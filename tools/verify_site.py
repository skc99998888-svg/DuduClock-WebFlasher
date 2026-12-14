#!/usr/bin/env python3
"""上线前自检 site/：manifest 关键字段、app 偏移/大小/魔数、sha256、禁止出现 full.bin。

用法： python -I tools/verify_site.py
"""
import hashlib
import json
import os
import sys

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
SITE = os.path.abspath(SITE)
KEYS = ["lamp-default", "lamp-imgwire", "nolamp-default", "nolamp-imgwire"]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    errs = []
    rel_path = os.path.join(SITE, "releases.json")
    if not os.path.isfile(rel_path):
        print("缺少 releases.json，先跑 publish_site.py")
        return 1
    rel = json.load(open(rel_path, encoding="utf-8"))
    variants = {v["key"]: v for v in rel.get("variants", [])}
    for k in KEYS:
        if k not in variants:
            errs.append(f"releases.json 缺少变体 {k}")
            continue
        v = variants[k]
        mdir = os.path.join(SITE, "firmware", k)
        mp = os.path.join(mdir, "manifest.json")
        ap = os.path.join(mdir, "app.bin")
        if not os.path.isfile(mp) or not os.path.isfile(ap):
            errs.append(f"[{k}] manifest.json 或 app.bin 缺失")
            continue
        m = json.load(open(mp, encoding="utf-8"))
        if m.get("new_install_prompt_erase") is not True:
            errs.append(f"[{k}] new_install_prompt_erase 必须为 true（否则默认整片擦除）")
        if m.get("new_install_improv_wait_time") != 0:
            errs.append(f"[{k}] new_install_improv_wait_time 应为 0")
        builds = m.get("builds") or []
        if len(builds) != 1 or builds[0].get("chipFamily") != "ESP32-C3":
            errs.append(f"[{k}] builds 应只有 1 个 ESP32-C3 项")
            continue
        parts = builds[0].get("parts") or []
        if len(parts) != 1 or parts[0].get("offset") != 65536 or parts[0].get("path") != "app.bin":
            errs.append(f"[{k}] parts 应只有 app.bin @ 65536（0x10000）")
        data = open(ap, "rb").read()
        if not data or data[0] != 0xE9:
            errs.append(f"[{k}] app.bin 魔数不对")
        if len(data) > 0x300000:
            errs.append(f"[{k}] app.bin 超出 3 MB 分区")
        s = sha256_file(ap)
        if s != v.get("sha256"):
            errs.append(f"[{k}] sha256 与 releases.json 不一致")
        if len(data) != v.get("size"):
            errs.append(f"[{k}] size 与 releases.json 不一致")
        print(f"[{k}] {len(data)} B  sha {s[:16]}…  manifest ok")

    # 禁止任何 full.bin 出现在站点目录
    for root, _, files in os.walk(SITE):
        for fn in files:
            if fn.lower().endswith("full.bin") or "full" in fn.lower():
                errs.append(f"站点里出现 full 文件: {os.path.join(root, fn)}")

    # 前端与运行时文件
    for f in ["index.html", "style.css", "app.js", "web/install-button.js"]:
        if not os.path.isfile(os.path.join(SITE, f)):
            errs.append(f"缺少 {f}")

    if errs:
        print("\n自检失败：")
        for e in errs:
            print("  -", e)
        return 1
    print(f"\n自检通过：版本 {rel.get('version')} {rel.get('date')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
