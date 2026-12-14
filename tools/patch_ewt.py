#!/usr/bin/env python3
"""把 esp-web-tools 的 dist/web 运行时复制到站点目录，并把烧录对话框关键文案汉化。

用法：
    python -I tools/patch_ewt.py <esp-web-tools 解包目录> <site/web 目录>

来源包：esp-web-tools@10.5.2（npm registry，Apache-2.0）。站点自托管 JS，
不依赖 unpkg / jsdelivr（大陆访问不稳定）。

汉化只替换字符串字面量内容，不改逻辑。所有替换都要求精确命中指定次数，
不命中直接报错退出——升级 esp-web-tools 后如果某条文案被上游改名，脚本会
提醒你重新核对，而不是悄悄漏汉化。
"""
import glob
import os
import shutil
import sys

# (旧文案, 新文案, 期望出现次数)
REPLACEMENTS = [
    (
        't="Confirm Installation";const s=i?"update to":"install";',
        't="确认烧录";const s=i?"更新到":"安装";',
        1,
    ),
    (
        "Do you want to ${s}\n          ${this._manifest.name}&nbsp;${this._manifest.version}?",
        "确定要${s}\n          ${this._manifest.name}&nbsp;${this._manifest.version} 吗？",
        1,
    ),
    (
        '${this._installErase?r`<br /><br />All data on the device will be erased.`:""}',
        '${this._installErase?r`<br /><br /><b>注意：已勾选擦除，设备上的所有数据都会被清空！</b>`:""}',
        1,
    ),
    (
        "          <ew-text-button @click=${this._confirmInstall}>\n            Install\n          </ew-text-button>",
        "          <ew-text-button @click=${this._confirmInstall}>\n            开始烧录\n          </ew-text-button>",
        1,
    ),
    (
        't="Installing",e=this._renderProgress("Erasing")',
        't="烧录中",e=this._renderProgress("整片擦除中…")',
        1,
    ),
    (
        't="Installing","finished"===this._installState.state?s="Wrapping up":this._installState.details.percentage<4?s="Installing"',
        't="烧录中","finished"===this._installState.state?s="收尾中…":this._installState.details.percentage<4?s="写入固件…"',
        1,
    ),
    (
        'label="Installation complete!"',
        'label="烧录完成！"',
        1,
    ),
    (
        'This will take\n          ${"ESP8266"===this._installState.chipFamily?"a minute":"2 minutes"}.<br />\n          Keep this page visible for fastest installation.',
        '大约需要\n          ${"ESP8266"===this._installState.chipFamily?"1 分钟":"2 分钟"}。<br />\n          请保持本页面在前台，不要锁屏或切换标签页。',
        1,
    ),
    (
        '          <ew-text-button\n            @click=${()=>{this._state=i&&this._installErase?"PROVISION":"DASHBOARD"}}\n          >\n            Next\n          </ew-text-button>',
        '          <ew-text-button\n            @click=${()=>{this._state=i&&this._installErase?"PROVISION":"DASHBOARD"}}\n          >\n            完成\n          </ew-text-button>',
        1,
    ),
    (
        't="Installation failed"',
        't="烧录失败"',
        1,
    ),
    (
        '          <ew-text-button\n            @click=${async()=>{this._initialize(),this._state="DASHBOARD"}}\n          >\n            Back\n          </ew-text-button>',
        '          <ew-text-button\n            @click=${async()=>{this._initialize(),this._state="DASHBOARD"}}\n          >\n            返回\n          </ew-text-button>',
        1,
    ),
    (
        't="Installing",e=this._renderProgress("Preparing installation")',
        't="烧录中",e=this._renderProgress("准备烧录…")',
        1,
    ),
    (
        '<div slot="headline">${`Install ${this._manifest.name}`}</div>',
        '<div slot="headline">${`烧录 ${this._manifest.name}`}</div>',
        1,
    ),
    (
        "${this._isSameFirmware?`Update ${this._manifest.name}`:`Install ${this._manifest.name}`}",
        "${this._isSameFirmware?`更新 ${this._manifest.name}`:`安装 ${this._manifest.name}`}",
        1,
    ),
    ("Logs & Console", "日志 / 控制台", 2),
    ('_renderError(t){return["Error",r`', '_renderError(t){return["出错了",r`', 1),
    (
        '<ew-text-button @click=${this._closeDialog}>Close</ew-text-button>',
        '<ew-text-button @click=${this._closeDialog}>关闭</ew-text-button>',
        1,
    ),
    (',["Logs",t]}', ',["日志",t]}', 1),
    ("Reset Device", "复位设备", 1),
    ("Download Logs", "下载日志", 1),
    (
        '        <ew-text-button\n          @click=${async()=>{await this.shadowRoot.querySelector("ewt-console").disconnect(),this._state="DASHBOARD",this._initialize()}}\n        >\n          Back\n        </ew-text-button>',
        '        <ew-text-button\n          @click=${async()=>{await this.shadowRoot.querySelector("ewt-console").disconnect(),this._state="DASHBOARD",this._initialize()}}\n        >\n          返回\n        </ew-text-button>',
        1,
    ),
    (
        'message:"Erasing device..."',
        'message:"正在整片擦除…"',
        1,
    ),
    ('message:"Device erased"', 'message:"擦除完成"', 1),
    ('message:"Installation prepared"', 'message:"准备就绪"', 1),
]

ASK_ERASE_START = '_renderAskErase(){return["Erase device"'
ASK_ERASE_END = "]}_renderInstall(){"
NEW_ASK_ERASE = """_renderAskErase(){return["⚠ 不要勾选擦除",r`
      <div slot="content">
        <div>
          <b>保持默认（不要勾选下面的选项），直接点「下一步」</b>，<br />
          WiFi 配网、主题、横幅都会保留。<br />
          勾选下面的选项才会清空设备上的所有数据。
        </div>
        <label class="formfield">
          <ew-checkbox touch-target="wrapper" class="danger"></ew-checkbox>
          Erase device（擦除设备：勾选会清空 WiFi、主题、横幅！）
        </label>
      </div>
      <div slot="actions">
        <ew-text-button
          @click=${()=>{this._state="DASHBOARD"}}
        >
          返回
        </ew-text-button>
        <ew-text-button
          @click=${()=>{const t=this.shadowRoot.querySelector("ew-checkbox");this._startInstall(t.checked)}}
        >
          下一步（保持不勾选）
        </ew-text-button>
      </div>
    `]}"""


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    src_root = sys.argv[1]
    dst_root = sys.argv[2]
    src_web = os.path.join(src_root, "dist", "web")
    if not os.path.isdir(src_web):
        print(f"找不到 {src_web}")
        return 1

    os.makedirs(dst_root, exist_ok=True)
    copied = 0
    for f in sorted(glob.glob(os.path.join(src_web, "*.js"))):
        shutil.copy2(f, os.path.join(dst_root, os.path.basename(f)))
        copied += 1
    lic = os.path.join(src_root, "LICENSE")
    if os.path.isfile(lic):
        shutil.copy2(lic, os.path.join(dst_root, "LICENSE"))
    print(f"copied {copied} js files -> {dst_root}")

    dialog_files = glob.glob(os.path.join(dst_root, "install-dialog-*.js"))
    if len(dialog_files) != 1:
        print(f"期望恰好 1 个 install-dialog-*.js，实际 {len(dialog_files)}")
        return 1
    path = dialog_files[0]
    text = open(path, encoding="utf-8").read()

    # 1) 整段替换擦除确认页
    i = text.find(ASK_ERASE_START)
    j = text.find(ASK_ERASE_END, i) if i >= 0 else -1
    if i < 0 or j < 0:
        print("找不到 _renderAskErase 段落")
        return 1
    text = text[:i] + NEW_ASK_ERASE + text[j + len("]}"):]

    # 2) 逐条精确替换
    problems = []
    for old, new, want in REPLACEMENTS:
        got = text.count(old)
        if got != want:
            problems.append((old[:70], want, got))
            continue
        text = text.replace(old, new)
    if problems:
        print("以下文案命中次数不对，未写入：")
        for old, want, got in problems:
            print(f"  want {want} got {got}: {old!r}")
        return 1

    open(path, "w", encoding="utf-8", newline="").write(text)
    print(f"patched {os.path.basename(path)} ({len(text)} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
