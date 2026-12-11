# Boot chain: факты и гипотезы

**VERIFIED_DEVICE**: `ro.boot.verifiedbootstate=orange`, `ro.boot.flash.locked=0`,
`ro.boot.veritymode=enforcing`; `vbmeta.device_state`, `avb_version` и
`secureboot` пусты, `ro.secure=1`, `ro.debuggable=0`, SELinux Enforcing и
ADB `uid=2000`. **VERIFIED_SOURCE**: [AOSP Verified Boot flow](https://source.android.com/docs/security/features/verifiedboot/boot-flow)
определяет оранжевое состояние для unlocked. **INFERRED**: текущий ABL
рапортует unlocked; это не подтверждает `fastboot boot`, отключение
`dm-verity`, отсутствие anti-rollback или отсутствие SoC Secure Boot.
**UNKNOWN**: железные fuses и доверенные корни PBL/XBL; dev-keys fingerprint
характеризует Android build, не fuses.

```text
PBL (ROM Qualcomm)                                 [INFERRED]
  → XBL / XBL backup; DDR, TZ/RPM/HYP/PMIC firmware   [partitions VERIFIED_DEVICE; order INFERRED]
  → ABL (Android boot loader)                       [partition VERIFIED_DEVICE; behaviour INFERRED]
  → boot или recovery; vbmeta/dm-verity              [partitions VERIFIED_DEVICE; policy UNKNOWN]
  → Linux 4.4.194 + DT                              [live VERIFIED_DEVICE; OTA boot ramdisk=0]
  → Android init → native services → system_server  [VERIFIED_DEVICE, process census]
```

`boot`, `recovery`, `vbmeta` denied при read open: сырые разделы не читались.
В системе не видно `dtbo/vendor_boot`; `chosen/linux,initrd-start/end` не
видны. `/dev/root` ext4 не доказывает, использовался ли ранний initrd.

**VERIFIED_SOURCE**, официальный OTA с `post-build` в точности равным live
fingerprint: пакет типа `BLOCK`, `boot.img` SHA‑256
`bfb6f6e53c33ca32d488510dde49cc7be3fd5b6cf6bb78e3ededebf21782c1be`;
Android header **v0**, 4096-byte page, kernel payload 12 965 103 B,
`ramdisk_size=0`, `second_size=0`. Payload — gzip ARM64 Image + один DTB
300 808 B сразу после gzip; MSM ID `0x159`, board-id `8,0`, модель панели и
корневые compatible `qcom,sdm636-mtp`, `qcom,sdm636`, `qcom,mtp` совпадают
с live DT. Это не устанавливает побайтовое равенство live FDT.
Санитизированный *header* cmdline содержит `console=ttyMSM0,115200,n8`,
`earlycon=msm_serial_dm,0xc170000`, `androidboot.hardware=qcom`,
`loop.max_part=7`, `buildvariant=user`; фактическая `/proc/cmdline` denied.
Пакет содержит `abl.elf` и `xbl.elf` (не извлекались), отдельных
`recovery.img`, `dtbo.img`, `vbmeta.img` нет. Это подтверждает stock
формат **точного релиза**, не хэш установленного раздела; ABL может добавлять
параметры, а принятие изменённого image/ramdisk **UNKNOWN**.
**COMMUNITY_REPORTED**: на старой прошивке Kon‑Tiki 2 в отдельном recovery
был ramdisk. Ссылки — [EDL](edl.md), [проверка OTA](../research/sources.md).

**INFERRED**, варианты для нового этапа (не проверялись):

1. Начать с проверенного `boot.img` из OTA. Отдельно получить matching
   recovery/vbmeta при авторизованном доступе, затем `unpack_bootimg`/`avbtool`
   для recovery cpio и AVB descriptors. UPX не образ eMMC.
2. При подтверждённом recoverability предпочесть RAM-only boot stock kernel +
   минимальный initramfs, без flash. Команда и поведение ABL на этой модели
   **UNKNOWN**; Note Air 1 сообщал зависание transfers.
3. Использование отдельного recovery/boot с обратной записью exact stock —
   только после нового разрешения и gates M1. Не заменять ABL/XBL, не
   переразмечать eMMC и не применять чужой boot/vbmeta. `kexec` не проверялся,
   не считать запасной кнопкой; на Note Air 1 отмечались зависания.

[Форматы Android boot image](https://source.android.com/docs/core/architecture/bootloader/boot-image-header) ·
[AVB](https://android.googlesource.com/platform/external/avb/+/master/README.md)
