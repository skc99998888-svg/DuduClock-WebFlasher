#!/usr/bin/env python3
"""把四个变体的最新 app 固件发布到站点目录（只更新 site/ 下的文件，不负责上传）。

用法（在 D:/projects/DuduClock_WebFlasher 下）：

    python -I tools/publish_site.py --version 2026.12.14 --note "修复每小时重启"

做的事：
  1. 从构建目录取 4 个 firmware.bin（有灯效/无灯效 × 默认接线/图片接线）
  2. 校验：ESP 镜像魔数 0xE9、大小不超过 app 分区（0x300000）
  3. 复制为 site/firmware/<变体>/app.bin，生成 manifest.json
     - 只写 app 到 0x10000（part offset = 65536）
     - new_install_prompt_erase = true：弹「Erase device」页且复选框默认不勾，
       用户不勾直接下一步就不会擦除（默认 false 会整片擦除，绝对不能用）
     - new_install_improv_wait_time = 0：固件没有 Improv，别让页面空等 10 秒
  4. 写 site/releases.json 供页面显示版本号/大小/sha256

本脚本不碰 firmware/ 历史归档目录，也不上传到任何托管平台（上传见 docs/deploy.md）。
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import sys

APP_OFFSET = 0x10000
APP_PART_SIZE = 0x300000

DEFAULT_LAMP_BUILD = r"C:/Users/skc99/Documents/Codex/2026-07-02/d-js-y-duduclock-2-2/work/pio-build-duduclock-2-2"
DEFAULT_NOLAMP_BUILD = r"D:/projects/pio-build-dudu-nolamp-20261121"

VARIANTS = [
    ("lamp-default", "有灯效·默认接线", "嘉创工坊天气时钟（有灯效·默认接线）", "lamp", "airm2m_core_esp32c3"),
    ("lamp-imgwire", "有灯效·图片接线", "嘉创工坊天气时钟（有灯效·图片接线）", "lamp", "airm2m_core_esp32c3_imgwire"),
    ("nolamp-default", "无灯效·默认接线", "嘉创工坊天气时钟（无灯效·默认接线）", "nolamp", "airm2m_core_esp32c3"),
    ("nolamp-imgwire", "无灯效·图片接线", "嘉创工坊天气时钟（无灯效·图片接线）", "nolamp", "airm2m_core_esp32c3_imgwire"),
]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", required=True, help="版本号，例如 2026.12.14")
    ap.add_argument("--date", default=datetime.date.today().isoformat(), help="发布日期 YYYY-MM-DD，默认今天")
    ap.add_argument("--note", default="", help="更新说明（显示在页面顶部）")
    ap.add_argument("--site", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site"))
    ap.add_argument("--lamp-build", default=DEFAULT_LAMP_BUILD)
    ap.add_argument("--nolamp-build", default=DEFAULT_NOLAMP_BUILD)
    args = ap.parse_args()

    site = os.path.abspath(args.site)
    builds = {"lamp": args.lamp_build, "nolamp": args.nolamp_build}

    release = {
        "version": args.version,
        "date": args.date,
        "note": args.note,
        "app_offset": APP_OFFSET,
        "variants": [],
    }

    errors = []
    staged = []
    for key, label, manifest_name, proj, env in VARIANTS:
        src = os.path.join(builds[proj], env, "firmware.bin")
        if not os.path.isfile(src):
            errors.append(f"[{key}] 找不到构建产物: {src}")
            continue
        with open(src, "rb") as f:
            head = f.read(1)
        if not head or head[0] != 0xE9:
            errors.append(f"[{key}] 不是 ESP 镜像（首字节不是 0xE9）: {src}")
            continue
        size = os.path.getsize(src)
        if size > APP_PART_SIZE:
            errors.append(f"[{key}] app {size} B 超过 app 分区 {APP_PART_SIZE} B")
            continue
        sha = sha256_file(src)
        staged.append((key, label, manifest_name, src, size, sha))

    if errors:
        print("发布中止：")
        for e in errors:
            print("  -", e)
        return 1

    for key, label, manifest_name, src, size, sha in staged:
        out_dir = os.path.join(site, "firmware", key)
        os.makedirs(out_dir, exist_ok=True)
        dst = os.path.join(out_dir, "app.bin")
        shutil.copyfile(src, dst)
        if sha256_file(dst) != sha:
            print(f"[{key}] 复制后 sha 不一致")
            return 1
        manifest = {
            "name": manifest_name,
            "version": args.version,
            "new_install_prompt_erase": True,
            "new_install_improv_wait_time": 0,
            "builds": [
                {
                    "chipFamily": "ESP32-C3",
                    "parts": [{"path": "app.bin", "offset": APP_OFFSET}],
                }
            ],
        }
        with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
            f.write("\n")
        release["variants"].append(
            {
                "key": key,
                "label": label,
                "size": size,
                "sha256": sha,
                "manifest": f"firmware/{key}/manifest.json",
                "file": f"firmware/{key}/app.bin",
            }
        )
        print(f"{key:15s} {size:>9d} B  {sha}  <- {src}")

    with open(os.path.join(site, "releases.json"), "w", encoding="utf-8") as f:
        json.dump(release, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"\n已发布到 {site}")
    print(f"版本 {args.version}  {args.date}  {args.note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
