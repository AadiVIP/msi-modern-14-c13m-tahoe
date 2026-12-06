# Troubleshooting

This page covers the problems that came up on the test unit and the checks that
distinguish them. It is not a generic OpenCore guide; for that, use the
[Dortania OpenCore Install Guide](https://dortania.github.io/OpenCore-Install-Guide/).

Keep the USB installer and a backup EFI. Most fixes below are reversible only if you
can boot something.

## OpenCore does not appear

1. Confirm the USB is FAT32 and has `EFI/BOOT/BOOTx64.efi` and
   `EFI/OC/OpenCore.efi`.
2. In the MSI boot menu (**F11**), choose the **UEFI** USB entry, not the legacy one.
3. BIOS: Secure Boot **off**, Fast Boot **off**, CSM **off**, boot mode **UEFI**.
4. Rebuild the USB's EFI from this repo; do not mix files from another EFI.
5. If the picker appears but the installer does not, see the next section.

## Installer hangs or reboots before the GUI

- The first Stage 1 boot is slow. On a Recovery-based USB, OpenCore hashes the whole
  image; wait at least 5 minutes before resetting.
- Confirm the active `config.plist` is **Stage 1** (contains
  `-vi2c-force-polling`, no `ngreen-` args).
- If the SSD is not visible in Disk Utility, VMD is still enabled. Go back to
  [INSTALL §2.2](INSTALL.md#22-storage--mandatory-vmd--ahci).
- If it reboots after `OC: Prelinked status - Success`, try the reference project's
  booter quirks (MMIO whitelist) or a different USB port. Capture the OpenCore log
  (`Misc → Debug → Target = 67`) before changing multiple settings.
- If the kernel panics, boot with `-v keepsyms=1` and photograph the last screen. The
  Stage 1 config already has both.

## Black screen after switching to Stage 2

1. Boot Stage 1 (NootedGreen off).
2. Confirm the GPU is spoofed:
   `ioreg -r -c IOPCIDevice -n IGPU -d 1 | grep -E 'device-id|AAPL,ig-platform-id'`
   — expect `499a0000` and `0000499A`.
3. Confirm `NootedGreen.kext` is enabled in Stage 2 and that the user-space stack is
   installed ([STAGE2.md](STAGE2.md)).
4. Remove the stack with `install.sh --uninstall`, switch to Stage 1, and reboot.
5. If Stage 1 also black-screens, reset NVRAM from the OpenCore picker and retry.

## No Wi-Fi

**Expected:** `AirportItlwm` 2.4.0-alpha, native Wi-Fi menu, no HeliPort.

```sh
kmutil showloaded | grep -i AirportItlwm
ioreg -l | grep -i AirportItlwm
```

- Confirm `AirportItlwm.kext` is enabled and `itlwm.kext` is **disabled** in the
  active config. Running both is not supported.
- Check `MinKernel`/`MaxKernel`: the entry is for 25.x; macOS 26.7.1 is 25.x.
- If the menu is empty, toggle Wi-Fi off/on in Control Center, or reboot. If it still
  fails, capture `log show --last 5m | grep -i -E 'AirportItlwm|itlwm|IO80211'`.
- `AirportItlwm` does not support AirDrop/AWDL, Handoff, or Universal Control. That is
  a driver limitation, not a config bug.
- `itlwm` + HeliPort is the fallback, but HeliPort must be installed after macOS; it
  is not available in Recovery.

## No Bluetooth

```sh
system_profiler SPBluetoothDataType
kmutil showloaded | grep -i -E 'IntelBluetooth|IntelBTPatcher|BlueTool'
```

- Confirm `SSDT-USB-Reset.aml` is enabled. It hides the ACPI `RHUB` device from Darwin
  so macOS enumerates all XHCI ports; without it, the AX211 Bluetooth device may not
  appear.
- Confirm the kext versions: IntelBluetoothFirmware 2.5.1, IntelBTPatcher 2.5.1,
  BlueToolFixup 2.7.3 (the versions in this EFI).
- Check USB: the Bluetooth device is USB `8087:0033` on internal port 10. The
  `UTBMap.kext` must mark that port as internal (255).
- If it appears but cannot connect, remove paired devices and re-pair; check
  `log show --last 5m | grep -i bluetooth`.

## No audio

**This is a known open issue on the test unit.** AppleALC and layout-id 5 are present,
but the internal speakers are silent. Do not assume the EFI is "supposed" to have
working audio.

Diagnostics:

```sh
system_profiler SPAudioDataType
kmutil showloaded | grep -i AppleALC
ioreg -l | grep -i -E 'HDEF|HDAU|AppleHDA|alc-layout-id'
log show --last 5m | grep -i -E 'AppleALC|AppleHDA|HDEF'
```

Try, one at a time:

1. A different layout via boot arg: `alcid=21`, `69`, `11`, `13`, `28`, `56`, `57`.
2. A different `layout-id` in DeviceProperties for
   `PciRoot(0x0)/Pci(0x1f,0x3)` (remember to reset NVRAM or update the config, not
   just the boot arg).
3. A USB audio adapter or Bluetooth headphones to confirm macOS audio output works at
   all.
4. Check that the output device in **System Settings → Sound** is the internal
   speakers, not HDMI/DisplayPort, and that the volume is not muted.

If you find a working layout, please open an issue with the exact codec dump
(`alcid=...` and `system_profiler SPAudioDataType`). The ALC256 is a common codec, so
a working layout is likely a configuration issue rather than missing hardware.

## Fn keys do nothing

**Brightness and volume/mute are known open issues.** See
[STATUS §2.2](STATUS.md#22-fn--media-keys) for the live evidence. Quick checks:

```sh
defaults read NSGlobalDomain com.apple.keyboard.fnState
# 1 = top row sends F-keys; 0/unset = media keys

ioreg -c BrightnessKeys
```

- If `fnState` is 1, the top row is sending F-keys. Hold `Fn` for the media function,
  or change the MSI BIOS "Function Key Behavior" setting.
- If a top-row key arrives in Terminal as `^[[18~` (F7), it is a plain F7, not a
  brightness event. That matches the live test.
- Brightness: `BrightnessKeys` only reacts to the ACPI notification. On this DSDT,
  `BRTN` only notifies `DD1F` when `(DIDX & 0x0F0F) == 0x0400`; `DIDX` is a GNVS
  field, and `DD1F._ADR` is `0x1F`, not `0x0400`. Use `xe-brilho` from the reference
  project or the Displays slider as a workaround.
- Volume/mute: there is no ACPI `VOLD`/`VOLU`/`MUTE` method. Use the menu-bar slider
  or `osascript -e 'set volume output volume 50'`. A custom shortcut in System
  Settings → Keyboard can map keys to those actions.
- Do not change kexts or boot args until you have captured `ioreg -c BrightnessKeys`,
  `log show --last 2m`, and a temporary `LogScanCodes=1` VoodooPS2Keyboard log. The
  evidence must distinguish PS/2 scancodes, ACPI EC queries, and MSI WMI events.

## Green-button full-screen lag

- Confirm the scenario: app(s), green-button full screen vs video full screen vs Space
  switch; does it freeze, stutter, or just delay?
- Check the reference `libxedrv` live switches. Create
  `/private/var/tmp/xedrv.off` with one letter at a time:
  - `x` — disable the blur fix
  - `o` — disable compute ordering
  - `b` — disable the serial barrier
  File absent = all fixes on. Reboot or restart the app as the reference directs.
- Capture WindowServer/xedrv logs during one reproduction. Do not change boot args
  until the evidence identifies the layer (WindowServer transition vs `libxedrv` vs
  GPU frequency).
- Workaround: use Zoom (Option-click the green button) or a tiled window instead of
  true full screen.

## Safari YouTube does not play

- Use Chrome or Firefox; the reference reports Chrome with GPU compositing works.
- Safari video needs a working audio output on this stack. Since internal audio is
  broken, install a virtual output such as BlackHole, or use Bluetooth headphones, and
  retry.
- Do not add `-ngreengva` just for YouTube. The reference notes that it can break
  FairPlay content (Apple Music/Apple TV+) because the VA plugin takes the hardware
  key-exchange path.
- Check `system_profiler SPAudioDataType` and the Sound output device first.

## Battery says "Service Recommended"

This is **not** a fake-EC bug. The test unit's battery is genuine MSI/BIF0_9
(`MYEC=1`): design capacity 3316 mAh, full charge 2040 mAh (~61.5 %), 384 cycles. macOS
is correctly reporting wear. Do not add `SSDT-EC0.aml` or a fake EC to hide it.

If the percentage is missing entirely, check:

```sh
kmutil showloaded | grep -i SMCBatteryManager
ioreg -rc AppleSmartBattery | grep -E 'CycleCount|DesignCapacity|MaxCapacity'
```

## Internal disk boot fails

- Confirm the internal ESP has `EFI/OC/OpenCore.efi` and that the firmware boot entry
  points to `\EFI\OC\OpenCore.efi`.
- Do not overwrite `EFI/Microsoft` or the existing `EFI/BOOT/BOOTx64.efi`.
- Restore the backed-up internal EFI and boot the USB. The USB is the recovery path.
- See [INSTALL §9](INSTALL.md#9-boot-without-the-usb-internal-esp).

## Windows no longer boots after VMD → AHCI

- Boot Windows Recovery → Startup Repair, or use the safe-mode procedure in
  [INSTALL §2.2](INSTALL.md#22-storage--mandatory-vmd--ahci).
- If Windows still fails, set the storage mode back to VMD, boot Windows, enable the
  `stornvme` driver, then switch to AHCI again.
- Keep the Windows EFI files untouched. OpenCore can chainload Windows from its own
  picker if the firmware entry is preserved.

## Kernel panic / GPU hang

- Boot Stage 1 (NootedGreen off).
- Remove the Stage 2 stack (`install.sh --uninstall`) or boot a backup EFI.
- Capture the panic screen and `log show --last boot` if you can still boot.
- The reference project explicitly warns that the stack is experimental and may hang.
  Keep a second bootable disk/USB.

## Collect logs for an issue

Run:

```sh
zsh scripts/collect-logs.sh
```

It writes a timestamped folder with `sw_vers`, `system_profiler`, `ioreg` excerpts,
`kmutil showloaded`, `nvram boot-args`, and recent logs. Review it for personal data
before posting; do not upload your real serial/MLB/UUID or Wi-Fi MAC.

## Reset NVRAM

At the OpenCore picker, choose **Reset NVRAM** (provided by
`ResetNvramEntry.efi`). This clears stale boot args and boot entries. It does not
erase macOS. After resetting, boot Stage 1/Stage 2 again and re-check `nvram
boot-args`.
