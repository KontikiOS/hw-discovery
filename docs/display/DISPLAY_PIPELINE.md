# Display Pipeline: Stock and Mainline Candidate

## Stock Kon-Tiki 2 path

```text
App / Onyx EpdController
  └─ refresh request / damage + waveform mode
      └─ ViewUpdateHelper / patched Surface & SurfaceFlinger
          └─ /dev/graphics/fb0 + ONYX EPDC ioctl
              └─ onyx_epdc_fb / MSM display pipeline
                  └─ MIPI-DSI → TC358762 → ED078KH4
                                     ↑
                              MAX17135 power/VCOM
```

- **`VERIFIED_DEVICE`:** Static tracing in the stock userspace shows refresh requests reaching `libsurfaceflinger.so`, which opens `/dev/graphics/fb0` and issues ioctl `0x700c`, sometimes followed by `0x700d`.
- **`VERIFIED_DEVICE`:** OTA kernel analysis shows `0x700c` copies 40 bytes and dispatches an update; `0x700d` copies 4 bytes and waits for update completion. The structure fields, fence/token contract, and exact error behavior remain `UNKNOWN`.
- **`VERIFIED_DEVICE`:** Stock kernel config uses ONYX's software EPDC, not DRM/KMS. The observed framebuffer dimensions and stride are in [`hardware/display.md`](../hardware/display.md); do not infer a mainline wire format from them.
- **`VERIFIED_DEVICE`:** The stock thermal setup names battery and eMMC temperature sources. Which is selected for the Kon-Tiki 2's active refresh path remains `UNKNOWN`.
- **`VERIFIED_DEVICE`:** The verified 1872×1404 panel timing block is not enough to derive the DSI transport timing or TC358762 register values.

## Mainline candidate path

```text
Application / compositor
  └─ grayscale content + update policy
      └─ userspace waveform engine (panel-matched WBF + temperature)
          └─ per-transition drive phases
              └─ DRM/KMS buffer + atomic commit
                  └─ Qualcomm MSM DPU → DSI command mode
                      └─ TC358762 → parallel data/control → E-Ink panel

Power sidecar: MAX17135 + verified supplies/GPIOs + bounded, guarded HV enable
```

- **`INFERRED`:** This decomposition follows the public GlassineOS Note Air architecture and is compatible with the stock fact that ONYX runs a software EPDC.
- **`VERIFIED_SOURCE`:** GlassineOS's Note Air transport presents a 285×1423 RGB888 mode over two DSI lanes. Its frame words carry 16 phase/data bits plus panel control signals in a 24-bit parallel output layout. This is a Note Air source fact, not a Kon-Tiki 2 property.
- **`UNKNOWN`:** The active Kon-Tiki 2 E-Ink DSI mode, lane count, timing, pixel packing, control-bit map, row orientation, byte order, scanout format, and whether it uses a 285×1423 stream. The boot DTB has an MDSS command-mode profile, but its connection to the `sepdc`/TC358762 path is not established.
- **`INFERRED`:** A first mainline implementation should separate (1) low-voltage DSI/bridge transport, (2) framebuffer/pixel packing, (3) waveform parsing and state tracking, and (4) high-voltage power policy. This makes no single unverified component capable of refreshing the panel by itself.

## Evidence by boundary

| Boundary | Established | Not established |
|---|---|---|
| App/framework → stock EPDC | **`VERIFIED_DEVICE`:** static refresh call path; `0x700c` / `0x700d` copy sizes | Exact ABI fields, refresh mode mapping, update concurrency, buffer ownership |
| Stock EPDC → MDSS/DSI | **`VERIFIED_DEVICE`:** stock uses SDM660-family MIPI mode and software EPDC build options | Kon-Tiki 2 controller register program, command/video mode flags, DSI clocks |
| DSI → TC358762 | **`VERIFIED_DEVICE`:** bridge at I²C bus 8, address `0x0b`; **`VERIFIED_SOURCE`:** factory DTB has `timing_index = 3`; upstream generic DPI bridge exists | K2 register table, active DSI mode, reset order, output mode and signal layout |
| TC358762 → panel | **`VERIFIED_DEVICE`:** panel resolution/timing properties | Electrical pin map, panel interface mode, phase encoding, line/frame program |
| MAX17135 → panel rails | **`VERIFIED_DEVICE`:** MAX17135 at I²C `8-0048`; **`VERIFIED_SOURCE`:** factory DTB records supply phandles, GPIOs, and timing properties; public MAX17135 exists for similar panels | Calibrated K2 VCOM, active sequencing, acceptable enable conditions |
| WBF → drive frames | **`VERIFIED_SOURCE`:** public WBF parsers document table pointers/RLE; **`VERIFIED_DEVICE`:** OTA-derived file size/hash/mode/temp counts recorded in repo | Local waveform bytes, compatibility, checksum verification, panel-lot selector |

## Mainline 6.12 reuse assessment

- **`VERIFIED_SOURCE`:** Linux 6.12 `tc358762.c` configures one DSI lane and video/DPI operation in its current implementation; its mode programming targets a conventional DPI panel. It is not the e-paper bridge transport driver.
- **`VERIFIED_SOURCE`:** Linux 6.12 MSM DSI host contains command-mode framebuffer DMA setup and TE triggering support. The exact K2 DPU/DSI graph and timing have not been tested.
- **`VERIFIED_SOURCE`:** Linux 6.12 contains `lm3630a_bl.c`; its platform-data / LED child configuration must be checked against the Kon-Tiki 2 channel routing and enable wiring.
- **`VERIFIED_SOURCE`:** Linux 6.12 does not contain a MAX17135 regulator driver in the checked source tree.
- **`INFERRED`:** Reuse MSM DPU/DSI and the LM3630A driver where board properties match; develop a dedicated e-paper command-mode bridge/panel link and do not bind the generic MAX17135 implementation until its register side effects and panel calibration policy have been reviewed.

## Data-path cautions

- **`UNKNOWN`:** `CONFIG_ONYX_EPDC_DISPLAY_BUF_PIXEL_FORMAT_RGBA=y` is a build option, not proof of every actual stock buffer's byte order.
- **`INFERRED`:** Keep the host converter explicit about pixel format, stride, and dimensions. Never let it silently assume the stock framebuffer stride or the Note Air DRM format.
- **`UNKNOWN`:** Exact mainline userspace mode numbering, update rectangle alignment, temperature bin boundaries, LUT identity, and pixel-state initialization policy.
- **`INFERRED`:** A waveform engine must track what each pixel is believed to display. Sending a valid byte stream alone does not ensure the optical state is correct.

## No live panel flow in host tools

All tools added under `tools/display/` operate on named local files. They do not open `/dev/fb*`, `/dev/dri/*`, `/dev/i2c-*`, sysfs, ADB, fastboot, or EDL. `mock` means host-side validation only; it is not an emulator of electrical or optical behavior.
