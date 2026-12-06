# Install checklist

Print this page or keep it open on a second device. Tick each item; do not skip the
backup and BIOS sections. If something fails, stop and use the recovery path at the
bottom instead of changing several settings at once.

Machine: **MSI Modern 14 C13M (MS-14J1)**, BIOS **E14J1IMS.314** or compatible.
Target: **macOS Tahoe 26.7.1 (25G241)**, OpenCore **1.0.8**.
Full instructions: [INSTALL.md](INSTALL.md).

## 0. Pre-flight

- [ ] Read [STATUS.md](STATUS.md). Audio, Fn brightness, Fn volume/mute, Safari
      YouTube, and full-screen lag are known open issues, not install failures.
- [ ] Back up Windows and all personal data.
- [ ] Record the BitLocker recovery key (if dual-booting).
- [ ] Copy the existing internal ESP (`EFI` folder) somewhere safe.
- [ ] Keep a second USB or a copy of this repo's `EFI` as a recovery fallback.
- [ ] Confirm you have a 32 GB USB stick and a way to make the installer.
- [ ] Download the repo and verify `SHA256SUMS.txt` / `logs/efi-manifest.csv`.

## 1. BIOS

- [ ] Enter BIOS with **Del**; unlock advanced pages if needed
      (**Right Ctrl + Right Shift + Left Alt**, then **F2**).
- [ ] Boot mode **UEFI**, CSM **disabled**.
- [ ] Secure Boot **disabled**.
- [ ] Fast Boot / MSI Fast Boot **disabled**.
- [ ] Intel VMD/RST **disabled**; storage mode **AHCI**.
- [ ] Windows safe-mode procedure completed before the VMD→AHCI change.
- [ ] VT-x **enabled**; VT-d may stay enabled (`DisableIoMapper=true`).
- [ ] Hyper-Threading **enabled**.
- [ ] CFG Lock **disabled** if visible (otherwise `AppleXcpmCfgLock` handles it).
- [ ] DVMT Pre-Allocated **64 MB** if visible.
- [ ] Above 4G Decoding **enabled** if visible; ReBAR disabled if it causes issues.
- [ ] Save with **F10**; note the original values.

## 2. SMBIOS

- [ ] Generate your own `MacBookPro16,2` serial, MLB, UUID, and 6-byte ROM.
- [ ] Set them in **both** `EFI/OC/config.plist` and `EFI/OC/config-install.plist`.
- [ ] Keep `ProcessorType = 3841`, `SpoofVendor = true`,
      `UpdateSMBIOSMode = Custom`, `CustomSMBIOSGuid = true`.
- [ ] Never publish your real serial/MLB/UUID/ROM.

## 3. Installer USB

- [ ] Create the macOS 26.7.1 installer with `createinstallmedia` (or Recovery).
- [ ] Copy the repo's `EFI` folder to the USB's EFI partition.
- [ ] Make **Stage 1** the active `config.plist`:
      `mv config.plist config-stage2.plist && mv config-install.plist config.plist`
      (Windows: `ren` equivalents).
- [ ] Verify Stage 1: `-vi2c-force-polling` is present, `ngreen-eu=80` is absent.
- [ ] Keep `config-stage2.plist` on the same EFI.

## 4. Stage 1 — install macOS

- [ ] Boot the **UEFI** USB entry from **F11**, not the legacy entry.
- [ ] OpenCore picker appears; choose the installer/recovery entry.
- [ ] Wait at least 5 minutes on a Recovery-based USB before assuming a hang.
- [ ] Disk Utility → Show All Devices: the SSD is visible (VMD is off).
- [ ] Erase only the macOS APFS container, or use free space when dual-booting.
- [ ] Install macOS; select the installer entry on each reboot.
- [ ] Complete Setup Assistant; skip Apple ID for now.
- [ ] Stage 1 desktop reached: `sw_vers` = 26.7.1 / 25G241.

## 5. Stage 2 — acceleration stack

- [ ] `xcode-select --install` completes.
- [ ] Clone the reference project and check out
      `24450b476d7ca025b83c85d7b8362caf3234d2f2`.
- [ ] Run `zsh install.sh --check`, then `zsh install.sh`.
- [ ] Copy the newly built `NootedGreen.kext` over `EFI/OC/Kexts/NootedGreen.kext`
      (keep the included one as a backup).
- [ ] Approve the system extension if macOS asks.
- [ ] Switch the EFI back to Stage 2:
      `mv config.plist config-install.plist && mv config-stage2.plist config.plist`
      (preserve `config-install.bak.plist` if present).
- [ ] Reboot with Stage 2.

## 6. Verify

- [ ] `kmutil showloaded | grep -i NootedGreen` → loaded.
- [ ] `system_profiler SPDisplaysDataType` → Iris Xe + Metal 2 or newer.
- [ ] `ioreg -rc IntelAccelerator -d1 | grep xe-topo` → `20486`.
- [ ] `nvram boot-args` contains `ngreen-eu=80 ngreen-l3=6`.
- [ ] Wi-Fi works with the native menu (`AirportItlwm`; no HeliPort).
- [ ] Bluetooth sees the AX211 (`SSDT-USB-Reset` enabled).
- [ ] Battery percentage and charging state work.
- [ ] Keyboard and touchpad work; test gestures and click.
- [ ] USB ports and the camera (if needed).
- [ ] `zsh scripts/check-stage2.sh` → no FAIL lines.
- [ ] Audio and Fn keys are still known issues; do not treat them as blockers.

## 7. Optional — boot without USB

Only after Stage 2 works and the internal ESP is backed up.

- [ ] Mount `disk0s1` read-only first; list `EFI/`.
- [ ] Back up the whole internal ESP and the USB EFI.
- [ ] Copy only `EFI/OC`; do not touch `EFI/Microsoft` or `EFI/BOOT/BOOTx64.efi`.
- [ ] Add a firmware boot entry for `\EFI\OC\OpenCore.efi` named `OpenCore`.
- [ ] Reboot with the USB removed.
- [ ] If it fails, restore the internal EFI and remove the boot entry.
- [ ] Keep the USB as recovery.

## 8. Privacy and security

- [ ] `csr-active-config = 0x0A13` and `amfi_get_out_of_my_way=1` are required by the
      Stage 2 stack; accept the reduced security or do not use Stage 2.
- [ ] Secure Boot stays off (unsigned OpenCore/NootedGreen).
- [ ] Do not publish logs with serial/MLB/UUID/MAC/Apple ID/personal paths.
- [ ] Review `scripts/collect-logs.sh` output before posting an issue.

## 9. Recovery kit

- [ ] USB installer with Stage 1 still boots.
- [ ] Backup of the working EFI on the macOS disk and a second USB.
- [ ] Internal ESP backup (if you did §7).
- [ ] Windows recovery media (if dual-booting).
- [ ] Know how to reset NVRAM from the OpenCore picker.
- [ ] Know how to remove the Stage 2 stack (`install.sh --uninstall`) from Stage 1.

If Stage 2 fails: boot Stage 1, remove the user-space stack, switch the EFI back to
Stage 1, reboot, and read [TROUBLESHOOTING.md](TROUBLESHOOTING.md). Do not change
multiple BIOS/config settings at once.
