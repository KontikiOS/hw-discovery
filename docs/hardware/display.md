# Display Pipeline & Frontlight

**`VERIFIED_DEVICE`** (`supplement.txt`, `display.txt`, `kernel.config`):
`/eink-timings/panel_name=ED078KH4`, `xres=1872`, `yres=1404`, `frame_rate=90`, `sdclk-frequency=40000000`, `panel_width=16`, `density=240`, `kernel_init_mode_disable=1`. Porch timings: left/right `10`/`70`, upper/lower `4`/`14`, hsync/vsync `15`/`1`. DT panel properties do not directly determine optical PPI, refresh latency, or DSI lane timing; physical panel sticker part number is `UNKNOWN`. Manufacturer datasheet states `7.8"` `300 ppi` (`VERIFIED_SOURCE`: [ONYX specs](https://onyxboox.com/boox_kontiki2)).

| Component | Observed (`VERIFIED_DEVICE`) | Interpretation |
|---|---|---|
| `fb0` (`29,0`) | `1872×2808` virtual, `32 bpp`, stride `7552 B`, `rotate=0` | `INFERRED`: double-height (`2×1404`) buffer with `64 B` row padding (`1872×4 = 7488`); do not assume pixel/flag layout without verified ABI |
| `fb1` (`29,1`) | `640×960` virtual, `32 bpp`, stride `2560 B` | `INFERRED`: auxiliary MDSS/writeback framebuffer; role unverified |
| `/dev/dri`, `/sys/class/drm` | Absent; `CONFIG_DRM=n` | No native DRM/KMS on stock 4.4 kernel |
| `/sepdc` | `onyx,sepdc` (`okay`), driver `onyx_epdc_fb` | Built with `CONFIG_FB_ONYX_SOFTWARE_EPDC_SDM660_PERF`, `…USE_MIPI_SDM660`, `…TCON_TYPE_LCDIF` (not `TYPE_EBC`) |
| Bridge & PMIC | `tc358762` (`I2C 8-000b`), `max17135` (`I2C 8-0048`), both bound | Toshiba DSI-to-parallel bridge + Maxim E-Ink HV/VCOM regulator (neither is a waveform TCON) |
| Frontlight | `LM3630A` (`I2C 6-0038`) + `white`/`warm` backlight classes | `0..255` raw scale; both `0` during snapshot; ignore anomalous negative `bl_power` readback |

`CONFIG_ONYX_EPDC_DISPLAY_BUF_PIXEL_FORMAT_RGBA=y` (`VERIFIED_DEVICE`) indicates build configuration rather than all scan-out buffer layouts; `FBIOGET_{VSCREENINFO,FSCREENINFO}` were not issued directly. Notice `ES133TT3_2200x1650` compiled in kernel config does not match the active DT (`ED078KH4`).

See [E-Ink Stack](../reverse-engineering/eink-stack.md) and [Mainline Feasibility](https://github.com/KontikiOS/kernel/blob/main/docs/research/mainline-feasibility.md). **Never issue experimental VCOM, HV, GPIO, bridge register, or unverified waveform writes.**
