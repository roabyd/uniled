"""Regression tests for BLE connection recovery."""

import asyncio
import importlib
from pathlib import Path
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch


def module(name, **attributes):
    result = ModuleType(name)
    result.__dict__.update(attributes)
    return result


class BLEDevice:
    def __init__(self, address, name="light"):
        self.address = address
        self.name = name


class AdvertisementData:
    def __init__(self, rssi):
        self.rssi = rssi


class BleakError(Exception):
    pass


class BleakDBusError(BleakError):
    pass


class BleReconnectTest(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1] / "custom_components"
        modules = {
            "custom_components": module("custom_components", __path__=[str(root)]),
            "custom_components.uniled": module(
                "custom_components.uniled", __path__=[str(root / "uniled")]
            ),
            "bleak": module("bleak", __path__=[]),
            "bleak.backends": module("bleak.backends", __path__=[]),
            "bleak.backends.device": module("bleak.backends.device", BLEDevice=BLEDevice),
            "bleak.backends.scanner": module(
                "bleak.backends.scanner", AdvertisementData=AdvertisementData
            ),
            "bleak.backends.service": module(
                "bleak.backends.service",
                BleakGATTCharacteristic=object,
                BleakGATTServiceCollection=object,
            ),
            "bleak.exc": module("bleak.exc", BleakDBusError=BleakDBusError),
            "bleak_retry_connector": module(
                "bleak_retry_connector",
                BLEAK_RETRY_EXCEPTIONS=(BleakError, asyncio.TimeoutError),
                BleakClientWithServiceCache=object,
                BleakError=BleakError,
                BleakNotFoundError=type("BleakNotFoundError", (BleakError,), {}),
                BleakConnectionError=type("BleakConnectionError", (BleakError,), {}),
                retry_bluetooth_connection_error=None,
                ble_device_has_changed=None,
                close_stale_connections=AsyncMock(),
                establish_connection=AsyncMock(),
                get_device=AsyncMock(),
            ),
            "async_timeout": module("async_timeout", timeout=asyncio.timeout),
            "homeassistant": module("homeassistant", __path__=[]),
            "homeassistant.config_entries": module(
                "homeassistant.config_entries", ConfigEntry=object, ConfigEntryState=object
            ),
            "homeassistant.core": module("homeassistant.core", HomeAssistant=object),
            "homeassistant.helpers": module("homeassistant.helpers", __path__=[]),
            "homeassistant.helpers.debounce": module(
                "homeassistant.helpers.debounce", Debouncer=object
            ),
            "homeassistant.helpers.update_coordinator": module(
                "homeassistant.helpers.update_coordinator",
                DataUpdateCoordinator=object,
                UpdateFailed=Exception,
                ConfigEntryError=Exception,
            ),
        }
        cls.module_patch = patch.dict("sys.modules", modules)
        cls.module_patch.start()
        cls.addClassCleanup(cls.module_patch.stop)
        cls.ble = importlib.import_module("custom_components.uniled.lib.ble.device")
        cls.coordinator = importlib.import_module("custom_components.uniled.coordinator")

    def make_device(self, ble_device_callback=None):
        with patch.object(self.ble.UniledBleDevice, "match_known_device", return_value=None):
            device = self.ble.UniledBleDevice(
                {}, BLEDevice("AA:BB"), AdvertisementData(-70),
                ble_device_callback=ble_device_callback,
            )
        self.addCleanup(device._cancel_disconnect_timer)
        return device

    async def test_retry_uses_advertisement_received_during_connection(self):
        device = self.make_device()
        latest = BLEDevice("AA:BB", "new adapter")
        advertisement = AdvertisementData(-45)
        client = SimpleNamespace(address="AA:BB", services=object())

        async def connect(*args, ble_device_callback, **kwargs):
            self.assertIs(ble_device_callback(), device._ble_device)
            device.set_device_and_advertisement(latest, advertisement)
            self.assertIs(ble_device_callback(), latest)
            return client

        with (
            patch.object(self.ble, "close_stale_connections", new=AsyncMock()),
            patch.object(self.ble, "establish_connection", side_effect=connect),
            patch.object(self.ble.asyncio, "sleep", new=AsyncMock()),
            patch.object(device, "_resolve_characteristics", return_value=True),
            patch.object(device, "_async_pair_with_device", new=AsyncMock(return_value=True)),
            patch.object(device, "_async_start_notify", new=AsyncMock(return_value=True)),
        ):
            async with device._operation_lock:
                self.assertTrue(await device._async_ensure_connected())

        self.assertIs(device._advertisement_data, advertisement)
        device.set_device_and_advertisement(BLEDevice("CC:DD"), AdvertisementData(-20))
        self.assertIs(device._ble_device, latest)

    async def test_connection_uses_current_connectable_adapter_and_falls_back(self):
        latest = BLEDevice("AA:BB", "best adapter")
        lookup = unittest.mock.Mock(return_value=latest)
        device = self.make_device(lookup)
        with (
            patch.object(self.ble, "close_stale_connections", new=AsyncMock()) as close,
            patch.object(self.ble, "establish_connection", new=AsyncMock()) as connect,
            patch.object(self.ble.asyncio, "sleep", new=AsyncMock()),
            patch.object(device, "_resolve_characteristics", return_value=True),
            patch.object(device, "_async_pair_with_device", new=AsyncMock(return_value=True)),
            patch.object(device, "_async_start_notify", new=AsyncMock(return_value=True)),
        ):
            self.assertTrue(await device._async_ensure_connected())
            close.assert_awaited_once_with(latest)
            self.assertIs(connect.await_args.args[1], latest)
            lookup.return_value = None
            self.assertIs(connect.await_args.kwargs["ble_device_callback"](), latest)

    async def test_successful_send_schedules_and_resets_idle_disconnect(self):
        device = self.make_device()
        device._model = object()
        client = SimpleNamespace(
            address="AA:BB", is_connected=True, disconnect=AsyncMock()
        )
        device._client = client
        with patch.object(device, "_send_command", new=AsyncMock(return_value=True)):
            self.assertTrue(await device.send(b"\x01"))
            first_timer = device._disconnect_timer
            self.assertIsNotNone(first_timer)
            self.assertTrue(await device.send(b"\x02"))
            self.assertTrue(first_timer.cancelled())
            self.assertIsNot(device._disconnect_timer, first_timer)

        device._disconnect_with_timer()
        await device._timed_disconnect_task
        client.disconnect.assert_awaited_once()
        self.assertIsNone(device._client)

    async def test_stop_cancels_pending_disconnect_when_already_disconnected(self):
        device = self.make_device()
        device._reset_disconnect_timer()
        timer = device._disconnect_timer
        with patch.object(self.ble, "close_stale_connections", new=AsyncMock()):
            await device.stop()
        self.assertTrue(timer.cancelled())
        self.assertIsNone(device._disconnect_timer)

    async def test_idle_disconnect_waits_for_in_progress_operation(self):
        device = self.make_device()
        device._reset_disconnect_timer()
        async with device._operation_lock:
            first_timer = device._disconnect_timer
            device._disconnect_with_timer()
            self.assertTrue(first_timer.cancelled())
            self.assertIsNotNone(device._disconnect_timer)
            self.assertIsNone(device._timed_disconnect_task)

    async def test_notification_failure_disconnects_before_retry(self):
        for error in (
            BleakError("GATT failure"),
            BleakDBusError("D-Bus failure"),
            asyncio.TimeoutError(),
        ):
            with self.subTest(error=type(error).__name__):
                device = self.make_device()
                first = SimpleNamespace(
                    address="AA:BB",
                    is_connected=True,
                    services=object(),
                    start_notify=AsyncMock(side_effect=error),
                    disconnect=AsyncMock(),
                    write_gatt_char=AsyncMock(),
                )
                second = SimpleNamespace(
                    address="AA:BB",
                    is_connected=True,
                    services=object(),
                    start_notify=AsyncMock(),
                    disconnect=AsyncMock(),
                    write_gatt_char=AsyncMock(),
                )
                connect = AsyncMock(side_effect=[first, second])

                def resolve(services):
                    device._write_char = object()
                    device._notify_char = object()
                    return True

                with (
                    patch.object(self.ble, "close_stale_connections", new=AsyncMock()),
                    patch.object(self.ble, "establish_connection", new=connect),
                    patch.object(self.ble.asyncio, "sleep", new=AsyncMock()),
                    patch.object(device, "_resolve_characteristics", side_effect=resolve),
                ):
                    self.assertTrue(await device.send(b"\x01", retry=1))

                first.disconnect.assert_awaited_once()
                first.write_gatt_char.assert_not_awaited()
                second.start_notify.assert_awaited_once()
                second.write_gatt_char.assert_awaited_once()
                self.assertEqual(connect.await_count, 2)

    async def test_disconnected_client_cannot_report_successful_write(self):
        device = self.make_device()
        device._client = SimpleNamespace(is_connected=False)
        device._write_char = object()
        with self.assertRaises(self.ble.BleakConnectionError):
            await device._execute_commands_locked([b"\x01"])

    async def test_old_client_disconnect_does_not_cancel_current_timer(self):
        device = self.make_device()
        device._client = SimpleNamespace(address="AA:BB")
        device._reset_disconnect_timer()
        timer = device._disconnect_timer
        device._disconnected(SimpleNamespace(address="AA:BB"))
        self.assertIs(device._disconnect_timer, timer)
        self.assertFalse(timer.cancelled())

    async def test_options_availability_uses_last_poll_for_idle_ble_only(self):
        coordinator = self.coordinator.UniledUpdateCoordinator.__new__(
            self.coordinator.UniledUpdateCoordinator
        )
        coordinator.device = SimpleNamespace(
            name="light", available=False, transport="ble"
        )
        coordinator.last_update_success = True
        self.assertTrue(coordinator.device_available)
        coordinator.last_update_success = False
        self.assertFalse(coordinator.device_available)
        coordinator.last_update_success = True
        coordinator.device.transport = "mesh"
        self.assertFalse(coordinator.device_available)
        coordinator.device.available = True
        self.assertTrue(coordinator.device_available)
