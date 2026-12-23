[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge)](https://github.com/hacs/integration)
[![GitHub Release][releases-shield]][releases]
[![GitHub Activity][commits-shield]][commits]
[![License][license-shield]][license]

# ![HA][ha-logo] UniLED - The Universal Light Controller

This is a maintained fork of [monty68/uniled](https://github.com/monty68/uniled).
Version 2.2.7 fixes setup on Home Assistant versions that no longer export
`ATTR_COLOR_TEMP`. The fix has been confirmed working in Home Assistant by the
fork maintainer; other controllers have not all been retested.

### UniLED supports the following range of BLE LED controllers:

### 📱LED Chord
  - **SP107E** - SPI RGB(W) Controller

### 📱LED Hue
  - **SP110E** - SPI RGB(W) Controller

### 📱BanlanX
  - **SP601E** / **SP602E** / **SP608E** - Multi Channel SPI RGB Controllers
  - **SP611E** - SPI RGB Controller
  - **SP613E** - PWM RGB Controller
  - **SP614E** - PWM RGBW Controller
  - **SP6117** - SPI RGBW Controller
  - **SP620E** - USB SPI RGB Mini Controller
  - **SP621E** - Mini SPI RGB Controller
  - **SP623E** - Mini PWM RGB Controller
  - **SP624E** - Mini PWM RGBW Controller
  - **SP630E** - PWM/SPI RGB, RGBW, RGBCCT Controller
  - **SP631E** / **SP641E** - PWM Single Color Controllers
  - **SP632E** / **SP642E** - PWM CCT Controllers
  - **SP633E** / **SP643E** - PWM RGB Controllers
  - **SP634E** / **SP644E** - PWM RGBW Controllers
  - **SP635E** / **SP645E** - PWM RGBCCT Controllers
  - **SP636E** / **SP646E** - SPI Single Color Controllers
  - **SP637E** / **SP647E** - SPI CCT Controllers
  - **SP638E** / **SP648E** - SPI RGB Controllers
  - **SP639E** / **SP649E** - SPI RGBW Controllers
  - **SP63AE** / **SP64AE** - SPI RGBCCT Controllers

#### 💡Hints and Tips
1. For those devices that support "Effect Length", set the length to the number of LEDS.
  
#### 🧐 Notes:
1. These devices only support a single bluetooth connection at any one time. If you connect via the app, then HA will not be able to connect and visa versa, when HA is connected and controlling the device, you will not be able to connect to it via the app.
2. For those devices that support custom effects, such as the SP630E, UniLED only supports selecting the custom effect, you will have to disable the device in HA and use the android or IOS app to configure it first, then renable in HA.
3. HA will report certain entities, such as Effect Speed as being unavailable when the chosen effect does not support it, for example when using a solid effect, the effect speed will show as unavailable until a dynamic effect is selected. 

### 📱Hao Deng
#### **Basic** support for Hao Deng/Zengge BLE Mesh devices.
---

## 🚀 Installation

### HACS Automated Installation

You can install this component through [HACS](https://hacs.xyz/) to easily receive updates.

1. Open HACS and select **Custom repositories** from its three-dot menu.
2. Add `https://github.com/roabyd/uniled` with the category **Integration**.
3. Find **Universal Lighting Controllers** in HACS and download the latest release.
4. Restart Home Assistant.
5. Go to **Settings -> Devices & services -> Add integration** and search for
   **Universal Light Controller**.

If UniLED is already configured, back up Home Assistant before switching the HACS
repository from the original to this fork. Keep your existing UniLED integration
entries; there is no need to add your lights again. Do not install both repositories,
as they use the same `uniled` integration directory.

### Manual Installation

1. Using the tool of choice open the directory (folder) for your HA configuration (where you find `configuration.yaml`).
2. If you do not have a `custom_components` directory (folder) there, you need to create it.
3. In the `custom_components` directory (folder) create a new folder called `uniled`.
4. Download and extract the source ZIP from the [latest release](https://github.com/roabyd/uniled/releases/latest). Use _all_ the files from its `custom_components/uniled/` directory (folder).
5. Place the files you downloaded in the new directory (folder) you created.
6. Restart Home Assistant
7. In the HA UI go to "Settings" -> "Devices & Services" -> "Integrations" click "+" and search for "Universal Light Controller"

### Maintaining a fork

1. [Fork this repository](https://github.com/roabyd/uniled/fork) into your GitHub account.
2. Keep the original repository as the `upstream` Git remote and use your fork as `origin`.
3. Publish your maintenance branch to your fork. For manual installation, download
   `custom_components/uniled/` from that branch, replacing the installed integration,
   then restart Home Assistant. Back up your Home Assistant configuration first.
4. Merge tested fixes into your fork's default branch, update the version in
   `custom_components/uniled/manifest.json`, and publish a matching GitHub release.
   For HACS updates, add your fork's URL as a custom `Integration` repository instead
   of the original URL.

The light platform uses Home Assistant's Kelvin API. The legacy `color_temp` key
is retained internally for device compatibility, without importing the removed
`ATTR_COLOR_TEMP` constant from Home Assistant.

Run the focused compatibility tests with `python -m unittest discover -s tests -v`.
These tests use a minimal Home Assistant API without the removed constant; they
do not replace testing setup and Bluetooth control in a running Home Assistant instance.

BLE connections are released after a short idle period so controllers can advertise
again. If a device is still unavailable, check that it is powered, in range of a
connectable Home Assistant Bluetooth adapter or proxy, and not connected to its app.
Enable debug logging below if it does not recover.

### ✍️ Adding Devices and Model Identification Issues

UniLED does it's best to identify the exact model through a number of different mechanisms, however
if you are having difficulty adding a device, especially where it fails to identify the model. Then,
first try using the applicable Android/IOS app and ensure the device name is set to match the devices
model then attempt adding the device into Home Assistant. If it still fails, enable debugging (see below) in Home Assistant, re-attempt adding the device, then open an issue attaching the debug log 
output to assist with further invetigation.

## 🪲 Debugging

To debug the integration, add the following to your `configuration.yaml`

```yaml
logger:
  default: warning
  logs:
    custom_components.uniled: debug
```

## 🙋 Contributions are always welcomed!

If you want to contribute to UniLED, please read the [Contribution guidelines](CONTRIBUTING.md)

## 🎉 Acknowledgements
[monty68](https://github.com/monty68) created the original UniLED integration.
You can [support the original author](https://www.buymeacoffee.com/monty68).

[SleepyNinja](https://github.com/SleepyNinja0o) for the great work deciphering and developing code for Zengge BLE Mesh devices and which has been used as a basis to implement support in UniLED.

***

[uniled]: https://github.com/roabyd/uniled
[ha-logo]: docs/img/ha-logo-32x32.png
[SP107E]: docs/sp107e.md
[SP110E]: docs/sp110e.md
[SP601E]: docs/sp601e.md
[SP61xE]: docs/sp61Xe.md
[SP620E]: docs/sp620e.md
[Info]: info.md
[user_profile]: https://github.com/roabyd
[maintenance-shield]: https://img.shields.io/badge/maintainer-roabyd-blue.svg?style=for-the-badge
[buymecoffee]: https://www.buymeacoffee.com/monty68
[buymecoffeebadge]: https://img.shields.io/badge/buy%20me%20a%20coffee-donate-yellow.svg?style=for-the-badge
[hacsbadge]: https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge
[releases-shield]: https://img.shields.io/github/v/release/roabyd/uniled?display_name=release&include_prereleases&style=for-the-badge
[releases]: https://github.com/roabyd/uniled/releases
[commits-shield]: https://img.shields.io/github/last-commit/roabyd/uniled?style=for-the-badge
[commits]: https://github.com/roabyd/uniled/commits/main
[license]: https://github.com/roabyd/uniled/blob/main/LICENSE
[license-shield]: https://img.shields.io/github/license/roabyd/uniled.svg?style=for-the-badge
