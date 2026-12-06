# Status and test log

This is the honest state of the build, not a sales page. It was tested on one
MSI Modern 14 C13M (MS-14J1, i5-1335U, Iris Xe 80 EU, 16 GB) running macOS Tahoe
26.7.1 (25G241) with OpenCore 1.0.8, Stage 2. Other BIOS versions, panel revisions,
or SSD models may behave differently.

**Last updated:** 2026-12-06.

## 1. Test matrix

Legend: ✅ works on the test unit · ⚠️ partial / untested / caveat · ❌ not working ·
🚧 not configured in this release.

| Area | Status | Evidence / notes |
|---|---|---|
| macOS installer (Stage 1) | ✅ | Tahoe 26.7.1 installed; Stage 1 verbose boot works |
| Daily boot (Stage 2) | ✅ | Boots to desktop with the accelerated config |
| Internal-disk boot | 🚧 | Still boots from USB. The internal ESP was not modified. Procedure: [INSTALL.md](INSTALL.md#9-boot-without-the-usb-internal-esp) |
| GPU / Metal | ✅ | Metal 2 reported; Liquid Glass and window compositing are GPU-accelerated |
| Native resolution | ✅ | 1920×1080; HiDPI optional with `xe-res` |
| Wi-Fi (AX211) | ✅ | Native Wi-Fi menu via `AirportItlwm` 2.4.0-alpha; no HeliPort |
| Bluetooth (AX211) | ✅ | `8087:0033` enumerates and works after `SSDT-USB-Reset` + kexts 2.5.1/2.5.1/2.7.3 |
| Battery | ✅ | Real MSI EC; charge and percentage work |
| Battery health | ✅ (legitimate wear) | Design 3316 mAh, full charge 2040 mAh ≈ 61.5 %, 384 cycles. "Service Recommended" is real battery wear, not a fake-EC bug |
| Keyboard | ✅ | PS/2 via VoodooPS2; used for Terminal and Setup Assistant |
| Touchpad | ✅ (test unit) | Synaptics I2C HID via patched VoodooI2C 2.9.1; gestures not exhaustively tested |
| USB ports | ✅ | Installer and USB devices work with the machine-specific `UTBMap.kext` |
| Camera | ⚠️ | USB `5986:211B` is mapped as internal; not verified in macOS |
| **Internal speakers** | ❌ | **No sound.** AppleALC 1.9.8 and layout-id 5 are present; no audible output |
| Headphones | ⚠️ | Not verified; the same audio stack is unresolved |
| Internal microphone | ⚠️ | Not verified; blocked by the audio issue |
| **Fn brightness** | ❌ | `BrightnessKeys` loads, but no ACPI notification reaches it; backlight does not change |
| **Fn volume / mute** | ❌ | No ACPI `VOLD`/`VOLU`/`MUTE` handler; keys do nothing |
| **Safari YouTube** | ❌ | Reported not playing. Chrome/Firefox are the known-good path; Safari video needs a working audio output |
| Green-button full screen | ⚠️ | Several-second delay in some apps; Terminal is smooth. Open issue |
| Sleep / wake | ⚠️ | Not tested; do not rely on it |
| HDMI / external display | ⚠️ | Not tested; framebuffer port mapping may need work |
| AirDrop / Handoff | ❌ | `AirportItlwm` does not support AWDL |
| iMessage / FaceTime | ⚠️ | Not tested; requires your own valid SMBIOS |
| DRM / Apple TV / Netflix | ⚠️ | Likely limited; no hardware FairPlay path |
| Fingerprint reader | ❌ | No macOS driver |
| SD card reader | ⚠️ | Mapped as internal in `UTBMap`; not tested |
| Thunderbolt / USB4 | ⚠️ | Not tested |

## 2. The open issues

### 2.1 No audio

**Symptom:** macOS boots, the volume icon works, but the internal speakers are
silent. No error is shown.

**What is known:**

- `AppleALC.kext` 1.9.8 is injected.
- The HDA device is `PciRoot(0x0)/Pci(0x1f,0x3)` with `layout-id = 05000000`
  (layout 5) and `hda-gfx = onboard-1`.
- The codec is Realtek ALC256 (`10EC:0256`), controller `8086:51CA`.
- Headphones and the internal microphone have not been verified.

**Not yet proven:** whether the codec is detected but the pin configuration is
wrong, whether AppleHDA/AppleALC is failing to match the controller, or whether the
EC/BIOS leaves the codec powered down. The next step is to capture
`system_profiler SPAudioDataType`, `ioreg -l | grep -i -E 'HDEF|HDAU|AppleHDA'`,
`kmutil showloaded | grep -i AppleALC`, and a `log show` around boot. See
[TROUBLESHOOTING.md](TROUBLESHOOTING.md#no-audio).

**Workarounds:** try `alcid=21`, `69`, `11`, `13`, `28`, `56`, or `57` as a boot arg
(one at a time), or change `layout-id` in DeviceProperties. A USB audio adapter or
Bluetooth headphones will work independently of the internal codec.

### 2.2 Fn / media keys

**Symptom:** Fn brightness and Fn volume/mute combinations do not change anything.

**Live evidence (2026-12-06):**

- `defaults read NSGlobalDomain com.apple.keyboard.fnState` was unset.
- During the test, a top-row key arrived in Terminal as `^[[18~` (F7), i.e. a plain
  F7, not a media-key event. The test did not prove the user was holding `Fn`.
- `BrightnessKeys` 1.0.3, `AppleBacklight` 180.12, and `AppleACPIEC` 6.1 were loaded.
- `PNLF` was attached with `AppleMaxBrightness=65403`,
  `ApplePanelRawBrightness=15777`, `_UID=19`.
- `DD1F` and `DD2F` exist under `GFX0`, but both report `_ADR = 0x1F` (31), not the
  `0x0400`/`0x0401` display-type values BrightnessKeys expects. `DEDP` is absent.
- The DSDT brightness path is `_QB7`/`_QB8` → `BRTN`. `BRTN` only notifies `DD1F`
  when `(DIDX & 0x0F0F) == 0x0400`; `DIDX` is a GNVS field, not a device property.
  If NootedGreen does not populate it, no notification is sent even when the EC query
  fires.
- Volume/mute has no `VOLD`/`VOLU`/`MUTE` ACPI name. `_QC0` raises a WMI event
  (`SCM0`, event `0xC0`); `_QC5`/`_QC6` only touch the mic/mute LED. Linux's
  `msi-wmi` mapping does not match this DSDT's `_WDG` GUIDs, so it cannot be assumed
  to apply.
- The backlight value did not change before/after the key presses. The release
  BrightnessKeys build emitted no log lines, so silence is not proof either way.

**Workarounds:**

- Brightness: use `xe-brilho` from the reference project (it can set the panel
  brightness directly), or the Displays slider. Avoid using System Settings >
  Displays to change **resolution**; use `xe-res` for that.
- Volume/mute: use the menu-bar volume slider, `osascript -e 'set volume output
  volume 50'`, or a keyboard shortcut assigned in System Settings.
- If the top row sends F-keys, check the MSI BIOS "Function Key Behavior" setting or
  hold `Fn` for the media function.

The next diagnostic is to confirm the exact key combinations and capture
`ioreg -c BrightnessKeys`, `log show --last 2m`, and a temporary
`LogScanCodes=1` build of VoodooPS2Keyboard. Do not change kexts or boot args until
the evidence distinguishes PS/2 scancodes, ACPI EC queries, and WMI events.

### 2.3 Safari YouTube

**Symptom:** YouTube in Safari does not play; the page may load but the video does
not start.

**Likely cause:** The reference project found that Safari video needs a working audio
output device; this machine currently has none. WebKit's GPU process also has
sandbox/driver-loading differences on this stack, and hardware decode is not enabled
by default here.

**Workarounds:**

- Use Chrome or Firefox. The reference reports Chrome with GPU compositing works up
  to 4K (VP9/AV1 decoded on the CPU).
- Install a virtual audio output such as BlackHole so Safari has an audio device, then
  retry.
- Do not enable `-ngreengva` just to fix YouTube: the reference notes that it can
  break FairPlay content (Apple Music/Apple TV+) because the VA plugin takes the
  hardware key-exchange path.

### 2.4 Green-button full-screen lag

**Symptom:** Clicking the green button to enter full screen can freeze or delay for a
few seconds in some apps. Terminal is smooth. It is a WindowServer transition issue,
not a general GPU slowdown.

**Workarounds:** use Zoom (Option-click the green button) or a tiled window instead of
true full screen while this is open. To help diagnose, the reference's `libxedrv` has
live switches: create `/private/var/tmp/xedrv.off` containing `x` (disable blur fix),
`o` (disable compute ordering), or `b` (disable serial barrier), one at a time, and
reproduce. File absent = all fixes on. Capture WindowServer logs during one
reproduction before changing boot args.

### 2.5 Internal-disk boot

The machine still boots from the USB. The internal ESP (`disk0s1`) is shared with
Windows and was deliberately not modified. The safe procedure — back up the ESP,
copy only `EFI/OC`, add a firmware boot entry for `\EFI\OC\OpenCore.efi`, keep the USB
as fallback — is in [INSTALL.md](INSTALL.md#9-boot-without-the-usb-internal-esp).

## 3. Test log

| Date | Test | Result | Notes |
|---|---|---|---|
| 2026-12-05 | Hardware/ACPI inspection | ✅ | DSDT + 20 unique SSDTs dumped; DSDT SHA-256 `8213A192…BE5AA9` |
| 2026-12-05 | EFI assembly | ✅ | OpenCore 1.0.8 DEBUG, 6 machine SSDTs, UTBMap, 21 kext bundles at the time |
| 2026-12-05 | `ocvalidate` 1.0.8 | ✅ | Both configs: no issues |
| 2026-12-06 | macOS 26.7.1 install | ✅ | Stage 1, offline installer; Setup Assistant completed |
| 2026-12-06 | Stage 2 boot | ✅ | NootedGreen + Metal 2; native 1920×1080 |
| 2026-12-06 | Wi-Fi | ✅ | `AirportItlwm` 2.4.0-alpha; native menu |
| 2026-12-06 | Bluetooth | ✅ | `SSDT-USB-Reset` + IntelBluetoothFirmware 2.5.1 / IntelBTPatcher 2.5.1 / BlueToolFixup 2.7.3 |
| 2026-12-06 | Battery | ✅ | Real EC; 61.5 % health, 384 cycles; Service Recommended is legitimate |
| 2026-12-06 | Reduce Transparency | ✅ (partial) | Reduced some Settings-window drag lag; full-screen lag remains |
| 2026-12-06 | Fn brightness/volume | ❌ | Backlight unchanged; no ACPI volume handler; see §2.2 |
| 2026-12-06 | Internal audio | ❌ | No sound; see §2.1 |
| 2026-12-06 | Safari YouTube | ❌ | Reported not playing; see §2.3 |
| 2026-12-06 | Internal ESP | 🚧 | Not modified; USB boot only |
| 2026-12-06 | Repo validation | ✅ | Sanitized configs, `ocvalidate` 0 issues, 77-file EFI manifest |

## 4. What was not tested

- Sleep/wake, lid close/open, and hibernation.
- HDMI, DisplayPort over USB-C, and external displays.
- Camera and microphone.
- SD card reader.
- Thunderbolt/USB4 devices.
- Wi-Fi 6E/6 GHz, WPA3-only networks, and roaming.
- AirDrop, Handoff, Universal Control, Sidecar.
- iMessage, FaceTime, iCloud, and App Store purchases with a real Apple ID.
- DRM playback (Apple TV+, Netflix, FairPlay audio).
- Windows/Linux dual-boot after the VMD→AHCI change (the procedure is documented, but
  this repo's test unit was not re-validated for Windows boot after the change).
- Long-duration stability, GPU hangs, and thermal throttling.

If you test any of these, please open an issue with the output requested in
[`../.github/ISSUE_TEMPLATE/bug_report.md`](../.github/ISSUE_TEMPLATE/bug_report.md).

## 5. Reproducing the status checks

On the macOS install:

```sh
# GPU / Metal
system_profiler SPDisplaysDataType
kmutil showloaded | grep -i NootedGreen
ioreg -rc IntelAccelerator -d1 | grep -E 'xe-topo|IOClass'

# Wi-Fi / Bluetooth
ioreg -l | grep -i AirportItlwm
system_profiler SPBluetoothDataType

# Battery
pmset -g batt
ioreg -rc AppleSmartBattery | grep -E 'CycleCount|DesignCapacity|MaxCapacity'

# Audio (expected to show the device but no working output)
system_profiler SPAudioDataType
kmutil showloaded | grep -i AppleALC
ioreg -l | grep -i -E 'HDEF|HDAU|AppleHDA'

# Fn keys
defaults read NSGlobalDomain com.apple.keyboard.fnState
ioreg -c BrightnessKeys
```

The repo's `scripts/check-stage2.sh` runs the GPU/Wi-Fi/Bluetooth/battery subset and
prints a checklist.
