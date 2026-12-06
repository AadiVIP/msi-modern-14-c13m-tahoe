// SSDT-USB-Reset — functionally equivalent source for documentation.
//
// The shipped EFI/OC/ACPI/SSDT-USB-Reset.aml is the 110-byte reference binary
// from the pinned Hackintosh-XPS13Plus-IrisXe-Tahoe snapshot:
//   SHA-256 724E382DA26C16A8960654B89D6657DC6C86382019AC847A7D58891285D0D172
//
// The AML overrides _STA on \_SB.PC00.XHCI.RHUB so that Darwin sees the ACPI
// RHUB as absent. macOS then enumerates the XHCI ports from the controller
// instead of the firmware's ACPI description. On this laptop that is what makes
// the AX211 Bluetooth device (USB 8087:0033, internal port 10) appear reliably.
//
// This source is not byte-identical to the shipped AML; recompiling it will
// produce a different header/checksum. Treat the shipped binary as the tested
// artifact and do not replace it without re-testing USB and Bluetooth.

DefinitionBlock ("", "SSDT", 2, "CORP", "USBReset", 0x00001000)
{
    External (_SB_.PC00.XHCI.RHUB, DeviceObj)

    Scope (\_SB.PC00.XHCI.RHUB)
    {
        Method (_STA, 0, NotSerialized)
        {
            If (_OSI ("Darwin"))
            {
                Return (Zero)
            }
            Else
            {
                Return (0x0F)
            }
        }
    }
}
