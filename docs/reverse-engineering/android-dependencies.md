# Android userspace: инвентарь и зависимости

**VERIFIED_DEVICE**: `android.txt` — список системных native/process names,
системных Binder дескрипторов, `lshal list -i` и имён файлов `system`/`vendor`;
`android.stderr` — включая HIDL `cannot be fetched … (null)`: таблица
регистрации и факт доступности объекта — разные вещи. Ни пакетов из `/data`,
ни cmdline процессов, ни пользовательских dumpsys. Сняты выбранные
`init.qcom.rc`, `init.qcom.usb.rc`, `init.onyx.rc`, HAL `.rc`, `fstab.qcom`,
vendor VINTF `manifest.xml` и `compatibility_matrix.xml`.

**VERIFIED_DEVICE**:
- System: `init`, `ueventd`, `vold`, `logd`, `lmkd`, `zygote[64]`,
  `system_server`, `adbd`, `servicemanager`, `hwservicemanager`, `vndservicemanager`,
  `surfaceflinger`; Binder `oec_service`/`onyx_device_service`.
- Vendor native: `rmt_storage`, `tftp_server`, `thermal-engine`; HAL audio,
  BT, composer/allocator, light, health, power, sensors, USB, WLAN, thermal;
  QTI display color/qdutils/perf/qtee/keymaster. `netd` и `wificond` — у Android,
  не ABI Wi‑Fi-чипа. Включение HAL в VINTF не доказывает наличие периферии
  (например NFC или radio RIL).
- `ro.vndk.version=29`, Treble включён, `binder,hwbinder,vndbinder` в config.
  `precompiled_sepolicy` доступна для open, но не копировалась;
  `/sys/fs/selinux/policy` denied. Инвентарь `plat_*.cil`, `vendor_*.cil` и
  сопутствующих файлов в raw. `init.onyx.rc` монтирует `onyxconfig` в event
  `charger` и обрабатывает две LED property. Ничего из `.rc` не запускалось.
- `libonyx_epd_listener`, `libgui`, `libandroid_runtime`, `libsurfaceflinger`,
  `libqdutils`, `gralloc.sdm660` скопированы; vendor `hwcomposer`,
  `lights.sdm660`, `power.qcom`, BT QTI impl, `libsdmcore` denied.
  `/vendor/firmware`/`/vendor/firmware_mnt/image` ограничены; `modem` vfat
  смонтирован в `/vendor/firmware_mnt`. Точный список закрытых firmware blobs
  **UNKNOWN**. `dsp`, `bluetooth`, `modem`, `persist`, `onyxconfig` — не
  взаимообменяемые образы.

Классы: **1** kernel; **2** firmware; **3** Android native daemon;
**4** Bionic/JNI/Binder/HIDL; **5** Android Framework; **6** неизвестно.
Оценка минимальной нативной зависимости — **INFERRED**, не результат запуска:

| Узел | Android сегодня (**VERIFIED_DEVICE**, кроме оговорок) | Для Debian, предполагаемый минимум |
|---|---|---|
| CPU / RAM / eMMC / USB gadget / evdev | sysfs, cpufreq, block, DWC3, input | **1**; для Wi‑Fi-less USB SSH нужен только проверенный gadget + SSH |
| Frontlight / Hall / батарея | lights/health, backlight, evdev, supplies | **1**; kernel interfaces, policy в отдельном daemon |
| E-Ink pixels/update | fb0 ioctl статически, SEPDC и bridge; Android compositing 4–5 | **1+2+6**; LUT/инициализация не известны. App API 4–5 не обязан сохраниться |
| GPU | KGSL, gralloc, composer | **1+2+6**; для stock hardware composition может быть **4**. CPU renderer первым |
| Wi‑Fi | icnss, `wlan`, supplicant/Android services, QTI storage/TFTP observed | **1+2+6**, возможен **3** на stock; mainline ищет эквиваленты `qrtr`, `rmtfs`, `pd-mapper`, TFTP/diag по Glassine |
| Bluetooth | WCN3990 DT, `bt_power`, QTI HAL | **1+2+6**, либо временно **3/4**; установить transport, firmware attach и BlueZ |
| Speaker / mic / sensors | ALSA-style input, smartpa, audio/HAL и DSP path | **1+2+6**, возможно **3/4**; сократить первую поставку |
| Suspend / PM | idle autosleep, HAL power/thermal, Hall wake enabled | **1+6**; kernel/DSP handshake отдельно от Android policy |
| Android-only UX / app optimisation | ONYX SDK, SystemServer, Binder | **4+5** в текущем Android, не зависимость KonOS по умолчанию |

**VERIFIED_SOURCE**: [libhybris](https://github.com/libhybris/libhybris) связывает
glibc-клиент с Bionic libraries, не эмулирует Android services, vendor namespaces,
Binder, буферы `native_handle`/ION/fences, SELinux, свойства или Framework.
**INFERRED**: первым пробовать прямой kernel ABI. При доказанном блокере —
отдельный маленький Bionic-процесс с совместимым VNDK и строго типизированным IPC
к Debian; не загружать всё в compositor и не давать network/разделы без причины.
Перед libhybris составить `DT_NEEDED`, relocations, service closure, права и лицензию.
Полный Android-контейнер на stock осложнён отсутствием PID/USER namespaces.
