# MSI Modern 14 C13M — macOS Tahoe 26.7.1 OpenCore EFI

OpenCore 1.0.8 EFI and field notes for running **macOS Tahoe 26.7.1 (25G241)** on the
**MSI Modern 14 C13M (MS-14J1)**: Intel Core i5-1335U, Iris Xe 80 EU, 16 GB RAM,
Intel AX211 Wi-Fi/Bluetooth, Realtek ALC256 audio, Synaptics I2C touchpad.

This is a **machine-specific** EFI built from this laptop's own ACPI tables, USB map,
and PCI IDs. It is not a generic Raptor Lake config. Read the status below before you
download it.

> ## Status: it boots and runs, but it is not finished
>
> **Working on the test unit:** macOS 26.7.1 installs and boots, Metal 2 GPU
> acceleration, native 1920×1080, Wi-Fi, Bluetooth, battery, keyboard, touchpad,
> USB.
>
> **Not working on the test unit:** **internal audio (no sound)**, **Fn brightness
> keys**, **Fn volume/mute keys**, and **YouTube playback in Safari**. The green-button
> full-screen transition can lag for a few seconds in some apps. The machine still
> boots from USB; internal-disk boot is documented but not configured in this release.
>
> These are documented as open issues, not hidden. If you need working audio or
> Fn keys today, this EFI is a starting point, not a finished daily driver.

## At a glance

| Item | Value |
|---|---|
| Laptop | MSI Modern 14 C13M (MS-14J1), BIOS E14J1IMS.314 |
| CPU | Intel Core i5-1335U, 10C/12T (2 P-cores + 8 E-cores) |
| iGPU | Intel Iris Xe `8086:A7A1`, 80 EU, spoofed to Tiger Lake `9A49` |
| RAM | 16 GB DDR4-3200 (2 × 8 GB) |
| Storage | Micron 2400 512 GB NVMe (must be switched from Intel VMD to AHCI) |
| Wi-Fi / Bluetooth | Intel AX211 (`8086:51F1` / USB `8087:0033`) |
| Audio | Realtek ALC256 (`10EC:0256`), AppleALC layout-id 5 — **no sound yet** |
| Touchpad | Synaptics I2C HID on Intel I2C `8086:51E8` |
| OpenCore | 1.0.8 DEBUG |
| SMBIOS | `MacBookPro16,2` — **placeholders; generate your own** |
| Target | macOS Tahoe 26.7.1 (25G241) |

## What works / what doesn't

Tested on the machine described above, Stage 2, macOS 26.7.1 (25G241). See
[`docs/STATUS.md`](docs/STATUS.md) for the full test log and evidence.

| Area | Status | Notes |
|---|---|---|
| macOS install and boot | ✅ Works | Stage 1 installer and Stage 2 daily boot from USB |
| Internal-disk boot | 🚧 Not configured | Copy `EFI/OC` to the internal ESP and add a firmware entry; see [`docs/INSTALL.md`](docs/INSTALL.md#9-boot-without-the-usb-internal-esp) |
| GPU acceleration | ✅ Works | NootedGreen + Tiger Lake user-space stack; Metal 2 |
| Display | ✅ Works | Native 1920×1080; HiDPI optional with `xe-res` |
| Wi-Fi (AX211) | ✅ Works | `AirportItlwm` 2.4.0-alpha; native menu, no HeliPort |
| Bluetooth (AX211) | ✅ Works | `SSDT-USB-Reset` + IntelBluetoothFirmware 2.5.1 / BlueToolFixup 2.7.3 |
| Battery | ✅ Works | Real MSI EC (`MYEC=1`); "Service Recommended" is genuine wear |
| Keyboard | ✅ Works | PS/2 via VoodooPS2 |
| Touchpad | ✅ Works on the test unit | Patched VoodooI2C 2.9.1 for `51E8`; verify gestures on your revision |
| USB ports | ✅ Works | Machine-specific `UTBMap.kext`; camera not verified |
| **Internal audio** | ❌ **No sound** | AppleALC 1.9.8 + layout-id 5 load, but no output; try other layouts (see below) |
| **Fn brightness keys** | ❌ **Do not work** | `BrightnessKeys` loads, but the ACPI `BRTN` path never fires; use `xe-brilho` or the Displays slider |
| **Fn volume / mute keys** | ❌ **Do not work** | No ACPI `VOLD`/`VOLU`/`MUTE` handler; use the menu-bar slider or `osascript` |
| **Safari YouTube** | ❌ **Reported broken** | Likely tied to the missing audio output and WebKit's GPU process; use Chrome/Firefox |
| Green-button full screen | ⚠️ Lag | A few seconds in some apps; Terminal is smooth. Open issue |
| Sleep / wake | ⚠️ Untested | Do not rely on it until you test it |
| HDMI / external display | ⚠️ Untested | Framebuffer port mapping may need work |
| Camera | ⚠️ Untested | USB `5986:211B`; mapped as internal |
| Microphone | ⚠️ Untested | Blocked by the audio issue |
| AirDrop / Handoff | ❌ Not supported | `AirportItlwm` does not provide AWDL |
| iMessage / FaceTime | ⚠️ Untested | Requires your own valid SMBIOS; not guaranteed |
| DRM / Apple TV / Netflix | ⚠️ Likely limited | No hardware FairPlay path on this hackintosh |
| Fingerprint reader | ❌ Not supported | No macOS driver |

### The three issues people ask about first

**1. No sound.** `AppleALC.kext` 1.9.8 is injected with `layout-id = 05000000` on
`PciRoot(0x0)/Pci(0x1f,0x3)`, but the internal speakers produce nothing. Headphones
and the internal microphone have not been verified. This is an open issue. Quick
things to try are in [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md#no-audio):
check that macOS sees an output device, try `alcid=21`, `69`, `11`, `13`, `28`, `56`,
or `57`, and capture `system_profiler SPAudioDataType` + `ioreg` output for a bug
report.

**2. Fn brightness/volume keys do nothing.** The top row may be sending plain F-keys
(the live test saw `^[[18~` = F7), and the MSI EC's brightness path (`_QB7`/`_QB8` →
`BRTN`) is gated by a GNVS field (`DIDX`) that NootedGreen does not populate. The
volume/mute keys have no ACPI handler at all. Workarounds: `xe-brilho` from the
reference project for brightness, and the menu-bar volume slider or
`osascript -e 'set volume output volume 50'` for volume. Details and diagnostics are
in [`docs/STATUS.md`](docs/STATUS.md#fn--media-keys) and
[`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md#fn-keys-do-nothing).

**3. Safari YouTube does not play.** The reference project notes that Safari video
needs a working audio output device; this machine currently has none. Chrome with GPU
compositing is the known-good path. Installing a virtual output such as BlackHole may
also unblock Safari. This is not a GPU-acceleration failure by itself.

## Quick start

> **Fresh install?** The repo ships **Stage 2** as `EFI/OC/config.plist` because that
> is the working daily-driver config. Before booting a bare installer, swap Stage 1
> in. See [The two configs](#the-two-configs).

1. **Read** [`docs/STATUS.md`](docs/STATUS.md) and
   [`docs/INSTALL.md`](docs/INSTALL.md) first. Keep the printable
   [`docs/CHECKLIST.md`](docs/CHECKLIST.md) open while you work.
2. **Back up** your existing EFI, Windows boot files, and personal data. A VMD→AHCI
   change can break Windows until the safe-mode procedure is done.
3. **BIOS:** disable Secure Boot and Fast Boot, switch Intel VMD/RST to **AHCI**,
   keep UEFI boot. Details in [`docs/INSTALL.md`](docs/INSTALL.md#2-bios).
4. **Make the installer USB**, copy this `EFI` folder to its EFI partition, and make
   **Stage 1** the active `config.plist`.
5. **Install macOS**, then boot the new install with Stage 1 and confirm the desktop.
6. **Install the Stage 2 acceleration stack** (the EFI's `NootedGreen.kext` alone is
   not enough for Metal). Follow [`docs/STAGE2.md`](docs/STAGE2.md).
7. **Switch to Stage 2** (`config.plist`) and verify with
   `scripts/check-stage2.sh`.
8. **Optional:** move OpenCore to the internal ESP and keep the USB as recovery.

## The two configs

OpenCore always loads the file named `config.plist`.

| File | Stage | What it does |
|---|---|---|
| `EFI/OC/config.plist` | **Stage 2** | NootedGreen **on**, full acceleration boot-args. This is the daily-driver config in this repo. |
| `EFI/OC/config-install.plist` | **Stage 1** | NootedGreen **off**, verbose, `-vi2c-force-polling`. Use this for the installer and first boot. |

**Fresh install — make Stage 1 active before booting the installer:**

```sh
cd /Volumes/<USB>/EFI/OC
mv config.plist config-stage2.plist
mv config-install.plist config.plist
```

On Windows:

```bat
cd /d X:\EFI\OC
ren config.plist config-stage2.plist
ren config-install.plist config.plist
```

Keep `config-stage2.plist` on the EFI. After macOS and the Stage 2 stack are installed,
swap them back. Do **not** boot Stage 2 on the bare installer: it enables NootedGreen,
which expects the installed Tiger Lake driver stack.

## What is in the EFI

```text
EFI/
  BOOT/BOOTx64.efi
  OC/
    OpenCore.efi
    config.plist                 Stage 2 (daily driver)
    config-install.plist         Stage 1 (installer / no acceleration)
    ACPI/
      SSDT-XOSI.aml              Windows 2015 _OSI emulation for TPD0._CRS
      SSDT-PLUG-ALT.aml          XCPM plugin-type for the hybrid CPU
      SSDT-RTCAWAC.aml           Select RTC over AWAC under Darwin
      SSDT-PNLF.aml              Backlight device under GFX0
      SSDT-SBUS-MCHC.aml         SMBus MCHC/BUS0
      SSDT-USBX.aml              USB power properties
      SSDT-USB-Reset.aml         Hide ACPI RHUB from Darwin (Bluetooth fix)
    Drivers/
      OpenRuntime.efi
      HfsPlus.efi
      ResetNvramEntry.efi
    Kexts/                       28 entries, 27 enabled in Stage 2 (Lilu, VirtualSMC, WhateverGreen,
                                 NootedGreen, AppleALC, AirportItlwm, Bluetooth,
                                 VoodooI2C, VoodooPS2, USBToolBox, UTBMap, ...)
```

The full kext list, versions, and reasons are in
[`docs/EFI-RATIONALE.md`](docs/EFI-RATIONALE.md).

## Stage 2 acceleration is a separate install

The EFI contains `NootedGreen.kext`, but full Metal acceleration also needs the
user-space Tiger Lake driver bundles that the reference project builds from Apple's
16.0.32 drivers: `AppleIntelTGLGraphics.kext`, the framebuffer, the patched Metal
driver, `libxedrv`, the shader compiler, and HookCase. **Those Apple binaries are not
redistributed in this repo.** Follow [`docs/STAGE2.md`](docs/STAGE2.md) to build and
install them with the pinned reference tooling. Without that step you get the Stage 1
framebuffer, not Metal.

## Validation

Both configs pass `ocvalidate` 1.0.8 with **no issues**:

```text
Completed validating EFI/OC/config.plist in 3 ms. No issues found.
Completed validating EFI/OC/config-install.plist in 4 ms. No issues found.
```

Structural verification:

```sh
python3 scripts/verify-efi.py
```

It checks both stages' required boot-args, kext order, ACPI/kext/driver paths,
`itlwm`/`AirportItlwm` state, `SSDT-USB-Reset`, `layout-id`, and the sanitized
SMBIOS placeholders. The EFI manifest is regenerated with:

```sh
python3 scripts/make-manifest.py
```

`logs/ocvalidate-stage1.txt`, `logs/ocvalidate-stage2.txt`,
`logs/efi-manifest.csv`, and `SHA256SUMS.txt` are included. Use **OpenCorePkg 1.0.8's**
`ocvalidate`; a different version will reject the config.

## Repository layout

| Path | Contents |
|---|---|
| `EFI/` | Ready-to-copy OpenCore EFI (two configs, ACPI, drivers, kexts) |
| `docs/STATUS.md` | Honest test matrix, live evidence, known issues, workarounds |
| `docs/INSTALL.md` | BIOS, installer USB, Stage 1/2, internal ESP, recovery |
| `docs/CHECKLIST.md` | Printable end-to-end install and recovery checklist |
| `docs/STAGE2.md` | NootedGreen/Tiger Lake user-space stack install and verification |
| `docs/TROUBLESHOOTING.md` | No boot, black screen, audio, Fn keys, Wi-Fi, Bluetooth, full-screen lag |
| `docs/HARDWARE.md` | Hardware IDs, ACPI paths, compatibility notes |
| `docs/EFI-RATIONALE.md` | Why each kext/SSDT/config choice exists |
| `docs/ACPI.md` | SSDT sources, DSDT patches, USB-Reset explanation |
| `acpi-src/` | SSDT `.dsl` sources used by this build |
| `scripts/` | Verification, manifest, Stage 2 check, log collection |
| `logs/` | ocvalidate output, EFI manifest, verification output |
| `AGENTS.md` | Rules for AI agents working on this repo |
| `NOTICE.md` / `licenses/` | Third-party licenses and provenance |

## Known limitations and security notes

- **SMBIOS is sanitized.** The serial, MLB, UUID, and ROM in the shipped configs are
  placeholders. Generate your own with OpenCore Configurator/`macserial`/OCPT before
  using iCloud, iMessage, or FaceTime. Never publish your real serial.
- **SIP is partially disabled** (`csr-active-config = 0x0A13`) and **AMFI is disabled**
  (`amfi_get_out_of_my_way=1`) in Stage 2. This is required by the NootedGreen stack.
  Treat the machine as less secure than a stock Mac.
- **Secure Boot must be off.** OpenCore and NootedGreen are unsigned.
- **No AirDrop/Handoff/Continuity** with `AirportItlwm`.
- **NootedGreen is experimental.** The reference project warns about occasional GPU
  hangs and kernel panics. Keep the USB installer and a second EFI backup.
- **Audio and Fn keys are open issues**, as described above.
- **Stage 1 is not a permanent fallback after the Stage 2 stack is installed.** The
  installer patches Apple's Tiger Lake kexts to match the spoofed `9A49` device; a
  Stage 1 boot may panic after that. Keep a pre-Stage-2 EFI backup.

## Credits

This build stands on the work of:

- **Acidanthera** — OpenCorePkg, Lilu, VirtualSMC, WhateverGreen, AppleALC, NVMeFix,
  RestrictEvents, BrightnessKeys, VoodooPS2, and the OpenCore tools.
- **StezzaPilot / sgiammori** — [NootedGreen](https://github.com/sgiammori/NootedGreen),
  the Iris Xe kernel plugin.
- **JulioNectar** — [Hackintosh-XPS13Plus-IrisXe-Tahoe](https://github.com/JulioNectar/Hackintosh-XPS13Plus-IrisXe-Tahoe),
  the Tiger Lake user-space stack, `xe-brilho`, `xe-res`, and the reference EFI this
  build was validated against.
- **laobamac / OpenIntelWireless** — `AirportItlwm-Tahoe` 2.4.0-alpha, `itlwm`,
  `IntelBluetoothFirmware`, `IntelBTPatcher`.
- **VoodooI2C**, **USBToolBox**, **CpuTopologyRebuild**, **BlueToolFixup**, and the
  other kext authors listed in [`NOTICE.md`](NOTICE.md).

## License

Original documentation, scripts, and SSDT sources in this repository are released
under the **MIT License** (see [`LICENSE`](LICENSE)). Third-party kexts, drivers, and
binaries keep their own licenses; see [`NOTICE.md`](NOTICE.md) and `licenses/`.
`NootedGreen.kext` is under the Thou Shalt Not Profit License 1.0; `AirportItlwm` is
GPL-2.0. This repository is not affiliated with or endorsed by Apple, Intel, MSI, or
the reference authors.
