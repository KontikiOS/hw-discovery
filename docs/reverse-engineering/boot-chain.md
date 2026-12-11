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
формат **точного релиза**, не хэш установленного раздела. Загрузка изменённых
RAM-образов и переданные параметры проверялись отдельно в [M2](../milestones/M2-ram-bringup.md).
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

## Передача управления ARM64 из OTA ABL

**VERIFIED_SOURCE**, только `abl.elf` из подписанного OTA 13752, не live
readback. `lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)` от `0x3078`
(заголовок GUID-секции в `0x3060`) даёт firmware volume 381 128 B, SHA-256
`70dd18478ebd254e9f6bec1a3f6d8e599972d002f64e640edc1c45b1346a21a4`.
Срез от `0xb8` до конца — `LinuxLoader.efi` (380 944 B), SHA-256
`b41192e8b11ee004ff615668e663271a51b1b9625e1d049d44176e7087c17bd7`.
`llvm-objdump -h` исходного PE вернул `debug directory has uneven size`
(пара debug RVA/size `0x5b9f0/0xea`). Для анализа в отдельной копии
обнулена только эта пара (8 B: `e_lfanew + 24 + 112 + 6*8`, PE32+).
Затем `llvm-objdump -d --no-show-raw-insn` и `strings -tx` позволяют сверять
ссылки на строки по RVA (`ImageBase=0`, у `.text` RVA и file offset `0x1000`).
Ни копия PE, ни декомпиляция не отправлялись на устройство.

| RVA | Что видно в статической ARM64-ветке |
|---|---|
| `0xa788`, `0xb12c–0xb2d4` | Функция со строками `BootLinux:` начинается у `0xa788`. Для адресов используются EFI-переменные `KernelBaseAddr` и `KernelSize` либо база из платформенной RAM и константы. В показанном пути выбор адреса загрузки идёт до распаковки, не по ARM64 `text_offset`. |
| `0xc8d8–0xcc20` | Gzip распаковывается в вычисленный адрес ядра. После проверки `ARMd` сравниваются `Image.image_size` (смещение `+0x10`) и расстояние до буфера DT; превышение ведёт к `DTB header can get corrupted due to runtime kernel size`. |
| `0xb924` → `0x11438` | Функция обновления DT заполняет `/memory/reg`, пишет `/chosen/bootargs`, а при ненулевом размере ramdisk — `/chosen/linux,initrd-start/end`. Подблок `0x11d4c` ищет `/reserved-memory/splash_region` (принимается `splash_region@…`) и пытается править `reg`. При отсутствии узла ветка `0x11e44` переходит к обработке `/chosen` (`0x11fcc`), а не прерывает загрузку сама по себе. |
| `0xbdc4–0xbdcc`, `0x8d48` | После выхода из UEFI boot services путь вызывает подготовку CPU: маскирует IRQ/FIQ/SError, подпрограммы очищают `SCTLR_ELx.C/I/M` для текущего EL и инвалидируют TLB. Это проверка намерения кода, не замер состояния CPU или согласованности кэшей на плате. |
| `0xc0e4–0xc0f8` | Прямой вызов ARM64 Image: `x0` — адрес итогового DTB, `x1–x3` обнулены; `blr x8` по вычисленному адресу ядра. `0xc0e0` — соседний переход из другой ветки, не вход в `BootLinux`. В бинарнике есть также отдельная ветка с гипервизором. |

**Расчёт, не наблюдение:** если выбран путь с константами и база `B`, ARM64
Image размещается в `K = B | 0x80000`, конец рабочего окна — `E = B + 0x5600000`.
При странице 4096 B и внешнем `ramdisk=0` ABL вычисляет `R = E - 0x1000`,
`D = R - 0x201000`, где `D` — начало рабочего буфера DT. Например, для
`B=0x40000000` (начало первого видимого банка) получаются `K=0x40080000`,
`D=0x453fe000`, `R=0x455ff000`. Ни `[K,K+image_size)` stock (`image_size=0x2519000`)
и v4 (`0x7a0000`), ни `[D,R)` в этом примере не пересекаются с фиксированными
резервами `stock-memory-v1.json`. Это не подтверждает фактическую базу или
отсутствие пересечений при другом размещении и после fixups.

[Протокол Linux 6.12 ARM64](https://www.kernel.org/doc/html/v6.12/arch/arm64/booting.html)
требует 2 MiB-выравнивания `K - text_offset`. У stock `text_offset=0x80000`,
у v4 — `0`. В приведённом сценарии stock выполняет условие, v4 — нет.
Однако v4 (`4 KiB`, `VA48`, `RELOCATABLE=y`, `RANDOMIZE_BASE=n`) работает
в QEMU и со смещением `0x80000`: `pi/map_kernel.c` учитывает
`pa_base % MIN_KIMG_ALIGN` и без рандомизации. Расхождение с протоколом —
гипотеза для проверки, не объяснение аппаратного симптома. Точные адреса
на BOOX, выбранная ветка ABL, `CurrentEL` и состояние регистров при входе
пока **UNKNOWN**. На BOOX подтверждён проход внутри `__enable_mmu`
до записи `SCTLR_EL1`, но не включение MMU. См. [отчёт M2](../milestones/M2-ram-bringup.md#контроль-входа-и-границы-mmu-на-полноразмерном-v4).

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
