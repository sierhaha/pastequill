<p align="center">
  <a href="https://sierhaha.github.io/pastequill/">
    <img src="docs/assets/readme-banner.zh.png" alt="PasteQuill — 复制过的，别再弄丢了。" width="100%">
  </a>
</p>

<p align="center">
  <a href="README.en.md">English</a> · <strong>简体中文</strong>
</p>

<p align="center">
  <a href="https://github.com/sierhaha/pastequill/actions/workflows/ci.yml"><img src="https://github.com/sierhaha/pastequill/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/sierhaha/pastequill/releases/latest"><img src="https://img.shields.io/badge/release-v0.2.0-FF8A5C?style=flat-square&logo=github&logoColor=white" alt="Release v0.2.0"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-6EA8FE?style=flat-square" alt="License: MIT"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/dependencies-0-2EA44F?style=flat-square" alt="Zero runtime dependencies"></a>
  <a href="#平台与限制"><img src="https://img.shields.io/badge/platform-Windows-0078D4?style=flat-square&logo=windows&logoColor=white" alt="Platform: Windows"></a>
</p>

<h3 align="center">本地剪贴板历史，为人和 AI 共用。</h3>

<p align="center">
  一个快捷键找回你复制过的文字；一个 stdio MCP 服务器，让你的 AI 助手也能读到。<br>
  Windows 10 / 11 · Python 3.10+ · SQLite · 零第三方依赖 · 完全离线
</p>

<p align="center">
  <a href="https://sierhaha.github.io/pastequill/"><strong>官方网站</strong></a>
  &nbsp;·&nbsp; <a href="#快速开始"><strong>快速开始</strong></a>
  &nbsp;·&nbsp; <a href="#功能"><strong>功能</strong></a>
  &nbsp;·&nbsp; <a href="#命令行"><strong>命令参考</strong></a>
</p>

**PasteQuill 在后台记住你复制过的文本。** 按 `Win + Alt + V` 呼出搜索面板，输入几个关键词，就能找回、复制或粘贴一条旧剪贴板；它同时内置了一个只监听 stdio 的 [MCP](https://modelcontextprotocol.io/) 服务器，让你本地的 AI 编程助手也能搜索、读取你之前复制过的内容。

没有账号、没有云端、没有遥测，也没有需要付费解锁的「专业版」。

<p align="center">
  <img src="docs/screenshot.png" alt="PasteQuill 搜索面板：顶部是搜索框，下方列出剪贴板历史，第一条已置顶并带星标。" width="860">
  <br>
  <sub>真实截图：按 <code>Win + Alt + V</code> 呼出的搜索面板。置顶条目带 <code>★</code>，底部提示可用按键。</sub>
</p>

## 为什么是 PasteQuill

复制粘贴是电脑上最频繁的动作，但剪贴板本身几乎没有记忆。Windows 自带的 `Win + V` 支持历史，却有两个限制：入口只能是一组固定条目，AI 编程工具也读不到它。PasteQuill 把同一份本地历史交给两个入口：

- **给你**：一个键盘优先、秒开的搜索面板。
- **给 AI 编程助手**：一个 MCP 服务器，通过 `search_clips` / `list_recent` / `get_clip` / `copy_clip` 读取和回写。

它刻意做得很小：只用 Python 标准库和 SQLite，没有守护进程框架、没有 Electron、没有远程依赖。小，才容易读、容易测试，也才可能被长期维护。

## 功能

| ⚡ 呼之即来，键落即走 | 🧠 你的 AI 助手也能读到 |
| :--- | :--- |
| 默认 `Win + Alt + V` 呼出面板。直接输入关键词筛选，`↑` `↓` 选择，`Enter` 或双击把全文复制回剪贴板并关闭，回到编辑器 `Ctrl + V`。 | 内置零依赖的 stdio MCP 服务器，提供 `search_clips`、`list_recent`、`get_clip`、`copy_clip` 四个工具。它直接读写同一个 SQLite 数据库，`run` 没开时也能查。 |
| **🔍 为日常文本准备的搜索** | **🔒 本地优先，小到可以托付** |
| 多个关键词用空格分隔，全部命中才返回；大小写不敏感。中文、命令、报错栈、URL 都能搜，默认只做可预测的字面子串匹配。 | 零第三方运行依赖，只有 Python 标准库 + SQLite；没有网络代码、遥测或自动更新。只保存文本，尊重剪贴板排除标记，置顶条目永不被自动清理。 |

还有这些：

- **自动记录与去重**：按内容 SHA-256 去重并累计复制次数；按 `max_items` 和 `retention_days` 自动淘汰旧条目。
- **完整的本地管理**：置顶、删除、清空、统计；同一数据目录只运行一个守护进程，`pastequill stop` 会请求优雅退出。
- **当前用户级开机自启**：`pastequill autostart enable` 写入 `HKCU\...\Run`，不需要管理员权限。
- **一键自检**：`pastequill doctor` 检查 Python、Tk、数据目录、配置、数据库、剪贴板和热键。
- **可选自动粘贴**：`auto_paste` 默认关闭；打开后选中条目会尝试切回原窗口并模拟 `Ctrl + V`。

## 安装

需要 Windows 10/11 和 Python 3.10+（已在 3.12 上验证）。从源码安装，不需要管理员权限：

```powershell
git clone https://github.com/sierhaha/pastequill.git
cd pastequill
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
```

如果 PowerShell 不允许激活虚拟环境，可以直接调用其中的可执行文件；或者先 `.\.venv\Scripts\Activate.ps1`，之后就可以直接输入 `pastequill`。下面的示例假设 `pastequill` 已在 PATH 中；没有的话用 `.\.venv\Scripts\pastequill.exe` 或 `python -m pastequill` 代替。

> 当前版本尚未发布到 PyPI，请从源码安装；也可以到 [Releases](https://github.com/sierhaha/pastequill/releases/latest) 下载 `v0.2.0` 的 wheel 或源码包。开发与测试见[参与贡献](CONTRIBUTING.md)。

## 快速开始

```powershell
pastequill doctor      # 检查环境、配置、Tk、剪贴板和热键
pastequill run         # 启动剪贴板监听（前台运行）
```

1. 复制两段文字，比如一个命令、一段报错、一句中文。
2. 按 **`Win + Alt + V`** 打开搜索面板。它会尝试出现在鼠标所在的显示器上，并保持在屏幕工作区内。
3. 输入关键词（多个词表示「都要包含」），用 `↑` `↓` 选中，按 `Enter` 或双击：全文回到剪贴板，面板关闭。
4. 回到编辑器里 `Ctrl + V` 粘贴即可。

在运行 `run` 的窗口按 `Ctrl + C`，或另开终端执行 `pastequill stop`，都可以让守护进程优雅退出。

想让它在登录后自动在后台运行：

```powershell
pastequill autostart enable
pastequill status
```

### 面板内的按键

| 按键 | 作用 |
| --- | --- |
| 直接输入 | 筛选；停顿约 90 ms 后刷新结果 |
| `↑` / `↓` | 上下移动选择（循环） |
| `PageUp` / `PageDown` | 每次移动 5 条 |
| `Home` / `End` | 跳到第一条 / 最后一条 |
| `Enter` | 把选中条目的全文复制回剪贴板并关闭面板 |
| 鼠标双击 | 同 `Enter` |
| 鼠标单击 / 滚轮 | 选中点击的那一条 / 上下一格移动选择 |
| 搜索框右侧 `×` | 清空当前筛选，回到全部记录 |
| `Esc` | 关闭面板 |

置顶条目排在最前，前面带 `★`。面板只有一个小窗口，不会在任务栏留下第二个图标。

### 可选：选择后自动粘贴

默认关闭。把配置里的 `auto_paste` 改为 `true` 并重启守护进程后，在面板中选中的文本不仅会回到剪贴板，还会尝试把焦点切回呼出面板之前的窗口并模拟一次 `Ctrl + V`。这对终端、远程桌面或输入法的兼容性因环境而异；如果遇到问题，保持 `auto_paste` 为 `false` 即可。

## 命令行

```
pastequill [--version] <command> [options]
```

| 命令 | 说明 |
| --- | --- |
| `run` | 启动剪贴板监听（Windows 守护进程；已有实例在跑会拒绝启动） |
| `palette` | 单独打开一次搜索面板，不启动守护进程 |
| `list [-n N] [--offset N] [--pinned] [--json]` | 列出剪贴板历史（默认 20 条，最新的在前） |
| `search QUERY... [-n N] [--json]` | 关键词搜索，多个词需要全部出现 |
| `get ID [--json]` | 打印某条的完整内容 |
| `copy ID` | 把某条写回剪贴板（Windows） |
| `add TEXT...` / `add --stdin` | 手动向历史里加一条文本 |
| `pin ID [--off]` | 置顶 / 取消置顶 |
| `rm ID` | 删除一条历史 |
| `clear [--all] [--yes]` | 清理历史；默认保留置顶条目，非交互终端需加 `--yes` |
| `stats [--json]` | 总条数、置顶数、字符数、时间范围、数据库大小 |
| `config` | 打印生效中的配置与数据文件路径（JSON） |
| `mcp` | 在本机 stdio 上启动 MCP 服务器 |
| `status` | 守护进程在运行返回 0，否则返回 1 |
| `stop` | 请求守护进程优雅停止（最多等 3 秒） |
| `autostart [status\|enable\|disable]` | 查看 / 设置 / 取消登录后自启 |
| `doctor [--json]` | 环境与健康自检 |

退出码：`0` 成功；`1` 一般错误（例如 `status` 未运行、`doctor` 未通过）；`2` 配置错误（会打印原因）；`130` 用户中断。

几个例子：

```powershell
pastequill list -n 10
pastequill search docker 部署
pastequill get 42
pastequill copy 42
pastequill pin 42
pastequill pin 42 --off
pastequill add "一段想留着以后用的文字"
Get-Content .\notes.txt -Raw | pastequill add --stdin
pastequill clear --yes          # 清掉未置顶的
pastequill clear --all --yes    # 连置顶一起清空
```

> `pastequill` 默认使用真正的剪贴板（会替换你当前复制的内容）。自动化或试玩时请用 `PASTEQUILL_HOME` 指向临时目录并配合 `add` / `list`。

## 配置

配置文件位于数据目录下，默认路径为 `%LOCALAPPDATA%\PasteQuill\config.json`。可以手动创建；文件中的所有字段都可省略，省略即取默认值。**未知字段会被拒绝**，以免拼错的配置悄悄失效。`pastequill config` 会打印完整路径与生效配置。

```json
{
  "max_items": 2000,
  "retention_days": 90,
  "max_chars": 200000,
  "poll_interval_ms": 250,
  "hotkey": "win+alt+v",
  "ignore_patterns": [],
  "auto_paste": false,
  "palette_limit": 50
}
```

| 字段 | 默认值 | 说明 |
| --- | --- | --- |
| `max_items` | `2000` | 历史最多保留多少条（允许范围 `0`–`10000000`）。`0` 表示不按条数淘汰。置顶条目计入预算但永不被清理；未置顶的最新一条总会保留。 |
| `retention_days` | `90` | 未置顶条目保留多少天（`0`–`36500`）。`0` 表示不按天数淘汰。 |
| `max_chars` | `200000` | 单条文本最大字符数；超过的会被跳过（`1`–`100000000`）。 |
| `poll_interval_ms` | `250` | 检查剪贴板变化的间隔，单位毫秒（`50`–`60000`）。 |
| `hotkey` | `"win+alt+v"` | 呼出面板的全局热键。至少包含一个修饰键（`ctrl`、`alt`、`shift`、`win`）和一个键，例如 `"win+alt+v"` 或 `"ctrl+shift+v"`（不区分大小写）。设为 `""` 可以禁用热键；此时守护进程仍在记录，只是不弹出面板。 |
| `ignore_patterns` | `[]` | Python 正则表达式列表；任意一条在文本任意位置匹配，就跳过该文本。 |
| `auto_paste` | `false` | 是否启用「选中后自动粘贴」功能，详见上文。 |
| `palette_limit` | `50` | 面板一次最多显示多少条匹配结果（`1`–`200`）。 |

修改配置后需要重启守护进程（`pastequill stop`，再 `pastequill run`）。`doctor` 自检可以帮你确认配置是否合法：

```powershell
pastequill config
pastequill doctor
```

一些敏感文本保护示例：

```json
{
  "ignore_patterns": [
    "(?i)password",
    "(?i)passwd",
    "BEGIN (RSA|OPENSSH|EC) PRIVATE KEY",
    "(?i)\\b(api[_-]?key|secret|token)\\s*[:=]"
  ]
}
```

正则过滤只是额外的安全网，不能保证识别所有秘密。真正可靠的排除来自写入方设置的剪贴板排除标记（PasteQuill 已遵守），以及你自己不把敏感内容放进剪贴板历史。

### 数据存在哪里

默认数据目录为 `%LOCALAPPDATA%\PasteQuill`，其中：

| 文件 | 内容 |
| --- | --- |
| `config.json` | 配置（可选） |
| `clips.db` | 剪贴板历史，SQLite 数据库（未加密，权限随你的 Windows 账户） |
| `daemon.pid` | 运行中的守护进程 PID（正常退出时删除） |

设置环境变量 `PASTEQUILL_HOME` 可以整体改变数据目录，适合便携使用、自动化测试或隔离不同用途的历史。在非 Windows 系统上，默认目录为 `$XDG_DATA_HOME/pastequill` 或 `~/.local/share/pastequill`。

## 给 AI 助手：MCP 服务器

`pastequill mcp` 是一个只走标准输入 / 输出的 MCP 服务器（JSON-RPC 2.0，逐行消息）。它不依赖守护进程，直接读写同一个 SQLite 数据库，因此即使 `run` 没开，也可以让助手搜索你已经记录的历史。

在 MCP 客户端的配置中添加（这是通用的 `mcpServers` 形式，具体位置取决于你使用的客户端）：

```json
{
  "mcpServers": {
    "pastequill": {
      "command": "pastequill",
      "args": ["mcp"]
    }
  }
}
```

如果客户端找不到 `pastequill`，请把 `command` 改成 `pastequill.exe` 的绝对路径，或改成安装了 PasteQuill 的那个 Python 解释器的绝对路径，并把 `args` 写成 `["-m", "pastequill", "mcp"]`。如果守护进程使用了自定义的 `PASTEQUILL_HOME`，请在这个服务器的启动环境里设置同一个变量。

提供的工具（返回内容都放在 MCP 的 `content[0].text` 中）：

| 工具 | 参数 | 返回 / 行为 |
| --- | --- | --- |
| `search_clips` | `query`（可选，空串等于最近）、`limit`（1–50，默认 10）、`pinned_only`（默认 `false`） | `{count, clips: [...]}`，每条含 `id`、`preview`（最多 200 字符）、`chars`、`pinned`、`copies`、`created_at` |
| `list_recent` | `limit`（1–50，默认 10）、`pinned_only` | 同上，按置顶优先、然后时间倒序 |
| `get_clip` | `id`（必填，正整数） | 单条的完整 `content` 及元数据 |
| `copy_clip` | `id`（必填） | 把该条全文写回 Windows 剪贴板，返回 `{copied: true, id, chars}` |

服务器在初始化说明中告诉助手：只在用户明确要求把某条内容放回剪贴板时才调用 `copy_clip`；其余工具只读。`copy_clip` 在非 Windows 上会返回 `isError: true`。如果你实现了自己的 MCP 客户端，请把它当作有潜在敏感数据的本地工具，并在调用写入类动作前征求用户同意。

MCP 本身不联网；它只通过你和客户端之间的 stdio 管道通信。

## 隐私与安全

- **全部在本地。** PasteQuill 没有遥测、自动更新、崩溃上报或任何网络代码。
- **剪贴板的排除标记会被尊重。** 写入方设置了「排除在剪贴板历史之外 / 不监控」标记（例如密码管理器）的内容不会被记录。
- **只保存文本。** 不保存图片、文件、HTML 或其他格式；文本按原样存进 SQLite。
- **历史未加密。** 数据库受你的 Windows 账户和磁盘权限保护。使用共享电脑或高敏感环境时，请缩短 `retention_days`、配置 `ignore_patterns`，或定期 `clear`。不要把 `clips.db` 或 `config.json` 提交到公开仓库。
- **MCP 能读到历史全文。** 接入的客户端或 AI 助手可以看到查询结果；请只连接你信任的客户端，并注意它可能把工具结果发送给它自己的模型服务。
- **数据的保留期限只在写入新记录时触发清理。** 如果长时间不再复制任何内容，数据库里的旧条目会保留到下一次 `add`。

发现安全问题请按 [SECURITY.md](SECURITY.md) 私下报告，不要直接公开利用细节。

## 平台与限制（v0.2.0）

- **Windows 10/11 是主要支持平台。** 剪贴板监听与回写、全局热键、搜索面板、`copy`、`autostart` 都依赖 Windows API。
- 在 Linux / macOS 上（无桌面环境）可以运行存储、搜索和 MCP 等逻辑，相关测试会在这些平台运行；剪贴板相关测试会被跳过。如出现平台相关问题，欢迎报告。
- **只监听文本剪贴板**（`CF_UNICODETEXT`）；不追踪图片、文件或富文本。
- **搜索是字面量子串匹配**，多个词是 AND，不做模糊拼写、正则或拼音；对几千条历史足够快。
- **单实例**：同一个数据目录只允许一个正在监听的守护进程。PID 文件存在但进程已死时，`doctor` 会报告，下一次 `run` 会接管。
- **尚未在系统托盘提供图标**：守护进程在后台无窗口运行；用 `pastequill stop` 停止，或把 `run` 放在终端里。
- 默认热键 `Win + Alt + V` 可能被其他软件占用。如果 `run` 打印热键不可用的警告，请修改 `hotkey`；弹不出面板时先看 `pastequill doctor`。
- 尚无自动更新与安装包，需通过源码安装；当前版本号是 `0.2.0`（Alpha）。在 `1.0` 之前接口与配置可能发生不兼容变化，但会在 [CHANGELOG](CHANGELOG.md) 中说明。

## 为什么适合长期维护

- **极小的攻击面与依赖面**：运行时零第三方依赖，只有 Python 标准库 + SQLite。
- **单一数据文件 + 显式 CLI**：出问题时能用 `pastequill list`、`get`、`config` 直接定位与导出，不依赖 GUI。
- **数据结构简单**：所有测试都可以在临时目录用 `PASTEQUILL_HOME` 隔离运行。
- **CI**：GitHub Actions 在 Windows 与 Linux、Python 3.10–3.13 上跑测试，并验证源码包与 wheel 的构建。
- **版本与变更记录**：遵循 [Keep a Changelog](https://keepachangelog.com/)，安全修复会写进更新日志。
- **诚实的边界**：这是一个小而专注的工具，不追求变成平台。尚未实现的功能会放在下面的路线图里，而不是含糊承诺。

## 路线图与欢迎的贡献

优先级从高到低，欢迎在 Issue 中讨论或认领：

- **更扎实的真机覆盖**：更多 Windows 版本 / 输入法 / 多显示器的回归记录。
- **可选的数据库加密**：依赖系统 DPAPI 或 SQLCipher；目前是未加密 SQLite。
- **搜索体验**：可选的大小写敏感 / 正则搜索、拼音首字母索引，仍保持默认可预测。
- **导入 / 导出**与按日期清理。
- **多语言界面**（目前为简体中文界面）和更完整的英文文档。
- **系统托盘图标**与暂停记录的快捷开关。
- 图片等其它剪贴板格式：暂不在核心路线内，原因是存储与隐私模型会显著复杂化。

提交前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。对长期维护而言，**一个清楚的小 PR、一个好的复现步骤、一个准确的 Issue** 都同样有价值。

## 开发与测试

```powershell
git clone https://github.com/sierhaha/pastequill.git
cd pastequill
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
```

单元测试不需要 Windows 桌面，也不会动你的剪贴板或真实数据目录；它们使用临时 `PASTEQUILL_HOME`。标记为 `live` 的测试会**真实读写剪贴板、创建窗口并注册热键**，因此默认跳过，需要显式开启：

```powershell
$env:PASTEQUILL_LIVE = "1"
.\.venv\Scripts\python.exe -m pytest -m live
Remove-Item Env:\PASTEQUILL_LIVE
```

运行 live 测试前请关掉正在运行的 PasteQuill 守护进程并保存剪贴板里需要保留的内容。CI 只运行离线测试。

模块地图：

| 模块 | 职责 |
| --- | --- |
| `config.py` | 数据目录、默认配置、配置读取与校验 |
| `store.py` | SQLite 存储、搜索、置顶、清理与统计 |
| `winclip.py` | Windows 剪贴板与相关 API 的 `ctypes` 封装（含 DPI 感知、光标所在显示器工作区） |
| `hotkey.py` | 全局热键解析与注册 |
| `watcher.py` | 轮询循环、`WatcherCore`、守护进程生命周期与停止请求 |
| `palette.py` | Tk 搜索面板 |
| `mcp_server.py` | MCP 协议与四个工具的实现，仅使用标准库 |
| `autostart.py` | 当前用户登录自启（注册表 `Run` 项） |
| `cli.py` | 命令行入口与子命令 |
| `tests/` | 单元测试与 `live` 真机测试 |

## 许可证

[MIT](LICENSE) © 2026 sierhaha

---

<p align="center">
  <sub>为每天复制粘贴的人（以及他们的 AI）而做。<br>
  <a href="https://sierhaha.github.io/pastequill/">官网</a> ·
  <a href="https://github.com/sierhaha/pastequill/issues">问题反馈</a> ·
  <a href="https://github.com/sierhaha/pastequill/pulls">参与贡献</a> ·
  <a href="CHANGELOG.md">更新日志</a><br>
  PR 与 Issue 欢迎使用中文或英文。
  </sub>
</p>
