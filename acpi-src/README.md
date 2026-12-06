# SSDT sources

These are the ASL sources behind `EFI/OC/ACPI/*.aml`. The shipped AML files are the
tested artifacts; recompiling is optional and changes the header/checksum.

| Source | Shipped AML | Purpose |
|---|---|---|
| `SSDT-XOSI.dsl` | `SSDT-XOSI.aml` (287 B) | `_OSI("Windows 2015")` emulation so `TPD0._CRS` returns the I2C + GPIO resources |
| `SSDT-PLUG-ALT.dsl` | `SSDT-PLUG-ALT.aml` (4,120 B) | `plugin-type=1` for the hybrid CPU (DSDT uses `Device (PR00…)`, not `Processor`) |
| `SSDT-RTCAWAC.dsl` | `SSDT-RTCAWAC.aml` (78 B) | Selects RTC over AWAC under Darwin |
| `SSDT-PNLF.dsl` | `SSDT-PNLF.aml` (144 B) | Backlight device under `\_SB.PC00.GFX0` |
| `SSDT-SBUS-MCHC.dsl` | `SSDT-SBUS-MCHC.aml` (232 B) | Adds `MCHC`/`BUS0` under `\_SB.PC00.SBUS` |
| `SSDT-USBX.dsl` | `SSDT-USBX.aml` (216 B) | USB power properties |
| `SSDT-USB-Reset.dsl` | `SSDT-USB-Reset.aml` (110 B, reference binary) | Hides the ACPI `RHUB` from Darwin so all XHCI ports enumerate |

## Build

```sh
cd acpi-src
iasl -ve -p SSDT-XOSI.aml SSDT-XOSI.dsl
iasl -ve -p SSDT-PLUG-ALT.aml SSDT-PLUG-ALT.dsl
iasl -ve -p SSDT-RTCAWAC.aml SSDT-RTCAWAC.dsl
iasl -ve -p SSDT-PNLF.aml SSDT-PNLF.dsl
iasl -ve -p SSDT-SBUS-MCHC.aml SSDT-SBUS-MCHC.dsl
iasl -ve -p SSDT-USBX.aml SSDT-USBX.dsl
```

`SSDT-USB-Reset.dsl` is documentation only. The tested artifact is the reference
binary; compiling the source produces a functionally equivalent but not byte-identical
SSDT. Do not replace the shipped binary without re-testing USB enumeration and
Bluetooth.

## Rules

- **Do not add `SSDT-EC0.aml`.** The real EC is `\_SB.PC00.LPCB.EC` (`PNP0C09`) and the
  battery is genuine (`MYEC=1`).
- **Do not add `SSDT-GPI0`.** `\_SB.GPI0` already exists (`INTC1055`, `_STA 0x0F`).
- Keep the `_OSI` → `XOSI` patch scoped to `TableSignature = DSDT`.
- After changing any AML, re-run `ocvalidate` and `scripts/verify-efi.py`, then
  regenerate the manifest.

The DSDT itself is not published: it can contain machine-specific firmware data. See
[`../docs/ACPI.md`](../docs/ACPI.md) for the analysis and device paths.
