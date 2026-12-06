# Installation guide

Target: **macOS Tahoe 26.7.1 (25G241)** on the **MSI Modern 14 C13M (MS-14J1)**,
i5-1335U, Iris Xe 80 EU, 16 GB RAM. OpenCore 1.0.8 DEBUG.

This guide assumes you are installing onto the internal NVMe SSD and keeping the USB
as a recovery disk. If you only want to boot an existing macOS install, skip to
[§6 Stage 2](#6-stage-2--acceleration-stack) and
[§9 Internal ESP](#9-boot-without-the-usb-internal-esp).

> **Read this first.** A hackintosh install can wipe disks and break the existing
> Windows bootloader. Back up your data and your existing EFI. The VMD→AHCI change is
> the step most likely to make Windows unbootable; do the safe-mode procedure in §2.2.
> Nothing in this repo writes to your internal disk automatically.

## 0. What you need

- The target laptop, charger, and a **32 GB** USB stick (16 GB is the bare minimum
  for a full installer; 32 GB is safer).
- A working Mac or macOS VM to create the installer, **or** a Windows/Linux machine
  and a macOS-compatible USB Ethernet adapter for Recovery networking.
- A second USB stick or a copy of the working EFI as a recovery fallback.
- Xcode Command Line Tools on the new macOS install (for the Stage 2 stack).
- Patience: the first Stage 1 boot is slow, and the Stage 2 build can take 10–30
  minutes depending on the machine.

## 1. Back up first

- [ ] Back up Windows and all personal data.
- [ ] If dual-booting, note the Windows BitLocker recovery key before changing VMD.
- [ ] Copy the existing internal ESP (`EFI` folder) to a safe place.
- [ ] Keep a copy of this repo's `EFI` folder on the macOS disk and on a second USB.

## 2. BIOS

### 2.1 Enter the MSI BIOS and unlock the advanced menus

1. Power on and tap **Del** repeatedly.
2. On the main BIOS screen, press and hold **Right Ctrl + Right Shift + Left Alt**,
   then tap **F2**. This exposes the MSI hidden advanced pages.
3. If the advanced pages are greyed out, set a supervisor password, change the
   settings, then remove the password.

The exact menu names vary by BIOS build. This machine was tested with
**E14J1IMS.314 (2025-05-14)**. Use the closest matching name.

### 2.2 Storage — mandatory: VMD → AHCI

The Micron 2400 is behind **Intel RST VMD** (`8086:A77F`). macOS has no VMD driver,
so the installer will not see the SSD until VMD is disabled.

Find one of these:

- `Advanced → Intel(R) Rapid Storage Technology` → disable VMD / set **AHCI**
- `Advanced → PCH-IO Configuration → SATA And RST Configuration` →
  `SATA Mode = AHCI`, `Intel VMD Controller = Disabled`
- `Advanced → SATA Configuration` → `SATA Mode = AHCI`

**Windows dual-boot safe procedure — do this before switching:**

```bat
:: 1. In Windows, elevated Command Prompt:
bcdedit /set {current} safeboot minimal

:: 2. Reboot into BIOS and switch VMD -> AHCI.

:: 3. Windows boots into Safe Mode once. In Safe Mode, elevated Command Prompt:
bcdedit /deletevalue {current} safeboot

:: 4. Reboot normally.
```

If Windows still fails with `INACCESSIBLE_BOOT_DEVICE`, boot Windows Recovery and
enable the NVMe driver at boot:

```bat
reg add HKLM\SYSTEM\CurrentControlSet\Services\stornvme /v Start /t REG_DWORD /d 0 /f
```

Do not install macOS until Windows is healthy again, or until you have decided to
remove Windows.

### 2.3 Other BIOS settings

| Setting | Value | Why |
|---|---|---|
| Boot mode / CSM | **UEFI**, CSM **disabled** | macOS requires UEFI |
| Secure Boot | **Disabled** | OpenCore and NootedGreen are unsigned |
| Fast Boot / MSI Fast Boot | **Disabled** | Makes USB and OpenCore entries reliable |
| Intel Virtualization Technology (VT-x) | **Enabled** | Needed by macOS |
| VT-d / IOMMU | **Enabled** is fine | The EFI sets `DisableIoMapper=true`; disable VT-d only if early boot hangs |
| Hyper-Threading | **Enabled** | The CPUID/topology work assumes 10C/12T |
| CFG Lock | **Disabled** if visible | `AppleXcpmCfgLock=true` handles it if hidden |
| DVMT Pre-Allocated | **64 MB** if visible | Helps the framebuffer; the EFI also uses `framebuffer-patch-enable` |
| Above 4G Decoding | **Enabled** if visible | Standard for modern GPUs |
| Re-Size BAR | **Disabled** if it causes boot issues | `ResizeGpuBars=-1` in the EFI; test |
| TPM / PTT | Leave enabled or disable | macOS does not use it |

Save with **F10** and note the original values so you can revert.

## 3. Generate your own SMBIOS (do not ship the placeholders)

The configs in this repo are **sanitized**: the serial, MLB, UUID, and ROM are
placeholders. macOS will boot with them, but iCloud/iMessage/FaceTime will not work
properly, and you should never publish your real values.

Use one of:

- **OpenCore Configurator** (macOS) → PlatformInfo → SMBIOS → `MacBookPro16,2` →
  generate serial/MLB/UUID, set ROM to 6 bytes (your Wi-Fi MAC or a random value).
- **OCAT / OpenCore Auxiliary Tools** (Windows/macOS) → same fields.
- **`macserial`** from OpenCorePkg:

  ```sh
  cd OpenCorePkg/Utilities/macserial
  make
  ./macserial --model MacBookPro16,2
  ```

Set these in **both** `EFI/OC/config.plist` and `EFI/OC/config-install.plist`:

| Field | Value |
|---|---|
| `SystemProductName` | `MacBookPro16,2` |
| `SystemSerialNumber` | your generated 12-character serial |
| `MLB` | your generated 17-character board serial |
| `SystemUUID` | a unique UUID (uppercase, hyphenated) |
| `ROM` | 6 bytes; your Wi-Fi MAC or random |
| `ProcessorType` | `3841` |
| `SpoofVendor` | `true` |
| `UpdateSMBIOSMode` | `Custom` |
| `CustomSMBIOSGuid` | `true` (Kernel → Quirks) |

After changing SMBIOS, reset NVRAM once from the OpenCore picker
(`Reset NVRAM` entry). Do not reuse another person's serial/MLB/UUID.

## 4. Create the installer USB

### Option A — recommended: a Mac or macOS VM

This produces an offline installer and does not depend on Recovery Wi-Fi.

```sh
# On a supported Mac or macOS VM:
softwareupdate --fetch-full-installer --full-installer-version 26.7.1

sudo /Applications/Install\ macOS\ Tahoe.app/Contents/Resources/createinstallmedia \
  --volume /Volumes/MyUSB
```

Then mount the USB's EFI partition and copy this repo's `EFI` folder:

```sh
diskutil list
diskutil mount diskXs1
cp -R /path/to/msi-modern-14-c13m-tahoe/EFI /Volumes/EFI/
```

Use **26.7.1 (25G241)** if possible. The NootedGreen patches were tested against that
build; other 26.x builds may need `XE_FORCE=1` and may not accelerate.

### Option B — Windows/Linux Recovery USB

Use OpenCorePkg's `macrecovery.py` to download a Recovery image, copy
`com.apple.recovery.boot` and the prepared `EFI` folder to the root of a FAT32 USB,
and boot it. Recovery networking is not guaranteed with the Intel AX211; use a
macOS-compatible USB Ethernet adapter, or build a full offline installer as described
in the reference project's install guide. The old `OPENCORE (dmg)` recovery entry is
visible because Stage 1 sets `HideAuxiliary=false`.

### Option C — install from an existing macOS

Use `createinstallmedia` as in Option A, or install directly to a spare partition/SSD.
Do not clone another machine's EFI; use this repo's EFI and generate your own SMBIOS.

## 5. Stage 1 — install macOS

### 5.1 Make Stage 1 the active config

OpenCore always loads `config.plist`. The repo ships **Stage 2** as `config.plist`
because that is the working daily-driver config. For a fresh install, swap it:

**macOS:**

```sh
cd /Volumes/EFI/EFI/OC
mv config.plist config-stage2.plist
mv config-install.plist config.plist
```

**Windows:**

```bat
cd /d X:\EFI\OC
ren config.plist config-stage2.plist
ren config-install.plist config.plist
```

Keep `config-stage2.plist` on the same EFI. Verify the active file is Stage 1:

```sh
grep -o -- '-vi2c-force-polling' /Volumes/EFI/EFI/OC/config.plist
grep -o -- 'ngreen-eu=80' /Volumes/EFI/EFI/OC/config.plist
```

The first should match; the second should **not**.

### 5.2 Boot the installer

1. Insert the USB. Power on and tap **F11** for the MSI boot menu.
2. Choose the **UEFI: <your USB>** entry, not the legacy entry.
3. The OpenCore picker appears. The exact installer label depends on how the USB was
   made: **`Install macOS Tahoe`**, **`OPENCORE (dmg)`**, or **`Recovery`**. Select the
   installer/recovery entry, not the USB's own OpenCore entry (which loops back to
   the picker).
4. Wait while the installer image loads. On a Recovery-based USB, OpenCore reads and
   SHA-256-hashes the whole image before starting; the picker can look frozen for
   1–3 minutes. Do not reset until at least 5 minutes have passed.
5. Stage 1 boot-args are `-v debug=0x100 keepsyms=1 -vi2c-force-polling`. The screen
   switches to verbose text; the installer can take several minutes to reach the GUI
   because Stage 1 has no GPU acceleration.

### 5.3 Disk Utility and install

- Open **Disk Utility → View → Show All Devices**.
- If macOS is the only OS: erase the internal SSD as **APFS** with a GUID partition
  map, name it `macOS`.
- If dual-booting: do **not** erase the whole disk. Select free space or create an
  APFS container in it. Leave the Windows partitions alone.
- The SSD must be visible. If it is not, VMD is still enabled; go back to §2.2.
- Install macOS Tahoe to the APFS volume.
- The machine reboots several times. Each time, choose the macOS installer entry until
  the final "macOS" boot.
- Complete Setup Assistant. Create a local account. Skip Apple ID for now; validate
  the machine with a low-value account later, after your own SMBIOS is set.

### 5.4 Stage 1 baseline checks

After the first desktop boot (still Stage 1):

```sh
sw_vers
# ProductVersion: 26.7.1, BuildVersion: 25G241

system_profiler SPDisplaysDataType
# Intel Iris Xe detected, little/no VRAM, no Metal (or a small framebuffer)

kmutil showloaded | grep -i -E 'Lilu|VirtualSMC|AirportItlwm|VoodooI2C'
```

The UI is slow and the resolution may be wrong. This is expected; Stage 1 is the
unaccelerated installer baseline. Do not judge performance yet.

## 6. Stage 2 — acceleration stack

Stage 2 has two independent parts:

1. **Kernel side:** `NootedGreen.kext` in the EFI (included; Stage 2 config enables
   it).
2. **User-space side:** Apple's Tiger Lake driver bundles, HookCase, the patched Metal
   driver, `libxedrv`, and the shader compiler in `/Library/Extensions`,
   `/Library/GPUBundles`, and `/System/Library/Caches`.

Both are required for Metal. The full procedure, pinned reference commit, verification,
and uninstall steps are in [`STAGE2.md`](STAGE2.md). Short version:

```sh
xcode-select --install

git clone https://github.com/JulioNectar/Hackintosh-XPS13Plus-IrisXe-Tahoe.git \
  ~/XPS13Plus-Tahoe-IrisXe
cd ~/XPS13Plus-Tahoe-IrisXe
git checkout 24450b476d7ca025b83c85d7b8362caf3234d2f2
zsh install.sh
```

The script downloads and builds the stack, installs it with `sudo`, and tells you
which `NootedGreen.kext` to copy to the EFI. Copy it over
`EFI/OC/Kexts/NootedGreen.kext` (keep the included one as a fallback), approve the
extension if macOS asks, and reboot. Then switch the EFI back to Stage 2:

```sh
cd /Volumes/EFI/EFI/OC
mv config.plist config-install.plist
mv config-stage2.plist config.plist
```

If Stage 2 does not reach the desktop without the user-space stack, boot Stage 1 and
run `install.sh` from there; the script tolerates NootedGreen not being loaded on a
first install. The accelerated config can be selected after the stack is installed.

## 7. Verify acceleration

```sh
kmutil showloaded | grep -i NootedGreen

system_profiler SPDisplaysDataType
# Expect: Intel Iris Xe Graphics, Metal Support: Metal 3 (or Metal 4)

ioreg -rc IntelAccelerator -d1 | grep -E 'xe-topo|IOClass'
# For 80 EU / 6 L3 banks the reference expects xe-topo = 20486
```

If `xe-topo` is not `20486`, the `ngreen-eu=80 ngreen-l3=6` topology is not being
applied. Confirm the boot args survived:

```sh
nvram boot-args
```

`boot-args` must also be listed under `NVRAM > Delete` for the same GUID in the
config; otherwise OpenCore reports `ignored, exists` and the old values remain. Both
configs already list it.

Run the repo's check script for a compact report:

```sh
zsh scripts/check-stage2.sh
```

## 8. Post-install checks

| Check | Command | Expected |
|---|---|---|
| macOS version | `sw_vers` | 26.7.1 / 25G241 |
| GPU / Metal | `system_profiler SPDisplaysDataType` | Iris Xe, Metal 2+ |
| Wi-Fi | `ioreg -l \| grep -i AirportItlwm` | driver loaded; native Wi-Fi menu |
| Bluetooth | `system_profiler SPBluetoothDataType` | AX211 present |
| Battery | `pmset -g batt` | percentage and charging state |
| Keyboard/touchpad | type and move the pointer | works |
| Audio | `system_profiler SPAudioDataType` | device may appear; **sound is an open issue** |
| Fn brightness | press Fn + brightness | **does not work**; see [STATUS](STATUS.md#22-fn--media-keys) |
| Full screen | green button in Safari/Terminal | Terminal smooth; some apps lag |

Do not use **System Settings → Displays** to change resolution; use `xe-res` from the
reference project. The Displays pane can trigger a WindowServer/accelerator mode set
that is slow or glitchy on this stack.

## 9. Boot without the USB (internal ESP)

The internal ESP (`disk0s1`) is shared with Windows. **Do not overwrite
`EFI/Microsoft` or the existing `EFI/BOOT/BOOTx64.efi`.** Keep the USB as a recovery
fallback. Do this only after Stage 2 works and you have a full backup.

1. **Read-only inspection:**

   ```sh
   diskutil list
   sudo diskutil mount disk0s1
   ls -la /Volumes/EFI/EFI
   df -h /Volumes/EFI
   du -sh /Volumes/<USB>/EFI/OC
   ```

2. **Back up the whole internal and USB EFI:**

   ```sh
   BACKUP=~/hackintosh-efi-backup-$(date +%Y%m%d-%H%M%S)
   mkdir -p "$BACKUP"
   sudo ditto /Volumes/EFI/EFI "$BACKUP/EFI-internal"
   sudo ditto /Volumes/<USB>/EFI "$BACKUP/EFI-usb"
   ```

3. **Copy only `EFI/OC`** (never `EFI/Microsoft` or `EFI/BOOT`):

   ```sh
   if [ -d /Volumes/EFI/EFI/OC ]; then
     sudo mv /Volumes/EFI/EFI/OC "/Volumes/EFI/EFI/OC.bak-$(date +%Y%m%d-%H%M%S)"
   fi
   sudo ditto --norsrc --noextattr --noacl \
     /Volumes/<USB>/EFI/OC /Volumes/EFI/EFI/OC
   sync
   ```

4. **Add a firmware boot entry** for `\EFI\OC\OpenCore.efi`:
   - Preferred: reboot, **F2 → Boot → Add Boot Option**, select the internal NVMe,
     file `\EFI\OC\OpenCore.efi`, name it `OpenCore`, move it to the top.
   - Fallback from Linux:
     `sudo efibootmgr -c -d /dev/nvme0n1 -p 1 -L "OpenCore" -l '\EFI\OC\OpenCore.efi'`
     then verify with `sudo efibootmgr -v`.

5. **Test with the USB removed.** If it fails, boot the USB, mount `disk0s1`, restore
   `$BACKUP/EFI-internal`, and remove the boot entry.

6. **Rollback:** restore the backed-up `EFI` folder and remove the `OpenCore` boot
   entry. The USB remains bootable throughout.

## 10. Recovery and rollback

### macOS boots but Stage 2 is broken

1. Boot the USB with **Stage 1** (NootedGreen off).
2. Mount the macOS data volume if needed.
3. Remove the installed Stage 2 files:

   ```sh
   sudo rm -rf /Library/Extensions/AppleIntelTGLGraphics.kext
   sudo rm -rf /Library/Extensions/AppleIntelTGLGraphicsFramebuffer.kext
   sudo rm -rf /Library/Extensions/AppleIntelTGLGraphics*.bundle
   sudo rm -rf /Library/Extensions/AppleIntelGraphicsShared.bundle
   sudo rm -rf /Library/Extensions/HookCase.kext
   sudo rm -rf /Library/GPUBundles/AppleIntelTGLGraphicsMTLDriver.bundle
   sudo rm -rf /Library/GPUBundles/AppleIntelGraphicsShared.bundle
   ```

   The `/System/Library/Caches/xe.bundle` shader compiler is only used by the
   accelerated stack; remove it with the reference uninstall script when you can boot.

4. Switch the EFI back to Stage 1 and reboot.

### OpenCore does not appear / boots Windows

- Boot the USB and confirm `EFI/OC/OpenCore.efi` exists.
- Check the firmware boot order; add the OpenCore entry again.
- Do not overwrite `EFI/Microsoft/Boot/bootmgfw.efi` or the existing
  `EFI/BOOT/BOOTx64.efi`.

### Reset NVRAM

The EFI includes `ResetNvramEntry.efi`. At the OpenCore picker, choose **Reset NVRAM**
and boot again. This clears stale `boot-args` and boot entries; it does not erase
macOS.

### Reinstall macOS

Boot the USB installer, erase only the macOS APFS container (not the whole disk if
dual-booting), and reinstall. The EFI and SMBIOS can stay.

## 11. Print checklist

Use the standalone [`CHECKLIST.md`](CHECKLIST.md) for the full pre-flight, BIOS,
Stage 1, Stage 2, verification, internal-ESP, privacy, and recovery checklist. It is
intended to be printed or kept open on a second device.
