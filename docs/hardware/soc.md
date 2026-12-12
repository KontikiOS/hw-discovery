# SDM636, Memory & Wireless Hardware

**`VERIFIED_DEVICE`** (`soc.txt`, DT): SoC ID `345` (`0x159`), raw ID `204`, revision `1.0`, platform `MTP`, `platform_version=65536`. Implementer `0x51` (Qualcomm), part `0x801` (CPU `0–3`) and `0x800` (CPU `4–7`), features: `fp asimd evtstrm aes pmull sha1 sha2 crc32` (`atomics` flag absent — compile ARM64 binaries for baseline ARMv8 without `-march=armv8.1-a+lse`).
**`VERIFIED_SOURCE`:** Qualcomm markets these cores as Kryo 260 ([SDM636 specs](https://www.qualcomm.com/products/mobile/snapdragon/smartphones/snapdragon-600-series-mobile-platforms/snapdragon-636-mobile-platform)); the `A53`/`A73`-class split matches Note Air reports rather than explicit ARM MIDR branding across all cores.

| Policy | CPUs | Available Frequencies, MHz (`VERIFIED_DEVICE`) |
|---|---|---|
| `0` | `0–3` | `633.6`, `902.4`, `1113.6`, `1401.6`, `1536`, `1612.8` |
| `4` | `4–7` | `1113.6`, `1401.6`, `1747.2`, `1804.8` |

Governor `interactive` via `msm` cpufreq driver (`conservative`, `ondemand`, `userspace`, `powersave`, `performance` also listed); all 8 CPUs online (`VERIFIED_DEVICE`).

**Memory Map (`VERIFIED_DEVICE`, `dt-targets.txt`, `sample-a.txt`):**
`/memory/reg` declares `0x40000000 + 0x60000000` (`1.5 GiB`) and `0xa0000000 + 0x5e9c0000` (~`1.48 GiB`). `reserved-memory` includes modem `126 MiB`, ADSP `30 MiB`, splash `35 MiB`, removed regions `55 MiB`, PIL MBA `2 MiB`, `pstore` `0.5 MiB`, and two `1 MiB` WLAN regions. The ~`307.54 MiB` difference between DT `/memory/reg` total and Linux `MemTotal` (`INFERRED` arithmetic) reflects carveouts, firmware reservations, and kernel image/data — exact `/proc/iomem` (`Permission denied`) and physical DRAM SKU remain `UNKNOWN`.

**GPU & Wireless (`VERIFIED_DEVICE`):**
- DT includes KGSL (`qcom,kgsl-3d0`), `/sys/class/kgsl/kgsl-3d0` attributes denied to UID 2000.
- WLAN binds via `icnss`; DT includes BT `qca,wcn3990` and kernel `CONFIG_BTFM_SLIM_WCN3990=y`. `hci0` was not present during snapshot; SDIO/SPI showed no BT/WLAN devices. (`CONFIG_BTFM_SLIM` does not prove hardware HCI bus; Note Air uses UART per `COMMUNITY_REPORTED`.) `/vendor/etc/wifi/WCNSS_qcom_cfg.ini` exists; `/vendor/firmware*` contents were restricted. MAC addresses, NVM, and per-unit calibrations were not collected.
