#!/bin/sh
# Collect read-only diagnostics for a GitHub issue.
# Usage: zsh scripts/collect-logs.sh [output-directory]
# The output may contain personal data. Review it before posting.

set -u

STAMP=$(date +%Y%m%d-%H%M%S)
OUT=${1:-"$HOME/Desktop/hackintosh-logs-$STAMP"}
mkdir -p "$OUT" || exit 1

run() {
    name=$1
    shift
    printf 'Collecting %s...\n' "$name"
    "$@" >"$OUT/$name.txt" 2>&1 || true
}

section() {
    printf '\n### %s\n' "$1" >>"$OUT/summary.txt"
}

section "System"
sw_vers >>"$OUT/summary.txt" 2>&1 || true
uname -a >>"$OUT/summary.txt" 2>&1 || true

run "sw_vers" sw_vers
run "hardware" system_profiler SPHardwareDataType
run "displays" system_profiler SPDisplaysDataType
run "audio" system_profiler SPAudioDataType
run "bluetooth" system_profiler SPBluetoothDataType
run "usb" system_profiler SPUSBDataType
run "pci" system_profiler SPPCIDataType
run "power" pmset -g
run "battery" pmset -g batt
run "diskutil" diskutil list
run "df" df -h
run "kmutil" kmutil showloaded
run "nvram-boot-args" nvram boot-args
run "nvram-csr" nvram csr-active-config
run "ioreg-accelerator" ioreg -rc IntelAccelerator -d1
run "ioreg-battery" ioreg -rc AppleSmartBattery
run "ioreg-brightnesskeys" ioreg -c BrightnessKeys
run "ioreg-acpi" ioreg -p IOACPIPlane
run "ioreg-usb" ioreg -p IOUSB
run "fnstate" defaults read NSGlobalDomain com.apple.keyboard.fnState
run "log-recent" log show --last 10m --style compact
run "kextstat" kmutil showloaded

# Keep a compact summary of the most useful fields.
{
    printf '\n### Loaded kexts of interest\n'
    kmutil showloaded 2>/dev/null | grep -i -E 'Lilu|VirtualSMC|NootedGreen|AirportItlwm|AppleALC|VoodooI2C|IntelBluetooth|BlueTool|BrightnessKeys' || true
    printf '\n### Boot args\n'
    nvram boot-args 2>/dev/null || true
    printf '\n### Display\n'
    system_profiler SPDisplaysDataType 2>/dev/null | grep -E 'Chipset Model|Metal|VRAM|Resolution' || true
} >>"$OUT/summary.txt" 2>&1

printf '\nWrote diagnostics to: %s\n' "$OUT"
printf 'Review the files for serial numbers, MAC addresses, and personal data before uploading.\n'
