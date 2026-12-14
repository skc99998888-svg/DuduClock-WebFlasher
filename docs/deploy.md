# 部署与回滚

站点是纯静态文件（`site/`），双托管：

1. **GitHub Pages**：源站 / 备用入口（免费、长期）
2. **腾讯云 CloudBase 静态网站托管**：大陆主入口（免费额度内，默认域名国内直连）

两个入口内容完全一样，都是 `site/` 目录。

## 当前线上地址（2026-12-14）

- GitHub Pages：<https://skc99998888-svg.github.io/DuduClock-WebFlasher/>（仓库 `skc99998888-svg/DuduClock-WebFlasher`）
- CloudBase（大陆主入口）：<https://outdoor-camel-d4gcr7q2095e855d3-1560677735.tcloudbaseapp.com/>
  - envId：`outdoor-camel-d4gcr7q2095e855d3`，地域 ap-shanghai，套餐「体验版」，**到期 2027-06-14**
  - 到期前需要在腾讯云控制台续期或改套餐，否则大陆入口会停（GitHub Pages 不受影响）

---

## 一、GitHub Pages

前置：本机 `gh` 未登录，需要先人工登录一次：

```bash
gh auth login          # 选 GitHub.com → HTTPS → Login with a web browser
```

初始化仓库（只需第一次；仓库名可自定，下面用 `DuduClock-WebFlasher`）：

```bash
cd /d/projects/DuduClock_WebFlasher
git init -b main
git add -A
git commit -m "site: 天气时钟 2.2 在线烧录"
gh repo create DuduClock-WebFlasher --public --source=. --remote=origin --push
```

GitHub Pages 的分支部署只支持仓库根目录 `/` 或 `/docs`，我们的发布目录是 `site/`，
所以用仓库里的 `.github/workflows/pages.yml`（GitHub Actions）把 `site/` 发布出去。
仓库 Settings → Pages → Build and deployment → Source 选 **GitHub Actions**，或者命令行：

```bash
gh api --method POST repos/{owner}/DuduClock-WebFlasher/pages -f build_type=workflow
```

（如果已存在 Pages 设置会返回 409，改用 `--method PUT`。）

访问地址：`https://<你的GitHub用户名>.github.io/DuduClock-WebFlasher/`
每次 `git push` 到 `main` 后 Actions 会自动重新部署，约 1–2 分钟生效。

### 每次发版后更新

```bash
cd /d/projects/DuduClock_WebFlasher
python -I tools/publish_site.py --version <版本> --note "<更新说明>"
git add -A
git commit -m "site: <版本> <更新说明>"
git push
```

GitHub Pages 约 1 分钟后生效。

> 注意：每个版本 4 个 app 约 12 MB，Git 历史会累积。仓库超过几百 MB 时，把当前 `site/`
> 拷到新目录重新 `git init` 推一个新仓库（或 orphan 提交）。`firmware/` 历史归档在两个固件工程里，不依赖这个仓库。

---

## 二、腾讯云 CloudBase 静态网站托管（大陆主入口）

需要你自己的腾讯云账号并完成实名认证（一次性，我无法代做）。

1. 登录 <https://console.cloud.tencent.com/tcb>，开通 CloudBase，创建一个**按量计费**环境
   （个人免费额度以控制台当期显示为准，本站 4 个 bin 约 12 MB，每人只下载自己那一个约 3 MB）。
2. 在环境里打开「静态网站托管」，记下环境的**默认域名**（形如 `xxx.tcloudbaseapp.com`）和 **envId**。
3. 上传 `site/` 整个目录（控制台「上传文件」选到站点根 `/`，或者用 CLI）：

```bash
npm install -g @cloudbase/cli
tcb login                                   # 浏览器授权登录腾讯云
tcb hosting deploy ./site -e outdoor-camel-d4gcr7q2095e855d3 --ignore ".nojekyll" --verify
```

CLI 装不了也可以直接在控制台手动上传 `site/` 里的全部文件（保留目录结构）。

4. 访问默认域名确认页首能打开、HTTPS 正常。

> 如果控制台提示默认域名受限或必须绑定自定义域名，按提示处理并告诉我——届时大陆入口
> 可退回 GitHub Pages（方案 B）或改走 Cloudflare Pages + 自购域名（方案 C）。

### 每次发版后更新

重新跑 `publish_site.py` 后重跑一次
`tcb hosting deploy ./site -e outdoor-camel-d4gcr7q2095e855d3 --ignore ".nojekyll" --verify`
即可（会覆盖同名文件；`.nojekyll` 是给 GitHub Pages 的，CloudBase 不上传它，不加 `--ignore` 一致性校验会报缺文件）。
旧版本 bin 文件名带目录不变，靠覆盖更新。

---

## 三、上线前后验证清单

- [ ] `http://localhost:8000` 本地打开：4 张卡片、版本号/大小/sha 显示正确
- [ ] 桌面 Chrome 点「有灯效·默认接线」→ 选 COM13 → 出现「⚠ 不要勾选擦除」页，
      复选框**未勾选** → 点「下一步（保持不勾选）」→「开始烧录」→ 完成
- [ ] 烧完开机正常；WiFi 不用重配；主题、横幅还在；网页 `/api/display` 版本为最新
- [ ] 图片接线板按页面提示拔插 USB 后能启动
- [ ] 手机打开页面时出现「请用电脑版 Chrome / Edge」提示
- [ ] GitHub Pages 地址与 CloudBase 默认域名都能从大陆网络打开（电脑 + 手机 4G 各试一次）

## 四、回滚

- 站点：`git revert` 到上一个提交并 push；CloudBase 重新上传上一个提交的 `site/`。或者直接删仓库/停托管。
- 设备：网页烧录只写 app 分区（0x10000），设置不动。烧坏了用
  `esptool.py --chip esp32c3 -p <COM> -b 460800 write_flash 0x10000 <旧app.bin>` 烧回旧版即可。
