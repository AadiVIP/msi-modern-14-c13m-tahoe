# Changelog

## 1.0.0 — 2026-12-06

First public snapshot of the MSI Modern 14 C13M macOS Tahoe 26.7.1 EFI.

### Included

- OpenCore 1.0.8 DEBUG EFI with two configs:
  - `config.plist` — Stage 2 daily driver (NootedGreen + CpuTopologyRebuild enabled)
  - `config-install.plist` — Stage 1 installer/first boot (both disabled,
    `-vi2c-force-polling`)
- Seven ACPI SSDTs, including the Darwin-only `SSDT-USB-Reset.aml` that fixed AX211
  Bluetooth enumeration.
- 28 kext entries (25 enabled in Stage 1, 27 enabled in Stage 2), including `AirportItlwm` 2.4.0-alpha for native Wi-Fi and the patched
  VoodooI2C 2.9.1 for the Synaptics I2C touchpad. `itlwm.kext` is present but disabled.
- Sanitized SMBIOS placeholders (`MacBookPro16,2`); users must generate their own
  serial/MLB/UUID/ROM.
- Documentation: status matrix, install guide, Stage 2 stack guide, troubleshooting,
  hardware report, EFI rationale, ACPI notes.
- Scripts: `verify-efi.py`, `make-manifest.py`, `check-stage2.sh`, `collect-logs.sh`.
- Validation evidence: `ocvalidate` output for both configs, EFI manifest, SHA-256
  sums.
- License/provenance: MIT for original content, TSNP 1.0 for NootedGreen, GPL-2.0 for
  AirportItlwm, notices for all other components.

### Verified working on the test unit

- macOS 26.7.1 (25G241) install and Stage 2 boot from USB.
- Metal 2 acceleration with the reference Tiger Lake user-space stack.
- Native 1920×1080 display.
- Wi-Fi (AX211) via `AirportItlwm`; Bluetooth via `SSDT-USB-Reset` + Intel kexts.
- Battery (genuine MSI EC), keyboard, touchpad, USB.

### Known issues (not fixed in this release)

- **No internal audio.** AppleALC 1.9.8 + layout-id 5 load; speakers are silent.
- **Fn brightness keys do nothing.** `BRTN` is gated by the GNVS field `DIDX`;
  `BrightnessKeys` receives no usable notification.
- **Fn volume/mute keys do nothing.** No ACPI `VOLD`/`VOLU`/`MUTE` handler.
- **Safari YouTube does not play.** Likely tied to the missing audio output.
- **Green-button full-screen can lag** for a few seconds in some apps.
- **Internal-disk boot is not configured.** The machine boots from USB; the internal
  ESP procedure is documented but was not performed in this release.
- Sleep/wake, HDMI, camera, microphone, SD reader, and Thunderbolt are untested.
- AirDrop/Handoff are unsupported by `AirportItlwm`.
