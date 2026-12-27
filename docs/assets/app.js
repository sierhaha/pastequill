/* PasteQuill landing page — tiny, dependency-free interactions. */
(function () {
  "use strict";

  var I18N = {
    zh: {
      "meta.title": "PasteQuill — 复制过的，别再弄丢了。",
      "meta.description": "PasteQuill 是一款本地优先的 Windows 剪贴板历史工具：一个快捷键呼出搜索面板，也让你的 AI 助手通过 MCP 读取你复制过的文字。标准库 · SQLite · 零第三方依赖 · 完全离线。",
      "meta.ogTitle": "PasteQuill — 复制过的，别再弄丢了。",
      "meta.ogDescription": "本地剪贴板历史，为人和 AI 共用。一个快捷键找回你复制过的文字，一个 stdio MCP 服务器让你的 AI 助手也能读到。",
      "a11y.skip": "跳到正文",
      "a11y.nav": "主导航",
      "a11y.top": "回到顶部",
      "nav.features": "功能",
      "nav.ai": "给 AI 助手",
      "nav.install": "安装",
      "nav.roadmap": "路线图",
      "nav.download": "下载",
      "hero.eyebrow": "本地剪贴板历史 · 为人和 AI 共用",
      "hero.title": "复制过的，<br><span class=\"grad-text\">别再弄丢了。</span>",
      "hero.lead": "PasteQuill 在后台安静地记住你复制过的文字。按下一个快捷键，输入几个关键词，就能把那条命令、报错或灵感找回来——也让你本地的 AI 助手，读懂你刚复制的内容。",
      "hero.ctaPrimary": "立即安装",
      "hero.ctaSecondary": "在 GitHub 查看",
      "hero.fact2": "Python 3.10+",
      "hero.fact3": "MIT 开源 · 无需管理员权限",
      "hero.chip1": "按下即呼出",
      "hero.chip2": "100% 本地运行",
      "hero.demo.mode": "本地剪贴板搜索 · 完全离线",
      "hero.demo.placeholder": "试试搜索：部署、pytest 或 剪贴板",
      "hero.demo.aria": "搜索剪贴板历史演示",
      "hero.demo.listAria": "剪贴板历史演示",
      "hero.demo.nav": "选择",
      "hero.demo.enter": "复制",
      "hero.demo.esc": "清空",
      "hero.demo.note": "网页演示：不必安装，直接敲几个字试试 PasteQuill 的搜索逻辑。",
      "metrics.aria": "PasteQuill 一览",
      "metrics.1.label": "第三方运行时依赖",
      "metrics.1.sub": "只有 Python 标准库与 SQLite",
      "metrics.2.label": "云端请求与遥测",
      "metrics.2.sub": "没有账号，没有网络代码",
      "metrics.3.label": "个 SQLite 数据文件",
      "metrics.3.sub": "clips.db，就在你的电脑里",
      "metrics.4.label": "个 MCP 工具",
      "metrics.4.sub": "留给本地 AI 助手的入口",
      "features.eyebrow": "为什么是 PasteQuill",
      "features.title": "小工具，<br>解决大麻烦。",
      "features.lead": "复制粘贴是电脑上最频繁的动作，剪贴板却几乎没有记忆。PasteQuill 把这份记忆还给你——也还给你本地的 AI 助手。它刻意做得很小：小，才容易读懂、容易测试，也才可能被长期维护。",
      "features.f1.title": "多个关键词，一次命中",
      "features.f1.body": "空格分隔的每个词都必须出现，中英文一视同仁，大小写不敏感。没有模糊猜测，也无需记起原句——输入「数据库 迁移」，相关的片段自己浮上来。",
      "features.f1.tag1": "多词 AND 搜索",
      "features.f1.tag2": "中文 / English",
      "features.f1.tag3": "置顶优先",
      "features.f1.query": "<mark>数据库</mark> <mark>迁移</mark>",
      "features.f1.result1": "部署步骤：先备份<mark>数据库</mark>，再执行<mark>数据库迁移</mark>，最后检查服务健康接口。",
      "features.f1.result2": "记录：本次<mark>迁移</mark>前已核对<mark>数据库</mark>版本与回滚脚本。",
      "features.f1.meta": "2 条匹配 · 全部关键词都已命中",
      "features.f2.title": "一个快捷键，随手呼出",
      "features.f2.body": "默认按下 Win + Alt + V，面板出现在鼠标所在的显示器。方向键选择，回车复制，Esc 离开。双手不用离开键盘，热键也可以换成你顺手的组合。",
      "features.f3.title": "该记的记，该忘的忘",
      "features.f3.body": "密码管理器等应用声明「不要记录」的剪贴内容会被直接跳过；你也可以用正则排除自己的敏感词。只收纯文本，不碰图片与文件。",
      "features.f3.pill": "排除标记已生效 · 不写入历史",
      "features.f4.title": "轻到几乎不存在",
      "features.f4.body": "零第三方运行时依赖：Python 标准库、SQLite 和 Tk。没有 Electron，没有后台框架，也没有需要你登录的账号。",
      "features.f5.title": "为长期使用而设计",
      "features.f5.body": "单实例守护进程，pastequill stop 优雅退出，登录后自动运行无需管理员权限。doctor 一条命令检查环境、配置、数据库、剪贴板与热键。",
      "showcase.eyebrow": "真实界面",
      "showcase.title": "不是概念图。<br>这就是 PasteQuill。",
      "showcase.lead": "没有多余的窗口，没有任务栏上的第二个图标。一个干净、深色、键盘优先的小面板——里面装着的，全是你真正复制过的内容。",
      "showcase.b1t": "置顶的，永远在最上面",
      "showcase.b1d": "把重要的命令、提示词或地址加上 ★，它们排在最前，也不会被自动清理。",
      "showcase.b2t": "搜索结果，当场高亮",
      "showcase.b2d": "空格分词、全部命中才显示；当前选中项与关键词一目了然，↑ ↓ 即可移动。",
      "showcase.b3t": "关掉面板，记忆还在",
      "showcase.b3d": "它是本地 SQLite 上的一层轻界面。窗口关闭后，守护进程仍在后台安静地记录。",
      "showcase.link": "查看原尺寸截图",
      "showcase.linkAria": "查看 PasteQuill 搜索面板原图",
      "showcase.badge": "真实应用 · 非网页模拟",
      "showcase.caption": "真实运行截图 · Windows 桌面 · 125% 缩放",
      "showcase.alt": "PasteQuill 搜索面板截图：深色窗口中显示中文与英文剪贴记录，顶部为搜索框，底部为按键提示。",
      "mcp.eyebrow": "给 AI 助手",
      "mcp.title": "让你的 AI 助手，<br>读懂你刚复制的东西。",
      "mcp.lead": "pastequill mcp 启动一个只走本机标准输入输出的 MCP 服务器。它是同一份 SQLite 历史的另一个入口——即使守护进程没有运行，助手也能搜索、读取你复制过的文字，省去反复粘贴大段上下文的麻烦。",
      "mcp.tool1": "按关键词搜索，返回预览与元数据",
      "mcp.tool2": "最近的记录，置顶优先",
      "mcp.tool3": "按 ID 读取完整内容",
      "mcp.tool4": "经你明确同意，把某条写回剪贴板",
      "mcp.note": "只有 copy_clip 会改动剪贴板。MCP 服务器自身不联网，也不会主动联系任何模型。",
      "mcp.copy": "复制配置",
      "mcp.copied": "已复制",
      "mcp.codeNote": "如果客户端找不到 pastequill，请改成可执行文件或 Python 解释器的绝对路径。",
      "mcp.flow": "2 条结果 · 只在本机往返，不经过云端",
      "copy.failed": "复制失败，请手动复制",
      "install.eyebrow": "开始使用",
      "install.title": "一分钟，把它装进你的 Windows。",
      "install.lead": "v0.2.0 尚未上架 PyPI，也还没有安装器。从 GitHub Release 取一个 wheel，或者克隆源码——两种方式都不需要管理员权限。",
      "install.s1t": "取回 wheel",
      "install.s1d": "在 Release 页面下载 <code>pastequill-0.2.0-py3-none-any.whl</code>，或直接运行右边的命令。也提供源码包 <code>.tar.gz</code>。",
      "install.s2t": "装进独立环境，然后自检",
      "install.s2d": "把 wheel 装进你自己的 Python 虚拟环境，用 <code>doctor</code> 检查环境、配置、Tk、剪贴板与热键。",
      "install.s3t": "启动，然后忘记它的存在",
      "install.s3d": "运行后它留在后台；复制几段文字，按 Win + Alt + V 呼出面板。想开机自启，就运行一次 autostart enable。",
      "install.sourceText": "更喜欢从源码开始？",
      "install.sourceLink": "查看源码安装步骤",
      "install.termTitle": "PowerShell · Windows 10 / 11",
      "install.copy": "复制命令",
      "install.copied": "已复制",
      "install.comment": "# 想让它登录后自动在后台运行：",
      "install.termNote": "运行前先 doctor；前台运行时按 Ctrl + C，或另开终端执行 pastequill stop 退出。",
      "install.note1": "要求：Windows 10 / 11、Python 3.10 及以上；已在 Python 3.12 上验证。",
      "install.note2": "如果 PowerShell 不允许激活脚本，不必 Activate：直接调用 .venv 里的 python.exe / pastequill.exe 即可。",
      "trust.eyebrow": "隐私与边界",
      "trust.title": "你的剪贴板，只属于这台电脑。",
      "trust.lead": "剪贴板里经常有最即时的上下文，也偶尔有不该留下的东西。PasteQuill 的设计从「不离开本机」开始，也把做不到的事坦白写出来。",
      "trust.c1Title": "完全本地，没有后门",
      "trust.c1b1": "没有账号，也没有云同步。",
      "trust.c1b2": "没有遥测、崩溃上报、广告或自动更新。",
      "trust.c1b3": "应用没有网络代码：它只读写本机文件与剪贴板。",
      "trust.c2Title": "记录与删除，都由你决定",
      "trust.c2b1": "历史只是一个普通 SQLite 文件：%LOCALAPPDATA%\\PasteQuill\\clips.db。",
      "trust.c2b2": "置顶、删除、清空随时可用；PASTEQUILL_HOME 能整体搬走数据目录。",
      "trust.c2b3": "ignore_patterns 可用正则排除敏感词，写入方的「不要记录」标记也会被尊重。",
      "trust.c3Title": "边界，也说清楚",
      "trust.c3b1": "历史库未加密，依赖你的 Windows 账户与磁盘权限。",
      "trust.c3b2": "只支持纯文本；图片、文件与富文本不会被记录。",
      "trust.c3b3": "保留期限只在写入新记录时触发；长期不复制，旧记录会留到下一次写入。",
      "roadmap.title": "小，是刻意的。<br>长久，是认真的。",
      "roadmap.lead": "PasteQuill 不打算变成平台。它只想把「找回复制过的文字」这一件事做得可靠、透明、可维护——然后在这件事上，陪你用很多年。",
      "roadmap.star": "去 GitHub 点一颗 Star",
      "roadmap.contributing": "参与贡献",
      "roadmap.nowTitle": "现在 · v0.2.0",
      "roadmap.now1": "文本剪贴板捕获、去重与排除标记",
      "roadmap.now2": "全局热键搜索面板与键盘操作",
      "roadmap.now3": "完整 CLI、单实例守护与开机自启",
      "roadmap.now4": "stdio MCP 服务器与四个工具",
      "roadmap.now5": "doctor 自检、离线测试与 GitHub Actions CI",
      "roadmap.nextTitle": "接下来 · 欢迎讨论或认领",
      "roadmap.next1": "可选的数据库加密（DPAPI 或 SQLCipher）",
      "roadmap.next2": "系统托盘图标与暂停记录开关",
      "roadmap.next3": "导入 / 导出与按日期清理",
      "roadmap.next4": "更多 Windows 版本、输入法与多显示器真机覆盖",
      "cta.title": "下一次复制，就让它记住。",
      "cta.download": "下载 v0.2.0",
      "footer.tagline": "本地剪贴板历史，为人和 AI 共用。<br>Windows · 零第三方依赖 · 完全离线。",
      "footer.product": "产品",
      "footer.features": "功能",
      "footer.ai": "给 AI 助手",
      "footer.install": "安装",
      "footer.roadmap": "路线图",
      "footer.developers": "开发",
      "footer.contributing": "贡献指南",
      "footer.changelog": "更新日志",
      "footer.security": "安全策略",
      "footer.community": "社区",
      "footer.releases": "下载与版本",
      "footer.made": "用 Python 标准库与一点执念写成。",
      "demo.countAll": "{n} 条记录",
      "demo.countFiltered": "找到 {n} 条 · 共 {total} 条",
      "demo.emptyTitle": "没有匹配的记录",
      "demo.emptyBody": "换个关键词试试——或者按 Esc 清空搜索。",
      "demo.copied": "已复制到剪贴板 · {preview}",
      "demo.copyFail": "已选中 · 浏览器未允许写入剪贴板",
      "demo.cleared": "搜索已清空"
    },
    en: {
      "meta.title": "PasteQuill — Copy it once. Find it forever.",
      "meta.description": "PasteQuill is a local-first clipboard history for Windows: one shortcut opens a searchable panel, and a stdio MCP server lets your AI assistant read what you copied. Python standard library. SQLite. Zero third-party dependencies. Fully offline.",
      "meta.ogTitle": "PasteQuill — Copy it once. Find it forever.",
      "meta.ogDescription": "Local clipboard history, shared by you and your AI. One shortcut finds the text you copied, and a stdio MCP server lets your assistant read it too.",
      "a11y.skip": "Skip to content",
      "a11y.nav": "Main navigation",
      "a11y.top": "Back to top",
      "nav.features": "Features",
      "nav.ai": "For AI assistants",
      "nav.install": "Install",
      "nav.roadmap": "Roadmap",
      "nav.download": "Download",
      "hero.eyebrow": "Local clipboard history · For you and your AI",
      "hero.title": "Copy it once.<br><span class=\"grad-text\">Find it forever.</span>",
      "hero.lead": "PasteQuill quietly remembers the text you copy. Hit one shortcut, type a few words, and get that command, error message, or passing thought back—and let your local AI assistant read what you just copied, too.",
      "hero.ctaPrimary": "Install PasteQuill",
      "hero.ctaSecondary": "View on GitHub",
      "hero.fact2": "Python 3.10+",
      "hero.fact3": "MIT licensed · No admin rights",
      "hero.chip1": "One shortcut away",
      "hero.chip2": "100% local",
      "hero.demo.mode": "Local clipboard search · Fully offline",
      "hero.demo.placeholder": "Try: deploy, pytest or clipboard",
      "hero.demo.aria": "Search clipboard history (demo)",
      "hero.demo.listAria": "Demo clipboard history",
      "hero.demo.nav": "Select",
      "hero.demo.enter": "Copy",
      "hero.demo.esc": "Clear",
      "hero.demo.note": "Web demo: nothing to install. Start typing to try PasteQuill’s search logic.",
      "metrics.aria": "PasteQuill at a glance",
      "metrics.1.label": "third-party runtime dependencies",
      "metrics.1.sub": "Just the Python standard library and SQLite",
      "metrics.2.label": "cloud requests or telemetry",
      "metrics.2.sub": "No account. No network code.",
      "metrics.3.label": "SQLite data file",
      "metrics.3.sub": "clips.db, right on your machine",
      "metrics.4.label": "MCP tools",
      "metrics.4.sub": "A doorway for local AI assistants",
      "features.eyebrow": "Why PasteQuill",
      "features.title": "A small tool.<br>A big relief.",
      "features.lead": "Copy and paste is the most repeated gesture on a computer—yet the clipboard barely remembers anything. PasteQuill gives that memory back to you, and to your local AI assistant. It is deliberately small: small enough to read, to test, and to keep maintaining for a long time.",
      "features.f1.title": "A few words. The exact clip.",
      "features.f1.body": "Every space-separated word has to appear. Chinese and English are treated alike, and case doesn’t matter. No fuzzy guessing, no remembering the original sentence—type “database migration” and the right snippet rises to the top.",
      "features.f1.tag1": "Multi-word AND search",
      "features.f1.tag2": "English / 中文",
      "features.f1.tag3": "Pinned first",
      "features.f1.query": "<mark>database</mark> <mark>migration</mark>",
      "features.f1.result1": "Deploy: back up the <mark>database</mark>, run the <mark>database migration</mark>, then check the health endpoint.",
      "features.f1.result2": "Note: before this <mark>migration</mark>, we verified the <mark>database</mark> version and rollback script.",
      "features.f1.meta": "2 matches · every keyword is present",
      "features.f2.title": "One shortcut. Always within reach.",
      "features.f2.body": "Press Win + Alt + V by default and the panel opens on the display under your pointer. Arrow keys to choose, Enter to copy, Esc to leave. Your hands stay on the keyboard—and the hotkey can be remapped to whatever feels natural.",
      "features.f3.title": "Keep what matters. Forget the rest.",
      "features.f3.body": "Clips that password managers mark as “do not record” are skipped right away, and you can exclude your own sensitive patterns with regex. Only plain text is captured—no images, no files.",
      "features.f3.pill": "Exclusion flag respected · Never saved",
      "features.f4.title": "So light it barely exists.",
      "features.f4.body": "Zero third-party runtime dependencies: the Python standard library, SQLite, and Tk. No Electron, no background framework, and no account to sign into.",
      "features.f5.title": "Built for the long run.",
      "features.f5.body": "A single-instance background daemon, graceful shutdown with pastequill stop, and optional sign-in autostart without admin rights. One pastequill doctor command checks your environment, config, database, clipboard, and hotkey.",
      "showcase.eyebrow": "The real thing",
      "showcase.title": "Not a mockup.<br>This is PasteQuill.",
      "showcase.lead": "No extra windows. No second icon in your taskbar. One quiet, dark, keyboard-first panel—filled only with the things you actually copied.",
      "showcase.b1t": "Pinned clips stay on top",
      "showcase.b1d": "Star the commands, prompts, or addresses you use often. They stay at the top and are never auto-cleaned.",
      "showcase.b2t": "See why a match matched",
      "showcase.b2d": "Space-separated words, all of which must match. The selected row and highlighted keywords are obvious at a glance; ↑ ↓ moves the selection.",
      "showcase.b3t": "Close the panel. The memory stays.",
      "showcase.b3d": "A lightweight UI over a local SQLite file. After the window closes, the daemon keeps recording quietly in the background.",
      "showcase.link": "View the full-size screenshot",
      "showcase.linkAria": "Open the full-size PasteQuill search panel screenshot",
      "showcase.badge": "Real app · Not a web mockup",
      "showcase.caption": "Actual screenshot · Windows desktop · 125% scaling",
      "showcase.alt": "PasteQuill search panel on Windows: a dark window listing recent clipboard entries in Chinese and English, with a search field at the top and keyboard hints at the bottom.",
      "mcp.eyebrow": "For AI assistants",
      "mcp.title": "Let your AI read<br>what you just copied.",
      "mcp.lead": "pastequill mcp starts a stdio-only MCP server on your machine. It is a second doorway into the same SQLite history: even when the daemon isn’t running, your assistant can search and read the text you copied—without pasting the same large blocks into chat over and over.",
      "mcp.tool1": "Keyword search with previews and metadata",
      "mcp.tool2": "Recent clips, pinned first",
      "mcp.tool3": "Full content by ID",
      "mcp.tool4": "Write back to the clipboard with your explicit consent",
      "mcp.note": "Only copy_clip writes to the clipboard. The MCP server has no network code and never contacts a model on its own.",
      "mcp.copy": "Copy config",
      "mcp.copied": "Copied",
      "mcp.codeNote": "If your client can’t find pastequill, use the absolute path to the executable or Python interpreter.",
      "mcp.flow": "2 results · round-trips locally, never through the cloud",
      "copy.failed": "Copy failed — copy it manually",
      "install.eyebrow": "Get started",
      "install.title": "One minute to install on Windows.",
      "install.lead": "v0.2.0 isn’t on PyPI yet, and there is no installer. Grab a wheel from GitHub Releases or clone the source—neither needs admin rights.",
      "install.s1t": "Download the wheel",
      "install.s1d": "Pick <code>pastequill-0.2.0-py3-none-any.whl</code> on the Releases page, or run the commands on the right. A source tarball (<code>.tar.gz</code>) is also provided.",
      "install.s2t": "Install in its own environment, then check it",
      "install.s2d": "Install the wheel into your own Python virtual environment and run <code>doctor</code> to verify Python, config, Tk, clipboard access, and the hotkey.",
      "install.s3t": "Start it, then forget it exists",
      "install.s3d": "It stays in the background. Copy a few things, then press Win + Alt + V to open the panel. To start it at sign-in, run autostart enable once.",
      "install.sourceText": "Prefer building from source?",
      "install.sourceLink": "See source install steps",
      "install.termTitle": "PowerShell · Windows 10 / 11",
      "install.copy": "Copy commands",
      "install.copied": "Copied",
      "install.comment": "# To start it automatically at sign-in:",
      "install.termNote": "Run doctor before your first launch. Press Ctrl + C in the foreground, or run pastequill stop from another terminal.",
      "install.note1": "Requirements: Windows 10 / 11 and Python 3.10 or newer. Verified on Python 3.12.",
      "install.note2": "If PowerShell blocks scripts, you don’t need Activate: call the python.exe / pastequill.exe inside .venv directly.",
      "trust.eyebrow": "Privacy & boundaries",
      "trust.title": "Your clipboard belongs to this PC.",
      "trust.lead": "The clipboard often holds your most immediate context—and sometimes things that shouldn’t linger. PasteQuill starts from “it never leaves this machine” and is equally candid about what it can’t do.",
      "trust.c1Title": "Local by design. No back doors.",
      "trust.c1b1": "No account, and no cloud sync.",
      "trust.c1b2": "No telemetry, crash reporting, ads, or auto-updates.",
      "trust.c1b3": "No network code in the app: it only reads and writes local files and your clipboard.",
      "trust.c2Title": "You decide what’s kept and forgotten.",
      "trust.c2b1": "History is just an ordinary SQLite file: %LOCALAPPDATA%\\PasteQuill\\clips.db.",
      "trust.c2b2": "Pin, delete, or clear at any time. Set PASTEQUILL_HOME to move the whole data directory.",
      "trust.c2b3": "Regex ignore_patterns exclude your own sensitive terms, and “do not record” flags from source apps are respected.",
      "trust.c3Title": "The limits, stated plainly.",
      "trust.c3b1": "The history database isn’t encrypted; it relies on your Windows account and disk permissions.",
      "trust.c3b2": "Plain text only: images, files, and rich text aren’t recorded.",
      "trust.c3b3": "Retention runs when a new clip is written. If you stop copying for a long time, old clips stay until the next write.",
      "roadmap.title": "Small is deliberate.<br>Long-term is a promise.",
      "roadmap.lead": "PasteQuill isn’t trying to become a platform. It wants to do one job—finding the text you copied—reliably, transparently, and sustainably, and then stay with you for years.",
      "roadmap.star": "Star PasteQuill on GitHub",
      "roadmap.contributing": "Contribute",
      "roadmap.nowTitle": "Now · v0.2.0",
      "roadmap.now1": "Text capture, dedupe, and exclusion flags",
      "roadmap.now2": "Global-hotkey search panel with full keyboard control",
      "roadmap.now3": "Complete CLI, single-instance daemon, sign-in autostart",
      "roadmap.now4": "stdio MCP server with four tools",
      "roadmap.now5": "doctor diagnostics, offline tests, and GitHub Actions CI",
      "roadmap.nextTitle": "Next · Discuss or claim one",
      "roadmap.next1": "Optional database encryption (DPAPI or SQLCipher)",
      "roadmap.next2": "System tray icon and a pause-capture switch",
      "roadmap.next3": "Import / export and date-based cleanup",
      "roadmap.next4": "Broader real-device coverage for more Windows builds, IMEs, and multi-monitor setups",
      "cta.title": "Let the next copy stay found.",
      "cta.download": "Download v0.2.0",
      "footer.tagline": "Local clipboard history, shared by you and your AI.<br>Windows · Zero third-party dependencies · Fully offline.",
      "footer.product": "Product",
      "footer.features": "Features",
      "footer.ai": "For AI assistants",
      "footer.install": "Install",
      "footer.roadmap": "Roadmap",
      "footer.developers": "Developers",
      "footer.contributing": "Contributing",
      "footer.changelog": "Changelog",
      "footer.security": "Security",
      "footer.community": "Community",
      "footer.releases": "Releases",
      "footer.made": "Made with the Python standard library and a little stubbornness.",
      "demo.countAll": "{n} clips stored",
      "demo.countFiltered": "{n} of {total} clips match",
      "demo.emptyTitle": "No matching clips",
      "demo.emptyBody": "Try another keyword — or press Esc to clear the search.",
      "demo.copied": "Copied to clipboard · {preview}",
      "demo.copyFail": "Selected · your browser blocked clipboard access",
      "demo.cleared": "Search cleared"
    }
  };

  var DEMO_CLIPS = {
    zh: [
      { content: "帮我评审这个 PR：重点看剪贴板监听的线程安全和异常处理，给出最小修改建议。", tag: "代码评审", time: "刚刚", pinned: true },
      { content: "（会议纪要）周五前确认发布说明与版本号。", tag: "会议", time: "8 分钟前" },
      { content: "pip install -e \".[dev]\" && pytest -q", tag: "命令", time: "12 分钟前" },
      { content: "部署步骤：先备份数据库，再执行数据库迁移，最后检查服务健康接口。", tag: "部署", time: "25 分钟前" },
      { content: "数据库迁移前先核对 schema 版本与回滚脚本。", tag: "部署", time: "32 分钟前" },
      { content: "The quick brown fox jumps over the lazy dog.", tag: "片段", time: "1 小时前" },
      { content: "export PYTHONUTF8=1", tag: "命令", time: "2 小时前" },
      { content: "https://github.com/sierhaha/pastequill", tag: "链接", time: "今天 09:44" },
      { content: "PasteQuill 的配置：把 max_items 改成 5000，retention_days 保持 90。", tag: "配置", time: "昨天" },
      { content: "SELECT id, content, created_at FROM clips ORDER BY created_at DESC LIMIT 20;", tag: "SQL", time: "昨天" },
      { content: "git status -sb && git diff --stat", tag: "命令", time: "昨天" },
      { content: "好的，就按这个方案推进。周四之前给出第一版可演示的原型。", tag: "灵感", time: "周一" }
    ],
    en: [
      { content: "Review this PR for me — focus on thread safety and error handling in the clipboard listener, and suggest the smallest safe change.", tag: "Code review", time: "just now", pinned: true },
      { content: "(Meeting notes) Confirm the release notes and version number by Friday.", tag: "Meeting", time: "8m ago" },
      { content: "pip install -e \".[dev]\" && pytest -q", tag: "Command", time: "12m ago" },
      { content: "Deploy: back up the database, run the database migration, then check the health endpoint.", tag: "Deploy", time: "25m ago" },
      { content: "Before the database migration, verify the schema version and rollback script.", tag: "Deploy", time: "32m ago" },
      { content: "The quick brown fox jumps over the lazy dog.", tag: "Snippet", time: "1h ago" },
      { content: "export PYTHONUTF8=1", tag: "Command", time: "2h ago" },
      { content: "https://github.com/sierhaha/pastequill", tag: "Link", time: "Today 09:44" },
      { content: "PasteQuill config: raise max_items to 5000 and keep retention_days at 90.", tag: "Config", time: "Yesterday" },
      { content: "SELECT id, content, created_at FROM clips ORDER BY created_at DESC LIMIT 20;", tag: "SQL", time: "Yesterday" },
      { content: "git status -sb && git diff --stat", tag: "Command", time: "Yesterday" },
      { content: "Sounds good — let’s move ahead with this plan. First demo prototype by Thursday.", tag: "Idea", time: "Mon" }
    ]
  };

  var state = { lang: "zh", query: "", selected: 0, results: [], toastTimer: null, revealObserver: null };
  var els = {};
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function t(key, vars) {
    var dict = I18N[state.lang] || I18N.zh;
    var value = dict[key];
    if (value === undefined) value = I18N.zh[key];
    if (value === undefined) return "";
    if (vars) {
      Object.keys(vars).forEach(function (name) {
        value = value.replace(new RegExp("\\{" + name + "\\}", "g"), String(vars[name]));
      });
    }
    return value;
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[ch];
    });
  }

  function escapeRegExp(value) {
    return String(value).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  function highlight(text, tokens) {
    var unique = [];
    tokens.forEach(function (token) { if (token && unique.indexOf(token) === -1) unique.push(token); });
    if (!unique.length) return escapeHtml(text);
    unique.sort(function (a, b) { return b.length - a.length; });
    var pattern = new RegExp("(" + unique.map(escapeRegExp).join("|") + ")", "gi");
    return text.split(pattern).map(function (part, index) {
      return index % 2 === 1 ? "<mark>" + escapeHtml(part) + "</mark>" : escapeHtml(part);
    }).join("");
  }

  function preview(text, max) {
    return text.length > max ? text.slice(0, max - 1) + "…" : text;
  }

  function applyLanguage(lang) {
    state.lang = I18N[lang] ? lang : "zh";
    document.documentElement.lang = state.lang === "zh" ? "zh-CN" : "en";

    var meta = {
      title: document.querySelector("title"),
      description: document.querySelector("meta[name=\"description\"]"),
      ogTitle: document.querySelector("meta[property=\"og:title\"]"),
      ogDescription: document.querySelector("meta[property=\"og:description\"]"),
      twitterTitle: document.querySelector("meta[name=\"twitter:title\"]"),
      twitterDescription: document.querySelector("meta[name=\"twitter:description\"]")
    };
    document.title = t("meta.title");
    if (meta.description) meta.description.setAttribute("content", t("meta.description"));
    if (meta.ogTitle) meta.ogTitle.setAttribute("content", t("meta.ogTitle"));
    if (meta.ogDescription) meta.ogDescription.setAttribute("content", t("meta.ogDescription"));
    if (meta.twitterTitle) meta.twitterTitle.setAttribute("content", t("meta.ogTitle"));
    if (meta.twitterDescription) meta.twitterDescription.setAttribute("content", t("meta.ogDescription"));

    Array.prototype.forEach.call(document.querySelectorAll("[data-i18n], [data-i18n-html]"), function (el) {
      var key = el.getAttribute("data-i18n") || el.getAttribute("data-i18n-html");
      el.innerHTML = t(key);
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-i18n-placeholder]"), function (el) {
      el.setAttribute("placeholder", t(el.getAttribute("data-i18n-placeholder")));
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-i18n-aria]"), function (el) {
      el.setAttribute("aria-label", t(el.getAttribute("data-i18n-aria")));
    });
    var shot = document.querySelector(".shot-frame img");
    if (shot) shot.setAttribute("alt", t("showcase.alt"));

    Array.prototype.forEach.call(document.querySelectorAll(".lang-switch button"), function (btn) {
      var active = btn.getAttribute("data-lang") === state.lang;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });

    state.query = "";
    if (els.input) els.input.value = "";
    state.selected = 0;
    renderDemo();
  }

  /* ---------- Interactive demo ---------- */
  function getTokens() {
    return state.query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  }

  function filterClips() {
    var tokens = getTokens();
    var clips = DEMO_CLIPS[state.lang] || DEMO_CLIPS.zh;
    var index = 0;
    var withOrder = clips.map(function (clip) { return { clip: clip, order: index++ }; });
    withOrder.sort(function (a, b) {
      var pin = Number(Boolean(b.clip.pinned)) - Number(Boolean(a.clip.pinned));
      return pin !== 0 ? pin : a.order - b.order;
    });
    if (!tokens.length) return withOrder.map(function (item) { return item.clip; });
    return withOrder.filter(function (item) {
      var haystack = item.clip.content.toLowerCase();
      return tokens.every(function (token) { return haystack.indexOf(token) !== -1; });
    }).map(function (item) { return item.clip; });
  }

  function ensureEmptyState() {
    if (els.empty) return els.empty;
    var box = document.createElement("div");
    box.className = "demo-empty";
    box.hidden = true;
    var mark = document.createElement("span");
    mark.className = "empty-mark";
    mark.setAttribute("aria-hidden", "true");
    mark.innerHTML = "<svg class=\"icon\"><use href=\"#i-search\"/></svg>";
    var title = document.createElement("strong");
    var body = document.createElement("span");
    box.appendChild(mark);
    box.appendChild(title);
    box.appendChild(body);
    els.listWrap.insertBefore(box, els.toast);
    els.empty = box;
    els.emptyTitle = title;
    els.emptyBody = body;
    return box;
  }

  function updateCount() {
    if (!els.count) return;
    var total = (DEMO_CLIPS[state.lang] || DEMO_CLIPS.zh).length;
    if (getTokens().length) {
      els.count.textContent = t("demo.countFiltered", { n: state.results.length, total: total });
    } else {
      els.count.textContent = t("demo.countAll", { n: total });
    }
  }

  function applySelection(scroll) {
    Array.prototype.forEach.call(els.list.children, function (row, index) {
      var selected = index === state.selected;
      row.classList.toggle("selected", selected);
      row.setAttribute("aria-selected", selected ? "true" : "false");
      if (selected) {
        els.input.setAttribute("aria-activedescendant", row.id);
        if (scroll) keepRowInView(row);
      }
    });
    if (!state.results.length) els.input.removeAttribute("aria-activedescendant");
  }

  function keepRowInView(row) {
    var list = els.list;
    var rowRect = row.getBoundingClientRect();
    var listRect = list.getBoundingClientRect();
    if (rowRect.top < listRect.top) {
      list.scrollTop -= listRect.top - rowRect.top + 4;
    } else if (rowRect.bottom > listRect.bottom) {
      list.scrollTop += rowRect.bottom - listRect.bottom + 4;
    }
  }

  function renderDemo() {
    if (!els.list) return;
    var clips = DEMO_CLIPS[state.lang] || DEMO_CLIPS.zh;
    var results = filterClips();
    state.results = results;
    if (state.selected >= results.length) state.selected = Math.max(0, results.length - 1);
    if (state.selected < 0) state.selected = 0;

    els.list.innerHTML = "";
    if (!results.length) {
      var empty = ensureEmptyState();
      els.list.hidden = true;
      empty.hidden = false;
      els.emptyTitle.textContent = t("demo.emptyTitle");
      els.emptyBody.textContent = t("demo.emptyBody");
      els.input.setAttribute("aria-expanded", "true");
      updateCount();
      return;
    }
    if (els.empty) els.empty.hidden = true;
    els.list.hidden = false;
    els.input.setAttribute("aria-expanded", "true");

    var tokens = getTokens();
    var fragment = document.createDocumentFragment();
    results.forEach(function (clip, index) {
      var row = document.createElement("li");
      row.className = "demo-row" + (clip.pinned ? " pinned" : "") + (index === state.selected ? " selected" : "");
      row.id = "demo-opt-" + index;
      row.setAttribute("role", "option");
      row.setAttribute("aria-selected", index === state.selected ? "true" : "false");
      row.dataset.index = String(index);

      var badge = document.createElement("span");
      badge.className = "demo-badge" + (clip.pinned ? " pinned" : "");
      badge.setAttribute("aria-hidden", "true");
      badge.textContent = clip.pinned ? "★" : "TXT";

      var text = document.createElement("span");
      text.className = "demo-text";
      if (tokens.length) text.innerHTML = highlight(clip.content, tokens);
      else text.textContent = clip.content;

      var tag = document.createElement("span");
      tag.className = "demo-tag";
      tag.textContent = clip.tag;

      var time = document.createElement("span");
      time.className = "demo-time";
      time.textContent = clip.time;

      row.appendChild(badge);
      row.appendChild(text);
      row.appendChild(tag);
      row.appendChild(time);
      fragment.appendChild(row);
    });
    els.list.appendChild(fragment);
    els.list.scrollTop = 0;
    applySelection(false);
    updateCount();
  }

  function showToast(message) {
    if (!els.toast) return;
    els.toast.textContent = message;
    els.toast.classList.add("show");
    window.clearTimeout(state.toastTimer);
    state.toastTimer = window.setTimeout(function () { els.toast.classList.remove("show"); }, 2600);
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(function () { return true; }).catch(function () { return fallbackCopy(text); });
    }
    return Promise.resolve(fallbackCopy(text));
  }

  function fallbackCopy(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.top = "-1000px";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (err) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }

  function chooseDemoClip(index) {
    var clip = state.results[index];
    if (!clip) return;
    state.selected = index;
    applySelection(true);
    copyText(clip.content).then(function (ok) {
      showToast(ok ? t("demo.copied", { preview: preview(clip.content, 30) }) : t("demo.copyFail"));
    });
  }

  function bindDemo() {
    els.input = document.getElementById("demo-input");
    els.list = document.getElementById("demo-list");
    els.listWrap = els.list ? els.list.parentElement : null;
    els.toast = document.getElementById("demo-toast");
    els.count = document.getElementById("demo-count");
    if (!els.input || !els.list || !els.listWrap) return;
    els.empty = null;

    els.input.setAttribute("role", "combobox");
    els.input.setAttribute("aria-haspopup", "listbox");
    els.input.setAttribute("aria-controls", "demo-list");
    els.input.setAttribute("aria-autocomplete", "list");

    els.input.addEventListener("input", function () {
      state.query = els.input.value || "";
      state.selected = 0;
      renderDemo();
    });

    els.input.addEventListener("keydown", function (event) {
      var count = state.results.length;
      if (event.key === "ArrowDown") {
        event.preventDefault();
        if (!count) return;
        state.selected = (state.selected + 1) % count;
        applySelection(true);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        if (!count) return;
        state.selected = (state.selected - 1 + count) % count;
        applySelection(true);
      } else if (event.key === "Enter") {
        event.preventDefault();
        if (count) chooseDemoClip(state.selected);
      } else if (event.key === "Escape") {
        if (!els.input.value) return;
        event.preventDefault();
        els.input.value = "";
        state.query = "";
        state.selected = 0;
        renderDemo();
        showToast(t("demo.cleared"));
      }
    });

    els.list.addEventListener("click", function (event) {
      var row = event.target.closest ? event.target.closest(".demo-row") : null;
      if (!row) return;
      var index = Number(row.dataset.index);
      if (!Number.isNaN(index)) chooseDemoClip(index);
    });

    document.addEventListener("keydown", function (event) {
      if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
      var target = event.target;
      var tag = target && target.tagName ? target.tagName.toLowerCase() : "";
      if (tag === "input" || tag === "textarea" || tag === "select" || (target && target.isContentEditable)) return;
      event.preventDefault();
      els.input.focus({ preventScroll: true });
      els.input.scrollIntoView({ block: "center", behavior: reduceMotion ? "auto" : "smooth" });
    });
  }

  /* ---------- Language switch ---------- */
  function bindLanguage() {
    var buttons = document.querySelectorAll(".lang-switch button");
    Array.prototype.forEach.call(buttons, function (button) {
      button.addEventListener("click", function () {
        var lang = button.getAttribute("data-lang");
        if (lang !== "zh" && lang !== "en") return;
        if (lang === state.lang) return;
        try { window.localStorage.setItem("pastequill-lang", lang); } catch (err) { /* private mode */ }
        try { window.history.replaceState(null, "", lang === "en" ? "?lang=en" : window.location.pathname); } catch (err2) { /* file:// */ }
        applyLanguage(lang);
      });
    });
  }

  /* ---------- Copy buttons ---------- */
  function bindCopyButtons() {
    Array.prototype.forEach.call(document.querySelectorAll(".copy-btn"), function (button) {
      var timer = null;
      var originalKey = button.getAttribute("data-i18n") || null;
      var label = button.querySelector("span[data-i18n]");
      var labelKey = label ? label.getAttribute("data-i18n") : button.getAttribute("data-copied-key");
      var resetKey = button.getAttribute("data-i18n-raw") || labelKey || "mcp.copy";
      if (originalKey) resetKey = originalKey;
      button.addEventListener("click", function () {
        var target = document.getElementById(button.getAttribute("data-copy-target"));
        if (!target) return;
        var text = target.textContent.replace(/^\s+|\s+$/g, "");
        copyText(text).then(function (ok) {
          var shown = ok ? t(button.getAttribute("data-copied-key")) : t("copy.failed");
          if (label) label.textContent = shown; else button.textContent = shown;
          button.classList.toggle("copied", ok);
          window.clearTimeout(timer);
          timer = window.setTimeout(function () {
            if (label) label.textContent = t(resetKey); else button.textContent = t(resetKey);
            button.classList.remove("copied");
          }, 2200);
        });
      });
    });
  }

  /* ---------- Reveal on scroll + card spotlight ---------- */
  function bindReveal() {
    var items = document.querySelectorAll(".reveal");
    if (!("IntersectionObserver" in window) || reduceMotion) {
      Array.prototype.forEach.call(items, function (el) { el.classList.add("is-visible"); });
      return;
    }
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -36px 0px" });
    state.revealObserver = observer;
    Array.prototype.forEach.call(items, function (el) { observer.observe(el); });
  }

  function bindSpotlight() {
    if (!window.matchMedia || !window.matchMedia("(hover: hover)").matches) return;
    Array.prototype.forEach.call(document.querySelectorAll(".card"), function (card) {
      card.addEventListener("pointermove", function (event) {
        if (event.pointerType === "touch") return;
        var rect = card.getBoundingClientRect();
        card.style.setProperty("--mx", (event.clientX - rect.left) + "px");
        card.style.setProperty("--my", (event.clientY - rect.top) + "px");
      });
    });
  }

  function pickInitialLanguage() {
    var match = /[?&]lang=([^&#]+)/.exec(window.location.search || "");
    if (match && (match[1] === "en" || match[1] === "zh")) return match[1];
    try {
      var saved = window.localStorage.getItem("pastequill-lang");
      if (saved === "en" || saved === "zh") return saved;
    } catch (err) { /* ignore */ }
    return "zh";
  }

  function init() {
    document.documentElement.classList.add("js");
    bindDemo();
    bindLanguage();
    bindCopyButtons();
    bindReveal();
    bindSpotlight();
    applyLanguage(pickInitialLanguage());
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
