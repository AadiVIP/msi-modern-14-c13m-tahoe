# License files

The root [`LICENSE`](../LICENSE) is the MIT license for the original documentation,
scripts, and SSDT sources in this repository.

Third-party components keep their own licenses:

| File | Covers |
|---|---|
| `NootedGreen-TSNP-1.0.txt` | `EFI/OC/Kexts/NootedGreen.kext`, the NootedGreen project, and the reference project it comes from |
| `itlwm-GPL-2.0.txt` | `EFI/OC/Kexts/AirportItlwm.kext`, `itlwm.kext`, and the GPL-2.0 VoodooI2C/VoodooGPIO/VoodooI2CHID bundles (the full GPL-2.0 text) |

Other components (OpenCore, Lilu, VirtualSMC, WhateverGreen, AppleALC, NVMeFix,
RestrictEvents, BrightnessKeys, VoodooPS2, VoodooI2C, USBToolBox, IntelBluetoothFirmware,
and the rest) keep the licenses of their upstream repositories. See
[`../NOTICE.md`](../NOTICE.md) for links and provenance.

`HfsPlus.efi` is an Apple binary distributed via acidanthera/OcBinaryData. No Apple
license is granted; it is included only so the EFI can boot HFS+ media.

If you redistribute this repository, keep `LICENSE`, `NOTICE.md`, and the files in this
directory. Do not remove third-party notices.
