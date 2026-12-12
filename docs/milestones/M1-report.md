# M1 — OTA Verification, Stock RAM Boot & Recovery Analysis

**Date & target:** `2026-12-11`, ONYX BOOX Kon-Tiki 2 (`Kon_Tiki2`), `3.3.2-mc` (build `13752`).
**Scope:** Verified `fastboot boot` of stock `boot.img`, verified non-programmer EDL `05c6:9008` entry and Power-button exit, verified stock recovery menu access (`Android Recovery`), cryptographically verified the full `update.upx` OTA package, and reconstructed `stock-recovery.img` offline. No flash writes occurred. (Subsequent Firehose EDL read/backup/write validation is documented in [`KontikiOS/edl-discovery`](https://github.com/KontikiOS/edl-discovery).)

## Stock Boot Origin & Verification (`VERIFIED_SOURCE`)

- Extracted `boot.img` from [official ONYX UPX](https://onyx-boox.ru/files/kontiki2/update.upx) (`Content-Length: 1,933,152,345`, `ETag: "6728a2b9-73399059"`) via targeted HTTP range reads (`tools/discovery/inspect_ota.py`).
- OTA `post-build` exactly matches device `ro.build.fingerprint`: `ONYX/Kon_Tiki2/Kon_Tiki2:10/2024-10-30_09-16_3.3.2-mc_a370d79c6/13752:user/dev-keys`.
- `boot.img`: `12,973,352` B, SHA-256 `bfb6f6e53c33ca32d488510dde49cc7be3fd5b6cf6bb78e3ededebf21782c1be` (Android v0, `4096` B page, kernel payload `12,965,103` B, `ramdisk=0`, `second=0`). `avbtool 1.4.0 info_image` exits `1` (expected — uses legacy AOSP BootSignature v1 rather than AVB2 footer).
- Extracted OTA `abl.elf` (`151,552` B, SHA-256 `c473e4579a77aadd17a021dfc4144aea8e494c1fff592f72e6d5252a76b9e905`) and decompressed LZMA FV at `0x3060`/`0x3078` (`381,128` B; `LinuxLoader.efi` `380,944` B). String inspection found `getvar:`, `download:`, `is-userspace`, `reboot-bootloader`, and did *not* find `reboot-edl`, `oem edl`, `fetch`, or `upload`.

## Device Boot & Fastboot Logs (UTC, `VERIFIED_DEVICE`)

| Time (UTC) | Command / Check | Observed Result |
|---|---|---|
| Pre-test | Individual `fastboot getvar` calls (`18d1:d00d`) | `product=sdm660`, `unlocked=yes`, `secure=no`, `kernel=uefi`, `max-download-size=595230720`; `partition-size`: `boot`/`recovery` `0x4000000`, `system` `0xc0000000`, `vbmeta` `0x10000` (`is-userspace` returns remote `GetVar Variable Not found`). |
| `14:04:27` | `timeout -k 2s 10s fastboot reboot` | `OKAY`; Android booted (`sys.boot_completed=1`, `orange` verified boot state). |
| `14:05:03` | `timeout -k 2s 10s adb -d reboot bootloader` | Fastboot re-entered (`product=sdm660`). |
| `14:05:25` | `timeout -k 2s 25s fastboot boot .../boot.img` | `Sending ... OKAY` (`0.303 s`), `Booting OKAY` (`0.020 s`); `14:05:36` ADB `sys.boot_completed=1`, build `13752`, `orange`. |
| `14:06:02` | `timeout -k 2s 10s adb -d reboot` | Stock Android confirmed (`sys.boot_completed=1`). |
| Post-test | ADB `mmcblk0/size`, `logical_block_size` | `61,071,360` sectors × `512` B = `31,268,536,320` B user area. |

## Stock Recovery Reconstructed Offline from Signed OTA (`VERIFIED_SOURCE`)

- Downloaded full encrypted UPX (`1,933,152,345` B, SHA-256 `c2216ff75e87e0534dfb160074b048c3a11d14f1a5a35aa78b087dd284769fe0`), decrypted streaming AES-CFB128 to `full.zip` (SHA-256 `3766e43e86380efbc6d15c6ec7528675c111fe2e17f1fa83122206e670963db0`).
- Parsed [AOSP whole-file footer](https://android.googlesource.com/platform/bootable/recovery/+/android-10.0.0_r47/install/verifier.cpp) (last 6 B) and verified signature via `openssl cms -verify` against certificate pulled from device `/system/etc/security/otacerts.zip` (certificate SHA-256 fingerprint `0d84cddc5cced2db0bbe2898eda0d3a59c060e37f7b0c2f2d734018e43ed51de`) → `CMS Verification successful`.
- Reconstructed full `system.img` offline (`tools/recovery/unpack_system.py` in `edl-discovery`), extracted `/system/recovery-from-boot.p` (`6,300,680` B, SHA-256 `117737da28a489d23c446219f66c337ea5dbab6c792ae7a84373119e22b10c79`, matching `install-recovery.sh` SHA-1 `e398c8db7c8656dc0632402279ff7ad955f8349a` → `9bc7d100a0f26872271a4f98df4d6046d5de62a0`), and applied `bsdiff4` (`tools/root/rebuild_stock_recovery.py`):

Run from `hw-discovery` with `edl-discovery` cloned alongside it. Use a private working directory containing only the verified `full.zip` as input. The OEM recovery script was inspected offline, not executed.

```bash
set -euo pipefail
set -o noclobber
umask 077
d=artifacts/analysis/m1/ota-replay
test -f ../edl-discovery/tools/recovery/unpack_system.py
unzip -p "$d/full.zip" boot.img > "$d/boot.img"
unzip -p "$d/full.zip" system.transfer.list > "$d/system.transfer.list"
unzip -p "$d/full.zip" system.new.dat.br | brotli -d -c > "$d/system.new.dat"
python3 ../edl-discovery/tools/recovery/unpack_system.py "$d/system.transfer.list" "$d/system.new.dat" "$d/system.img"
debugfs -R 'cat /system/recovery-from-boot.p' "$d/system.img" > "$d/signed-recovery-from-boot.p"
uv run --no-project --with bsdiff4==1.2.6 python tools/root/rebuild_stock_recovery.py \
  "$d/boot.img" "$d/signed-recovery-from-boot.p" "$d/stock-recovery.img"
python3 tools/root/inspect_image.py "$d/stock-recovery.img"
```

- **Reconstructed `stock-recovery.img`:** `19,252,524` B, SHA-256 `151fbe43ba6c95f41c4d276704a692a8c778b91ced547d82840b7178945301bf`. Legacy v0, page `4096`, identical kernel+DTB payload to `boot.img`, plus gzip ramdisk (`6,277,699` B → `15,932,160` B `newc` cpio, `334` entries). Both `boot.img` (`@12,972,032`) and `stock-recovery.img` (`@19,251,200`) carry valid DER [AOSP BootSignature v1](https://android.googlesource.com/platform/system/extras/+/android-10.0.0_r47/verity/BootSignature.java) signatures (`/boot` and `/recovery` targets, `openssl dgst -sha256 -verify` → `Verified OK`).
- **Extracted WBF:** `/waveform/eink_waveform.wbf` from `system.img`: `284,075` B, SHA-256 `4860192fc9a670fae8cc5f3db4e7fd7f49aa6db5c8f127eef31688d0ebcb0589`.

### What the signatures establish

The OTA certificate came from the device trust store, not from the ZIP being tested. The separate BootSignature checks used the certificates embedded in each image and covered the aligned payload plus DER authenticated attributes. These checks do **not** establish whether ABL trusts the embedded keys. A second offline reconstruction reproduced the same recovery bytes. OTA images are reference files, not backups of the entire installed partitions.

## Additional Device Checks (`VERIFIED_DEVICE`)

- **Temporary `fastboot boot stock-recovery.img` (`14:23:58 UTC`):** Both stages returned `OKAY`, exit `0`. Neither ADB nor Fastboot was visible at `14:24:11`, `14:24:22` or `14:24:33`. After cable reconnection, ADB confirmed Android at `14:26:41` (`uptime 160.10 s`, build `13752`). Whether the supplied recovery ramdisk ran is **`UNKNOWN`**. Only the separate stock recovery test below confirmed a menu.
- **EDL entry/exit without programmer:** `15:06:37 UTC` `adb -d reboot edl` enumerated `05c6:9008` at `15:06:42 UTC`; forced Power hold/restart restored stock Android cleanly at `15:09:22 UTC` (`05c6:9008` gone).
- **Stock recovery menu:** `16:59:47 UTC` `adb -d reboot recovery` displayed stock `Android Recovery` (`3.3.2-mc`, build `13752`, verified by owner photo; ADB disabled in recovery per `ro.debuggable=0`/`ro.adb.secure=1`). Selecting `Reboot system now` returned cleanly to Android at `17:01:31 UTC`.
- **Legacy `dm-verity` verification:** Confirmed `magic 0xb001b001`, v0 RSA-2048 signatures against OTA `/verity_key`, and SHA-256 match of live `/vendor/etc/fstab.qcom` (`wait,verify` on `system`/`vendor`).

## Historical EDL Reference Alignment (`bkerler/edl#125`)

See the [original M1 record (Russian)](https://github.com/KontikiOS/hw-discovery/blob/06c9f2c7db2a27022fbe2d9c515f6602428daaf4/docs/milestones/M1-report.md) for the signed OTA replay, recovery timeline, offline backup acceptance tests and ABL readback analysis. Its EDL status predates the separate Firehose experiments.

- `COMMUNITY_REPORTED`: Issue `#125` (`edl_1.txt` / `edl_2.txt`) shows `QC_SDM636.bin` Sahara upload, `NOP`, and `0.2%` of `boot` read; `rawprogram0.xml` (`48` partitions) matches M0 sysfs geometry 100%. Note the original `QC_SDM636.bin` bytes have not been recovered for hash comparison; subsequent live Firehose read, backup, and bounded write validation using `000cc0e100000000_7be49b72f9e43372_fhprg_bqx2_peek.bin` (MD5 `0f159e0b43ad95974e4ce507ee362aec`) is documented in [`KontikiOS/edl-discovery`](https://github.com/KontikiOS/edl-discovery).
