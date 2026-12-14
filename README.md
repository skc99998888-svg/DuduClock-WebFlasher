# 嘉创工坊天气时钟 2.2 · 网页在线烧录站

给用户用浏览器（Web Serial）直接烧录最新 app 固件的静态网站。源码与站点在同一个仓库，
`site/` 是发布目录（GitHub Pages 通过 `.github/workflows/pages.yml` 发布 `site/`）。

## 线上地址

- 大陆主入口（CloudBase）：<https://outdoor-camel-d4gcr7q2095e855d3-1560677735.tcloudbaseapp.com/>
- 备用入口（GitHub Pages）：<https://skc99998888-svg.github.io/DuduClock-WebFlasher/>

两个入口内容一致；CloudBase 体验版 2027-06-14 到期，见 `docs/deploy.md`。

## 为什么是网页 USB 直烧，不是 OTA

- `huge_app.csv` 只有一个 3 MB 的 app 槽（app 已占 3,009,728 B ≈ 95.7%），SPIFFS 917 KB 且被主题占满，
  4 MB flash 放不下双槽 OTA。
- 设备运行期最大连续堆约 16 KB，TLS 握手要 ~32 KB，运行时也不适合再加 HTTPS 下载。
- 所以用 [ESP Web Tools](https://github.com/esphome/esp-web-tools)（Apache-2.0，10.5.2）在浏览器里跑
  esptool-js：`write_flash 0x10000 app.bin`，等价于 `esptool.py write_flash 0x10000 <app.bin>`。

## 安全不变量（改站点时不要破坏）

1. **只烧 app 到 0x10000**：manifest 里每个变体只有一个 part，`offset: 65536`，`path: "app.bin"`。
   不放 `full.bin`，不加 bootloader/partitions/SPIFFS 分片。
2. **`new_install_prompt_erase: true` 必须保留**：我们的固件不带 Improv，ESP Web Tools 永远按
   「新安装」处理；该字段会让它弹出 Erase device 页，复选框**默认不勾**，不勾直接下一步 = 不擦除。
   如果删掉或设 false，默认行为是 `_startInstall(true)` 整片擦除 → 丢 WiFi、主题、横幅。
3. **`new_install_improv_wait_time: 0`**：固件没有 Improv，避免连上后空等 10 秒。
4. **JS 自托管**：`site/web/` 是 esp-web-tools 的 `dist/web` 副本（已汉化关键文案），不使用
   unpkg/jsdelivr CDN（大陆访问不稳定）。
5. **`firmware/` 历史归档目录只增不改**：本仓库的 `site/firmware/` 只放最新版，旧版在
   `DuduClock_2.2/firmware/` 和 `DuduClock无灯效版本_20261121/firmware/` 归档，不动。

## 目录

```
site/                        发布目录（整体上传/推送即可）
  index.html  style.css  app.js
  web/                       esp-web-tools 10.5.2 运行时（patch_ewt.py 生成，汉化过）
  firmware/<变体>/app.bin    最新 app（publish_site.py 生成）
  firmware/<变体>/manifest.json
  releases.json              版本/大小/sha256（页面顶部展示用）
tools/
  patch_ewt.py               从 esp-web-tools npm 包复制运行时并汉化（升级时重跑）
  publish_site.py            把 4 个 build 产物拷进 site/ 并写 manifest/releases.json
  make_full_image.py         拼 0x3F0000 整机 full.bin（归档用，不用于网页烧录）
docs/
  deploy.md                  GitHub Pages + 腾讯云 CloudBase 部署与回滚
```

## 四个变体

| key | 页面名称 | 工程 / env | 归档名（app） |
|---|---|---|---|
| `lamp-default` | 有灯效·默认接线 | `DuduClock_2.2` / `airm2m_core_esp32c3` | `JiachuangWeather_<特性>_<日期>_app.bin` |
| `lamp-imgwire` | 有灯效·图片接线 | `DuduClock_2.2` / `airm2m_core_esp32c3_imgwire` | `JiachuangWeather_图片接线_<日期>_app.bin` |
| `nolamp-default` | 无灯效·默认接线 | `DuduClock无灯效版本_20261121` / `airm2m_core_esp32c3` | `JiachuangWeather_无灯效_<特性>_<日期>_app.bin` |
| `nolamp-imgwire` | 无灯效·图片接线 | `DuduClock无灯效版本_20261121` / `airm2m_core_esp32c3_imgwire` | `JiachuangWeather_无灯效_图片接线_<日期>_app.bin` |

## 每次发版流程

1. 两个工程各编两个 env（4 个 env 全编）：
   ```bash
   cd D:/projects/DuduClock_2.2 && pio run -e airm2m_core_esp32c3 && pio run -e airm2m_core_esp32c3_imgwire
   cd D:/projects/DuduClock无灯效版本_20261121 && pio run -e airm2m_core_esp32c3 && pio run -e airm2m_core_esp32c3_imgwire
   ```
2. 归档到两个工程的 `firmware/`（app + full，见 `改动日志.md` 惯例；full 用 `make_full_image.py`，
   SPIFFS 用 `DuduClock_2.2/firmware/JiachuangWeather_主题SPIFFS_20261211.bin`）。只增不改。
3. 更新站点：
   ```bash
   cd D:/projects/DuduClock_WebFlasher
   python -I tools/publish_site.py --version 2026.12.14 --note "修复每小时重启"
   ```
4. 部署：`git add -A && git commit && git push`（GitHub Pages）+ 同步 CloudBase 镜像（见 `docs/deploy.md`）。

## 本地测试

```bash
cd D:/projects/DuduClock_WebFlasher/site
python -m http.server 8000 --bind 127.0.0.1
```

浏览器打开 `http://localhost:8000`（localhost 属于安全上下文，Web Serial 可用）。
