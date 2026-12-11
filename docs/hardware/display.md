# Дисплей и фронтальная подсветка

**VERIFIED_DEVICE** (`supplement.txt`, `display.txt`, `kernel.config`):
`/eink-timings/panel_name=ED078KH4`, `xres=1872`, `yres=1404`, `frame_rate=90`,
`sdclk-frequency=40000000`, `panel_width=16`, `density=240`, `kernel_init_mode_disable=1`.
Горизонтальные поля left/right 10/70, вертикальные upper/lower 4/14, hsync/vsync
15/1. Поля DT не равны измеренным оптическому PPI, скорости листания или сигнальному
режиму DSI; точный парт-номер наклейки и ревизия матрицы **UNKNOWN**.
Производитель указывает 7,8″, 300 ppi (**VERIFIED_SOURCE**: [спецификация](https://onyxboox.com/boox_kontiki2)).

| Объект | **VERIFIED_DEVICE** | Интерпретация |
|---|---|---|
| `fb0` `(29,0)` | 1872×2808 virtual, 32 bpp, stride 7552 B, rotate 0 | **INFERRED**: 2×1404 строки, 64 B padding на строку относительно 1872×4; не предполагать channels/offset без ABI. |
| `fb1` `(29,1)` | 640×960 virtual, 32 bpp, stride 2560 B | **INFERRED**: вспомогательный MDSS/writeback; идентичность роли не проверена. |
| `/dev/dri`, `/sys/class/drm` | отсутствуют; `CONFIG_DRM` отключён | Native DRM/KMS на заводском ядре нет. |
| `/sepdc` | `onyx,sepdc`, okay, driver `onyx_epdc_fb` | `CONFIG_FB_ONYX_SOFTWARE_EPDC_SDM660_PERF`, `…USE_MIPI_SDM660`, `…TCON_TYPE_LCDIF`; не `…TYPE_EBC`. |
| Bridge / питание | `tc358762` I²C `8-000b`, `max17135` I²C `8-0048`, оба привязаны | TC358762 — bridge, MAX17135 — power/VCOM, не waveform TCON. |
| Light | LM3630A + классы `white`/`warm` | `raw`, 0…255, обе яркости 0 при срезе; аномальный отрицательный `bl_power` не интерпретировать. |

`CONFIG_ONYX_EPDC_DISPLAY_BUF_PIXEL_FORMAT_RGBA=y` (**VERIFIED_DEVICE**) описывает
опцию сборки EPDC, не доказательство layout всех scan-out буферов;
`FBIOGET_{VSCREENINFO,FSCREENINFO}` не выполнялись. Имя fb и panel info
нечитабельны. `ES133TT3_2200x1650` в общей конфигурации не соответствует живому
DT и не является моделью установленного дисплея.

См. [E-Ink stack](../reverse-engineering/eink-stack.md) и ограничения по
[mainline](../research/mainline-feasibility.md). Не трогать VCOM, HV, GPIO,
регистры моста и неизвестные waveform даже «для проверки».
