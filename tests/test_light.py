"""Light platform regression tests with a minimal Home Assistant API."""

import importlib
from pathlib import Path
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch


class CoordinatorEntity:
    """Stand-in for Home Assistant's generic coordinator base."""

    def __class_getitem__(cls, item):
        return cls


def module(name, **attributes):
    result = ModuleType(name)
    result.__dict__.update(attributes)
    return result


class LightCompatibilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1] / "custom_components"
        modules = {
            "custom_components": module("custom_components", __path__=[str(root)]),
            "custom_components.uniled": module(
                "custom_components.uniled", __path__=[str(root / "uniled")]
            ),
            "homeassistant.core": module(
                "homeassistant.core",
                HomeAssistant=object,
                callback=lambda function: function,
                CALLBACK_TYPE=object,
            ),
            "homeassistant.config_entries": module(
                "homeassistant.config_entries", ConfigEntry=object
            ),
            "homeassistant.helpers.event": module(
                "homeassistant.helpers.event", async_call_later=None
            ),
            "homeassistant.helpers.update_coordinator": module(
                "homeassistant.helpers.update_coordinator",
                CoordinatorEntity=CoordinatorEntity,
            ),
            "homeassistant.util.color": module(
                "homeassistant.util.color",
                color_temperature_to_rgbww=None,
                rgbww_to_color_temperature=None,
                color_temperature_kelvin_to_mired=lambda value: int(1000000 // value),
                color_temperature_mired_to_kelvin=lambda value: int(1000000 // value),
            ),
            "homeassistant.components.light": module(
                "homeassistant.components.light",
                **{
                    "ATTR_" + name.upper(): name
                    for name in (
                        "brightness", "color_mode", "color_temp_kelvin", "effect",
                        "rgb_color", "rgbw_color", "rgbww_color",
                        "supported_color_modes", "transition", "white",
                    )
                },
                LIGHT_TURN_ON_SCHEMA={},
                LightEntity=type("LightEntity", (), {}),
                LightEntityFeature=object,
                ColorMode=SimpleNamespace(COLOR_TEMP="color_temp", ONOFF="onoff"),
                color_supported=None,
            ),
            "custom_components.uniled.entity": module(
                "custom_components.uniled.entity",
                UniledUpdateCoordinator=object,
                UniledChannel=object,
                UniledEntity=type("UniledEntity", (), {}),
                Platform=object,
                async_uniled_entity_setup=None,
                AddEntitiesCallback=object,
                DOMAIN="uniled",
            ),
            "voluptuous": module("voluptuous"),
        }
        for name in (
            "homeassistant", "homeassistant.helpers", "homeassistant.components",
            "homeassistant.util", "homeassistant.helpers.entity_platform",
            "homeassistant.helpers.config_validation",
        ):
            modules[name] = module(name, __path__=[])
        cls.module_patch = patch.dict("sys.modules", modules)
        cls.module_patch.start()
        cls.addClassCleanup(cls.module_patch.stop)
        # Import the real platform without the removed ATTR_COLOR_TEMP export.
        cls.light = importlib.import_module("custom_components.uniled.light")

    def entity(self, state):
        entity = self.light.UniledLightEntity.__new__(self.light.UniledLightEntity)
        entity.channel = SimpleNamespace(has=state.__contains__, get=state.get)
        return entity

    def test_legacy_temperature_state_remains_supported(self):
        entity = self.entity({"color_temp": 250})
        self.assertEqual(entity.supported_color_modes, {"color_temp"})
        self.assertEqual(entity.color_temp_kelvin, 4000)
        self.assertEqual(entity.color_temp, 250)

    def test_kelvin_temperature_state_remains_supported(self):
        entity = self.entity({"color_temp_kelvin": 4000})
        self.assertEqual(entity.supported_color_modes, {"color_temp"})
        self.assertEqual(entity.color_temp_kelvin, 4000)
        self.assertEqual(entity.color_temp, 250)
