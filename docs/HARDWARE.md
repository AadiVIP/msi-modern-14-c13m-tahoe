# Hardware report — MSI Modern 14 C13M

Read-only inspection of the test unit, plus the ACPI analysis that drove the SSDTs.
No serial numbers, MAC addresses, or Windows product data are included.

## 1. Machine

| Item | Detected |
|---|---|
| Manufacturer | Micro-Star International Co., Ltd. |
| Model | Modern 14 C13M |
| Board | MS-14J1 REV:1.0 |
| BIOS | AMI E14J1IMS.314 (2025-05-14) |
| CPU | 13th Gen Intel Core i5-1335U |
| Cores / threads | 10C / 12T (2 P-cores + 8 E-cores) |
| L2 / L3 | 4 MB / 12 MB |
| RAM | 16 GB (2 × 8 GB Samsung M471A1G44BB0-CWE, DDR4-3200 SODIMM) |
| dGPU | None |
| Boot mode | UEFI |
| Secure Boot (stock) | On — must be disabled for OpenCore |
| VBS | Not enabled |
| Target OS | macOS Tahoe 26.7.1 (25G241) |

## 2. PCI / USB devices

| Function | Vendor:Device | Subsystem | Path | macOS relevance |
|---|---|---|---|---|
| Intel Iris Xe Graphics | `8086:A7A1` | `1462:134E` | `00:02.0`, `PciRoot(0x0)/Pci(0x2,0x0)` | NootedGreen target; 80 EU |
| Intel Wi-Fi 6E AX211 | `8086:51F1` | `8086:0094` | `00:14.3` | `AirportItlwm` 2.4.0-alpha |
| Intel Bluetooth (AX211) | USB `8087:0033` | — | USB port 10 | IntelBluetoothFirmware + BlueToolFixup |
| Intel HDA controller | `8086:51CA` | `1462:13D0` | `00:1F.3` | AppleALC; ALC256 codec |
| Realtek ALC256 | `10EC:0256` | `1462:13D0` | HDA link under `51CA` | layout-id 5 — **no sound yet** |
| Intel RST VMD | `8086:A77F` | `8086:0080` | `00:0E.0` | macOS-incompatible; switch to AHCI |
| VMD managed controller | `8086:09AB` | — | `00:1D.0` | Disappears in AHCI |
| NVMe SSD | Micron 2400 `MTFDKBA512QFM` | — | behind VMD | 512 GB, QLC/HMB; test heavily |
| Touchpad | Synaptics I2C HID (`VID_06CB`) | — | `ACPI\PNP0C50` on I2C0 `8086:51E8` (`00:15.0`) | VoodooI2C + VoodooI2CHID |
| GPIO | `INTC1055` | — | `\_SB.GPI0` | GPIO interrupts |
| USB xHCI | `8086:51ED` | `1462:134E` | `00:14.0` | `UTBMap` + `XHCI-unsupported` |
| SMBus | `8086:51A3` | `1462:134E` | `00:1F.4` | `SSDT-SBUS-MCHC` |
| LPC | `8086:519D` | `1462:134E` | `00:1F.0` | EC/AWAC/PNLF scope |
| Camera | USB `5986:211B` | — | USB port 7 | UVC; untested |

### iGPU confirmation

- Windows PnP: `PCI\VEN_8086&DEV_A7A1&SUBSYS_134E1462&REV_04`
- Location: PCI bus 0, device 2, function 0
- OpenCore path: `PciRoot(0x0)/Pci(0x2,0x0)` — confirmed
- Device ID: `8086:A7A1`; spoof target Tiger Lake `8086:9A49`
- EU count: **80**; L3 banks: expected **6**
- Check after Stage 2: `ioreg -rc IntelAccelerator -d1 | grep xe-topo` → `20486`

## 3. Storage — the critical BIOS step

The Micron 2400 is managed by **Intel RST VMD** (`8086:A77F`; child `8086:09AB`).
macOS has no VMD driver, so Disk Utility will not see the SSD until the BIOS is
switched from VMD/RST to **AHCI**.

Switching an existing Windows install from VMD to AHCI can make Windows unbootable
unless the `stornvme` driver is enabled first. Use the safe-mode procedure in
[INSTALL §2.2](INSTALL.md#22-storage--mandatory-vmd--ahci).

The Micron 2400 is a DRAM-less QLC client SSD using HMB. It is not on the classic
macOS blacklist (unlike Samsung PM981/PM991), but QLC/HMB behavior is a risk.
`NVMeFix.kext` is included; test sustained writes and sleep carefully.

## 4. Audio

- Controller: Intel Smart Sound Technology `8086:51CA` (HDA-compatible link).
- Codec: Realtek ALC256, `HDAUDIO\FUNC_01&VEN_10EC&DEV_0256&SUBSYS_146213D0`.
- AppleALC 1.9.8, layout-id 5 (generic ALC256: headphone, internal speaker, mic, line
  in).
- **Status: no sound on the test unit.** Headphones and the internal microphone are
  unverified. This is an open issue, not a supported feature.
- Fallback layouts to try: `21, 69, 11, 13, 28, 56, 57`.

## 5. Input

- Touchpad: `ACPI\PNP0C50` I2C HID, HID vendor `VID_06CB` (Synaptics).
- Parent I2C: `PCI\VEN_8086&DEV_51E8` (Intel Serial IO I2C0, `00:15.0`).
- ACPI device: `\_SB.PC00.I2C0.TPD0` (also declared on I2C1–I2C3; the active bus is
  gated by EC fields `TPDT`/`TPDM`/`I2CN`).
- GPIO: `INTC1055` at `\_SB.GPI0`, `_STA = 0x0F`; Windows IRQ 1025.
- `TPD0._STA` returns `0x0F` only when `TPDT != 0` and `I2CN & 1`.
- `TPD0._CRS` returns only `SBFI` while `OSYS < 0x07DC`; with `SSDT-XOSI` providing
  Windows 2015, `OSYS = 0x07DF` and `_CRS` returns the I2C `I2cSerialBus` + `GpioInt`.
- Driver: patched VoodooI2C 2.9.1 + VoodooGPIO + VoodooI2CHID. Official 2.9.1 lacks
  the `51E8` PCI personality and the Tiger Lake LP GPIO fix.
- Stage 1 uses `-vi2c-force-polling`; Stage 2 uses GPIO interrupts.
- Do **not** add `SSDT-GPI0`: the real GPI0 is already enabled.

## 6. ACPI

| Table | Size | Notes |
|---|---:|---|
| DSDT | 607,201 B | OEM `MSI_NB`, table `MEGABOOK`, rev 2; SHA-256 `8213A1922CC5736E95CFEB83FC7AD80B7F07D9FDDB1F257B32D5343508BE5AA9` |
| SSDT (unique) | 14,845 B | OEM `DptfTb`, table `DptfTabl` (Intel DPTF) |
| FACP | 276 B | FADT |
| APIC | 476 B | MADT |
| DMAR | 136 B | VT-d |
| MCFG | 60 B | PCIe ECAM |
| HPET | 56 B | HPET |
| LPIT | 204 B | Low-power idle |
| NHLT | 3,918 B | Audio topology |
| TPM2 | 76 B | dTPM 2.0 |
| Others | — | BGRT, DBG2, DBGP, FIDT, FPDT, MSDM, PHAT, SDEV, SLIC, UEFI ×3, WSMT |

Notes:

- The firmware did not enumerate the DSDT via `EnumSystemFirmwareTables`; it was
  extracted explicitly with `GetSystemFirmwareTable('ACPI','DSDT')`.
- 13 SSDT entries were byte-identical aliases of the single DPTF SSDT.
- DSDT paths: `\_SB.PC00` (PCI0), `\_SB.PC00.GFX0` (iGPU),
  `\_SB.PC00.LPCB.EC` (real EC, `PNP0C09`, `_STA 0x0F` / `0x1F` with `MBTS`),
  `\_SB.AWAC` (`ACPI000E`) and `\_SB.PC00.LPCB.RTC` (`PNP0B00`) gated by `STAS`,
  `\_SB.PC00.I2C0.TPD0`, `\_SB.GPI0` (`INTC1055`), `\_SB.PC00.SBUS`,
  `\_SB.PC00.XHCI`, `\_SB.PC00.LPCB.HDAS`.
- The DSDT has no `OSID` symbol and no root `MCHC`/`BUS0` devices. `PNLF` in the DSDT
  is a GNVS field, not a device.
- `SSDT-USB-Reset.aml` is a 110-byte Darwin-only `_STA` override for
  `\_SB.PC00.XHCI.RHUB`; it hides the ACPI RHUB from macOS so all XHCI ports enumerate.
  It is required for the AX211 Bluetooth device on this machine.

## 7. Compatibility summary

| Item | Status |
|---|---|
| CPU / hybrid topology | Supported with `ProvideCurrentCpuInfo`, CPUID spoof, CpuTopologyRebuild (Stage 2) |
| iGPU | Stage 1 uses the firmware framebuffer; Stage 2 needs NootedGreen + the Tiger Lake stack |
| Wi-Fi AX211 | `AirportItlwm` 2.4.0-alpha works; no AirDrop/AWDL |
| Bluetooth AX211 | Works with `SSDT-USB-Reset` + IntelBluetoothFirmware 2.5.1 / IntelBTPatcher 2.5.1 / BlueToolFixup 2.7.3 |
| Audio ALC256 | AppleALC layout 5 present; **no sound yet** |
| Touchpad | Patched VoodooI2C 2.9.1; works on the test unit |
| NVMe Micron 2400 | Blocked by VMD until AHCI; QLC/HMB risk |
| Secure Boot | Must be disabled |
| CFG Lock / DVMT | Not readable from Windows; check the unlocked MSI Advanced menu |
| Sleep / HDMI / camera | Untested |
| Fingerprint | No macOS driver |

## 8. Remaining manual checks

- [ ] Disable Secure Boot.
- [ ] Disable Intel VMD / set AHCI (Windows-safe procedure first).
- [ ] Disable Fast Boot.
- [ ] Disable CFG Lock if the hidden BIOS exposes it; otherwise rely on
      `AppleXcpmCfgLock`.
- [ ] Set DVMT Pre-Allocated to 64 MB if exposed.
- [ ] Verify Above 4G Decoding and ReBAR settings.
- [ ] Verify touchpad gestures, Wi-Fi, Bluetooth, battery, camera, sleep, and HDMI.
- [ ] Confirm `xe-topo = 20486` after Stage 2.
- [ ] Test audio layouts; report the working one if found.
