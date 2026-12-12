#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

"""M0: collect an allowlisted snapshot to a new, private host directory."""

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import time


ROOT = Path(__file__).resolve().parents[2]
PROPS = """
ro.product.model ro.product.device ro.product.board ro.product.manufacturer
ro.product.cpu.abilist ro.board.platform ro.hardware ro.build.version.release
ro.build.version.sdk ro.build.version.security_patch ro.build.fingerprint
ro.boot.hardware.revision ro.boot.hwrev ro.boot.hardware.sku ro.boot.bootdevice
ro.boot.verifiedbootstate ro.boot.flash.locked ro.boot.vbmeta.device_state
ro.boot.veritymode ro.boot.avb_version ro.boot.slot_suffix ro.boot.slot
ro.boot.dynamic_partitions ro.boot.force_normal_boot ro.boot.secureboot
ro.build.ab_update ro.virtual_ab.enabled ro.treble.enabled ro.vndk.version
ro.secure ro.debuggable sys.usb.config sys.usb.state
""".split()

# Every other key (including bare tokens) is omitted, with a count.
CMD_SAFE = {
    "androidboot.hardware", "androidboot.bootdevice", "androidboot.boot_devices",
    "androidboot.verifiedbootstate", "androidboot.flash.locked", "androidboot.veritymode",
    "androidboot.vbmeta.device_state", "androidboot.slot_suffix", "androidboot.avb_version",
    "androidboot.baseband", "androidboot.mode", "androidboot.force_normal_boot",
    "rootwait", "ro", "rw", "skip_initramfs", "init", "rootfstype", "console", "earlycon",
    "cgroup_no_v1", "loop.max_part", "firmware_class.path", "memcg",
    "buildvariant", "androidboot.selinux", "selinux", "enforcing", "root",
}

READ_ATTRS = r"""
attrs() { for f in "$@"; do printf '\n[%s]\n' "$f"; cat "$f"; done; }
"""

PROBES = {
    "identity": "uname -a; id; getenforce; for k in "
    + " ".join(PROPS)
    + '; do printf "%s=" "$k"; getprop "$k"; done',
    "soc": READ_ATTRS + """
attrs /sys/devices/soc0/{vendor,machine,family,soc_id,revision,raw_id,raw_version,hw_platform,platform_subtype,platform_subtype_id,platform_version,pmic_model,pmic_die_revision,accessory_chip};
grep -E '^(processor|BogoMIPS|Features|CPU implementer|CPU architecture|CPU variant|CPU part|CPU revision|Hardware)[[:space:]]*:' /proc/cpuinfo
attrs /sys/devices/system/cpu/{possible,present,online,offline}
for p in /sys/devices/system/cpu/cpufreq/policy*; do
 attrs "$p"/{affected_cpus,related_cpus,cpuinfo_min_freq,cpuinfo_max_freq,scaling_min_freq,scaling_max_freq,scaling_cur_freq,scaling_available_frequencies,scaling_available_governors,scaling_governor,scaling_driver}
done
attrs /sys/class/kgsl/kgsl-3d0/{gpu_model,gpuclk,max_gpuclk,gpu_available_frequencies}
""",
    "storage": READ_ATTRS + """
ls -l /dev/block/by-name; ls /dev/block/mapper; ls /sys/block
attrs /proc/partitions /sys/block/mmcblk0/{size,queue/logical_block_size,queue/physical_block_size,removable,device/type,device/name,device/manfid,device/oemid,device/hwrev,device/fwrev}
for p in /sys/block/mmcblk0/mmcblk0p* /sys/block/mmcblk0boot* /sys/block/mmcblk0rpmb; do
 [ -e "$p" ] && attrs "$p"/{start,size}
done
awk '$2 == "/" || $2 ~ /^\\/(system|vendor|product|odm|cache|firmware|vendor\\/firmware_mnt|sys\\/fs\\/cgroup|dev\\/(cpuctl|cpuset|memcg|stune|blkio)|config)$/ {print $1,$2,$3}' /proc/mounts
ls -l /dev/block/by-name/{boot,recovery,dtbo,vbmeta,system,vendor,super}
for n in boot recovery dtbo vbmeta; do
 p="/dev/block/by-name/$n"; [ -e "$p" ] || continue
 # Open only, without returning any bytes from a partition.
 ( : < "$p" ) && printf '%s: open for reading permitted\\n' "$p"
done
""",
    "kernel": READ_ATTRS + """
attrs /proc/{modules,filesystems,cgroups,fb} /sys/kernel/seccomp/actions_avail
ls -l /proc/config.gz /proc/iomem /sys/firmware/fdt /sys/kernel/debug/wakeup_sources
for p in /proc/iomem /sys/firmware/fdt /sys/kernel/debug/wakeup_sources; do
 ( : < "$p" ) && printf '%s: open for reading permitted\\n' "$p"
done
ls /proc/self/ns; ls /sys/fs/cgroup /dev/{cpuctl,cpuset,memcg,stune,blkio}
ls /sys/bus/platform/{devices,drivers}
ls /sys/bus/{i2c,spi,spmi,sdio,usb,mmc,pci}/drivers
""",
    "dt-compatible": r"""
cd /sys/firmware/devicetree/base || exit 1
# grep -a preserves all NUL-separated compatible strings for host-side decoding.
find . -type f -name compatible | sort | xargs grep -aH ''
""",
    "dt-targets": r"""
cd /sys/firmware/devicetree/base || exit 1
for p in model name; do printf '%s: ' "$p"; tr '\000' ' ' < "$p"; printf '\n'; done
find . -type d | grep -Ei 'eink|epdc|hall|tc358|max171|lm363|wacom|fts|focal|kgsl|battery|wlan|cnss|dwc3|bt_wcn|msm_dsi|reserved-memory|memory@' | sort |
while IFS= read -r d; do printf '\n[%s]\n' "$d"; ls "$d"; done
find ./chosen -maxdepth 1 -type f | sort
for p in ./memory/reg ./memory/linux,usable-memory ./qcom,{msm-id,board-id,pmic-id} \
 ./chosen/linux,initrd-{start,end} ./reserved-memory/*/reg ./sepdc/* ./eink-timings/*; do
 [ -f "$p" ] || continue
 case "$p" in *eink*|*sepdc*) case "${p##*/}" in
 *timing*|*clk*|*res*|*mode*|*width*|*height*|*panel*|compatible|status|reg|*sync*|*margin*|density|frame_rate) ;;
 *) continue;; esac;; esac
 printf '\n[%s]\n' "$p"; od -An -v -tx1 "$p"
done
""",
    "display": READ_ATTRS + """
ls -l /dev/graphics /dev/dri /dev | grep -Ei '(^/|^ls:|^total|fb[0-9]|epdc|eink|kgsl|/dev/dri)'
ls /sys/class/graphics /sys/class/drm; ls -l /sys/class/graphics/fb*/device
for p in /sys/class/graphics/fb*; do
 ls "$p"; attrs "$p"/{name,virtual_size,bits_per_pixel,stride,mode,modes,rotate,msm_fb_type,msm_fb_panel_info}
done
for d in /sys/bus/{i2c,spi,spmi,sdio}/devices/*; do
 [ -e "$d" ] || continue
 printf '\\n%s driver=%s of=%s\\n' "$d" "$(readlink "$d/driver")" "$(readlink "$d/of_node")"
 [ ! -f "$d/name" ] || cat "$d/name"
done
""",
    "input": READ_ATTRS + """
ls -l /dev/input
# Capability query only; Android getevent -p exits, never streams input.
getevent -lp
for p in /sys/class/input/input*; do
 printf '\\n%s physical=%s\\n' "$p" "$(readlink -f "$p")"
 attrs "$p"/{name,capabilities/ev,capabilities/key,capabilities/sw,capabilities/abs,device/power/wakeup}
done
""",
    "power": READ_ATTRS + """
ls /sys/power /sys/class/{backlight,leds,power_supply,wakeup,udc,extcon,remoteproc}
attrs /sys/power/{state,mem_sleep,autosleep,pm_async,system_sleep,wakeup_count}
attrs /sys/devices/system/cpu/cpuidle/{current_driver,current_governor,current_governor_ro,available_governors}
for p in /sys/devices/system/cpu/cpu{0,4}/cpuidle/state*; do
 attrs "$p"/{name,desc,latency,residency,disable,usage,time}
done
for p in /sys/class/backlight/*; do
 printf '\\n%s physical=%s\\n' "$p" "$(readlink -f "$p")"
 attrs "$p"/{type,max_brightness,brightness,actual_brightness,bl_power}
done
for p in /sys/class/power_supply/{battery,bms}; do
 attrs "$p"/{type,technology,capacity,voltage_now,current_now,temp,charge_full,charge_full_design,cycle_count,status,health}
done
for p in /sys/class/udc/*; do
 attrs "$p"/{function,state,current_speed,maximum_speed,device/power/runtime_status}
done
for p in /sys/bus/platform/devices/*; do
 case "${p##*/}" in *hall*|*eink*|*epdc*|*suspend*|*wifi*|*wlan*|*cnss*|*dwc3*|*kgsl*)
 attrs "$p"/power/{wakeup,control,runtime_status,runtime_enabled};; esac
done
# Do not log wakelock names: applications may choose arbitrary tags.
for p in /sys/power/{wake_lock,wake_unlock}; do
 printf '\\n[%s token count only]\\n' "$p"
 cat "$p" | wc -w
done
""",
    "android": r"""
printf '\n[system/native processes by NAME, no cmdlines]\n'
ps -A -o NAME | awk '/^(init|ueventd|adbd|servicemanager|hwservicemanager|vndservicemanager|surfaceflinger|system_server|logd|lmkd|netd|vold|zygote(64)?|healthd|suspend|sensors|rmt_storage|tftp_server|thermal-engine|poweroff|ueventd|wificond|wpa_supplicant|hostapd|mdss|epdc|eink|android\.hardware\.|vendor\.|qti\.|\/vendor\/bin\/)/ { print }'
printf '\n[Binder (only system descriptor namespaces)]\n'
service list | awk '/\[(android\.|com\.android\.|com\.onyx\.|vendor\.|com\.qualcomm\.|com\.qti\.)/ || /(^Found|[Ee][Pp][Dd]|[Ee][Ii][Nn][Kk])/'
printf '\n[HIDL, only interface identifiers]\n'
lshal list -i
printf '\n[System trees; names only]\n'
ls -p /vendor/{bin,bin/hw,lib/hw,lib64/hw,lib64,firmware,firmware_mnt,firmware_mnt/image,etc/init,etc/vintf,etc/vintf/manifest,etc/selinux,lib/modules} /system/{bin/hw,framework,lib64,etc/init,etc/selinux,priv-app,app} /odm/{etc/vintf,etc/init,etc/selinux} /lib/firmware
printf '\n[Init rc locations]\n'
ls -l /init*.rc /system/etc/init/hw/*.rc /vendor/etc/init/hw/*.rc
printf '\n[SELinux policy readability]\n'
ls -l /sys/fs/selinux/policy /vendor/etc/selinux/precompiled_sepolicy /sepolicy
for p in /sys/fs/selinux/policy /vendor/etc/selinux/precompiled_sepolicy; do
 ( : < "$p" ) && printf '%s: open for reading permitted\n' "$p"
done
""",
    "firmware-metadata": r"""
ls -d /sys/module/{wlan,cnss*,qca*,bt*,sepdc*,epdc*,ntx*}
ls -l /vendor/etc/{firmware,wifi,bluetooth} /vendor/firmware/wlan /vendor/firmware_mnt/image/wlanmdsp.mbn
for p in /sys/class/net/wlan0/device /sys/class/bluetooth/hci0/device; do
 printf '%s -> %s\n' "$p" "$(readlink -f "$p")"
done
""",
    "display-endpoints": """
ls -ld /dev/onyx /dev/onyx/epdc-listener /system/etc/firmware /onyxconfig /vendor/firmware
ls /sys/power/system_sleep
""",
    "waveform-metadata": """
# Kernel literal paths only; do not enumerate /onyxconfig or copy calibration.
ls -ld /onyxconfig/waveform /onyxconfig/waveform/eink_waveform.wbf \\
 /sys/class/graphics/fb0/waveform_version /sys/bus/platform/devices/sepdc/waveform_version
""",
    "waveform-stock-paths": """
ls -ld /waveform /waveform/eink_waveform.wbf /onyxconfig/waveform/waveform.wbf \\
 /vendor/waveform/eink_waveform.wbf /vendor/firmware/eink_waveform.wbf
# OTA disassembly: waveform_version_read just returns a constant string.
cat /sys/bus/platform/devices/sepdc/waveform_version
grep -h '^firmware_directories ' /ueventd.rc /system/etc/ueventd.rc /vendor/ueventd.rc /vendor/etc/ueventd.rc
""",
    "display-thermal-dt": r"""
cd /sys/firmware/devicetree/base || exit 1
for p in ./epdc-thermal-zones/thermal-zones-{0,1}/{type,factor}; do
 printf '\n[%s]\n' "$p"; od -An -v -tx1 "$p"
done
""",
    "supplement": READ_ATTRS + """
printf '\\n[Verified mount points via /proc/mounts: no user paths]\\n'
awk '$2 == "/" || $2 ~ /^\\/(system|vendor|product|odm|cache|firmware|vendor\\/firmware_mnt|sys\\/fs\\/cgroup|dev\\/(cpuctl|cpuset|memcg|stune|blkio)|config)$/ {print $1,$2,$3}' /proc/mounts
printf '\\n[Battery service only, fixed field names]\\n'
dumpsys battery | grep -E '^ *([Aa][Cc] powered|USB powered|Wireless powered|status|health|present|level|scale|voltage|temperature|technology|Charge counter|Max charging current|Max charging voltage):'
printf '\\n[Stock LUT names only, system areas]\\n'
ls -ld /system/waveform /system/waveform/eink_waveform.wbf /vendor/waveform /vendor/etc/waveform
ls -l /system/waveform
printf '\\n[Driver binding]\\n'
for k in /sys/class/graphics/fb* /sys/class/power_supply/{battery,bms} /sys/class/udc/* /sys/bus/platform/devices/*; do
 case "$k" in */fb[0-9]|*/battery|*/bms|*hall*|*sepdc*|*mdss*|*dwc3*|*icnss*|*smb*|*wcn*|*fg*)
 printf '%s physical=%s driver=%s of=%s\\n' "$k" "$(readlink -f "$k")" "$(readlink "$k/driver")" "$(readlink "$k/of_node")";; esac
done
printf '\\n[DT display mode properties as hex]\\n'
cd /sys/firmware/devicetree/base || exit 1
for p in ./eink-timings/* ./epdc-thermal-zones/* ./soc/onyx_hall/{compatible,status,linux,code,wakeup-source} ./bt_wcn3990/{compatible,status} ./soc/qcom,icnss@18800000/{compatible,status}; do
 [ -f "$p" ] && { printf '\\n[%s]\\n' "$p"; od -An -v -tx1 "$p"; }
done
""",
    "sample": r"""
printf '\n[/proc/uptime]\n'; cat /proc/uptime
printf '\n[/proc/stat CPU]\n'; grep -E '^cpu[0-9]* ' /proc/stat
printf '\n[/proc/meminfo]\n'; cat /proc/meminfo
""",
}

FILES = """
/proc/config.gz
/system/framework/framework.jar
/system/framework/services.jar
/system/framework/boot-framework.vdex
/system/framework/oat/arm64/services.vdex
/system/app/kreader2-release/kreader2-release.apk
/system/priv-app/OnyxOtaService/OnyxOtaService.apk
/system/lib64/libonyx_epd_listener.so
/system/lib64/libonyx_neo_dither.so
/system/lib64/libsurfaceflinger.so
/system/lib64/libandroid_runtime.so
/system/lib64/libgui.so
/vendor/lib64/hw/hwcomposer.sdm660.so
/vendor/lib64/hw/gralloc.sdm660.so
/vendor/lib64/hw/lights.sdm660.so
/vendor/lib64/hw/power.qcom.so
/vendor/lib64/hw/android.hardware.bluetooth@1.0-impl-qti.so
/vendor/lib64/libbluetooth_qti.so
/vendor/lib64/libqdutils.so
/vendor/lib64/libsdmcore.so
/vendor/etc/vintf/manifest.xml
/vendor/etc/vintf/compatibility_matrix.xml
/vendor/etc/init/hw/init.qcom.rc
/vendor/etc/init/hw/init.qcom.usb.rc
/vendor/etc/init/android.hardware.graphics.composer@2.1-service.rc
/vendor/etc/init/android.hardware.power@1.0-service.rc
/vendor/etc/init/android.hardware.bluetooth@1.0-service-qti.rc
/vendor/etc/fstab.qcom
/vendor/etc/init/hw/init.onyx.rc
/system/waveform/eink_waveform.wbf
/waveform/eink_waveform.wbf
""".split()


def sanitize_cmdline(data):
    cleaned = []
    omitted = 0
    for token in data.decode("utf-8", "replace").split():
        key, _, value = token.partition("=")
        if key not in CMD_SAFE:
            omitted += 1
        elif not re.fullmatch(r"[a-zA-Z0-9_.,:/@+-]*", value) or (
            key == "root" and value and not re.fullmatch(r"/dev/[\w./-]+|/dev/ram\d*", value)
        ) or re.search(r"(?i)\b[0-9a-f]{12,}\b", value):
            cleaned.append(key + "=[REDACTED]")
        else:
            cleaned.append(token)
    return ("\n".join(cleaned) + f"\n[omitted non-allowlisted tokens: {omitted}]\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts/raw" / stamp)
    parser.add_argument("--adb", default="adb", help="path to the host adb executable")
    parser.add_argument("--files", action="store_true", help="also copy fixed system files; no app data")
    parser.add_argument("--probe", action="append", choices=[*PROBES, "cmdline"],
                        help="run only the named probes plus identity; repeatable")
    parser.add_argument("--file", action="append", choices=FILES,
                        help="copy only these allowlisted files; repeatable")
    args = parser.parse_args()
    os.umask(0o077)
    state = subprocess.run([args.adb, "get-state"], capture_output=True, timeout=10)
    if state.returncode or state.stdout.strip() != b"device":
        parser.exit(1, "ADB: connect exactly one authorized, online device (no identifier logged).\n")
    args.out.mkdir(parents=True, exist_ok=False)
    journal = args.out / "commands.jsonl"

    def run(name, remote, *, binary=False, transform=None, output=None):
        argv = [args.adb, "exec-out" if binary else "shell", remote]
        start = time.monotonic()
        try:
            result = subprocess.run(argv, capture_output=True, timeout=45)
            code, stdout, stderr = result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired as e:
            code, stdout, stderr = 124, e.stdout or b"", e.stderr or b""
            stderr += b"\nHost timeout after 45 seconds\n"
        # ADB host errors may include a transport identifier.
        scrub = rb"(?i)((?:device|serial)\s+)[\"'][^\"'\r\n]+[\"']"
        stderr = re.sub(scrub, rb"\1[REDACTED]", stderr)
        dest = args.out / (output or f"{name}.txt")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if binary:
            # exec-out has no remote exit-status channel and may merge errors into stdout.
            text = dest.suffix in {".rc", ".xml", ".qcom"}
            recognized = (stdout.lstrip().startswith((b"<?xml", b"<!--", b"<manifest",
                          b"<compatibility-matrix", b"#", b"on ", b"service ")) if text
                          else stdout.startswith((b"\x1f\x8b", b"PK\x03\x04", b"\x7fELF", b"vdex")))
            # WBF is allowlisted by exact path; it has no universal ZIP/ELF-like magic.
            if dest.suffix == ".wbf":
                recognized = len(stdout) > 1024 and b"\0" in stdout
            if code == 0 and recognized:
                dest.write_bytes(stdout)
            else:
                # Never save an unexpected binary as a diagnostic.
                diag = stdout if len(stdout) < 1024 and all(b in (9, 10, 13) or 32 <= b < 127 for b in stdout) else b"[unexpected content omitted]"
                stderr += b"\nNo recognized signature; possible remote read failure:\n" + diag
        else:
            dest.write_bytes(transform(stdout) if transform else stdout)
        if stderr:
            (args.out / f"{name}.stderr").write_bytes(stderr)
        with journal.open("a", encoding="utf-8") as log:
            log.write(json.dumps({"name": name, "argv": argv, "exit": code,
                                  "seconds": round(time.monotonic() - start, 3),
                                  "output": str(dest.relative_to(args.out)) if dest.exists() else None,
                                  "stderr": bool(stderr), "transformed": bool(transform)}) + "\n")

    run("identity", PROBES["identity"])
    if not re.search(rb"(?m)^uid=2000\(shell\)", (args.out / "identity.txt").read_bytes()):
        parser.exit(1, "Refusing to collect: transport does not run as Android shell UID 2000.\n")
    default_probes = ["sample", "cmdline", *[k for k in PROBES if k not in ("sample", "identity")]]
    selected = args.probe or ([] if args.file else default_probes)
    for key in dict.fromkeys(selected):
        if key == "sample":
            run("sample-a", PROBES["sample"])
            time.sleep(2)
            run("sample-b", PROBES["sample"])
        elif key == "cmdline":
            run("cmdline", "cat /proc/cmdline", transform=sanitize_cmdline)
        elif key == "dt-compatible":
            run(key, PROBES[key], transform=lambda data: data.replace(b"\0", b" "))
        elif key != "identity":
            run(key, PROBES[key])
    chosen_files = args.file or (FILES if args.files else [] if args.probe else FILES[:1])
    for path in dict.fromkeys(chosen_files):
        run(f"file-{FILES.index(path):02d}", "cat " + shlex.quote(path), binary=True, output="files/" + path.lstrip("/"))
    print(args.out)


if __name__ == "__main__":
    main()
