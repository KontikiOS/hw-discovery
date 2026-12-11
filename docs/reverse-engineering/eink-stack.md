# E-Ink: два пути обновления

Источники: [`display.txt`, `supplement.txt`, `display-endpoints.txt`, `kernel.config`,
JADX, AArch64 disassembly](../research/sources.md). `VERIFIED_DEVICE` ниже для
идентичности полученных файлов и статически доказанных последовательностей,
не для аппаратной трассировки (не выполнялась).

```text
 Явное обновление (stock; статически прослежено)
 App / NeoReader SDK EpdController
   → Device.currentDevice() → SDMDevice (sdm660 BSP) → отражение android.view.View
   → android.onyx.ViewUpdateHelper → Binder "SurfaceFlinger" / ISurfaceComposer
   → libsurfaceflinger.so → /dev/graphics/fb0 → stock EPDC/fb ioctl
   → onyx_epdc_fb / MDSS MDP → MIPI DSI → TC358762 → ED078KH4
                                       (MAX17135 управляет HV/VCOM)

 Redraw/damage (часть цепочки статически прослежена)
 View.invalidate(rect, mode) → ViewRootImpl / ViewUpdateHelper update entries
   → Surface.addEpdc(int[]) → nativeAddEpdc → libgui::Surface::transferEpdc
   → EPDC metadata в графическом тракте → SurfaceFlinger [последняя связка INFERRED]

 Отдельный наблюдатель политики / оптимизации, не драйвер панели
 libgui / FIFO /dev/onyx/epdc-listener → libonyx_epd_listener.so JNI → EpdEventListener
```

Физическая топология после software EPDC — **INFERRED** на основе конфигурации,
привязанных драйверов и Note Air 1; работа именно этого ioctl runtime не проверялась.

## Уровни APK, JAR, HAL

- **VERIFIED_DEVICE**: `kreader2-release.apk` содержит `EpdController`, `EpdDeviceManager`,
  `UpdateMode`, `SDMDevice`. Для `sdm660` `Device` выбирает `SDMDevice`; реализации
  `refreshScreen`/`refreshScreenRegion` отражают методы модифицированного `View`.
  `View.refreshScreen` передаёт `ViewUpdateHelper` прямоугольник; `fullRefreshScreen`
  передаёт mode 98 (`UI_GC_MODE`). Полный размер и waveform mode — разные оси.
  Большой прямоугольник не автоматически эквивалентен полному очистному циклу.
- **VERIFIED_DEVICE**: `framework.jar` содержит расширения `View`, `ViewRootImpl`,
  `Surface`, `android.onyx.*`. `ViewUpdateHelper` кладёт `left/top/width/height/mode`
  в Parcel явного refresh. Для обычного redraw `ViewRootImpl` формирует список
  dirty region/режимов (`ENTRY_SIZE=5`) и передаёт JNI через `Surface.addEpdc`.
  `libandroid_runtime.so` импортирует `transferEpdc` и `updateHookEpdc`;
  `libgui.so` содержит EPDC flatten/unflatten и `EpdcWrapper`.
- **VERIFIED_DEVICE**: `oec_service` (`IOECService`), `onyx_device_service`
  (`IOnyxDeviceService`), `SurfaceFlinger` в Binder. `/dev/onyx/epdc-listener` — FIFO,
  а не char dev; Android Q класс `Constant` и `libgui` используют этот путь.
  JNI `libonyx_epd_listener` экспортирует `nativeStart/Stop/IsValid/Debug`;
  `libonyx_neo_dither` экспортирует `DitherUtils_dither`. FIFO не читался.
- **VERIFIED_DEVICE**: VINTF и HIDL census включают graphics allocator/mapper/composer,
  видны `hwcomposer.sdm660.so`, `gralloc.sdm660.so` (последний доступен), но сам
  `hwcomposer` закрыт для shell. Регистрация отдельных E-Ink HAL не установлена
  (**UNKNOWN**). Нельзя ставить HWC/HAL обязательной ступенью для любого refresh:
  SurfaceFlinger содержит прямой fbdev путь. Для обычного Android composition
  разграничение gralloc/MDSS/ION/sync и vendor composer остаётся **UNKNOWN**.
- **VERIFIED_DEVICE**: `OnyxOtaService.apk` — системный APK `com.onyx.android.onyxotaservice`;
  его манифест декодирован, зависимости display в нём не установлены.
  `services.jar` содержит ссылку на `OnyxDeviceService`; некоторые partial-decompile
  runs вернули `3`, результаты только там, где код подтверждается артефактами.

## Нижний ABI: получено статически (не интерфейс для тестов)

**VERIFIED_DEVICE** (`libsurfaceflinger.so`, локальный `llvm-objdump`):
literal `/dev/graphics/fb0` по `0x1c8a25` → `open` в `0x3f25bc`;
`ioctl` запросы `0x4600/0x4602` в `0x3f25d0/0x3f25e8` — стандартные Linux
`FBIOGET_VSCREENINFO/FBIOGET_FSCREENINFO` (**VERIFIED_SOURCE**, `linux/fb.h`).
В отдельном пути передачи региона `0x3f2c50` вызывает ioctl `0x700c`,
рядом log `refresh screen … waveform_mode … flags … marker …`.
`0x700d` — условный соседний вызов `0x3f2c68` с указателем в stack buffer.
**VERIFIED_SOURCE**: `epdc_ioctl` из реконструированного ELF ядра точного OTA:
ветка `0x700c` копирует 40 B (`0x…49f8c0`) и обрабатывает update;
`0x700d` копирует 4 B (`0x…49fea8`) и вызывает
`onyx_epdc_fb_wait_update_complete` (`0x…49febc`). Это подтверждает назначение
команд и размеры, но не полный контракт `struct`, таймингов, ошибок и ownership.
В userspace наблюдаются также `0x7008–0x700b`,
`0x700e`, `0x700f`, `0x7010`, `0x701d`; не переносить их значения в runtime.
**UNKNOWN**: точная структура, unit/packing/token semantics, sync/completion,
compat32, fencing/ION и error codes, mapping fd/ops всех веток. Это не UAPI
MXCFB для i.MX и не доказательство ABI Rockchip.

## Режимы, ghosting и температура

**VERIFIED_DEVICE**, Java semantics: `UI_DEFAULT_MODE`, `SCHEME_NORMAL`,
`UI_DU_MODE`, `UI_A2_PERFORMANCE_MODE`, `UI_A2_QUALITY_MODE`, `UI_MONO_A2_MODE`,
`UI_X_A2_MODE`, `UI_X_DU_MODE`, `GU`, `GC`, `DEEP_GC`, `REGAL/REGAL_D`.
`EpdDeviceManager` содержит `refreshScreenWithGCInterval` (регулярная очистка GC
между GU/REGAL). Эти имена показывают partial, режимы A2/X и политику компенсации
ghosting. **UNKNOWN**: точное соответствие пунктов Normal/Speed/A2/X из системной
шторки mode/flags/индексам LUT и минимальные безопасные интервалы. Speed ≠
гарантированно один waveform, `REGAL` не считать доступным на любой партии.

**VERIFIED_DEVICE**: `CONFIG_ONYX_EPDC_INIT_WAVE_FIRMWARE=y`,
`CONFIG_ONYX_EPDC_WAVEFORM_VENDOR_DIR="onyxconfig"`, DT `/epdc-thermal-zones`
и `panel-pwrdown-delay=100`. **VERIFIED_SOURCE**: в `onyx_epdc_init_wavefw`
точного OTA сначала `filp_open` проверяет `/onyxconfig/waveform/waveform.wbf`,
при ошибке выбирается `/waveform/eink_waveform.wbf` (путь для лога и
basename `eink_waveform.wbf` в `request_firmware_nowait`). **VERIFIED_DEVICE**:
override не найден; корневой `/waveform` есть, но чтение основного кандидата
denied. `/system/waveform` отсутствует (не путать с root `/waveform`).
`/sys/bus/platform/devices/sepdc/waveform_version` возвращает `onyx waveform sg` —
это строковая константа по `waveform_version_read`, не версия LUT.
Содержимое onyxconfig не снималось.

**VERIFIED_SOURCE**: из подписанного OTA Kon‑Tiki 2 3.3.2-mc (build 13752)
извлечён `/waveform/eink_waveform.wbf` (284 075 B;
SHA-256 `4860192fc9a670fae8cc5f3db4e7fd7f49aa6db5c8f127eef31688d0ebcb0589`).
Проверены заявленная длина и CRC32 `85236ce3` (при нулевых первых четырёх
байтах), по [описанию формата inkwave](https://github.com/fread-ink/inkwave/blob/ebc27ae10a3ede08a417549421ba68a19327a7bd/main.c#L247).
В заголовке 8 индексов режимов и 14 температурных интервалов (поля
`0x25`/`0x26` + 1). Границы от `0x30` строго возрастают:
`0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 38, 43, 48 °C`;
сумма байтов границ по модулю 256 совпала с байтом контроля `0x47`.
Это метаданные файла, не рабочий диапазон панели и не доказательство,
что штатный драйвер использует все интервалы. Данные LUT не декодировались.

**VERIFIED_DEVICE / VERIFIED_SOURCE**: live DT и OTA FDT объявляют thermal source
`battery` (`factor=1000`) и `emmc_therm` (`factor=1`).
`epdc_thermal_get_temp_from_soc` вызывает `thermal_zone_get_temp`, делит успешные
результаты на значения factor и усредняет. Есть также отдельная функция
`onyx_epdc_get_temp_from_pmic`
с `regulator_get_voltage` (возврат через regulator API в данной реализации)
и поиск температурного индекса `onyx_epdc_fb_get_temp_index`.
**UNKNOWN**: какая ветка выбрана в runtime, полный порядок fallback,
какие интервалы WBF реально использует драйвер, совпадает ли активный WBF
с OTA, VCOM и sequence питания. WBF Note Air на ED078KH4 не переносить.

**INFERRED**: для backend stock есть основание заменить Framework нативным
процессом: kernel SEPDC и прямой fd существуют. Сначала подтвердить
ownership, конфигурацию panel/LUT, base fb layout, completion, native
initialization и правила shutdown/suspend. На mainline другой контракт:
пользовательский waveform engine → DRM с отдельным драйвером link/power.
Ни одного экспериментального EPD ioctl, refresh или аппаратного теста на M0.
