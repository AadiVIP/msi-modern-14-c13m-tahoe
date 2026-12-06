#!/bin/sh
# Check the Stage 2 acceleration stack on a running macOS install.
# Usage: zsh scripts/check-stage2.sh
# This is read-only. It does not change the EFI, kexts, or NVRAM.

set -u

pass=0
fail=0
warn=0

ok()   { printf 'PASS  %s\n' "$1"; pass=$((pass + 1)); }
bad()  { printf 'FAIL  %s\n' "$1"; fail=$((fail + 1)); }
note() { printf 'WARN  %s\n' "$1"; warn=$((warn + 1)); }

section() { printf '\n--- %s ---\n' "$1"; }

section "System"
printf 'macOS: '; sw_vers -productVersion 2>/dev/null || echo "unknown"
printf 'Build: '; sw_vers -buildVersion 2>/dev/null || echo "unknown"
printf 'Arch:  '; uname -m

[ "$(uname -m)" = "x86_64" ] && ok "Intel x86_64" || bad "not x86_64"

section "Kernel extensions"
loaded=$(kmutil showloaded 2>/dev/null || true)
printf '%s\n' "$loaded" | grep -qi NootedGreen && ok "NootedGreen loaded" || bad "NootedGreen not loaded"
printf '%s\n' "$loaded" | grep -qi Lilu && ok "Lilu loaded" || bad "Lilu not loaded"
printf '%s\n' "$loaded" | grep -qi VirtualSMC && ok "VirtualSMC loaded" || bad "VirtualSMC not loaded"
printf '%s\n' "$loaded" | grep -qi AirportItlwm && ok "AirportItlwm loaded" || bad "AirportItlwm not loaded"
printf '%s\n' "$loaded" | grep -qi AppleALC && ok "AppleALC loaded" || note "AppleALC not loaded (audio is an open issue)"
printf '%s\n' "$loaded" | grep -qi VoodooI2C && ok "VoodooI2C loaded" || note "VoodooI2C not loaded"
printf '%s\n' "$loaded" | grep -qi BrightnessKeys && ok "BrightnessKeys loaded" || note "BrightnessKeys not loaded"

section "GPU / Metal"
gpu=$(system_profiler SPDisplaysDataType 2>/dev/null || true)
printf '%s\n' "$gpu" | grep -qi "Intel Iris Xe" && ok "Iris Xe detected" || bad "Iris Xe not detected"
printf '%s\n' "$gpu" | grep -qi "Metal" && ok "Metal reported" || bad "Metal not reported"
printf '%s\n' "$gpu" | grep -E "Chipset Model|Metal|VRAM" || true

topo=$(ioreg -rc IntelAccelerator -d1 2>/dev/null | grep -o 'xe-topo[^,}]*' | head -1 || true)
if [ -n "$topo" ]; then
    printf 'Topology: %s\n' "$topo"
    printf '%s\n' "$topo" | grep -q "20486" && ok "xe-topo is 20486 (80 EU / 6 L3)" || note "xe-topo is not 20486; check ngreen-eu/ngreen-l3"
else
    note "xe-topo not found (NootedGreen may not be fully attached)"
fi

section "Wi-Fi"
if ioreg -l 2>/dev/null | grep -qi AirportItlwm; then
    ok "AirportItlwm present in IORegistry"
else
    bad "AirportItlwm not present in IORegistry"
fi

section "Bluetooth"
bt=$(system_profiler SPBluetoothDataType 2>/dev/null || true)
printf '%s\n' "$bt" | grep -qi "Bluetooth" && ok "Bluetooth controller present" || bad "Bluetooth controller not found"
printf '%s\n' "$bt" | grep -qi "AX211" && ok "AX211 identified" || note "AX211 not named in the Bluetooth report"

section "Battery"
batt=$(pmset -g batt 2>/dev/null || true)
printf '%s\n' "$batt"
printf '%s\n' "$batt" | grep -qi "InternalBattery" && ok "Internal battery present" || bad "Internal battery not found"

section "Audio (known open issue)"
audio=$(system_profiler SPAudioDataType 2>/dev/null || true)
printf '%s\n' "$audio" | grep -qi "Output" && note "Audio output device exists; internal speakers are still an open issue" || note "No audio output device reported; audio is an open issue"

section "Fn keys (known open issue)"
fnstate=$(defaults read NSGlobalDomain com.apple.keyboard.fnState 2>/dev/null || true)
if [ -z "$fnstate" ]; then
    note "com.apple.keyboard.fnState is unset (top row behavior unknown)"
else
    printf 'fnState: %s\n' "$fnstate"
    [ "$fnstate" = "1" ] && note "Top row sends F-keys; hold Fn for media keys" || note "Top row is in media-key mode"
fi

section "Boot arguments"
nvram boot-args 2>/dev/null || true

printf '\n=== Summary ===\n'
printf 'Passed: %s\n' "$pass"
printf 'Failed: %s\n' "$fail"
printf 'Warnings: %s\n' "$warn"

if [ "$fail" -gt 0 ]; then
    printf '\nRESULT: FAIL (see the FAIL lines above)\n'
    exit 1
fi
printf '\nRESULT: PASS (with warnings for the known open issues)\n'
exit 0
