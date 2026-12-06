# Stage 2 — Metal acceleration stack

Stage 2 is what turns the unaccelerated Stage 1 framebuffer into a usable Metal GPU.
It has two independent parts:

| Part | Where it lives | Included here? |
|---|---|---|
| **Kernel side** — `NootedGreen.kext` | `EFI/OC/Kexts/NootedGreen.kext` | ✅ Yes, prebuilt |
| **User-space side** — Apple's Tiger Lake driver bundles, HookCase, patched Metal driver, `libxedrv`, shader compiler | `/Library/Extensions`, `/Library/GPUBundles`, `/System/Library/Caches` | ❌ No — built by the reference project |

The EFI's `NootedGreen.kext` alone gives the framebuffer/bring-up path, not full
Metal. The user-space part is built from **Apple's own 16.0.32 Tiger Lake driver
bundles**, which are not redistributed in this repo. The reference project's
`install.sh` downloads/builds them on your machine.

## 1. What this repo pins

| Component | Version / commit | Notes |
|---|---|---|
| NootedGreen (included kext) | `1.0.0`, SHA-256 `8DB5CE949E77E534ACFBF737D596ECFBBD59CADB519A912894CC6CFFE48CEAFA` | Prebuilt from the reference EFI snapshot; 528,160 bytes |
| Reference stack | [`JulioNectar/Hackintosh-XPS13Plus-IrisXe-Tahoe`](https://github.com/JulioNectar/Hackintosh-XPS13Plus-IrisXe-Tahoe) at `24450b476d7ca025b83c85d7b8362caf3234d2f2` | Tested snapshot (2026-11-03); contains `install.sh` and the patched drivers |
| NootedGreen upstream | `sgiammori/NootedGreen` at `95f81898be65cb9f7b3d370ca78054be4cc8a62d` | Pinned by `install.sh`; the reference's fork adds the Tahoe patches |
| AirportItlwm | `2.4.0-alpha`, commit `738d4c6`, SHA-256 `259BAC9432BFFA8BF9C73411D8AC8F4A854552375E9F60BA0870EA3151ED973C` | GPL-2.0; native Wi-Fi |
| macOS target | 26.7.1 (25G241) | The stack's binary patches are build-specific |

The reference repository is a living project. Pinning the commit above keeps this
guide reproducible; newer commits may have fixes but have not been tested with this
EFI.

## 2. Prerequisites

- macOS boots (Stage 1 or Stage 2).
- Internet access. Stage 1 with `AirportItlwm` can work; Ethernet is more reliable.
- Xcode Command Line Tools:

  ```sh
  xcode-select --install
  ```

- The reference clone must live on an **APFS or HFS** volume (your home folder), not
  on a FAT/exFAT USB. macOS stores `._` metadata on FAT volumes, which corrupts bundle
  signatures and makes `install.sh` fail.
- Keep a backup of the current EFI. Do not run `make-efi.sh` to update; it generates
  new serial numbers and signs you out of iCloud/iMessage.

## 3. Install (recommended: reference installer)

```sh
git clone https://github.com/JulioNectar/Hackintosh-XPS13Plus-IrisXe-Tahoe.git \
  ~/XPS13Plus-Tahoe-IrisXe
cd ~/XPS13Plus-Tahoe-IrisXe
git checkout 24450b476d7ca025b83c85d7b8362caf3234d2f2

# Check the machine first (no changes):
zsh install.sh --check

# Build and install (asks for your password once):
zsh install.sh
```

What `install.sh` does:

1. Checks Intel x86_64, the macOS build, Command Line Tools, the GPU spoof, and
   whether NootedGreen is loaded.
2. Downloads NootedGreen at the pinned commit, which provides Apple's 16.0.32 Tiger
   Lake driver bundles.
3. Builds `NootedGreen.kext`, `HookCase.kext`, the patched Metal driver, `libxedrv`,
   and the shader compiler.
4. Installs the user-space stack with `sudo`.
5. Prints the path to the freshly built `NootedGreen.kext`.

If the macOS build is not **25G241**, the script refuses by default. `XE_FORCE=1
zsh install.sh` is unsupported and may fail; use 26.7.1 for this EFI.

### After the script finishes

1. Copy the newly built `build/NootedGreen.kext` over
   `EFI/OC/Kexts/NootedGreen.kext` on the EFI you boot from. Keep the included kext
   as a fallback:

   ```sh
   # Example: USB EFI mounted at /Volumes/EFI
   cp -R /Volumes/EFI/EFI/OC/Kexts/NootedGreen.kext \
     ~/NootedGreen.kext.included-backup
   sudo rm -rf /Volumes/EFI/EFI/OC/Kexts/NootedGreen.kext
   sudo cp -R ~/XPS13Plus-Tahoe-IrisXe/build/NootedGreen.kext \
     /Volumes/EFI/EFI/OC/Kexts/
   ```

2. If macOS asks to allow a system extension, approve it in
   **System Settings → Privacy & Security**.
3. Reboot.
4. Verify with §4.

### If Stage 2 does not reach the desktop before the stack is installed

Boot **Stage 1** (NootedGreen off), run `install.sh` from there, then switch to
Stage 2 after the stack is installed. The script warns that NootedGreen is not
loaded, but that is acceptable for a first install. The accelerated config is what
uses the stack.

## 4. Verify

```sh
# Kernel extension
kmutil showloaded | grep -i NootedGreen

# Metal
system_profiler SPDisplaysDataType
# Expect: Intel Iris Xe Graphics, Metal Support: Metal 3 (or Metal 4)

# 80 EU / 6 L3 banks
ioreg -rc IntelAccelerator -d1 | grep -E 'xe-topo|IOClass'
# Expect xe-topo = 20486

# Boot args
nvram boot-args
# Must include ngreen-eu=80 ngreen-l3=6 and the rest of the Stage 2 args
```

The repo's `scripts/check-stage2.sh` runs the same checks and prints a compact report.

If `xe-topo` is not `20486`, the topology boot args are not reaching NootedGreen.
Confirm `boot-args` in NVRAM and that `NVRAM > Delete` contains the same GUID in the
config; otherwise OpenCore reports `ignored, exists` and keeps the old values.

## 5. Manual build (alternative)

If you prefer to build each piece yourself:

```sh
# 0. Reference repository (build/install scripts)
git clone https://github.com/JulioNectar/Hackintosh-XPS13Plus-IrisXe-Tahoe.git \
  ~/XPS13Plus-Tahoe-IrisXe
cd ~/XPS13Plus-Tahoe-IrisXe
git checkout 24450b476d7ca025b83c85d7b8362caf3234d2f2

# 1. Pinned NootedGreen source
git clone https://github.com/sgiammori/NootedGreen.git ~/NootedGreen
git -C ~/NootedGreen checkout 95f81898be65cb9f7b3d370ca78054be4cc8a62d

# 2. Metal driver + shader compiler + shared bundle
zsh macos/build-all.sh ~/NootedGreen/sle_Internal/sle

# 3. HookCase (required by Apple's TGL kexts)
zsh build-hookcase.sh

# 4. Install (asks for sudo)
sudo zsh macos/install-macos.sh \
  ~/NootedGreen/sle_Internal/sle \
  ~/NootedGreen/sle_Internal/le
```

The installer writes:

| Destination | Content |
|---|---|
| `/Library/Extensions/AppleIntelTGLGraphics.kext` | TGL accelerator |
| `/Library/Extensions/AppleIntelTGLGraphicsFramebuffer.kext` | Framebuffer |
| `/Library/Extensions/AppleIntelTGLGraphicsMTLDriver.bundle` | Metal driver |
| `/Library/Extensions/AppleIntelTGLGraphicsGLDriver.bundle` | OpenGL driver |
| `/Library/Extensions/AppleIntelTGLGraphicsVADriver.bundle` | Video decode |
| `/Library/Extensions/AppleIntelTGLGraphicsVAME.bundle` | Video encode |
| `/Library/Extensions/AppleIntelGraphicsShared.bundle` | Shared graphics |
| `/Library/Extensions/HookCase.kext` | HookCase runtime |
| `/Library/GPUBundles/AppleIntelTGLGraphicsMTLDriver.bundle` | Metal lookup path |
| `/Library/GPUBundles/AppleIntelGraphicsShared.bundle` | Shared lookup path |
| `/System/Library/Caches/xe.bundle` | Shader compiler |

## 6. Update

1. Back up the EFI you boot from.
2. In the reference clone:

   ```sh
   git pull
   zsh install.sh
   ```

3. Copy the new `build/NootedGreen.kext` over the EFI's copy.
4. Reboot and verify with §4.

Do **not** run `make-efi.sh` to update. It generates new SMBIOS values.

## 7. Uninstall / rollback

```sh
cd ~/XPS13Plus-Tahoe-IrisXe
zsh install.sh --uninstall
```

Then disable `NootedGreen.kext` in the EFI (or boot Stage 1) and reboot.

If macOS no longer boots after installing the stack, boot the USB with Stage 1 and
remove the installed files from the data volume:

```sh
diskutil list
diskutil mount diskXsY          # the macOS data volume
sudo rm -rf "/Volumes/Macintosh HD/Library/Extensions/AppleIntelTGLGraphics.kext"
sudo rm -rf "/Volumes/Macintosh HD/Library/Extensions/AppleIntelTGLGraphicsFramebuffer.kext"
sudo rm -rf "/Volumes/Macintosh HD/Library/Extensions/AppleIntelTGLGraphics"*.bundle
sudo rm -rf "/Volumes/Macintosh HD/Library/Extensions/AppleIntelGraphicsShared.bundle"
sudo rm -rf "/Volumes/Macintosh HD/Library/Extensions/HookCase.kext"
sudo rm -rf "/Volumes/Macintosh HD/Library/GPUBundles/AppleIntelTGLGraphicsMTLDriver.bundle"
sudo rm -rf "/Volumes/Macintosh HD/Library/GPUBundles/AppleIntelGraphicsShared.bundle"
```

Then switch the EFI back to Stage 1 and reboot. Keep a known-good EFI copy on the
macOS disk and on a second USB.

## 8. Troubleshooting

| Symptom | Likely cause / next step |
|---|---|
| `install.sh` refuses "macOS build is …" | The stack is pinned to 26.7.1 (25G241). Use that build, or `XE_FORCE=1` at your own risk |
| `install.sh` refuses "repository is on a 'msdos' volume" | Move the clone to APFS/HFS; FAT/exFAT breaks bundle signatures |
| Black screen after reboot | Boot Stage 1; remove the stack; confirm the GPU spoof (`device-id 499A0000`) and that `NootedGreen.kext` is enabled in Stage 2 |
| `kmutil showloaded` has no NootedGreen | Check the Stage 2 config, `MinKernel 25.0.0`, and that the kext path is correct |
| Metal says "Software" | The user-space stack did not install or the extension was blocked; check Privacy & Security and `/Library/GPUBundles` |
| `xe-topo` is not 20486 | Boot args missing; check `nvram boot-args` and NVRAM Delete |
| GPU hangs / panics | Experimental stack; boot Stage 1, remove the stack, and report with logs |
| Audio still silent | The GPU stack does not fix HDA audio; see [TROUBLESHOOTING](TROUBLESHOOTING.md#no-audio) |

The reference project's own `docs/INSTALL.md`, `docs/STATUS.md`, and `CHANGELOG.md`
are the authoritative source for stack-specific behavior.
