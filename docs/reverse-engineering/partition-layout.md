# eMMC Partition Layout (LUN 0, User Data Area)

**`VERIFIED_DEVICE`** (M0 `/dev/block/by-name` + sysfs `start`/`size`, cross-verified byte-for-byte against live EDL primary/backup GPT and historical `rawprogram0.xml` in [`KontikiOS/edl-discovery`](https://github.com/KontikiOS/edl-discovery)):
Sector size `512` B; `48` unsuffixed partitions (A-only, non-dynamic layout — no `super`, `dtbo`, `vendor_boot`, or `_a`/`_b` slots). User area ends at `LBA 61,071,359` (`31,268,536,320` B); last partition (`userdata`) ends at `LBA 61,071,326` ahead of the 33-sector backup GPT (`61,071,327..61,071,359`).

| # | Partition | Start LBA | Sectors (512 B) |
|--:|---|--:|--:|
| 1 | `xbl` | `131072` | `7168` |
| 2 | `xblbak` | `138240` | `7168` |
| 3 | `tz` | `145408` | `8192` |
| 4 | `rpm` | `153600` | `1024` |
| 5 | `hyp` | `154624` | `1024` |
| 6 | `pmic` | `155648` | `1024` |
| 7 | `fsg` | `156672` | `4096` |
| 8 | `boot` | `262144` | `131072` |
| 9 | `recovery` | `393216` | `131072` |
| 10 | `system` | `524288` | `6291456` |
| 11 | `vendor` | `6815744` | `1638400` |
| 12 | `cache` | `8519680` | `524288` |
| 13 | `keymaster` | `9043968` | `2048` |
| 14 | `cmnlib` | `9046016` | `2048` |
| 15 | `cmnlib64` | `9048064` | `2048` |
| 16 | `mdtpsecapp` | `9050112` | `8192` |
| 17 | `mdtp` | `9058304` | `65536` |
| 18 | `modem` | `9123840` | `225280` |
| 19 | `dsp` | `9349120` | `32768` |
| 20 | `abl` | `9381888` | `2048` |
| 21 | `dip` | `9383936` | `2048` |
| 22 | `devinfo` | `9385984` | `8` |
| 23 | `apdp` | `9385992` | `512` |
| 24 | `msadp` | `9386504` | `512` |
| 25 | `dpo` | `9387016` | `2` |
| 26 | `splash` | `9387024` | `66848` |
| 27 | `limits` | `9453872` | `8` |
| 28 | `toolsfv` | `9453880` | `2048` |
| 29 | `logfs` | `9568256` | `16384` |
| 30 | `ddr` | `9699328` | `2048` |
| 31 | `sec` | `9701376` | `32` |
| 32 | `bluetooth` | `9701408` | `2048` |
| 33 | `fsc` | `9830400` | `2` |
| 34 | `ssd` | `9830408` | `16` |
| 35 | `modemst1` | `9830424` | `4096` |
| 36 | `modemst2` | `9834520` | `4096` |
| 37 | `persist` | `9838616` | `65536` |
| 38 | `misc` | `9904152` | `2048` |
| 39 | `keystore` | `9906200` | `1024` |
| 40 | `devcfg` | `9907224` | `2048` |
| 41 | `frp` | `9909272` | `1024` |
| 42 | `logdump` | `9910296` | `131072` |
| 43 | `sti` | `10041368` | `4096` |
| 44 | `storsec` | `10092544` | `256` |
| 45 | `rawdump` | `10223616` | `262144` |
| 46 | `vbmeta` | `10485760` | `128` |
| 47 | `onyxconfig` | `10616832` | `65536` |
| 48 | `userdata` | `10682368` | `50388959` |

> [!CAUTION]
> Never treat unallocated LBA gaps between partitions as free writable space. Always exclude unit-specific partitions (`onyxconfig`, `persist`, `modemst*`, `fsg`/`fsc`, `ddr`, `keystore`, `frp`, `userdata`) from portable images.
