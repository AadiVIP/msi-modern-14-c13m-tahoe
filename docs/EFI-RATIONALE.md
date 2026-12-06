# EFI rationale — why each piece is here

This is the companion to [`HARDWARE.md`](HARDWARE.md) and
[`INSTALL.md`](INSTALL.md). It explains the choices that are easy to get wrong, and
records where this build deliberately differs from the reference project.

Machine: MSI Modern 14 C13M (MS-14J1), i5-1335U, Iris Xe 80 EU, 16 GB.
Target: macOS Tahoe 26.7.1 (25G241). OpenCore 1.0.8 DEBUG.

## 1. ACPI SSDTs

All seven SSDTs are either generated from this laptop's own DSDT/SSDT dump or are the
small reference override noted below. The DSDT SHA-256 is
`8213A1922CC5736E95CFEB83FC7AD80B7F07D9FDDB1F257B32D5343508BE5AA9`.

| File | Size | Scope / effect | Why it is needed |
|---|---:|---|---|
| `SSDT-XOSI.aml` | 287 B | Root `XOSI` method; the config renames DSDT `_OSI` → `XOSI` | `TPD0._CRS` returns only `SBFI` while `OSYS < 0x07DC`. With XOSI answering "Windows 2015", `OSYS = 0x07DF` and `_CRS` returns the I2C `I2cSerialBus` + `GpioInt` that VoodooI2C needs |
| `SSDT-PLUG-ALT.aml` | 4,120 B | `\_SB.C000`–`C03F`, `plugin-type=1` on C000, `_STA` Darwin-only | The DSDT declares CPUs as `Device (PR00…)` (ACPI0007), not `Processor`. This is the OpenCore "PLUG-ALT" form for XCPM on hybrid CPUs |
| `SSDT-RTCAWAC.aml` | 78 B | Root `_INI` sets `STAS = One` only under Darwin | `\_SB.AWAC` and `\_SB.PC00.LPCB.RTC` are both gated by `STAS`. macOS has no AWAC driver, so the RTC must be selected |
| `SSDT-PNLF.aml` | 144 B | Device under `\_SB.PC00.GFX0`, `_UID 0x13`, `_STA 0x0B` under Darwin | Backlight control for the internal panel; scoped under the real GPU, not root |
| `SSDT-SBUS-MCHC.aml` | 232 B | `MCHC` and `BUS0` under `\_SB.PC00.SBUS` | Provides the SMBus device/path macOS expects; the DSDT has `SBUS` but not the expected `MCHC`/`BUS0` pair |
| `SSDT-USBX.aml` | 216 B | USB power properties | Proper USB power/current properties for macOS |
| `SSDT-USB-Reset.aml` | 110 B | Darwin-only `_STA` override for `\_SB.PC00.XHCI.RHUB` | Hides the ACPI RHUB device from macOS so all XHCI ports enumerate. This is what made the AX211 Bluetooth device appear reliably |

### SSDT-USB-Reset is not a reset

Despite the name, the AML is a tiny ACPI override:

```asl
Scope (\_SB.PC00.XHCI.RHUB)
{
    Method (_STA, 0, NotSerialized)
    {
        If (_OSI ("Darwin")) { Return (Zero) }
        Else { Return (0x0F) }
    }
}
```

It tells macOS the ACPI RHUB is absent, so macOS builds the USB topology from the
controller instead of the firmware's ACPI description. This was required for Bluetooth
on this machine. The shipped AML is the reference binary
(SHA-256 `724E382DA26C16A8960654B89D6657DC6C86382019AC847A7D58891285D0D172`); the
equivalent source is in `acpi-src/SSDT-USB-Reset.dsl` for documentation.

### SSDTs deliberately not included

| SSDT | Why omitted |
|---|---|
| `SSDT-EC` / fake EC | The real EC is `\_SB.PC00.LPCB.EC` (`PNP0C09`) and its `_STA` returns `0x0F` (or `0x1F` with `MBTS`). A fake EC would conflict. The battery is genuine; do not add `SSDT-EC0.aml` |
| `SSDT-GPI0` | `\_SB.GPI0` already exists with `_HID INTC1055` and `_STA 0x0F` |
| `SSDT-ALS0` | No ambient-light sensor is exposed |
| `SSDT-XPS-I2C` | XPS-specific I2C `_ADR` workaround; this machine's TPD0 is handled by XOSI + VoodooI2C |

The ACPI patch list contains exactly one entry: `_OSI` → `XOSI`, scoped with
`TableSignature = DSDT`. It is intentionally not applied to SSDTs, because
`SSDT-XOSI` itself calls the real `_OSI("Darwin")`.

## 2. Kexts

Order is deliberate: **Lilu first, VirtualSMC second**, then the rest. This overrides
the reference repository's order (which put IntelBluetooth before VirtualSMC); Lilu's
documentation requires the patch engine first.

| # | Kext | Version | Stage | Reason |
|---:|---|---|---|---|
| 1 | `Lilu.kext` | 1.7.2 | 1 + 2 | Patch engine required by WhateverGreen, NootedGreen, AppleALC, NVMeFix, RestrictEvents, BrightnessKeys, etc. Must load first |
| 2 | `VirtualSMC.kext` | 1.3.8 | 1 + 2 | SMC emulation. Must load second |
| 3 | `SMCBatteryManager.kext` | 1.3.8 | 1 + 2 | Battery status/charging info |
| 4 | `SMCProcessor.kext` | 1.3.8 | 1 + 2 | CPU temperature/sensor keys |
| 5 | `WhateverGreen.kext` | 1.7.1 | 1 + 2 | Framebuffer/GPU fixes and the `AAPL,ig-platform-id` / `device-id` path |
| 6 | `NootedGreen.kext` | 1.0.0 (prebuilt) | **2 only** | Tiger Lake/Iris Xe Metal acceleration. MinKernel 25.0.0. Disabled in Stage 1 |
| 7 | `AppleALC.kext` | 1.9.8 | 1 + 2 | ALC256 audio; layout-id 5. Audio is an open issue |
| 8 | `NVMeFix.kext` | 1.1.3 | 1 + 2 | NVMe power management/quirks for the Micron 2400 QLC/HMB drive. MinKernel 18.0.0 |
| 9 | `RestrictEvents.kext` | 1.1.6 | 1 + 2 | CPU name/`revcpu` handling and update-policy control |
| 10 | `CpuTopologyRebuild.kext` | 2.0.2 | **2 only** | Rebuilds P+E core topology for the 10C/12T hybrid CPU. Disabled in Stage 1 |
| 11 | `BrightnessKeys.kext` | 1.0.3 | 1 + 2 | Fn brightness keys. Loads, but the ACPI notification path is unresolved |
| 12 | `IntelBluetoothFirmware.kext` | 2.5.1 | 1 + 2 | AX211 Bluetooth firmware loader |
| 13 | `IntelBTPatcher.kext` | 2.5.1 | 1 + 2 | Intel Bluetooth patches |
| 14 | `BlueToolFixup.kext` | 2.7.3 | 1 + 2 | BlueTool compatibility on modern macOS. MinKernel 21.0.0 |
| 15 | `USBToolBox.kext` | 1.2.0 | 1 + 2 | Loader for the machine USB map |
| 16 | `UTBMap.kext` | 1.1 (generated) | 1 + 2 | Codeless map: 11 ports on `8086:51ED`, `port-count=15`, internal camera/BT/card reader marked 255 |
| 17 | `VoodooI2CServices.kext` (plugin) | 1.0 | 1 + 2 | VoodooI2C service; plugin order follows the reference |
| 18 | `VoodooGPIO.kext` (plugin) | 1.2 | 1 + 2 | Patched Tiger Lake LP GPIO `start` path; critical for `INTC1055` |
| 19 | `VoodooI2C.kext` | 2.9.1 (patched) | 1 + 2 | I2C HID transport; includes a `51E8` Alder/Raptor Lake PCI personality that official 2.9.1 lacks |
| 20 | `VoodooInput.kext` (plugin) | 1.1.7 | 1 + 2 | Input stack for VoodooI2CHID |
| 21 | `VoodooI2CHID.kext` | 1.0 | 1 + 2 | Synaptics I2C HID touchpad |
| 22 | `VoodooPS2Controller.kext` | 2.3.7 | 1 + 2 | PS/2 controller for the internal keyboard |
| 23 | `VoodooPS2Keyboard.kext` (plugin) | 2.3.7 | 1 + 2 | Internal PS/2 keyboard |
| 24 | `VoodooPS2Mouse.kext` (plugin) | 2.3.7 | 1 + 2 | PS/2 mouse fallback |
| 25 | `VoodooPS2Trackpad.kext` (plugin) | 2.3.7 | 1 + 2 | PS/2 trackpad fallback; the real touchpad is I2C |
| 26 | `XHCI-unsupported.kext` | 0.9.2 (codeless) | 1 + 2 | Adds the `AppleUSBXHCISPT 600` personality for `8086:51ED` (and `8086:7AE0`); Tahoe's native XHCI list does not include this controller |
| 27 | `itlwm.kext` | 2.3.0 | **disabled** | Intel AX211 fallback; needs HeliPort. Disabled in favour of AirportItlwm |
| 28 | `AirportItlwm.kext` | 2.4.0-alpha | 1 + 2 | Native IO80211Family/Skywalk Wi-Fi; no HeliPort. MinKernel 25.0.0, MaxKernel 25.99.99 |

### Kext exceptions (documented, not official releases)

- **NootedGreen**: no official GitHub release. The EFI uses the prebuilt kext from the
  pinned reference EFI snapshot:
  SHA-256 `8DB5CE949E77E534ACFBF737D596ECFBBD59CADB519A912894CC6CFFE48CEAFA`
  (528,160 bytes). [`STAGE2.md`](STAGE2.md) documents rebuilding it with the reference
  scripts.
- **VoodooI2C / VoodooGPIO / VoodooI2CHID 2.9.1**: the reference-patched prebuilt
  includes the `51E8` PCI personality and the Tiger Lake LP GPIO fix. Official 2.9.1
  lacks `51E8`. If you must use official 2.9.1, add `-vi2c-force-polling` and expect
  polling-only behavior.
- **AirportItlwm 2.4.0-alpha**: the unmodified release build from laobamac's fork of
  itlwm (commit `738d4c6`, GPL-2.0). It links Tahoe's own IO80211Family/Skywalk.
- **HfsPlus.efi** is Apple's binary from `acidanthera/OcBinaryData`, not an OpenCore
  release asset.

## 3. Drivers

| Driver | Enabled | Why |
|---|---|---|
| `OpenRuntime.efi` | yes | Required OpenCore runtime services (NVRAM, boot variables, memory fixes) |
| `HfsPlus.efi` | yes | HFS+ filesystem support for HFS+ installer media. APFS is handled by OpenCore's APFS driver |
| `ResetNvramEntry.efi` | yes | Adds "Reset NVRAM" to the picker; useful when changing SMBIOS/boot-args |

No `OpenCanopy.efi` (the picker is `Builtin`), no `AudioDxe.efi` (no OpenCore audio),
and no `OpenShell.efi` (not needed for normal use).

## 4. Config decisions

### 4.1 Booter

| Quirk | Value | Reason |
|---|---|---|
| `AvoidRuntimeDefrag` | true | Standard runtime defrag fix |
| `DevirtualiseMmio` | true | Reference uses it for this firmware class; may be needed for MMIO mapping |
| `MmioWhitelist` | 3 entries (`0xC0000000`, `0xF9000000`, `0xFF000000`) | Reference values; entries are only applied if present in the firmware memory map |
| `EnableSafeModeSlide` | true | Safe-mode slide support |
| `FixupAppleEfiImages` | true | Fixes Apple EFI image quirks on newer firmware |
| `ProtectUefiServices` | true | Protects UEFI runtime services from macOS |
| `ProvideCustomSlide` | true | Slide selection |
| `RebuildAppleMemoryMap` | true | Rebuilds the memory map for macOS |
| `SetupVirtualMap` | false | Reference value for this generation; try `true` if early boot fails |
| `SyncRuntimePermissions` | true | Syncs runtime permissions |
| `EnableWriteUnprotector` | false | Not needed on this firmware generation |

The MMIO whitelist is the item most likely to need local tuning. If the first verbose
boot hangs before the kernel or reports MMIO errors:

1. Boot with `-v` and capture the OpenCore log (`Target 67` writes it).
2. Try `DevirtualiseMmio=false`.
3. If that fixes it, leave it false; otherwise add the runtime MMIO ranges shown in the
   log to `MmioWhitelist` and retest.

### 4.2 Kernel

| Setting | Value | Reason |
|---|---|---|
| `Emulate > Cpuid1Data` | `55060A00000080000000000000000000` | Required CPUID spoof from the build specification/reference |
| `Emulate > Cpuid1Mask` | `FFFFFFFF0000FF000000000000000000` | Mask matching the data above |
| `ProvideCurrentCpuInfo` | true | Hybrid CPU topology |
| `AppleXcpmCfgLock` | true | Handles CFG Lock when the BIOS hides it |
| `CustomSMBIOSGuid` | true | Required with `UpdateSMBIOSMode=Custom` |
| `DisableIoMapper` | true | Avoids IOMMU/VT-d dependency; VT-d can stay enabled |
| `DisableLinkeditJettison` | true | Lilu/kext compatibility on modern macOS |
| `PanicNoKextDump` | true | Cleaner panic output |
| `PowerTimeoutKernelPanic` | true | Standard power-management fix |
| `SetApfsTrimTimeout` | -1 | Do not force TRIM timeout; lets macOS/SSD decide |
| `XhciPortLimit` | false | The USB map is the correct fix; the port-limit patch is unnecessary on Tahoe |
| `Kernel > Patch` | empty | The reference's three HT patches were disabled; not needed here |

### 4.3 DeviceProperties

**iGPU `PciRoot(0x0)/Pci(0x2,0x0)` — Tiger Lake spoof for Iris Xe:**

| Key | Value |
|---|---|
| `AAPL,ig-platform-id` | `0000499A` |
| `device-id` | `499A0000` |
| `AAPL,slot-name` | `built-in` |
| `built-in` | `00` |
| `complete-modeset` | `01000000` |
| `enable-max-pixel-clock-override` | `01000000` |
| `force-online` | `01000000` |
| `framebuffer-patch-enable` | `01000000` |
| `hda-gfx` | `onboard-1` |
| `model` | `Intel Iris Xe Graphics` |
| `rps-control` | `01000000` |

**HDA `PciRoot(0x0)/Pci(0x1f,0x3)` — ALC256:**

| Key | Value |
|---|---|
| `hda-gfx` | `onboard-1` |
| `layout-id` | `05000000` (layout 5) |

The spoof is present in both stages. Stage 1 simply has NootedGreen disabled; this keeps
the GPU identity stable between stages.

### 4.4 NVRAM / boot arguments

`NVRAM > Add > 7C436110-AB2A-4BBB-A880-FE41995C9F82`:

**Stage 1:**

```text
-v debug=0x100 keepsyms=1 -vi2c-force-polling
```

**Stage 2:**

```text
IGLogLevel=3 -ngreentglwithgfx -allow3d -disablegfxfirmware
ngreen-dmc=adlp -ngreenv189 -ngreenkeepefi -ngreenxefix -ngreenfixbootmode
amfi_get_out_of_my_way=1 ngreenSched=4 ngreenV142=3 ngreenblmax=17777
gfxrst=1 ngreenpm=22 ngreen-eu=80 ngreen-l3=6 -ngreenpm
-v debug=0x100 keepsyms=1
```

`boot-args` is also listed under `NVRAM > Delete` for the same GUID. This is required:
otherwise OpenCore reports `ignored, exists` and the old boot arguments remain.

Other NVRAM entries:

| Key | Value | Reason |
|---|---|---|
| `csr-active-config` | `130a0000` (0x0A13) | Partial SIP disable for the NootedGreen user-space stack |
| `revcpu` | 1 | RestrictEvents CPU name |
| `revcpuname` | `13th Gen Intel(R) Core(TM) i5-1335U` | Correct CPU branding |
| `revpatch` | `sbvmm,cpuname` | RestrictEvents options |
| `SystemAudioVolume` | `46` (0x46) | Default volume |
| `bluetoothExternalDongleFailed` | `00` | Bluetooth compatibility |
| `bluetoothInternalControllerInfo` | 14 zero bytes | Bluetooth compatibility |
| `run-efi-updater` | `No` | Prevent firmware/EFI updates from macOS |
| `DefaultBackgroundColor` | `00000000` | Black picker background |

### 4.5 PlatformInfo / SMBIOS

The published configs are **sanitized**. The values below are placeholders; generate
your own before using iCloud/iMessage.

| Field | Placeholder |
|---|---|
| `SystemProductName` | `MacBookPro16,2` |
| `SystemSerialNumber` | `C02AAAAAAAAAA` |
| `MLB` | `C02AAAAAAAAAAAAAA` |
| `SystemUUID` | `00000000-0000-0000-0000-000000000000` |
| `ROM` | `112233445566` |
| `ProcessorType` | `3841` |
| `SpoofVendor` | true |
| `UpdateSMBIOSMode` | `Custom` |
| `CustomSMBIOSGuid` | true |
| `Automatic` | true |
| `UpdateDataHub` / `UpdateNVRAM` / `UpdateSMBIOS` | true |
| `UseRawUuidEncoding` | false |

`MacBookPro16,2` is the Ice Lake 13-inch MacBook Pro (2020, four Thunderbolt 3 ports).
It is the reference SMBIOS used by the Iris Xe Tahoe project and the closest Apple model
for this GPU spoof. The original build used a generated serial/MLB/UUID and the local
AX211 MAC as ROM; those values are deliberately not published.

### 4.6 Misc / Debug / Security

| Setting | Value | Reason |
|---|---|---|
| `Misc > Debug > Target` | `67` | Required logging target; writes the OpenCore log and enables boot logging |
| `Misc > Debug > LogModules` | `*` | Log all modules |
| `Misc > Debug > DisplayLevel` | `2147483714` | Reference value |
| `Misc > Security > SecureBootModel` | `Disabled` | Required; the build is unsigned |
| `Misc > Security > DmgLoading` | `Signed` | Standard |
| `Misc > Security > ScanPolicy` | `0` | Show all installers/drives |
| `Misc > Security > Vault` | `Optional` | No vault |
| `Misc > Security > BlacklistAppleUpdate` | true | Prevent unwanted Apple firmware updates |
| `Misc > Security > ExposeSensitiveData` | `6` | Standard |
| `Misc > Boot > PickerMode` | `Builtin` | No OpenCanopy |
| `Misc > Boot > PickerAttributes` | `17` | Reference |
| `Misc > Boot > HideAuxiliary` | false (Stage 1) / true (Stage 2) | Stage 1 must show the installer/recovery entry; Stage 2 can hide auxiliary entries |
| `Misc > Boot > Timeout` | 0 (Stage 1) / 1 (Stage 2) | Stage 1 waits for a deliberate selection; Stage 2 auto-boots after 1 s |
| `Misc > Boot > PollAppleHotKeys` | true | Apple hotkeys |

### 4.7 UEFI

| Setting | Value | Reason |
|---|---|---|
| `ConnectDrivers` | true | Connect all UEFI drivers |
| `APFS > EnableJumpstart` | true | APFS volume support |
| `APFS > MinDate` / `MinVersion` | -1 / -1 | Allow all APFS versions |
| `Output > Resolution` | 1024x768 (Stage 1) / Max (Stage 2) | Installer readability / native max |
| `Output > ProvideConsoleGop` | true | Console GOP |
| `Output > TextRenderer` | `BuiltinGraphics` | Reference |
| `Quirks > ReleaseUsbOwnership` | true | USB handover |
| `Quirks > RequestBootVarRouting` | true | Boot-entry routing |
| `Quirks > ResizeGpuBars` | -1 | Do not modify GPU BARs |
| `Quirks > ResizeUsePciRbIo` | false | Reference |

## 5. Deviations from the reference build

| Reference | This build | Why |
|---|---|---|
| Kext order started Lilu → IntelBluetooth → BlueToolFixup | Lilu → VirtualSMC → rest | Lilu/VirtualSMC dependency order |
| Stage 2 used `AirportItlwm`; install config used `itlwm` | `AirportItlwm` in both stages; `itlwm` disabled | Native Wi-Fi without HeliPort; one stack for both stages |
| `UTBDefault.kext` placeholder | Machine-generated `UTBMap.kext` | Real 11-port map from this laptop's USBToolBox discovery |
| XPS-specific SSDTs (`SSDT-EC`, `SSDT-GPI0`, `SSDT-ALS0`, `SSDT-USB-Reset`, `SSDT-XPS-I2C`) | Omitted except `SSDT-USB-Reset` | This machine has a real EC, real GPI0, no ALS, and no XPS I2C workaround; `SSDT-USB-Reset` was added later because it fixed Bluetooth |
| `DisableIoMapper=false` | `true` | Avoids relying on an unknown MSI VT-d state; VT-d can remain enabled |
| Reference ACPI patches for PNLF/OSID/GPI0 | Only `_OSI` → `XOSI` | This DSDT has no `OSID`; PNLF is a GNVS field, not a device; GPI0 is already enabled |
| Reference `Misc > Debug > Target` 65/0 | 67 both stages | User requirement |
| Reference SMBIOS serials | Sanitized placeholders | The public repo must not contain the test unit's identity |
| Reference built NootedGreen from source | Prebuilt pinned kext + documented source build | NootedGreen has no official release; the prebuilt is pinned and hashed, with a reproducible source path |
| Reference Bluetooth kexts 2.4.0 | 2.5.1 / 2.5.1 / 2.7.3 | The newer set, combined with `SSDT-USB-Reset`, made the AX211 work |

## 6. Validation

- `ocvalidate` 1.0.8:
  - `config-install.plist`: **No issues found**
  - `config.plist`: **No issues found**
- `scripts/verify-efi.py`: checks required boot-args, CPUID, SMBIOS fields, kext order,
  kext/ACPI/driver paths, `itlwm`/`AirportItlwm` state, `SSDT-USB-Reset`, layout-id,
  and quirks.
- EFI manifest: `logs/efi-manifest.csv` — 77 files with SHA-256.

The build is structurally valid. Hardware behavior (BIOS settings, VMD, Secure Boot,
touchpad, Wi-Fi, Bluetooth, audio nodes, GPU topology) still requires the manual checks
in [`INSTALL.md`](INSTALL.md). Audio and Fn keys remain open issues.
