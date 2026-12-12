# Input: Touchscreen, Buttons & Cover Sensor

**`VERIFIED_DEVICE`** (`input.txt`, `display.txt`, DT): Node `focaltech,fts` on `c178000.i2c` address `0x08`, bound to `fts_ts`; `event1` reports multitouch capabilities via `getevent -lp` (read-only capability ioctl only; event streams were not opened). Always match input devices via udev/OF parent and capabilities rather than volatile `eventN` indices.

**`VERIFIED_DEVICE`:** Enumerated input nodes: `qpnp_pon`, `fts_ts`, `hbtp_vm`, `sf-keys`, `onyx-hall`, `gpio-keys`, and two `sdm660-snd-card-skush` jack/button nodes. Device Tree also registers `wacom_i2c` (`I2C 6-0009`) with **no driver bound**; DT node presence does not mean a Wacom digitizer is installed. `UNKNOWN`: exact FocalTech IC SKU, touch firmware dependency, suspend/resume behavior, and display coordinate transform.

**`VERIFIED_DEVICE` (Hall Cover Sensor):** `onyx-hall` exposes key events only (`capabilities/sw=0`; possible codes `KEY_LEFTALT`, `KEY_POWER`, `KEY_WAKEUP`) with `power/wakeup=enabled`. `UNKNOWN`: exact open/close key mappings, duplicate-event suppression, and wake behavior across sleep states. Do not assume `EV_SW`/`SW_LID` on the stock kernel; verify GPIO, polarity, and debounce in DT before enabling mainline support.
