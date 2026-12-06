# AGENTS.md — rules for AI agents working on this repository

This repository is a **published, machine-specific OpenCore EFI** for the MSI Modern
14 C13M. It is not a generic hackintosh template and it is not a place to experiment on
someone's live boot disk. Read this file before changing anything.

## 1. What this repo is

- `EFI/` — the bootable OpenCore 1.0.8 EFI. `EFI/OC/config.plist` is **Stage 2**
  (NootedGreen on, daily driver). `EFI/OC/config-install.plist` is **Stage 1**
  (NootedGreen off, installer/first boot).
- `docs/` — the public documentation. `docs/STATUS.md` is the honest test matrix.
- `acpi-src/` — SSDT sources used by this build.
- `scripts/` — verification and manifest tools.
- `logs/` — validation evidence and the EFI manifest.
- `NOTICE.md`, `licenses/` — third-party licenses and provenance.

The test unit is an MSI Modern 14 C13M (MS-14J1), i5-1335U, Iris Xe 80 EU, 16 GB,
macOS Tahoe 26.7.1 (25G241), OpenCore 1.0.8. The build is **not** finished: internal
audio, Fn brightness, Fn volume/mute, Safari YouTube, and green-button full-screen lag
are open issues. Do not describe them as working.

## 2. Ground truth and source-of-truth rules

1. **The live USB EFI is the source of truth for the working machine.** The repo's
   configs are sanitized and may lag behind the live config. Before copying a repo
   config over a live config, diff them. Never overwrite the live Stage 2 config with
   an older/pre-Wi-Fi workspace config.
2. **Do not overwrite backups.** The live USB may contain
   `config-stage1-working.bak.plist`, `config-install.bak.plist`, or a
   `config-stage2.plist`. Preserve them. If a change needs a backup, create a new
   timestamped one; do not delete the existing fallback.
3. **The published configs must stay sanitized.** Never commit a real
   `SystemSerialNumber`, `MLB`, `SystemUUID`, `ROM`, Wi-Fi MAC, Windows product key,
   personal path, or Apple ID. The placeholders are intentional.
4. **The EFI is machine-specific.** Do not "clean it up" by replacing the USB map,
   SSDTs, or SMBIOS model with generic values. Those choices are why it boots.

## 3. Safety rules — do not do these without explicit user confirmation

These are destructive or user-visible actions. Ask the user for explicit confirmation
with the exact disk/path and a backup plan before doing any of them:

- Writing to the internal ESP (`disk0s1`), any internal partition, or the live USB EFI.
- Adding/removing UEFI NVRAM boot variables or running `bless`/`efibootmgr` on the
  user's machine.
- Overwriting `EFI/Microsoft/Boot/bootmgfw.efi` or an existing
  `EFI/BOOT/BOOTx64.efi`.
- Erasing, repartitioning, or formatting a disk.
- Changing BIOS settings (VMD/AHCI, Secure Boot, CFG Lock, DVMT).
- Installing or removing kexts in `/Library/Extensions` or `/System/Library`.
- Running a third-party `install.sh` with `sudo` without telling the user what it
  installs and where.

For repo-only work (docs, scripts, config text, manifest), no confirmation is needed,
but still run the validators in §4.

## 4. Build and verification commands

Run these from the repo root on Windows, macOS, or Linux with Python 3:

```sh
python3 scripts/verify-efi.py
python3 scripts/make-manifest.py
```

`verify-efi.py` checks both configs' required values, kext order, enabled
ACPI/kext/driver paths, `itlwm`/`AirportItlwm` state, `SSDT-USB-Reset`, layout-id,
and the sanitized SMBIOS placeholders. It exits non-zero on failure.

`ocvalidate` must be the **1.0.8** build from OpenCorePkg 1.0.8:

```sh
# Example; put ocvalidate on PATH or set OCVALIDATE
OCVALIDATE=/path/to/OpenCorePkg/Utilities/ocvalidate/ocvalidate
"$OCVALIDATE" EFI/OC/config.plist
"$OCVALIDATE" EFI/OC/config-install.plist
```

Both must print `No issues found.` A different `ocvalidate` version will reject the
config even when it is correct.

On a macOS test machine, the Stage 2 check is:

```sh
zsh scripts/check-stage2.sh
```

## 5. Known pitfalls

- **Stage 1 vs Stage 2.** OpenCore always loads `config.plist`. The repo ships Stage 2
  as `config.plist`; a fresh installer must swap Stage 1 in first. Do not boot Stage 2
  on a bare installer.
- **NootedGreen is Stage 2 only.** It is disabled in `config-install.plist` and
  enabled in `config.plist`. It needs `MinKernel 25.0.0` and the user-space Tiger Lake
  stack for Metal. The kext alone is not full acceleration.
- **Wi-Fi is `AirportItlwm`, not `itlwm`.** `itlwm.kext` is deliberately disabled;
  enabling both breaks Wi-Fi. `AirportItlwm` is 2.4.0-alpha from the reference; do not
  replace it with an "official" release that does not exist for Tahoe.
- **`SSDT-USB-Reset.aml` is required for Bluetooth.** It hides
  `\_SB.PC00.XHCI.RHUB` from Darwin. Removing it can make the AX211 Bluetooth device
  disappear. It is not a generic "USB reset".
- **Do not add `SSDT-EC0.aml`.** The real EC is enabled and the battery is genuine
  (`MYEC=1`). "Service Recommended" is real wear, not a fake-EC bug.
- **Brightness keys are an ACPI/GNVS issue, not a missing kext.** `BRTN` only notifies
  `DD1F` when `(DIDX & 0x0F0F) == 0x0400`; `DIDX` is a GNVS field. `DD1F._ADR` is
  `0x1F`, not `0x0400`. Do not "fix" it by adding random brightness kexts or boot args
  without live evidence.
- **Volume/mute has no ACPI handler.** There is no `VOLD`/`VOLU`/`MUTE` method. The
  Linux `msi-wmi` mapping does not match this DSDT's `_WDG` GUIDs.
- **Audio is unresolved.** AppleALC 1.9.8 + layout-id 5 load, but the internal speakers
  are silent. Try layouts 21/69/11/13/28/56/57 with evidence; do not claim a fix
  without a test.
- **Do not use System Settings → Displays for resolution changes.** Use `xe-res` from
  the reference project. The Displays pane can trigger slow/glitchy mode sets.
- **SMBIOS is sanitized.** Do not "restore" the original serial/MLB/UUID/ROM from an
  old log or config. Generate a fresh set on the target machine.
- **The Stage 2 stack is pinned.** The reference commit is
  `24450b476d7ca025b83c85d7b8362caf3234d2f2`; NootedGreen upstream is
  `95f81898be65cb9f7b3d370ca78054be4cc8a62d`; AirportItlwm is `738d4c6`. Changing
  these without testing can break boot or acceleration.
- **Do not run `make-efi.sh` to update.** It generates new SMBIOS values and signs the
  user out of iCloud/iMessage.
- **Keep the USB fallback.** The internal ESP is shared with Windows. A failed internal
  copy must be recoverable by booting the USB.

## 6. What to change, and how

- **Docs/status:** update `docs/STATUS.md` with the date, exact test, result, and
  evidence. Keep the README status table in sync. Never mark an open issue as fixed
  without a live test.
- **Config:** edit both stages intentionally. Stage 1 must keep
  `-vi2c-force-polling`, NootedGreen disabled, CpuTopologyRebuild disabled, and
  `HideAuxiliary=false`/`Timeout=0`. Stage 2 must keep the NootedGreen boot args,
  NootedGreen enabled, CpuTopologyRebuild enabled, and `HideAuxiliary=true`/`Timeout=1`.
- **ACPI:** edit `acpi-src/*.dsl`, compile with `iasl`, copy the AML to
  `EFI/OC/ACPI/`, and update the rationale. Do not add a fake EC or GPI0.
- **Kexts:** keep Lilu first and VirtualSMC second. Keep the VoodooI2C plugin order
  (Services, GPIO, I2C, Input, HID). Do not enable both `itlwm` and `AirportItlwm`.
- **Scripts:** keep them cross-platform where possible; no personal paths, no
  destructive defaults, no network uploads.
- **Manifest:** regenerate `logs/efi-manifest.csv` and `SHA256SUMS.txt` after any EFI
  change.

## 7. Validation checklist for a PR/commit

- [ ] `python3 scripts/verify-efi.py` passes.
- [ ] `ocvalidate` 1.0.8 reports no issues for both configs.
- [ ] `logs/efi-manifest.csv` and `SHA256SUMS.txt` are regenerated.
- [ ] No real serial/MLB/UUID/ROM/MAC/personal path is in the diff.
- [ ] `docs/STATUS.md` and README status table are honest and in sync.
- [ ] No destructive command was added to a script without a confirmation guard.
- [ ] Third-party license/provenance is updated if a binary changed.

## 8. Issue triage

When a user reports a problem, ask for:

- Laptop model, BIOS version, macOS build, OpenCore version, Stage 1 or Stage 2.
- `system_profiler SPDisplaysDataType`, `system_profiler SPAudioDataType`,
  `system_profiler SPBluetoothDataType`.
- `kmutil showloaded` filtered for Lilu/VirtualSMC/NootedGreen/AirportItlwm/AppleALC/
  VoodooI2C/IntelBluetooth.
- `nvram boot-args`, `pmset -g batt`.
- The exact Fn combination and `defaults read NSGlobalDomain
  com.apple.keyboard.fnState` for hotkey issues.
- The output of `scripts/collect-logs.sh` (reviewed for personal data).

Do not ask for a full serial/MLB/UUID, Apple ID, or Wi-Fi MAC. Do not tell users to
disable SIP/AMFI further or to run random scripts from the internet.

## 9. Licensing

Original docs, scripts, and SSDT sources are MIT. Third-party binaries keep their
licenses; see `NOTICE.md` and `licenses/`. `NootedGreen.kext` is under the Thou Shalt
Not Profit License 1.0; `AirportItlwm` is GPL-2.0. Do not relicense third-party files
or remove their notices.
