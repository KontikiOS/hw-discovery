# Boot Chain: Facts & Hypotheses

**`VERIFIED_DEVICE`:** `ro.boot.verifiedbootstate=orange`, `ro.boot.flash.locked=0`, `ro.boot.veritymode=enforcing`; `vbmeta.device_state`, `avb_version`, and `secureboot` properties are empty, `ro.secure=1`, `ro.debuggable=0`, SELinux Enforcing, ADB `uid=2000`.
**`VERIFIED_SOURCE`:** [AOSP Verified Boot Flow](https://source.android.com/docs/security/features/verifiedboot/boot-flow) defines `orange` as unlocked boot state.
**`VERIFIED_DEVICE`:** `fastboot getvar unlocked` → `yes`, `secure` → `no`. (Note: unlocked state does not imply disabled `dm-verity`, absent anti-rollback, or fused/unfused SoC Secure Boot; `dev-keys` describes the Android build, not hardware fuses.)

```text
PBL (Qualcomm Mask ROM)                                 [INFERRED; Sahara v2 verified in edl-discovery]
  └─► XBL / XBLBAK (DDR, TZ/RPM/HYP/PMIC firmware)      [partitions VERIFIED_DEVICE; sequence INFERRED]
        └─► ABL (abl -> LinuxLoader.efi)                [partition VERIFIED_DEVICE; Fastboot VERIFIED_DEVICE]
              └─► boot or recovery (legacy v0 + BootSignature v1; vbmeta = 64 KiB all 0x00)
                    └─► Linux 4.4.194 + DT              [live VERIFIED_DEVICE; OTA boot ramdisk=0]
                          └─► Android init → native services → system_server  [VERIFIED_DEVICE]
```

## Official OTA `boot.img` & `abl.elf` Analysis (`VERIFIED_SOURCE`)

From the official `13752` OTA (`post-build` exactly matching live `ro.build.fingerprint`):
- **`boot.img`:** `12,973,352` B, SHA-256 `bfb6f6e53c33ca32d488510dde49cc7be3fd5b6cf6bb78e3ededebf21782c1be`. Android header **v0**, `4096` B page, kernel payload `12,965,103` B, `ramdisk_size=0`, `second_size=0`. Payload = gzip ARM64 `Image` + appended DTB (`300,808` B; MSM ID `0x159`, board-id `8,0`, compatible `qcom,sdm636-mtp`, `qcom,sdm636`, `qcom,mtp`). Header cmdline contains `console=ttyMSM0,115200,n8`, `earlycon=msm_serial_dm,0xc170000`, `androidboot.hardware=qcom`, `loop.max_part=7`, `buildvariant=user`.
- **`abl.elf` & `xbl.elf`:** Packaged inside OTA (separate `recovery.img`, `dtbo.img`, `vbmeta.img` are absent; recovery is reconstructed from `system/recovery-from-boot.p`). Live eMMC verification (`gpt`, `boot`, `recovery`, `vbmeta`) was subsequently completed via EDL in [`KontikiOS/edl-discovery`](https://github.com/KontikiOS/edl-discovery).

## ARM64 Boot Handoff in OTA `ABL` (`VERIFIED_SOURCE`)

Decompressing `abl.elf` (`151,552` B) via `lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)` from offset `0x3078` (GUID section header at `0x3060`) yields a firmware volume (`381,128` B, SHA-256 `70dd18478ebd254e9f6bec1a3f6d8e599972d002f64e640edc1c45b1346a21a4`), containing PE32+ **`LinuxLoader.efi`** from `0xb8` onward (`380,944` B, SHA-256 `b41192e8b11ee004ff615668e663271a51b1b9625e1d049d44176e7087c17bd7`). Zeroing the uneven debug directory RVA/size pair (`0x5b9f0/0xea`, 8 B at `e_lfanew + 24 + 112 + 6*8`) in an offline analysis copy allows `llvm-objdump -d` disassembly (`ImageBase=0`, `.text` RVA/offset `0x1000`):

| RVA | Static Findings in `LinuxLoader.efi` ARM64 Path |
|---|---|
| `0xa788`, `0xb12c–0xb2d4` | `BootLinux:` entry; selects kernel load address using EFI vars `KernelBaseAddr`/`KernelSize` or platform RAM constants *before* decompression (not via ARM64 `text_offset`). |
| `0xc8d8–0xcc20` | Decompresses gzip kernel into load address, checks `ARMd`, verifies `Image.image_size` (`+0x10`) fits before DT buffer (`DTB header can get corrupted due to runtime kernel size`). |
| `0xb924` → `0x11438` | DT update routine populates `/memory/reg`, `/chosen/bootargs`, and `/chosen/linux,initrd-start/end` when ramdisk > 0. Sub-block `0x11d4c` locates `/reserved-memory/splash_region` (`splash_region@…`); if absent, `0x11e44` continues to `/chosen` (`0x11fcc`) rather than aborting. |
| `0xbdc4–0xbdcc`, `0x8d48` | After UEFI `ExitBootServices`, masks IRQ/FIQ/SError, clears `SCTLR_ELx.{C,I,M}`, and invalidates TLB. |
| `0xc0e4–0xc0f8` | Direct ARM64 `Image` jump: `x0 = DTB`, `x1–x3 = 0`, `blr x8` to kernel address (adjacent `0xc0e0` is another branch; a separate hypervisor boot branch also exists). |

**Address calculation (`INFERRED` — assuming constant-base branch from base `B`):**
`K = B | 0x80000`, window end `E = B + 0x5600000`, `R = E - 0x1000`, DT buffer start `D = R - 0x201000`. For `B = 0x40000000`, `K = 0x40080000`, `D = 0x453fe000`, `R = 0x455ff000` (no overlap with `stock-memory-v1.json` carveouts for stock `image_size=0x2519000` or mainline v4 `0x7a0000`). Note [Linux 6.12 ARM64 booting protocol](https://www.kernel.org/doc/html/v6.12/arch/arm64/booting.html) asks for 2 MiB alignment of `K - text_offset`; `v4` (`4 KiB`, `VA48`, `RELOCATABLE=y`, `RANDOMIZE_BASE=n`) booted cleanly in QEMU at `+0x80000` (`pi/map_kernel.c` handles `pa_base % MIN_KIMG_ALIGN`). Subsequent device probing in [`KontikiOS/kernel`](https://github.com/KontikiOS/kernel/blob/main/docs/milestones/M2-ram-bringup.md) confirmed physical entry up to `start_kernel`.

## Legacy `dm-verity` & Stock Recovery Mode

- **`VERIFIED_SOURCE`:** In OTA `vendor/etc/fstab.qcom`, `system` and `vendor` specify `wait,verify` (not `avb`). Legacy `dm-verity` v0 metadata sits past ext4 (`system`: `0xbe7dd000`, `vendor`: `0x319af000`), and both 236-byte tables pass RSA-2048 PKCS#1 v1.5 SHA-256 verification against OTA `/verity_key`.
- **`VERIFIED_DEVICE`:** Live `/vendor/etc/fstab.qcom` SHA-256 (`8b1aa4ca70e03ab45bcb686593c31610396d8e39284d54a33e77caf766a1b9b3`) matches OTA; `/vendor` mounts `ro` via device-mapper with `ro.boot.veritymode=enforcing` and `skip_initramfs` in `chosen/bootargs`.
- **`VERIFIED_SOURCE` / `VERIFIED_DEVICE`:** Stock recovery `prop.default` sets `ro.debuggable=0`, `ro.adb.secure=1` (no ADB shell in stock recovery menu even though `adbd` binary exists). `adb -d reboot recovery` opened the stock `Android Recovery` menu (`3.3.2-mc`, build `13752`, verified by owner photo), and `Reboot system now` returned cleanly to Android.

See also [Android Boot Image Header](https://source.android.com/docs/core/architecture/bootloader/boot-image-header) · [AOSP AVB](https://android.googlesource.com/platform/external/avb/+/master/README.md).
