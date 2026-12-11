# Ввод: сенсор, кнопки и обложка

**VERIFIED_DEVICE** (`input.txt`, `display.txt`, DT): узел `focaltech,fts` под
`c178000.i2c`, адрес `0x08`, драйвер `fts_ts`, `event1` сообщает multitouch.
Использовался `getevent -lp` (только ioctl чтения возможностей evdev;
поток событий не открывался). Имена `eventN` нестабильны; обнаруживать по
udev/OF parent и capability, а не по номеру.

**VERIFIED_DEVICE**: `qpnp_pon`, `fts_ts`, `hbtp_vm`, `sf-keys`, `onyx-hall`,
`gpio-keys`, два события `sdm660-snd-card-skush`. Зарегистрирован `wacom_i2c`
I²C 6‑0009 без драйвера; наличие узла не означает наличие цифрового пера.
**UNKNOWN**: точная модель FocalTech, требования к прошивке сенсора, поведение
после suspend, ориентация/преобразование в координаты экрана.

**VERIFIED_DEVICE**: Hall имеет только key events; sysfs `capabilities/sw=0`,
возможны `KEY_LEFTALT`, `KEY_POWER`, `KEY_WAKEUP`, а `power/wakeup=enabled`.
**UNKNOWN**: какой код на открытие/закрытие, подавление дублей,
пробуждение из разных энергосостояний. Не заменять Hall на `SW_LID` в описании
заводского ядра: мост в userspace или поправка драйвера должны опираться
на будущие наблюдения. Для mainline проверить GPIO, polarity и debounce по DT.
