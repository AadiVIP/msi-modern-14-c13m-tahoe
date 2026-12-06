# Validation evidence

Generated on **2026-12-06** from the files in this repository. Logs go stale: after any
EFI change, regenerate them and update the version/date here.

| File | What it is |
|---|---|
| `ocvalidate-stage2.txt` | `ocvalidate` 1.0.8 output for `EFI/OC/config.plist` (Stage 2) |
| `ocvalidate-stage1.txt` | `ocvalidate` 1.0.8 output for `EFI/OC/config-install.plist` (Stage 1) |
| `verification.txt` | Full output of `python3 scripts/verify-efi.py` (199 checks) |
| `efi-manifest.csv` | Every file under `EFI/`, with size and SHA-256 (77 files) |
| `manifest-build.txt` | Output of `python3 scripts/make-manifest.py` |
| `key-binaries.txt` | SHA-256 and size of the security-relevant payloads |

`SHA256SUMS.txt` in the repository root is generated at the same time as
`efi-manifest.csv`; both list the same 77 EFI files.

## Result

```text
ocvalidate 1.0.8, config.plist:          No issues found.
ocvalidate 1.0.8, config-install.plist:  No issues found.
verify-efi.py:                           199 passed, 0 failed.
EFI manifest:                            77 files, 52,401,041 bytes (50.0 MiB).
```

## Reproduce

From the repository root:

```sh
# ocvalidate must be the 1.0.8 build from OpenCorePkg 1.0.8
/path/to/ocvalidate EFI/OC/config.plist
/path/to/ocvalidate EFI/OC/config-install.plist

python3 scripts/verify-efi.py
python3 scripts/make-manifest.py
```

Expected: both `ocvalidate` runs print `No issues found.`, `verify-efi.py` exits 0 with
`RESULT: PASS`, and `make-manifest.py` reports 77 files / 52,401,041 bytes.

`ocvalidate` from a different OpenCore version will report false errors; use 1.0.8.
The manifest total will change only if the EFI changes. Size and hashes are not a
signature; compare them with the release you downloaded.

## Key payload hashes

| File | SHA-256 |
|---|---|
| `NootedGreen` executable | `8DB5CE949E77E534ACFBF737D596ECFBBD59CADB519A912894CC6CFFE48CEAFA` |
| `AirportItlwm` executable | `259BAC9432BFFA8BF9C73411D8AC8F4A854552375E9F60BA0870EA3151ED973C` |
| `SSDT-USB-Reset.aml` | `724E382DA26C16A8960654B89D6657DC6C86382019AC847A7D58891285D0D172` |
| `OpenCore.efi` | `11BA0B763D765FB82187214D1FA2EE5A9330F851461C12E34D532B7B91097875` |
| `BOOTx64.efi` | `7B26E33BFD84FBC5025FCB16994F7EDA3224D15EDCFC004D71C8761E08A766FD` |

`NootedGreen` and `AirportItlwm` are the two non-official-release exceptions described
in [`../docs/EFI-RATIONALE.md`](../docs/EFI-RATIONALE.md#kext-exceptions-documented-not-official-releases).
