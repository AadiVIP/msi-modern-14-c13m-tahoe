---
name: Bug report
about: Report a reproducible problem with this EFI or its documentation
title: "[bug] "
labels: bug
assignees: ""
---

<!--
Before filing:
1. Read docs/STATUS.md. Audio, Fn brightness, Fn volume/mute, Safari YouTube, and
   green-button full-screen lag are known issues.
2. Remove your real serial number, MLB, SystemUUID, ROM/Wi-Fi MAC, Apple ID, and
   personal paths from every log before posting.
3. Do not paste a whole EFI or a full config with real SMBIOS values.
-->

## Machine

- Laptop model / board:
- BIOS version:
- CPU / iGPU / RAM:
- Storage model and mode (VMD or AHCI):
- macOS build (`sw_vers`):
- OpenCore version:
- Config: Stage 1 (`config-install.plist`) or Stage 2 (`config.plist`):

## What happens

<!-- A clear description. Include the exact screen/app and whether it is reproducible. -->

## Steps to reproduce

1.
2.
3.

## Expected result

## Actual result

## Did you change anything?

- [ ] SMBIOS (own serial/MLB/UUID/ROM)
- [ ] BIOS settings
- [ ] EFI files (kexts, ACPI, config)
- [ ] Stage 2 user-space stack
- [ ] Nothing

## Evidence

Please attach the relevant files, sanitized:

- `sw_vers`
- `system_profiler SPDisplaysDataType`
- `system_profiler SPAudioDataType` (audio issues)
- `system_profiler SPBluetoothDataType` (Bluetooth issues)
- `kmutil showloaded` filtered for Lilu / VirtualSMC / NootedGreen / AirportItlwm /
  AppleALC / VoodooI2C / IntelBluetooth / BrightnessKeys
- `nvram boot-args`
- `pmset -g batt`
- `ioreg -c BrightnessKeys` and the exact Fn combination (hotkey issues)
- `zsh scripts/collect-logs.sh` output, reviewed for personal data

## Checks

- [ ] I read `docs/STATUS.md` and this is not one of the documented open issues.
- [ ] I generated my own SMBIOS and did not publish it.
- [ ] I removed serial/MLB/UUID/MAC/personal paths from the logs.
- [ ] I kept a bootable USB as a fallback.
