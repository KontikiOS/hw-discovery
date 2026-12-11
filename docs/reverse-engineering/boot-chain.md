# Boot chain: факты и гипотезы

**VERIFIED_DEVICE**: `ro.boot.verifiedbootstate=orange`, `ro.boot.flash.locked=0`,
`ro.boot.veritymode=enforcing`; `vbmeta.device_state`, `avb_version` и
`secureboot` пусты, `ro.secure=1`, `ro.debuggable=0`, SELinux Enforcing и
ADB `uid=2000`. **VERIFIED_SOURCE**: [AOSP Verified Boot flow](https://source.android.com/docs/security/features/verifiedboot/boot-flow)
определяет оранжевое состояние для unlocked. **VERIFIED_DEVICE**: `fastboot
getvar unlocked` → `yes`, `secure` → `no`. Эти переменные не доказывают
отключение `dm-verity`, отсутствие anti-rollback или отсутствие SoC Secure Boot.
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
Пакет содержит `abl.elf` и `xbl.elf` (анализировались только на хосте), отдельных
`recovery.img`, `dtbo.img`, `vbmeta.img` нет. Это подтверждает stock
формат **точного релиза**, не хэш установленного раздела; ABL может добавлять
параметры, а принятие изменённого image/ramdisk **UNKNOWN**.
**COMMUNITY_REPORTED**: на старой прошивке Kon‑Tiki 2 в отдельном recovery
был ramdisk. Ссылки — [EDL](edl.md), [проверка OTA](../research/sources.md).

## M1: граница проверенного

1. **VERIFIED_DEVICE:** `fastboot boot` принял оригинальный `boot.img`
   указанного SHA-256. Android загрузился, затем штатная перезагрузка также
   прошла. Flash-команд не было. См. [журнал M1](../milestones/M1-report.md).
2. **VERIFIED_SOURCE:** образ stock recovery точной сборки восстановлен из
   подписанного OTA, его gzip-ramdisk содержит cpio с `init` и recovery.
   У обоих образов есть валидный legacy DER BootSignature (`/boot` и
   `/recovery` соответственно), не AVB2 footer. **VERIFIED_DEVICE:** отдельный
   `vbmeta` имеет 64 KiB. Его дескрипторы и live policy **UNKNOWN**.
3. **INFERRED:** штатный путь Magisk для boot без ramdisk — recovery.
   ABL ответил `OKAY` на `fastboot boot` со стоковым `/recovery`. USB
   пропал; после переподключения кабеля ADB подтвердил штатный Android.
   Не доказано, что использовался recovery ramdisk или открывалось меню.
   Это не доказательство запуска своего `/init`; отдельная проба описана в
   [M2](../milestones/M2-ram-bringup.md). Не менять AVB, не имитировать
   подпись. `kexec` не проверен как путь возврата.

## Legacy dm-verity и штатный режим recovery

- **VERIFIED_SOURCE:** в подписанном OTA у строки `system` в `vendor/etc/fstab.qcom`
  есть `wait,verify`, а не `avb`. За ext4 найдены legacy-метаданные версии 0:
  `system` — `0xbe7dd000`, `vendor` — `0x319af000`. В обоих случаях 236-байтная
  таблица проходит RSA-2048/PKCS#1 v1.5/SHA-256 с `/verity_key` из OTA `system`;
  указанные в таблицах начала деревьев совпадают с концами ext4. Проверена
  подпись таблиц, не пересчитаны деревья и не проверено содержимое live `vbmeta`.
- **VERIFIED_DEVICE:** SHA-256 live `/vendor/etc/fstab.qcom` совпал с OTA
  (`8b1aa4ca70e03ab45bcb686593c31610396d8e39284d54a33e77caf766a1b9b3`),
  `/vendor` смонтирован `ro` через device-mapper, `ro.boot.veritymode=enforcing`.
  В доступном `chosen/bootargs` есть `skip_initramfs` и `root` с device-mapper;
  проверялось только наличие разрешённых параметров, сырая строка не сохранена.
  `skip_initramfs` относится к штатной загрузке Android. Он не доказывает, какие
  параметры передавались во время предыдущего `fastboot boot stock-recovery.img`.
- **VERIFIED_SOURCE:** stock recovery `prop.default` задаёт `ro.debuggable=0`,
  `ro.adb.secure=1`; `init.rc` автоматически включает ADB на `ro.debuggable=1`,
  поэтому наличие `adbd` в образе не гарантирует ADB в меню.
- **VERIFIED_DEVICE:** после согласованного `adb -d reboot recovery` владелец
  сфотографировал штатное меню 3.3.2-mc (build 13752), в этом режиме хост не
  увидел ADB. После `Reboot system now` ADB подтвердил загрузку Android.
  Этот результат не подтверждает путь к бэкапу или запуск recovery через RAM.

[Форматы Android boot image](https://source.android.com/docs/core/architecture/bootloader/boot-image-header) ·
[AVB](https://android.googlesource.com/platform/external/avb/+/master/README.md)
