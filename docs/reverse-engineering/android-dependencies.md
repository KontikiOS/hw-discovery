# Android Userspace: Inventory & Dependencies

**`VERIFIED_DEVICE`** (`android.txt` / `android.stderr`): System process names, Binder descriptors, `lshal list -i`, `system`/`vendor` filenames, and selected `.rc` / `fstab.qcom` / VINTF manifests (noting HIDL `cannot be fetched … (null)` indicates registration vs live availability are separate facts). No `/data` packages, process `cmdline`, or user dumpsys were collected.

## Observed Components (`VERIFIED_DEVICE`)

- **System:** `init`, `ueventd`, `vold`, `logd`, `lmkd`, `zygote[64]`, `system_server`, `adbd`, `servicemanager`, `hwservicemanager`, `vndservicemanager`, `surfaceflinger`; ONYX Binder services `oec_service` and `onyx_device_service`.
- **Vendor native:** `rmt_storage`, `tftp_server`, `thermal-engine`; QTI audio, BT, composer/allocator, light, health, power, sensors, USB, WLAN, thermal, color/qdutils/perf/qtee/keymaster HALs. (`netd` and `wificond` are Android wrappers, not chip ABIs; VINTF listings do not prove optional hardware such as NFC or RIL exists.)
- **Treble / SELinux:** `ro.vndk.version=29`, Treble enabled, `binder`/`hwbinder`/`vndbinder` active; `/sys/fs/selinux/policy` denied. `init.onyx.rc` mounts `onyxconfig` on `charger` events and handles two LED properties.
- **Readable vs restricted libraries:** `libonyx_epd_listener`, `libgui`, `libandroid_runtime`, `libsurfaceflinger`, `libqdutils`, and `gralloc.sdm660` copied cleanly; `hwcomposer`, `lights.sdm660`, `power.qcom`, QTI BT libs, `libsdmcore`, and `/vendor/firmware*` were restricted (`modem` vfat mounts at `/vendor/firmware_mnt`). Exact closed firmware closure is `UNKNOWN`; `dsp`, `bluetooth`, `modem`, `persist`, and `onyxconfig` are non-portable per-device images.

## Minimal Native Dependency Estimate (`INFERRED`)

Classes: **1** kernel · **2** firmware · **3** Android native daemon · **4** Bionic/JNI/Binder/HIDL · **5** Android Framework · **6** unknown.

| Subsystem | Current Android (`VERIFIED_DEVICE` except caveats) | Estimated Debian Minimum |
|---|---|---|
| CPU / RAM / eMMC / USB gadget / evdev | sysfs, cpufreq, block, DWC3, input | **1** (USB SSH requires only gadget driver + SSH daemon) |
| Frontlight / Hall / Battery | lights/health, backlight, evdev, supplies | **1** (kernel interfaces + userspace policy daemon `kon-powerd`) |
| E-Ink pixels / refresh | `fb0` ioctl (static trace), SEPDC, bridge; compositing **4–5** | **1+2+6** (LUT/init sequence unresolved; Android Java API **4–5** not required) |
| GPU | KGSL, gralloc, composer | **1+2+6** (stock HW composer may require **4**; CPU renderer first) |
| Wi-Fi | `icnss`, `wlan`, supplicant, `rmt_storage`/`tftp_server` observed | **1+2+6**, possibly **3** on stock (mainline uses `qrtr`, `rmtfs`, `pd-mapper` equivalents) |
| Bluetooth | `WCN3990` DT, `bt_power`, QTI HAL | **1+2+6**, or interim **3/4** until HCI transport + BlueZ attach verified |
| Audio / sensors | ALSA/smartpa, audio/sensor HALs + DSP path | **1+2+6**, possibly **3/4** (defer past MVP) |
| Suspend / PM | idle autosleep, power/thermal HALs, Hall wakeup | **1+6** (kernel/DSP PM handshake separate from Android policy) |
| Android UX / app stack | ONYX SDK, `SystemServer`, Binder | **4+5** in stock Android; **not** a default KontikiOS dependency |

**`VERIFIED_SOURCE`:** [`libhybris`](https://github.com/libhybris/libhybris) bridges glibc callers to Bionic libraries but does not emulate Android Binder services, vendor namespaces, `native_handle`/ION fences, or SELinux properties.
**`INFERRED`:** Target direct kernel ABIs first. If a proven vendor dependency blocks an interim step, isolate a minimal Bionic process behind typed IPC and plan for removal. Full Android containers on the stock 4.4 kernel are blocked by missing `PID_NS` / `USER_NS`.
