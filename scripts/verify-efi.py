#!/usr/bin/env python3
"""Verify the two OpenCore configs and every enabled EFI path.

Cross-platform (Windows/macOS/Linux), Python 3.8+, no third-party modules.
Run from anywhere:

    python3 scripts/verify-efi.py

Exit code 0 = all checks passed; 1 = at least one failure.
"""

from __future__ import annotations

import plistlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OC = ROOT / "EFI" / "OC"
ACPI = OC / "ACPI"
KEXTS = OC / "Kexts"
DRIVERS = OC / "Drivers"

failures: list[str] = []
passes = 0


def check(condition: bool, message: str) -> None:
    global passes
    if condition:
        passes += 1
        print(f"PASS  {message}")
    else:
        failures.append(message)
        print(f"FAIL  {message}")


def as_bytes(value) -> bytes:
    if isinstance(value, bytes):
        return value
    if isinstance(value, str):
        return value.encode("utf-8", "backslashreplace")
    return b""


def load_config(name: str) -> dict:
    path = OC / name
    check(path.is_file(), f"{name} exists")
    with path.open("rb") as handle:
        return plistlib.load(handle)


def find_kext(config: dict, bundle_path: str) -> dict | None:
    for entry in config.get("Kernel", {}).get("Add", []):
        if entry.get("BundlePath") == bundle_path:
            return entry
    return None


def check_common(name: str, config: dict) -> None:
    generic = config.get("PlatformInfo", {}).get("Generic", {})
    check(generic.get("SystemProductName") == "MacBookPro16,2",
          f"{name}: SMBIOS is MacBookPro16,2")
    check(generic.get("ProcessorType") == 3841,
          f"{name}: ProcessorType is 3841")
    check(generic.get("SpoofVendor") is True,
          f"{name}: SpoofVendor is true")
    check(config.get("PlatformInfo", {}).get("UpdateSMBIOSMode") == "Custom",
          f"{name}: UpdateSMBIOSMode is Custom")

    security = config.get("Misc", {}).get("Security", {})
    check(security.get("SecureBootModel") == "Disabled",
          f"{name}: SecureBootModel is Disabled")
    check(config.get("Misc", {}).get("Debug", {}).get("Target") == 67,
          f"{name}: Misc > Debug > Target is 67")
    check(config.get("Misc", {}).get("Boot", {}).get("PickerMode") == "Builtin",
          f"{name}: PickerMode is Builtin")

    quirks = config.get("Kernel", {}).get("Quirks", {})
    check(quirks.get("CustomSMBIOSGuid") is True,
          f"{name}: CustomSMBIOSGuid is true")

    emulate = config.get("Kernel", {}).get("Emulate", {})
    check(as_bytes(emulate.get("Cpuid1Data")) == bytes.fromhex("55060A00000080000000000000000000"),
          f"{name}: Cpuid1Data matches the build")
    check(as_bytes(emulate.get("Cpuid1Mask")) == bytes.fromhex("FFFFFFFF0000FF000000000000000000"),
          f"{name}: Cpuid1Mask matches the build")

    add = config.get("Kernel", {}).get("Add", [])
    check(len(add) >= 28, f"{name}: Kernel > Add has at least 28 entries")
    check(bool(add) and add[0].get("BundlePath") == "Lilu.kext",
          f"{name}: Lilu is the first kext")
    check(len(add) > 1 and add[1].get("BundlePath") == "VirtualSMC.kext",
          f"{name}: VirtualSMC is the second kext")

    itlwm = find_kext(config, "itlwm.kext")
    check(itlwm is not None and itlwm.get("Enabled") is False,
          f"{name}: itlwm.kext is present and disabled")

    airport = find_kext(config, "AirportItlwm.kext")
    check(airport is not None and airport.get("Enabled") is True,
          f"{name}: AirportItlwm.kext is enabled")
    if airport:
        check(airport.get("MinKernel") == "25.0.0",
              f"{name}: AirportItlwm MinKernel is 25.0.0")
        check(airport.get("MaxKernel") == "25.99.99",
              f"{name}: AirportItlwm MaxKernel is 25.99.99")

    acpi_add = config.get("ACPI", {}).get("Add", [])
    usb_reset = [a for a in acpi_add if a.get("Path") == "SSDT-USB-Reset.aml"]
    check(len(usb_reset) == 1 and usb_reset[0].get("Enabled") is True,
          f"{name}: SSDT-USB-Reset.aml is enabled")

    acpi_paths = {a.get("Path") for a in acpi_add if a.get("Enabled")}
    check("SSDT-EC0.aml" not in acpi_paths,
          f"{name}: no fake EC (SSDT-EC0.aml) is enabled")

    patches = config.get("ACPI", {}).get("Patch", [])
    osi_patch = None
    for patch in patches:
        if as_bytes(patch.get("Find")) == b"_OSI" and as_bytes(patch.get("Replace")) == b"XOSI":
            osi_patch = patch
            break
    check(osi_patch is not None, f"{name}: _OSI -> XOSI patch exists")
    if osi_patch:
        check(as_bytes(osi_patch.get("TableSignature")) == b"DSDT",
              f"{name}: _OSI -> XOSI patch is scoped to DSDT")
        check(osi_patch.get("Enabled") is True,
              f"{name}: _OSI -> XOSI patch is enabled")

    nvram_add = config.get("NVRAM", {}).get("Add", {}).get(
        "7C436110-AB2A-4BBB-A880-FE41995C9F82", {})
    boot_args = nvram_add.get("boot-args", "")
    check(bool(boot_args), f"{name}: boot-args is present")
    delete = config.get("NVRAM", {}).get("Delete", [])
    if isinstance(delete, dict):
        # OpenCore 1.0.x also emits Delete as { GUID: [names] }.
        has_boot_args = "boot-args" in delete.get(
            "7C436110-AB2A-4BBB-A880-FE41995C9F82", [])
    else:
        has_boot_args = any(
            isinstance(entry, dict)
            and entry.get("GUID") == "7C436110-AB2A-4BBB-A880-FE41995C9F82"
            and entry.get("Name") == "boot-args"
            for entry in delete)
    check(has_boot_args, f"{name}: boot-args is listed in NVRAM > Delete")

    props = config.get("DeviceProperties", {}).get("Add", {})
    igpu = props.get("PciRoot(0x0)/Pci(0x2,0x0)", {})
    check(as_bytes(igpu.get("AAPL,ig-platform-id")) == bytes.fromhex("0000499A"),
          f"{name}: iGPU AAPL,ig-platform-id is 0000499A")
    check(as_bytes(igpu.get("device-id")) == bytes.fromhex("499A0000"),
          f"{name}: iGPU device-id is 499A0000")
    hda = props.get("PciRoot(0x0)/Pci(0x1f,0x3)", {})
    check(as_bytes(hda.get("layout-id")) == bytes.fromhex("05000000"),
          f"{name}: HDA layout-id is 5")

    output = config.get("UEFI", {}).get("Output", {})
    check(output.get("Resolution") in ("Max", "1024x768"),
          f"{name}: UEFI Output Resolution is Max or 1024x768")


def check_stage1(name: str, config: dict) -> None:
    nooted = find_kext(config, "NootedGreen.kext")
    check(nooted is not None and nooted.get("Enabled") is False,
          f"{name}: NootedGreen is disabled")
    topology = find_kext(config, "CpuTopologyRebuild.kext")
    check(topology is not None and topology.get("Enabled") is False,
          f"{name}: CpuTopologyRebuild is disabled")

    nvram = config.get("NVRAM", {}).get("Add", {}).get(
        "7C436110-AB2A-4BBB-A880-FE41995C9F82", {})
    boot_args = nvram.get("boot-args", "")
    check("-vi2c-force-polling" in boot_args,
          f"{name}: boot-args contains -vi2c-force-polling")
    check("ngreen-eu=80" not in boot_args,
          f"{name}: boot-args does not enable NootedGreen")

    boot = config.get("Misc", {}).get("Boot", {})
    check(boot.get("HideAuxiliary") is False,
          f"{name}: HideAuxiliary is false (installer visible)")
    check(boot.get("Timeout") == 0,
          f"{name}: Timeout is 0")
    check(config.get("UEFI", {}).get("Output", {}).get("Resolution") == "1024x768",
          f"{name}: UEFI resolution is 1024x768")


def check_stage2(name: str, config: dict) -> None:
    nooted = find_kext(config, "NootedGreen.kext")
    check(nooted is not None and nooted.get("Enabled") is True,
          f"{name}: NootedGreen is enabled")
    if nooted:
        check(nooted.get("MinKernel") == "25.0.0",
              f"{name}: NootedGreen MinKernel is 25.0.0")
    topology = find_kext(config, "CpuTopologyRebuild.kext")
    check(topology is not None and topology.get("Enabled") is True,
          f"{name}: CpuTopologyRebuild is enabled")

    nvram = config.get("NVRAM", {}).get("Add", {}).get(
        "7C436110-AB2A-4BBB-A880-FE41995C9F82", {})
    boot_args = nvram.get("boot-args", "")
    for token in ("-ngreentglwithgfx", "ngreen-eu=80", "ngreen-l3=6",
                  "amfi_get_out_of_my_way=1", "gfxrst=1"):
        check(token in boot_args, f"{name}: boot-args contains {token}")
    csr = as_bytes(nvram.get("csr-active-config"))
    check(csr == bytes.fromhex("130A0000"),
          f"{name}: csr-active-config is 0x0A13")

    boot = config.get("Misc", {}).get("Boot", {})
    check(boot.get("HideAuxiliary") is True,
          f"{name}: HideAuxiliary is true")
    check(boot.get("Timeout") == 1,
          f"{name}: Timeout is 1")
    check(config.get("UEFI", {}).get("Output", {}).get("Resolution") == "Max",
          f"{name}: UEFI resolution is Max")


def check_paths(name: str, config: dict) -> None:
    for entry in config.get("ACPI", {}).get("Add", []):
        if not entry.get("Enabled"):
            continue
        path = ACPI / str(entry.get("Path", ""))
        check(path.is_file(), f"{name}: ACPI file exists: {entry.get('Path')}")

    for entry in config.get("Kernel", {}).get("Add", []):
        if not entry.get("Enabled"):
            continue
        path = KEXTS / str(entry.get("BundlePath", ""))
        check(path.is_dir(), f"{name}: kext bundle exists: {entry.get('BundlePath')}")
        executable = entry.get("ExecutablePath")
        if executable:
            check((path / executable).is_file(),
                  f"{name}: kext executable exists: {entry.get('BundlePath')}/{executable}")

    for entry in config.get("UEFI", {}).get("Drivers", []):
        if not entry.get("Enabled"):
            continue
        path = DRIVERS / str(entry.get("Path", ""))
        check(path.is_file(), f"{name}: driver exists: {entry.get('Path')}")


def main() -> int:
    print("=== OpenCore EFI verification ===")
    print(f"Repo: {ROOT.name}\n")

    check((ROOT / "EFI" / "BOOT" / "BOOTx64.efi").is_file(),
          "EFI/BOOT/BOOTx64.efi exists")
    check((OC / "OpenCore.efi").is_file(), "EFI/OC/OpenCore.efi exists")

    stage1 = load_config("config-install.plist")
    stage2 = load_config("config.plist")

    for name, config in (("config-install.plist", stage1), ("config.plist", stage2)):
        print(f"\n--- {name} ---")
        check_common(name, config)
        check_paths(name, config)

    print("\n--- Stage-specific checks ---")
    check_stage1("config-install.plist", stage1)
    check_stage2("config.plist", stage2)

    print("\n=== Summary ===")
    print(f"Passed: {passes}")
    print(f"Failed: {len(failures)}")
    if failures:
        print("\nFailures:")
        for failure in failures:
            print(f"  - {failure}")
        print("\nRESULT: FAIL")
        return 1
    print("\nRESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
