# KontikiOS — Repository & Safety Rules (`hw-discovery`)

*(Translated from the original `KonOS` safety policy; `kon-*` and `ram-probe` internal identifiers remain unchanged.)*

- M0 discovery operates strictly read-only over `adb shell` (UID 2000): no reboots, EDL/fastboot transitions, config changes, root exploits, raw block reads, writes, input-event polling, register dumps, or panel tests. Only allowlisted system files may be copied locally to the host.
- Never collect or commit serial numbers, MAC addresses, `/data` contents, books, user apps, calibrations, personal logs, or credentials. File readability on Android is not permission to copy it.
- Keep raw captures and local decompilation outputs inside gitignored `artifacts/`. Commit only documentation, scripts, tests, and sanitized derivatives.
- Explicitly distinguish `VERIFIED_DEVICE`, `VERIFIED_SOURCE`, `COMMUNITY_REPORTED`, `INFERRED`, and `UNKNOWN`. Android property visibility, Device Tree presence, and verified Linux runtime operation are three distinct facts.
- Architectural invariant: keep factory PBL, XBL, XBLBAK, ABL, stock recovery, both GPTs, and critical firmware/modem/calibration partitions untouched.
- Licensing: original host tools/tests are MIT and original documentation is CC-BY-SA-4.0; see the repository license files. Do not apply these licenses to third-party OTA images, firmware, or cited upstream work.
