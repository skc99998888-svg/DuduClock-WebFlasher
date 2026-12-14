#!/usr/bin/env python3
"""拼 4 MB 整机 full.bin（和 esptool merge-bin 产物逐字节一致的分区布局）。

布局（总长 0x3F0000 = 4,128,768 B，空隙填 0xFF）：
  0x000000  bootloader.bin
  0x008000  partitions.bin
  0x00E000  boot_app0.bin
  0x010000  app.bin（firmware.bin）
  0x310000  主题 SPIFFS 镜像（JiachuangWeather_主题SPIFFS_20261211.bin）

⚠️ full.bin 只能用于 0x0 整机烧录 / 出厂；日常升级请只烧 app 到 0x10000，
绝不擦 flash、绝不烧 full.bin（会丢 WiFi 配网和用户设置）。

用法：
  python -I tools/make_full_image.py --app ... --bootloader ... --partitions ... \
      --spiffs ... --out xxx_full.bin
"""
import argparse
import hashlib
import os
import sys

TOTAL = 0x3F0000
BOOT_APP0 = r"C:/Users/skc99/.platformio/packages/framework-arduinoespressif32/tools/partitions/boot_app0.bin"
LAYOUT = [
    ("bootloader", 0x000000, 0x8000),
    ("partitions", 0x008000, 0x10000),
    ("boot_app0", 0x00E000, 0x10000),
    ("app", 0x010000, 0x310000),
    ("spiffs", 0x310000, TOTAL),
]


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True)
    ap.add_argument("--bootloader", required=True)
    ap.add_argument("--partitions", required=True)
    ap.add_argument("--boot-app0", default=BOOT_APP0)
    ap.add_argument("--spiffs", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    files = {
        "bootloader": args.bootloader,
        "partitions": args.partitions,
        "boot_app0": args.boot_app0,
        "app": args.app,
        "spiffs": args.spiffs,
    }
    buf = bytearray(b"\xFF" * TOTAL)
    for name, off, end in LAYOUT:
        p = files[name]
        data = open(p, "rb").read()
        if off + len(data) > end:
            print(f"{name} ({len(data)} B) 超出区域 0x{off:x}..0x{end:x}")
            return 1
        buf[off : off + len(data)] = data
        print(f"{name:10s} @ 0x{off:06x}  {len(data):>8d} B  sha256 {sha(p)[:16]}…")
    if os.path.exists(args.out):
        print(f"输出文件已存在，拒绝覆盖（归档只增不改）: {args.out}")
        return 1
    with open(args.out, "wb") as f:
        f.write(buf)
    print(f"wrote {args.out}  {len(buf)} B  sha256 {sha(args.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
