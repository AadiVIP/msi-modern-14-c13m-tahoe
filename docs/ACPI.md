# ACPI notes and SSDT sources

This page records the ACPI work behind the EFI. It is not a general ACPI tutorial;
it explains what was changed on this laptop and why.

## 1. Source tables

The DSDT and SSDTs were dumped read-only from the laptop's firmware on Windows, then
disassembled with `iasl`. The DSDT is 607,201 bytes:

```text
SHA-256 8213A1922CC5736E95CFEB83FC7AD80B7F07D9FDDB1F257B32D5343508BE5AA9
OEM ID  MSI_NB
Table   MEGABOOK
Revision 2
```

The dump contained one unique DPTF SSDT (14,845 bytes, OEM `DptfTb`, table
`DptfTabl`) and 13 byte-identical aliases. The raw dump is not published because it
can contain machine-specific firmware data; the generated SSDT sources are in
[`../acpi-src/`](../acpi-src/).

## 2. SSDTs in the EFI

| SSDT | Source | Purpose |
|---|---|---|
| `SSDT-XOSI.aml` | `SSDT-XOSI.dsl` | Emulates `_OSI("Windows 2015")` so the DSDT sets `OSYS = 0x07DF` and `TPD0._CRS` returns the I2C + GPIO resources |
| `SSDT-PLUG-ALT.aml` | `SSDT-PLUG-ALT.dsl` | Adds `plugin-type=1` to the hybrid CPU objects for XCPM; `_STA` is Darwin-only |
| `SSDT-RTCAWAC.aml` | `SSDT-RTCAWAC.dsl` | Sets `STAS = 1` under Darwin so the RTC is selected instead of AWAC |
| `SSDT-PNLF.aml` | `SSDT-PNLF.dsl` | Backlight device under `\_SB.PC00.GFX0`, `_UID 0x13`, `_STA 0x0B` under Darwin |
| `SSDT-SBUS-MCHC.aml` | `SSDT-SBUS-MCHC.dsl` | Adds `MCHC` and `BUS0` under `\_SB.PC00.SBUS` |
| `SSDT-USBX.aml` | `SSDT-USBX.dsl` | USB power/current properties |
| `SSDT-USB-Reset.aml` | reference binary; equivalent `SSDT-USB-Reset.dsl` | Hides `\_SB.PC00.XHCI.RHUB` from Darwin so macOS enumerates all XHCI ports (Bluetooth fix) |

The first six `.dsl` files are the actual sources used to compile the shipped AML.
`SSDT-USB-Reset.aml` is the 110-byte reference binary; the `.dsl` in `acpi-src/` is a
functionally equivalent source for documentation, not the exact source of the shipped
binary. Its SHA-256 is
`724E382DA26C16A8960654B89D6657DC6C86382019AC847A7D58891285D0D172`.

## 3. The `_OSI` → `XOSI` patch

The config contains exactly one ACPI patch:

| Field | Value |
|---|---|
| Comment | `_OSI -> XOSI for TPD0 _CRS` |
| Find | `5F4F5349` (`_OSI`) |
| Replace | `584F5349` (`XOSI`) |
| TableSignature | `DSDT` |
| Enabled | true |

`SSDT-XOSI.aml` defines a root `XOSI` method that answers "Windows 2015" for Darwin
and otherwise forwards to the real `_OSI`. With this, the DSDT sets `OSYS` to
`0x07DF`; `TPD0._CRS` then returns the I2C `I2cSerialBus` + `GpioInt` instead of only
`SBFI`. VoodooI2C needs those resources.

The patch is scoped to the DSDT only. Applying it to SSDTs would also rename the
`_OSI` call inside `SSDT-XOSI` itself, breaking the fallback.

## 4. Why there is no fake EC

The real embedded controller is `\_SB.PC00.LPCB.EC` (`PNP0C09`). Its `_STA` returns
`0x0F`, or `0x1F` when `MBTS` is set. The battery is genuine MSI/BIF0_9 hardware
(`MYEC=1`), and macOS reads it through `SMCBatteryManager`.

Adding `SSDT-EC`/`SSDT-EC0` or a fake EC would conflict with the real device and can
break battery/thermal behavior. **Do not add `SSDT-EC0.aml`.** The "Service
Recommended" battery status on the test unit is real wear (61.5 % health, 384 cycles),
not a fake-EC bug.

## 5. Brightness / Fn key path

This is the ACPI side of the unresolved Fn brightness issue:

- EC query `_QB7` → `BRTN(0x87)` (brightness down); `_QB8` → `BRTN(0x86)` (up). Both
  are gated by `OSVR >= 0x02`.
- `BRTN` only notifies `\_SB.PC00.GFX0.DD1F` when `(DIDX & 0x0F0F) == 0x0400`, and
  `DD2F` when `(DIDY & 0x0F0F) == 0x0401`. `DEDP` is used when
  `(DGDX & 0x0F0F) == 0x0400`.
- `DD1F`/`DD2F`/`DEDP` are declared `External` in the DSDT and live in OEM graphics
  SSDTs.
- `DIDX` is a GNVS field, not a device property. If NootedGreen does not populate it,
  `BRTN` sends no notification even when the EC query fires.
- On the live unit, `DD1F` and `DD2F` exist but both report `_ADR = 0x1F`, not
  `0x0400`/`0x0401`; `DEDP` is absent. `BrightnessKeys` matches by `_ADR` display type
  and falls back by name (`DD1F`), but no backlight change was observed.
- `PNLF` is attached with `AppleMaxBrightness=65403`,
  `ApplePanelRawBrightness=15777`, `_UID=19`.

There is no `VOLD`/`VOLU`/`MUTE` ACPI method. `_QC0` raises a WMI event (`SCM0`,
event `0xC0`); `_QC5`/`_QC6` only touch the mic/mute LED. The Linux `msi-wmi` mapping
does not match this DSDT's `_WDG` GUIDs, so it cannot be assumed to apply.

This is why the current workaround is `xe-brilho`/the Displays slider for brightness
and the menu-bar slider for volume, not a kext change.

## 6. Compiling the sources

Use `iasl` from the ACPICA tools (the reference build used a recent Windows build):

```sh
cd acpi-src
iasl -ve -p SSDT-XOSI.aml SSDT-XOSI.dsl
iasl -ve -p SSDT-PLUG-ALT.aml SSDT-PLUG-ALT.dsl
iasl -ve -p SSDT-RTCAWAC.aml SSDT-RTCAWAC.dsl
iasl -ve -p SSDT-PNLF.aml SSDT-PNLF.dsl
iasl -ve -p SSDT-SBUS-MCHC.aml SSDT-SBUS-MCHC.dsl
iasl -ve -p SSDT-USBX.aml SSDT-USBX.dsl
iasl -ve -p SSDT-USB-Reset.aml SSDT-USB-Reset.dsl
```

The shipped AMLs are the tested binaries. Recompiling can change the header/checksum
and is not required for a normal install. If you do recompile, keep a backup and
re-run `ocvalidate`.

## 7. ACPI device paths used by the config

| Path | Device |
|---|---|
| `\_SB.PC00` | PCI0 |
| `\_SB.PC00.GFX0` | iGPU |
| `\_SB.PC00.LPCB.EC` | Real EC (`PNP0C09`) |
| `\_SB.PC00.LPCB.RTC` | RTC (`PNP0B00`) |
| `\_SB.AWAC` | AWAC (`ACPI000E`) |
| `\_SB.PC00.I2C0.TPD0` | Synaptics touchpad (`PNP0C50`) |
| `\_SB.GPI0` | GPIO (`INTC1055`) |
| `\_SB.PC00.SBUS` | SMBus |
| `\_SB.PC00.XHCI` | USB xHCI |
| `\_SB.PC00.XHCI.RHUB` | ACPI RHUB (hidden from Darwin by `SSDT-USB-Reset`) |
| `\_SB.PC00.LPCB.HDAS` | HDA audio |

## 8. Rules for future edits

- Do not add `SSDT-EC0.aml`; the real EC is enabled and the battery is genuine.
- Do not add `SSDT-GPI0`; the real GPI0 is enabled.
- Keep the `_OSI` → `XOSI` patch scoped to `DSDT`; do not apply it to SSDTs.
- Do not change `SSDT-USB-Reset` without re-testing Bluetooth and USB enumeration.
- Re-run `ocvalidate` and `scripts/verify-efi.py` after any ACPI/config change.
- Keep a backup of the working EFI; ACPI mistakes can prevent boot.
