# M1 — Root & Recovery: промежуточный отчёт

**2026-12-11, Kon-Tiki 2, 3.3.2-mc (build 13752).** Штатный `fastboot boot`
из RAM и возврат в Android подтверждены. Вход в EDL и возврат кнопкой
Power без programmer подтверждены. Root, чтение из EDL и восстановление
после повреждения flash **UNKNOWN**. Ни один раздел не прошивался и не
читался поблочно. Штатное меню recovery подтверждено фото владельца,
возврат через `Reboot system now` — по ADB.

## Происхождение оригинального образа

- **VERIFIED_SOURCE:** `uv run --no-project --with pycryptodome python
  tools/discovery/inspect_ota.py --metadata --out artifacts/analysis/m1/ota`
  повторно извлёк boot с проверкой ZIP CRC из [официального UPX ONYX](https://onyx-boox.ru/files/kontiki2/update.upx).
  HEAD: `Content-Length: 1933152345`, `ETag: "6728a2b9-73399059"`;
  загружено 12 521 755 B выбранных диапазонов перед RAM-тестом. Полная
  подпись проверена позже (ниже). Это не дамп установленного раздела.
- **VERIFIED_DEVICE / VERIFIED_SOURCE:** OTA `post-build` в точности совпал
  с ADB `ro.build.fingerprint`:
  `ONYX/Kon_Tiki2/Kon_Tiki2:10/2024-10-30_09-16_3.3.2-mc_a370d79c6/13752:user/dev-keys`.
- `boot.img`: 12 973 352 B; SHA-256
  `bfb6f6e53c33ca32d488510dde49cc7be3fd5b6cf6bb78e3ededebf21782c1be`
  (совпал с M0 и повторно проверен перед передачей). v0, page 4096 B,
  kernel 12 965 103 B, ramdisk 0 B, second 0 B. `avbtool 1.4.0 info_image`
  вернул 1 (`Given image does not look like a vbmeta image`); `AVBf` на
  ожидаемом смещении в конце отсутствует. Это не исключает отдельный `vbmeta`.
- Офлайн извлечён и изучен только **OTA** `abl.elf` (151 552 B, SHA-256
  `c473e4579a77aadd17a021dfc4144aea8e494c1fff592f72e6d5252a76b9e905`):
  `readelf -lW`, загружаемый сегмент с firmware volume `_FVH` по смещению
  `0x3000`; LZMA GUID-defined section `0x3060`, поток с `0x3078`
  раскрылся в 381 128 B. Найдены `download:` и `reboot-bootloader`,
  не найдены ASCII/UTF-16LE `reboot-edl` и `oem edl`. Поиск строк не
  доказывает отсутствие перехода и не устанавливает версию live ABL.

## Журнал устройства (UTC)

| Время | Команда / проверка | Результат |
|---|---|---|
| До теста | `fastboot getvar` по одному имени | `product=sdm660`, `unlocked=yes`, `secure=no`, `kernel=uefi`, `max-download-size=595230720`; `is-userspace` — удалённый FAIL `GetVar Variable Not found` при host exit 0. `boot/recovery` `0x4000000`, `system` `0xc0000000`, `vbmeta` `0x10000`. USB `18d1:d00d`. |
| 14:04:27 | `timeout -k 2s 10s fastboot reboot` | `OKAY`; ADB `sys.boot_completed=1`, fingerprint совпал, verified boot `orange`. |
| 14:05:03 | `timeout -k 2s 10s adb -d reboot bootloader` | Fastboot вернулся; `getvar product` подтвердил `sdm660`. |
| 14:05:25 | `timeout -k 2s 25s fastboot boot artifacts/analysis/m1/ota/boot.img` | Одна попытка: `Sending ... OKAY` (0.303 s), `Booting OKAY` (0.020 s), exit 0; в 14:05:36 ADB `sys.boot_completed=1`, ожидаемые device/fingerprint, `orange`, UID 2000. |
| 14:06:02 | `timeout -k 2s 10s adb -d reboot` | Штатный Android снова прошёл `sys.boot_completed=1`; fingerprint совпал. |
| После теста | ADB read-only: `mmcblk0/size`, `queue/logical_block_size` | 61 071 360 секторов × 512 B = 31 268 536 320 B user area. |

Хост: `fastboot 37.0.1-android-tools`. Санитизированные логи в
`artifacts/analysis/m1/{stock-reboot,stock-baseline,return-fastboot,stock-ram-boot,stock-ram-result,stock-after-ram}.log`.
На момент контроля не было известно, примет ли ABL изменённый payload/initramfs;
последующая проба — в [M2](M2-ram-bringup.md). Если загруженный
и установленный boot побайтово одинаковы, штатный Android не позволяет по
одному fingerprint различить их. `fastboot boot` не делает явной записи
раздела; сам Android при обычной работе может писать служебные данные.

## Решение для root и backup

- **COMMUNITY_REPORTED:** [root на Kon-Tiki 2](https://www.mobileread.com/forums/showpost.php?p=4144874)
  и [отдельный recovery ramdisk](https://www.mobileread.com/forums/showpost.php?p=4145884)
  обсуждались для старой прошивки. Для 3.3.2-mc не найдена независимая
  воспроизводимая проверка Magisk. Прямое получение постов MobileRead
  с хоста истекло по таймауту; вывод ограничен M0, поисковой выдачей
  и связанной [веткой EDL](https://github.com/bkerler/edl/issues/125).
- **INFERRED:** по [руководству Magisk](https://github.com/topjohnwu/Magisk/blob/9ff8d5aa45ab459dedbdca3bb3b4174ec63d3bca/docs/install.md)
  для boot без ramdisk кандидат — точный `recovery.img` с Recovery Mode.
  Но запуск recovery-образа через `fastboot boot` не гарантирует тех же
  boot parameters и режима Magisk, что штатная ветка recovery. Проверить
  сначала немодифицированный recovery и сохранение штатного возврата в
  отдельном сеансе. Не добавлять ramdisk в boot наугад и не править AVB.
  Magisk в RAM не означает строго read-only для `/data` или отсутствия
  долговременных следов; не устанавливать app/modules в этот сеанс.
- Офлайн `tools/root/inspect_image.py` проверяет границы образа v0,
  сообщает формат ramdisk и наличие магии AVB footer, ничего не распаковывает
  и не патчит. Cpio и подпись стокового recovery исследованы ниже.
- Пин и проверка хост-инструментария, ограничения loader и объём бэкапа —
  [EDL](../reverse-engineering/edl.md). При наличии авторизованного root
  собрать только санитизированный `/proc/cmdline`, хэш/allowlist live FDT
  без seeds и идентификаторов, карту памяти без приватных данных,
  счётчики wakeups и хэш WBF. Не собирать `/data`, идентификаторы или
  калибровки и не монтировать debugfs ради недоступных узлов.

## Stock recovery восстановлен офлайн из подписанного OTA

- Полный UPX получен по HTTPS с прежним ETag; 1 933 152 345 B,
  SHA-256 `c2216ff75e87e0534dfb160074b048c3a11d14f1a5a35aa78b087dd284769fe0`.
  После потокового AES-CFB128 с теми же параметрами, что у `inspect_ota.py`,
  ZIP SHA-256 `3766e43e86380efbc6d15c6ec7528675c111fe2e17f1fa83122206e670963db0`.
  Разобран [AOSP whole-file footer](https://android.googlesource.com/platform/bootable/recovery/+/android-10.0.0_r47/install/verifier.cpp):
  из последних 6 B получены длина комментария и смещение DER от конца.
  `openssl cms -verify -binary -inform DER -in whole-file.der -content
  signed-prefix -nointern -certfile device-ota-cert.pem -noverify -out
  /dev/null` → `CMS Verification successful`. `signed-prefix` — байты
  до поля длины комментария EOCD; сертификат взят из читаемого
  `/system/etc/security/otacerts.zip` **устройства**, не из подписываемого ZIP.
  Fingerprint SHA-256 закреплённого публичного сертификата:
  `0d84cddc5cced2db0bbe2898eda0d3a59c060e37f7b0c2f2d734018e43ed51de`.
  Это проверка по локальному OTA trust store, не аттестация PBL/ABL.
  `unzip -p full.zip boot.img | cmp - boot.img` подтвердил совпадение
  с образом, ранее загруженным через fastboot.
- В живом Android чтение `/system/bin/install-recovery.sh` запрещено (750),
  `/system/recovery-from-boot.p` читается. Полное системное ext4 восстановлено
  **на хосте** из подписанного OTA; дельта официального пакета совпала
  побайтно с live файлом (6 300 680 B, SHA-256
  `117737da28a489d23c446219f66c337ea5dbab6c792ae7a84373119e22b10c79`).
  Первая проба пути `/recovery-from-boot.p` через `debugfs` не нашла файл;
  правильный путь в ext4 — `/system/recovery-from-boot.p`. OEM-скрипт
  прочитан офлайн, **не исполнен**; он задаёт SHA-1 входа
  `e398c8db7c8656dc0632402279ff7ad955f8349a` и SHA-1 результата
  `9bc7d100a0f26872271a4f98df4d6046d5de62a0`, оба совпали.

```sh
# Только хост, из корня репозитория. $d — приватный каталог с проверенным full.zip.
set -euo pipefail
umask 077
set -o noclobber
d=artifacts/analysis/m1/ota-replay
unzip -p "$d/full.zip" boot.img > "$d/boot.img"
unzip -p "$d/full.zip" system.transfer.list > "$d/system.transfer.list"
unzip -p "$d/full.zip" system.new.dat.br | brotli -d -c > "$d/system.new.dat"
python3 tools/recovery/unpack_system.py "$d/system.transfer.list" "$d/system.new.dat" "$d/system.img"
debugfs -R 'cat /system/recovery-from-boot.p' "$d/system.img" > "$d/signed-recovery-from-boot.p"
uv run --no-project --with bsdiff4==1.2.6 python tools/root/rebuild_stock_recovery.py \
  "$d/boot.img" "$d/signed-recovery-from-boot.p" "$d/stock-recovery.img"
python3 tools/root/inspect_image.py "$d/stock-recovery.img"
```

- **VERIFIED_SOURCE:** recovery 19 252 524 B, SHA-256
  `151fbe43ba6c95f41c4d276704a692a8c778b91ced547d82840b7178945301bf`.
  Legacy v0, page 4096, kernel payload побайтно равен boot (с DTB), ramdisk
  gzip 6 277 699 B → 15 932 160 B `newc`. Cpio разобран без извлечения:
  334 записи с `TRAILER!!!`, есть `init`, `system/bin/{recovery,adbd,minadbd}`
  и `system/etc/recovery.fstab`. Это не обещание ADB shell в recovery.
- Boot и recovery **подписаны**, несмотря на отрицательный `avbtool`:
  после выровненных payload по смещениям 12 972 032 и 19 251 200 находятся
  DER [AOSP BootSignature v1](https://android.googlesource.com/platform/system/extras/+/android-10.0.0_r47/verity/BootSignature.java)
  с разными authenticated targets (`/boot`, `/recovery`). Для обоих
  `openssl dgst -sha256 -verify` → `Verified OK`: использован встроенный
  публичный сертификат, данные — выровненный образ + DER authenticated
  attributes. Доверие ABL к этому ключу и политика Fastboot/recovery
  **UNKNOWN**; отдельный live `vbmeta` ещё не получен.
- **VERIFIED_SOURCE:** из системного ext4 по `/waveform/eink_waveform.wbf`
  получен штатный WBF: 284 075 B, SHA-256
  `4860192fc9a670fae8cc5f3db4e7fd7f49aa6db5c8f127eef31688d0ebcb0589`.
  Какой файл фактически выбран драйвером на устройстве, пока не доказано.

Хост-проверки: 8 unittest для `tools/recovery`, `tools/root`, `tools/discovery`;
GPT-тесты используют синтетические данные. Реконструкция проверяется на
файлах точного OTA. На этом этапе согласован был только объём малого
бэкапа; более поздняя отдельная проба EDL описана ниже.

## Временная загрузка stock recovery (согласована отдельно)

- 14:23:37 UTC: из Android 3.3.2-mc `timeout -k 2s 10s adb -d reboot
  bootloader`; в fastboot подтверждён `product: sdm660`.
- 14:23:58 UTC: непосредственно перед отправкой `sha256sum --check` →
  `OK` для реконструированного stock recovery. Один вызов `timeout -k 2s
  25s fastboot boot artifacts/analysis/m1/ota/stock-recovery.img`: `Sending
  'boot.img' (18801 KB) OKAY` (0.444 s), `Booting OKAY` (0.020 s), exit 0.
- В 14:24:11, 14:24:22 и 14:24:33 UTC нет устройства ни в `adb devices`,
  ни в `fastboot devices`; просмотр USB VID:PID без идентификаторов также
  не обнаружил новую функцию. Команд `flash`, `erase` или перехода в EDL
  не было. Логи `artifacts/analysis/m1/stock-recovery-*.log` приватные.
- В 14:26:41 UTC после переподключения кабеля владельцем `adb -d get-state`
  → `device`; `sys.boot_completed=1`, штатный fingerprint, `orange`, UID
  2000, uptime 160.10 s. Начало этого сеанса ядра по uptime — около
  14:24:01 UTC, сразу после команды, а не при переподключении. Лог:
  `artifacts/analysis/m1/stock-recovery-usb-reconnect.log`.
- **VERIFIED_DEVICE:** протокол принял образ; позднее ADB подтвердил
  загрузившийся Android. **UNKNOWN:** использовался ли переданный recovery
  ramdisk, открывалось ли меню recovery и почему USB отсутствовал. Это не
  успешная проверка recovery mode и не основание запускать patched recovery.

## Публичный поиск Firehose и `vbmeta`

- Сопоставлены дата #125, gitlink `Loaders` и дерево закреплённой ревизии;
  единственный кандидат SDM636 скачан и хэширован на хосте. Ссылка,
  SHA-256 и сравнение сертификатов — в [EDL](../reverse-engineering/edl.md).
  Совпадение с `QC_SDM636.bin` автора и совместимость с нашей читалкой
  остаются неподтверждёнными.
- Проверены имена членов `full.zip`, `updater-script`, `compatibility.zip`
  и позиции AVB footer в реконструированных `system`/`vendor`. Live
  `vbmeta` не получен; проверка `test -r` под UID 2000 отрицательна для
  всех трёх block-устройств малого бэкапа. Содержимое блоков не читалось.
- Найдено описание принудительного выключения в руководстве для этой
  модели, но не подтверждение его работы из EDL. Android 3.3.2-mc
  по ADB подтверждён; ни режима, ни содержимого разделов не меняли.

## Контроль входа и выхода из EDL без programmer (согласован отдельно)

- Перед входом ADB подтвердил `Kon_Tiki2`, штатную 3.3.2-mc и
  `sys.boot_completed=1`; USB-питание подключено, заряд 99% по `dumpsys battery`.
  Прямое чтение `battery/capacity` через sysfs Android вернуло `Permission denied`.
  На хосте до пробы `05c6:9008` отсутствовал.
- **VERIFIED_DEVICE:** в 15:06:37 UTC один `timeout -k 1s 5s adb -d reboot edl`
  → exit 0; в 15:06:42 UTC хост увидел `05c6:9008` через USB sysfs. Лог в
  `artifacts/analysis/m1/edl-entry-no-programmer.*.log`. Sahara/Firehose не
  запускались, чтения и записи разделов не было.
- **VERIFIED_DEVICE:** после выключения и включения кнопкой Power владельцем
  в 15:09:22 UTC `adb -d get-state` → `device`, `sys.boot_completed=1`,
  `Kon_Tiki2`, штатная 3.3.2-mc, UID 2000, uptime 53.80 s; `05c6:9008`
  исчез. Лог: `artifacts/analysis/m1/edl-exit-no-programmer.*.log`.
  Это возврат с рабочей загрузочной цепочкой без Firehose, а не проверка
  выхода после загрузки programmer или восстановления повреждённых разделов.

## Офлайн-проверка малого бэкапа

- Синтетическая пара 64 MiB файлов из нулей ранее проходила `pair` по
  размеру и SHA-256. Теперь полностью нулевые или полностью `0xff` копии
  отклоняются как непригодные для подтверждения бэкапа. Это фильтр пустых
  захватов, не проверка валидности образа и не доказательство независимости
  чтений: пустой live-раздел, если такой встретится, нужно разбирать отдельно.

## Дальнейшая проверка происхождения Firehose и политики загрузки

- До переорганизации `Loaders` тот же blob находился одновременно под
  именами BQ и ASUS. Его происхождение как сервисного файла ONYX не
  подтверждено; кандидат не запускался. См. [EDL](../reverse-engineering/edl.md).
- Только на хосте: `debugfs -R 'cat /etc/fstab.qcom' vendor.img`,
  `debugfs -R 'cat /verity_key' system.img`. В `system.img`/`vendor.img` по
  указанным в [boot chain](../reverse-engineering/boot-chain.md#legacy-dm-verity-и-штатный-режим-recovery)
  смещениям проверены magic `0xb001b001`, версия 0, RSA-подпись (байты
  8–263), длина таблицы (LE32 по 264) и сама таблица (с 268). Для ключа
  Android RSAPublicKey (524 B) использованы modulus (LE по 8, 256 B) и
  exponent (LE32 по 520); проверялся PKCS#1 v1.5 DigestInfo SHA-256.
- Только чтение в Android: `sha256sum /vendor/etc/fstab.qcom` совпал с OTA;
  из `chosen/bootargs` проверены только разрешённые признаки. Найденный legacy
  dm-verity не доказывает, что отдельный `vbmeta` не используется. Эти
  наблюдения сделаны в штатном Android, до отдельной пробы recovery.

## Штатный вход в recovery (согласован отдельно)

- Перед пробой ADB подтвердил `Kon_Tiki2`, штатную 3.3.2-mc и
  `sys.boot_completed=1`; USB-питание подключено, заряд 100%.
- В 16:59:47 UTC один `timeout -k 1s 5s adb -d reboot recovery` → exit 0.
  В 17:00:02 UTC `adb devices` пуст, известных USB VID:PID читалки не видно;
  повторная проверка `adb -d shell` → `adb: no devices found`, exit 1.
- **VERIFIED_DEVICE:** фото владельца показывает меню `Android Recovery`
  для `Kon_Tiki2`, 3.3.2-mc, build 13752. По сообщению владельца выбран
  `Reboot system now`. В 17:01:31 UTC `adb -d get-state` → `device`,
  `sys.boot_completed=1`, штатная 3.3.2-mc, UID 2000, uptime 45.57 s.
  Лог: `artifacts/analysis/m1/stock-native-recovery-return.*.log`.
  Команд wipe, sideload, EDL или прошивки не подавалось. Это подтверждает
  штатный recovery и возврат, но не режим при прежней RAM-пробе и не путь
  поблочного чтения.

## Проверка альтернативы чтения и офлайн-приёмка бэкапа

- **VERIFIED_SOURCE:** в реконструированном stock recovery есть `minadbd` и
  `libminadbd_services.so` с маркерами sideload/rescue. Штатный
  [диспетчер сервисов AOSP Android 10](https://android.googlesource.com/platform/bootable/recovery/+/refs/tags/android-10.0.0_r47/minadbd/minadbd_services.cpp#239)
  не предоставляет shell, `pull` или экспорт raw-разделов. В ramdisk нет
  исполняемого `fastbootd`, хотя `init.rc` объявляет соответствующий сервис.
  **INFERRED:** sideload и объявление сервиса не дают подтверждённого
  пути к бэкапу. Это сравнение с AOSP и инвентарь файлов, а не проверка
  всех веток исполняемого кода ONYX. На устройстве не запускались.
- Публичный поиск по модели на страницах ONYX и по упоминаниям сервисных
  пакетов не дал проверенного programmer именно для Kon‑Tiki 2. Ссылка на
  подписанный OTA уже проверена; OTA не заменяет live-бэкап.
- Офлайн `verify_backup.py` раньше принимал две согласованные GPT с верными
  CRC, но нулевым или повторяющимся GUID раздела. Оба случая воспроизведены
  на синтетических срезах и теперь отклоняются; значения GUID не выводятся.
  Это структурная проверка, не подтверждение состояния live GPT.
- CLI `verify_backup.py pair` на синтетических файлах полного размера
  (64 МиБ для `boot` и `recovery`, 64 КиБ для `vbmeta`) принял совпадающие
  пары и отклонил изменение последнего байта во всех трёх случаях. Все 9
  unittest и `git diff --check` прошли. ADB подтвердил штатный Android,
  UID 2000; команды смены режима или записи не подавались.

## Проверка штатного чтения через ABL

- **VERIFIED_SOURCE:** `abl.elf` побайтно совпал с записью подписанного
  `full.zip`. На хосте повторно распакована LZMA-секция по `0x3060`:
  381 128 B, SHA-256
  `70dd18478ebd254e9f6bec1a3f6d8e599972d002f64e640edc1c45b1346a21a4`.
  Найдены отдельные ASCII-строки `getvar:`, `download:`, `is-userspace`;
  не найдены ASCII/UTF-16LE-маркеры `fetch`, `fetch:`, `max-fetch-size`,
  `upload`, `upload:`, `readback` и `read-back`. `is-userspace` в OTA
  при отрицательном ответе живого fastboot показывает, почему наличие строки
  не равно поддержке команды. Отсутствие строк также не доказывает
  отсутствие других реализаций чтения. Приватный журнал:
  `artifacts/analysis/m1/ota-abl-readback.*.log`.
- **VERIFIED_SOURCE:** `updater-script` подписанного OTA пишет `abl`, `xbl`
  и `persist` и не извлекает `vbmeta`. Установка пакета не является тестом
  чтения или способом получить недостающий образ; пакет не устанавливался.
- **VERIFIED_DEVICE:** не выходя из Android, `adb -d shell` подтвердил
  `sys.boot_completed=1`, `Kon_Tiki2`, UID 2000; `test -r` отрицателен для
  `boot`, `recovery`, `vbmeta`. Попыток сырого чтения или смены режима не было.
  Подтверждённого способа снять согласованный малый бэкап пока нет.

## Сверка исторического readback Kon‑Tiki 2

- **COMMUNITY_REPORTED:** в [#125](https://github.com/bkerler/edl/issues/125#issue-969625510)
  `edl_1.txt` сообщает о загрузке `QC_SDM636.bin` и успешном `NOP`,
  `edl_2.txt` показывает начало чтения `boot` до 0,2%, без завершения.
  О дальнейшей работе команд сообщил [автор](https://github.com/bkerler/edl/issues/125#issuecomment-898057184);
  приложенные логи этого не подтверждают.
- Геометрия всех 48 разделов из `rawprogram0.xml` совпала с M0 (Android
  sysfs), включая `userdata`. Запись fastboot в M1 подтверждает только
  размеры `boot`, `recovery`, `system`, `vbmeta`; значения для `userdata`
  нет, в M0 fastboot не использовали.
- История `Loaders` 2021–2022 связывает три имени с одним бинарником,
  но байты `QC_SDM636.bin` автора неизвестны. Источники и пределы проверки —
  [в исследовании EDL](../reverse-engineering/edl.md#публичный-поиск-programmer-и-возврата-2026-12-11).
  Эта сверка выполнена без взаимодействия с устройством и публикаций.

## Локальный эталон stock boot/recovery

- Сверены сохранённый signed prefix и CMS-данные с самим `full.zip`;
  повторная проверка `openssl cms -verify` с сертификатом из OTA trust
  store читалки прошла. `boot.img` извлечён заново, recovery заново
  восстановлен из pinned дельты. `cmp` подтвердил совпадение recovery
  с прошлой сборкой, `sha256sum -c SHA256SUMS` прошёл для обоих образов.
- Файлы, `SHA256SUMS` и описание лежат отдельно в игнорируемом
  `artifacts/analysis/m1/stock-reference.swqyzh/`. Это эталон из OTA,
  не дамп установленных разделов, не набор для проверенного восстановления
  и не разрешение на запись. Live GPT и `vbmeta` не получены.
