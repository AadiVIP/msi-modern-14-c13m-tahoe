# Third-party notices and provenance

This repository contains original documentation, scripts, and SSDT sources, plus
third-party binaries needed to boot the machine. The original content is MIT (see
`LICENSE`). The third-party components keep their own licenses.

## Main components

| Component | Where | License / provenance |
|---|---|---|
| OpenCorePkg 1.0.8 | `EFI/BOOT/BOOTx64.efi`, `EFI/OC/OpenCore.efi`, `EFI/OC/Drivers/` | BSD-3-Clause; [acidanthera/OpenCorePkg](https://github.com/acidanthera/OpenCorePkg) |
| Lilu 1.7.2 | `EFI/OC/Kexts/Lilu.kext` | BSD-3-Clause; [acidanthera/Lilu](https://github.com/acidanthera/Lilu) |
| VirtualSMC 1.3.8 + SMCBatteryManager / SMCProcessor | `EFI/OC/Kexts/` | BSD-3-Clause; [acidanthera/VirtualSMC](https://github.com/acidanthera/VirtualSMC) |
| WhateverGreen 1.7.1 | `EFI/OC/Kexts/WhateverGreen.kext` | BSD-3-Clause; [acidanthera/WhateverGreen](https://github.com/acidanthera/WhateverGreen) |
| AppleALC 1.9.8 | `EFI/OC/Kexts/AppleALC.kext` | BSD-3-Clause; [acidanthera/AppleALC](https://github.com/acidanthera/AppleALC) |
| NVMeFix 1.1.3 | `EFI/OC/Kexts/NVMeFix.kext` | BSD-3-Clause; [acidanthera/NVMeFix](https://github.com/acidanthera/NVMeFix) |
| RestrictEvents 1.1.6 | `EFI/OC/Kexts/RestrictEvents.kext` | BSD-3-Clause; [acidanthera/RestrictEvents](https://github.com/acidanthera/RestrictEvents) |
| BrightnessKeys 1.0.3 | `EFI/OC/Kexts/BrightnessKeys.kext` | BSD-3-Clause; [acidanthera/BrightnessKeys](https://github.com/acidanthera/BrightnessKeys) |
| VoodooPS2Controller 2.3.7 | `EFI/OC/Kexts/VoodooPS2Controller.kext` | See upstream; [acidanthera/VoodooPS2](https://github.com/acidanthera/VoodooPS2) |
| VoodooI2C 2.9.1 (patched) + VoodooGPIO / VoodooI2CHID / VoodooInput | `EFI/OC/Kexts/VoodooI2C.kext`, `VoodooI2CHID.kext` | GPL-2.0; [VoodooI2C/VoodooI2C](https://github.com/VoodooI2C/VoodooI2C). The prebuilt is the reference project's patched 2.9.1 (51E8 personality + Tiger Lake LP GPIO fix). GPL-2.0 text: `licenses/itlwm-GPL-2.0.txt`; source is available at the upstream repository and the reference project's pinned tree |
| USBToolBox 1.2.0 + UTBMap 1.1 | `EFI/OC/Kexts/` | See upstream; [USBToolBox](https://github.com/USBToolBox/kext). UTBMap is a machine-generated codeless map |
| XHCI-unsupported 0.9.2 | `EFI/OC/Kexts/XHCI-unsupported.kext` | See upstream; [RehabMan/OS-X-USB-Inject-All](https://github.com/RehabMan/OS-X-USB-Inject-All) / acidanthera forks |
| CpuTopologyRebuild 2.0.2 | `EFI/OC/Kexts/CpuTopologyRebuild.kext` | See upstream; [b00t0x/CpuTopologyRebuild](https://github.com/b00t0x/CpuTopologyRebuild) |
| IntelBluetoothFirmware 2.5.1, IntelBTPatcher 2.5.1 | `EFI/OC/Kexts/` | GPL-2.0; [OpenIntelWireless/IntelBluetoothFirmware](https://github.com/OpenIntelWireless/IntelBluetoothFirmware). Contains Intel Bluetooth firmware under Intel's firmware license |
| BlueToolFixup 2.7.3 | `EFI/OC/Kexts/BlueToolFixup.kext` | See upstream; [acidanthera/BrcmPatchRAM](https://github.com/acidanthera/BrcmPatchRAM) |
| itlwm 2.3.0 | `EFI/OC/Kexts/itlwm.kext` (disabled) | GPL-2.0; [OpenIntelWireless/itlwm](https://github.com/OpenIntelWireless/itlwm) |
| AirportItlwm 2.4.0-alpha | `EFI/OC/Kexts/AirportItlwm.kext` | GPL-2.0; laobamac's itlwm fork at commit `738d4c6`; executable SHA-256 `259BAC9432BFFA8BF9C73411D8AC8F4A854552375E9F60BA0870EA3151ED973C`. Contains Intel Wi-Fi firmware under Intel's firmware license. License text: `licenses/itlwm-GPL-2.0.txt` |
| NootedGreen 1.0.0 | `EFI/OC/Kexts/NootedGreen.kext` | Thou Shalt Not Profit License 1.0 (the NootedGreen license). Prebuilt from the reference EFI; executable SHA-256 `8DB5CE949E77E534ACFBF737D596ECFBBD59CADB519A912894CC6CFFE48CEAFA`. Upstream: [sgiammori/NootedGreen](https://github.com/sgiammori/NootedGreen). License text: `licenses/NootedGreen-TSNP-1.0.txt` |
| `SSDT-USB-Reset.aml` | `EFI/OC/ACPI/SSDT-USB-Reset.aml` | From the reference project (TSNP 1.0); SHA-256 `724E382DA26C16A8960654B89D6657DC6C86382019AC847A7D58891285D0D172`. The equivalent `.dsl` in `acpi-src/` is original MIT content |
| HfsPlus.efi | `EFI/OC/Drivers/HfsPlus.efi` | Apple binary distributed via [acidanthera/OcBinaryData](https://github.com/acidanthera/OcBinaryData); no Apple license is granted. Included only for HFS+ boot-media compatibility |
| ResetNvramEntry.efi | `EFI/OC/Drivers/ResetNvramEntry.efi` | OpenCorePkg, BSD-3-Clause |

## Reference project

The Tiger Lake user-space stack, the pinned NootedGreen build, the patched VoodooI2C
prebuilt, `SSDT-USB-Reset.aml`, and the `xe-brilho` / `xe-res` tools come from:

- [JulioNectar/Hackintosh-XPS13Plus-IrisXe-Tahoe](https://github.com/JulioNectar/Hackintosh-XPS13Plus-IrisXe-Tahoe),
  tested snapshot commit `24450b476d7ca025b83c85d7b8362caf3234d2f2`.
  That project is distributed under the Thou Shalt Not Profit License 1.0 (the
  NootedGreen license). Its `NOTICE.md` documents the Apple driver bundles, HookCase,
  BlackHole, SOF firmware, and other components.

This repository does **not** redistribute Apple's Tiger Lake driver bundles, HookCase,
BlackHole, or Intel SOF firmware. The Stage 2 installer downloads/builds them on the
user's machine; see `docs/STAGE2.md`.

## Apple, Intel, MSI

Apple, macOS, Metal, and related names are trademarks of Apple Inc. Intel and Iris Xe
are trademarks of Intel Corporation. MSI and Modern 14 are trademarks of Micro-Star
International. This project is not affiliated with or endorsed by any of them.

## No warranty

The EFI and documentation are provided "as is", without warranty of any kind. A
hackintosh install can break bootloaders, erase disks, or void warranties. You are
responsible for your own backups and BIOS changes.
