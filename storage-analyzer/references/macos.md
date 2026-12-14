# macOS 数据布局与分级参考

分析 macOS 扫描结果时读这份。讲"东西存在哪、怎么辨认、归哪一级"。

## APFS 容器与多卷空间共享（必读核心机制）

macOS 现代文件系统为 APFS（Apple File System）。分析磁盘占用时切勿仅按传统单个分区理解：

1. **容器内多卷动态共享池（Space Sharing）**：
   - 物理 SSD 上划分出一个 APFS Container，容器内多个卷（Volume）共享同一个总容量池与空闲空间。
   - **Data 卷**（挂载于 `/System/Volumes/Data`）：存放全部用户主目录、应用与可写数据。
   - **macOS 系统保留卷**：包含只读 Sealed System Snapshot (`Macintosh HD`)、`Preboot`（系统固件与启动引导内核，常达 10~20 GB）、`VM`（虚拟内存 swapfile 与休眠镜像 sleepimage）、`Recovery`（恢复系统）以及 `Update` 临时增量。
   - **容量核算公式**：
     $$\text{容器总物理容量} = \text{Data 卷已用} + \text{系统保留卷开销 (Preboot + Snapshot + VM + Recovery)} + \text{容器空闲可用}$$
   - **为什么 `df -h` 与容器总占用有差额？**：`df -h /` 或 `df -h /System/Volumes/Data` 仅展示 Data 卷自身已用空间（如 148 GiB），而物理容器已用包含了只读系统卷与 Preboot/VM 开销（合计常有 40~55 GB）。`scan.py` 会自动通过 `diskutil apfs list` 动态解析各卷角色与物理基准，报告中会以独立的紫段清晰呈现"系统卷保留"。

2. **APFS Copy-on-Write (CoW) 与 `clonefile()` 克隆体表象**：
   - APFS 支持亚秒级零拷贝克隆（`clonefile`）。克隆出的文件或 bundle 拥有完整独立的目录树和 inode，但底层物理 extents 完全共享同一批存储块。
   - **典型现象（Chrome 代码签名克隆）**：Chrome 或 Electron 应用在更新及执行代码签名验证时，会在 `/private/var/folders/.../X/com.google.Chrome.code_sign_clone/` 产生数十个克隆副本。
   - **根因与复发**：Chrome 正常优雅退出时会自行清理这些克隆；用 SIGKILL 结束 Chrome 的自动化会话（Selenium/Playwright 等自动化浏览器）会跳过清理，克隆就此滞留。它们随每次启动重新积累，属正常表象不是持续增长——修复方向是让自动化优雅退出，或定期清理该目录；长期建议里可提“让自动化会话用优雅退出代替 SIGKILL”。
   - **`du` 统计的逻辑膨胀陷阱**：标准 Unix `du` 是按逻辑文件大小累加遍历的，无法识别跨目录的 APFS CoW 块共享。30 个 2.1 GB 的 Chrome 克隆包在 `du` 视角下看似占用了 60+ GB，但实际物理磁盘上只占一份应用本体加上极少量的修改差分块。
   - **报告处置规则**：`scan.py` 会自动聚合带有 `clone` 或大量重复前缀的目录聚类为 `(apparent)` 并打上 `CoW 块共享` 徽标。在给出预估释放空间时，**绝不可**直接将克隆副本的逻辑总和作为可释放空间宣称，应明确向用户说明其为 CoW 块共享，实际释放仅为增量差分。

## 关键目录与扩展排查点

| 目录 | 装什么 | 典型分级 | 说明 |
|---|---|---|---|
| `~/Library/Caches/*` | 应用/工具缓存（浏览器、Homebrew、pip、playwright） | 🟢 可自动清 | 可再生 |
| `~/.cache/*`、`~/.npm`、`~/.cargo`、`~/.gradle`、`~/.m2` | 开发缓存工具链 | 🟢 | 可再生 |
| `~/Library/Developer/Xcode/DerivedData` | Xcode 构建产物 | 🟢 | 可安全直接删除 |
| `/Library/Developer/CoreSimulator` 或 `~/Library/Developer/CoreSimulator` | iOS/watchOS 模拟器 Runtime 与设备镜像 | 🟢/🟡 | 运行时可用 `xcrun simctl runtime list` 查看；废弃版本可彻底安全卸载 |
| `/Library/Developer/CommandLineTools` | Xcode 命令行工具链 | 🔴 | 属开发基座，不建议手删 |
| `/usr/local/texlive` | TeX Live 完整科学排版发行版（常达 8~12 GB） | 🟡/🔴 | 若已不再使用 LaTeX 可走官方卸载卸载 |
| `/opt/homebrew` 或 `/usr/local/Homebrew` | Homebrew 包管理器根目录 | 🟡/🔴 | 谨慎删除，优先用 `brew cleanup --prune=all` |
| `~/.local/share/*` | 现代 CLI/开发工具数据（AI 本地模型、搜索索引、虚拟机等） | 🟡 | `scan.py` 会自适应下钻该目录 |
| `~/.config/colima`、`~/.orbstack` | 容器虚拟机磁盘（Lima/Colima/OrbStack qcow2 镜像） | 🟡 | 随容器运行膨胀，清退无用容器可收缩 |
| `/private/var/folders/<xx>/<hash>/X` | 应用临时克隆区（Chrome code-sign 克隆等，`scan.py` 的 `var_folders` 组） | 🟢（克隆集群） | CoW 块共享，删的是表象不是实体；删前确认没有应用正在启动 |
| `/private/var/folders/<xx>/<hash>/T` | 本机用户临时区（构建工具与自动化脚本的 dbt/pytest 转储等，`var_folders` 组） | 🟡 | 可能有运行中的进程正在使用，删前用 `lsof`/进程 cwd 确认归属 |
| `~/.local/share/ticket-review/runs` | ticket-review 评审运行包；`inputs/repo.extras` 是目标仓库的整份快照（单次可达 4~11 GB），报告本身只有几 KB | 🟢(超过保留期的)/🟡(近期) | 保留 report.md 与 trace，按保留期只清 `inputs/repo.extras`；这是重度自动化机器上最典型的真实空间增长源 |
| `~/.treehouse/<repo>-<hash>` | treehouse 任务工作树，多为未登记的孤儿 | 🟡 | 绝不进绿灯；先 `treehouse status` 看注册状态，再查活跃进程 cwd（lsof/pgrep），`git status` 干净后用 `treehouse destroy` 或核对无进程后删除 |
| `~/.no-mistakes/{repos,worktrees,eval,evidence}` | 验证流水线状态与历史证据 | 🟡 | 优先走工具自身清理入口，不动 state.sqlite |
| `~/Library/Containers/<UUID 或 bundleid>` | 沙盒应用数据（聊天记录、离线视频、设置） | 🟡 | 多为用户数据 |
| `~/Library/Application Support/*` | 应用数据（Chrome Profile、Claude VM、飞书） | 🟡 | 用户日常数据 |
| `~/Downloads` 里的 .dmg/.pkg | 安装包残留 | 🟢 | 安装后可安全移废纸篓 |
| `/Applications/*.app` | 应用本体 | 🔴 | 仅当重复/想卸时上灯，否则归蓝色 |
| `/System/Volumes/Data/System/Library/AssetsV2` | Siri 语音包、字体、移动资源 | 不上灯 | 系统管理只读资源，由系统按需调度 |

## 辨认"神秘 UUID 容器"

`~/Library/Containers/` 下 UUID 命名的大目录，要查清属于哪个 App：
- `ls` 进 `Data/Documents/`、`Data/Library/`，找带 bundle id 的子目录（如 `com.bilibili.bbad` → 哔哩哔哩）
- 大头常藏在隐藏目录（如 `.Downloads/` 里的 `.bilitask` 离线视频）
- 仍只读，别动文件

## 间接释放（写进 long_term，不上红灯）

- 系统"可清除空间"磁盘紧张时自动回收
- 重启释放部分 swap / 临时快照
- `brew cleanup --prune=all`、清 Xcode DerivedData
- 调整 Time Machine 本地快照保留策略：`tmutil listlocalsnapshots /`
- 模拟器清理：`xcrun simctl delete unavailable` 与 `xcrun simctl erase all`

## 删除机制

`server.py` 在 macOS 用 osascript 调访达入废纸篓；首次弹自动化授权，点允许。
