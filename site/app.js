// 读取 releases.json，把版本号/大小/sha256 填进页面；并做浏览器环境提示。
async function loadRelease() {
  const line = document.getElementById("release-line");
  try {
    const resp = await fetch("releases.json", { cache: "no-cache" });
    if (!resp.ok) throw new Error("HTTP " + resp.status);
    const rel = await resp.json();
    line.textContent =
      "最新版本 " + rel.version + " · " + rel.date + " · " + rel.note;

    const byKey = new Map((rel.variants || []).map((v) => [v.key, v]));
    for (const card of document.querySelectorAll(".card")) {
      const v = byKey.get(card.dataset.key);
      if (!v) continue;
      card.querySelector(".ver").textContent = "版本 " + rel.version;
      card.querySelector(".size").textContent =
        (v.size / 1048576).toFixed(2) + " MB";
      const sha = card.querySelector(".sha");
      sha.textContent =
        "sha256 " + v.sha256.slice(0, 16) + "…";
      sha.title = v.sha256;
    }
  } catch (e) {
    line.textContent = "版本信息读取失败（不影响烧录，按钮仍可使用）";
  }
}

function showEnvBanner() {
  const banner = document.getElementById("browser-banner");
  const hasSerial = "serial" in navigator || "usb" in navigator;
  const ua = navigator.userAgent || "";
  const mobile = /Android|iPhone|iPad|iPod|Mobile/i.test(ua);
  const isHttps = window.isSecureContext;
  let msg = "";
  if (!isHttps) {
    msg = "当前不是 HTTPS 安全连接，浏览器不允许网页烧录，请使用 https:// 地址打开本页。";
  } else if (!hasSerial) {
    msg = "当前浏览器不支持网页烧录（Web Serial），请改用电脑版 Chrome 或 Edge 浏览器打开本页。";
  } else if (mobile) {
    msg = "检测到你在手机上：iPhone/iPad 不支持网页烧录；安卓 Chrome 配 OTG 线理论可用但未验证，建议换电脑操作。";
  }
  if (msg) {
    banner.textContent = msg;
    banner.hidden = false;
  }
}

showEnvBanner();
loadRelease();
