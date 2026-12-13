# E-Ink Display Pipeline & ABI Analysis

Sources: `display.txt`, `supplement.txt`, `display-endpoints.txt`, `kernel.config`, JADX decompilation, and local AArch64 disassembly ([Sources](https://github.com/KontikiOS/kontikios/blob/main/docs/research/sources.md)). `VERIFIED_DEVICE` indicates file identity and static execution paths; no runtime EPD hardware tracing or experimental screen refreshes were performed in M0.

```text
Explicit Refresh Path (stock Android; statically traced)
App / NeoReader SDK EpdController
  ─► Device.currentDevice() ─► SDMDevice (sdm660 BSP) ─► patched android.view.View
  ─► android.onyx.ViewUpdateHelper ─► Binder "SurfaceFlinger" / ISurfaceComposer
  ─► libsurfaceflinger.so ─► /dev/graphics/fb0 ─► stock EPDC fb ioctl (0x700c / 0x700d)
  ─► onyx_epdc_fb / MDSS MDP ─► MIPI DSI ─► TC358762 (8-000b) ─► ED078KH4
                                              (MAX17135 8-0048 supplies HV / VCOM)

Implicit Redraw / Damage Path (statically traced up to SurfaceFlinger [last hop INFERRED])
View.invalidate(rect, mode) ─► ViewRootImpl / ViewUpdateHelper update entries (ENTRY_SIZE=5)
  ─► Surface.addEpdc(int[]) ─► nativeAddEpdc ─► libgui::Surface::transferEpdc

Policy / Telemetry Observer (FIFO listener, not panel driver)
libgui / FIFO /dev/onyx/epdc-listener ─► libonyx_epd_listener.so JNI ─► EpdEventListener
```

## Framework, Binder & HAL Layers (`VERIFIED_DEVICE`)

- **`kreader2-release.apk`:** Contains `EpdController`, `EpdDeviceManager`, `UpdateMode`, `SDMDevice`. For `sdm660`, `Device` selects `SDMDevice`; `refreshScreen` / `refreshScreenRegion` invoke patched `View` methods passing rectangles to `ViewUpdateHelper`, while `fullRefreshScreen` sends mode `98` (`UI_GC_MODE`). Rectangle size and waveform mode are independent parameters.
- **`framework.jar` & native libs:** `ViewUpdateHelper` packs `left/top/width/height/mode` for explicit updates; `ViewRootImpl` queues dirty region/mode entries (`ENTRY_SIZE=5`) via `Surface.addEpdc`. `libandroid_runtime.so` imports `transferEpdc` / `updateHookEpdc`; `libgui.so` implements EPDC flatten/unflatten (`EpdcWrapper`).
- **Services & FIFO:** `oec_service` (`IOECService`), `onyx_device_service` (`IOnyxDeviceService`), `/dev/onyx/epdc-listener` (FIFO), `libonyx_epd_listener.so` (`nativeStart/Stop/IsValid/Debug`), `libonyx_neo_dither.so` (`DitherUtils_dither`).
- **Composer / HAL boundary:** `hwcomposer.sdm660.so` is unreadable as UID 2000 while `gralloc.sdm660.so` is readable; whether an external E-Ink HAL participates alongside `libsurfaceflinger.so`'s direct `fb0` ioctl path remains `UNKNOWN`.

## Lower Kernel ABI (`VERIFIED_SOURCE` + `VERIFIED_DEVICE`, Static Only)

- **`libsurfaceflinger.so` (disassembly):** References `/dev/graphics/fb0` (`0x1c8a25`) → `open` (`0x3f25bc`); issues `0x4600`/`0x4602` (`0x3f25d0`/`0x3f25e8`, standard `FBIOGET_VSCREENINFO`/`FBIOGET_FSCREENINFO`). A regional refresh helper at `0x3f2c50` issues ioctl **`0x700c`** (near log string `"refresh screen … waveform_mode … flags … marker …"`), conditionally followed by **`0x700d`** (`0x3f2c68`) taking a pointer to a stack buffer.
- **OTA kernel `epdc_ioctl` (`vmlinux.elf` reconstructed from public OTA `13752`):** `0x700c` copies **`40` B** (`0x…49f8c0`) and dispatches an update; `0x700d` copies **`4` B** (`0x…49fea8`) and calls `onyx_epdc_fb_wait_update_complete` (`0x…49febc`). Userspace also references ioctls `0x7008–0x700b`, `0x700e–0x7010`, and `0x701d`. Exact struct field packing, token/fence semantics, error codes, and fd ownership remain `UNKNOWN` (not compatible with i.MX `MXCFB` or Rockchip EBC).

## Refresh Modes, Ghosting & Waveform (`WBF`)

- **Java constants (`VERIFIED_DEVICE`):** `UI_DEFAULT_MODE`, `SCHEME_NORMAL`, `UI_DU_MODE`, `UI_A2_PERFORMANCE_MODE`, `UI_A2_QUALITY_MODE`, `UI_MONO_A2_MODE`, `UI_X_A2_MODE`, `UI_X_DU_MODE`, `GU`, `GC`, `DEEP_GC`, `REGAL`/`REGAL_D`, plus `EpdDeviceManager.refreshScreenWithGCInterval`. Exact mapping from system UI presets ("Normal/Speed/A2/X") to ioctl mode/flags and safe pulse intervals is `UNKNOWN`.
- **Waveform loading (`VERIFIED_DEVICE` + `VERIFIED_SOURCE`):** Stock kernel sets `CONFIG_ONYX_EPDC_INIT_WAVE_FIRMWARE=y`, `CONFIG_ONYX_EPDC_WAVEFORM_VENDOR_DIR="onyxconfig"`, DT `/epdc-thermal-zones`, and `panel-pwrdown-delay=100`. In OTA `onyx_epdc_init_wavefw`, `filp_open` checks `/onyxconfig/waveform/waveform.wbf` first and falls back to `/waveform/eink_waveform.wbf`. `/sys/bus/platform/devices/sepdc/waveform_version` returns constant `"onyx waveform sg"`.
- **Extracted OTA WBF (`VERIFIED_SOURCE`):** `/waveform/eink_waveform.wbf` from signed `13752` OTA is **`284,075` B**, SHA-256 `4860192fc9a670fae8cc5f3db4e7fd7f49aa6db5c8f127eef31688d0ebcb0589`, header CRC-32 `85236ce3` (matching [inkwave header format](https://github.com/fread-ink/inkwave/blob/ebc27ae10a3ede08a417549421ba68a19327a7bd/main.c#L247)). Header lists `8` mode indices and `14` temperature intervals spanning `0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 38, 43, 48 °C` (checksum byte `0x47`). Active runtime WBF, VCOM, and thermal fallback (`battery` `factor=1000`, `emmc_therm` `factor=1`) remain `UNKNOWN` (`onyxconfig` unread; never apply Note Air WBF files to `ED078KH4`).
- **Fresh local-artifact check (`VERIFIED_SOURCE`):** The old KonOS-edl tree contains the official `update.upx` candidate, but it is opaque/encrypted. The existing OTA extraction script fetches key material over the network, so it was not run; no key was retrieved or inspected. No standalone WBF was found in the permitted loose-file paths, so the historical size/hash/header record could not be re-parsed with `tools/display` during this pass.

**`INFERRED` Architecture Path:** Native stock userspace can drive `onyx_epdc_fb` directly once struct ABI, buffer stride, LUT identity, and ownership rules are resolved; mainline requires a user-space waveform engine feeding DRM/DSI link + discrete power control (`GlassineOS/epd`).
