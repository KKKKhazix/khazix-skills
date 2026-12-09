---
name: storage-analyzer
description: >
  macOS / Windows / Linux 只读存储分析助手（自动识别系统）。扫描整机磁盘占用，找出
  占空间大户，把每一项分成 🟢可自动清理 / 🟡需人工判断 / 🔴谨慎清理 三级并给出
  可执行处置方案，生成排版精美、可折叠、命令可一键复制的交互式 HTML 报告，并可
  起本地服务在网页上一键删除（移废纸篓/直接删）。扫描全程只读。务必在以下场景
  使用：用户说"存储分析""磁盘满了""C盘/硬盘满了""空间不够""清理空间"
  "清理磁盘""占空间""哪些东西占地方""帮我看看存储""看一下电脑存储/空间"
  "存储空间""电脑空间不够""内存满了/不够/不足""看下内存/存储"（中文口语里
  "内存"常指存储空间）"storage analysis""disk cleanup""清缓存""磁盘清理"；
  或用户抱怨电脑没空间、想知道什么东西吃硬盘、想要清理建议时。注意：若用户明确
  指运行内存/RAM（如"哪个进程吃内存""内存占用高"想看活动监视器），那是 RAM
  不是存储，不属于本 skill。
---

# Storage Analyzer

对 macOS / Windows / Linux 做一次只读存储分析，产出交互式 HTML 报告。流程：扫描 → 分析分级 → 生成网页 → 打开。

## 铁律

- **全程只读。** 只能跑扫描/统计/列目录/读元信息（df、du、diskutil、stat、ls）。扫描阶段不执行删除、移动、清空回收站或改权限。
- **清理必须有明确授权。** 只请求分析不等于授权删除；用户已批准具体对象时，Agent 可在相同边界内代为操作，无需要求再点一次浏览器。网页按钮保留逐次确认。
- **估算标注清楚。** 涉及"可释放空间"一律说明是估算值。
- **路径、命令保留原文不翻译。**

## 执行流程

### Step 1 扫描（只读）

从宿主当前加载的 Skill 位置取得实际绝对目录并设为 `STORAGE_SKILL_DIR`；每个新 shell 都要重新赋值。输出写入当前任务的工作目录，脚本使用带引号的绝对路径：

```bash
python3 "$STORAGE_SKILL_DIR/scripts/scan.py" > storage_scan.json
```

`scan.py` 自动识别系统（`sys.platform`）：
- **macOS**：通过 `stat` + `diskutil apfs list` 自动发现 APFS 容器动态边界、物理总容量、空闲容量及所有卷角色（Data 卷、Preboot、只读系统快照、VM 交换、Recovery），多线程并发扫描 home、library、caches、containers、group_containers、app_support、applications、downloads、dev_caches，并自适应下钻 `home_subdirs`（~/.local/share、~/.config/colima 等）与 `system_storage`（TeX Live、命令行工具、AssetsV2、Chrome CoW 代码签名克隆集群等）与 `var_folders`（本机用户 Darwin 临时区 `…/<hash>/{T,C,X}`：X 聚类 CoW 克隆，T 是构建工具与自动化脚本的临时转储，可能有活跃进程在用），自动聚类 CoW 克隆目录。算大小用 `du -x`（不跨卷）；挂载点会被跳过并写进 `warnings`，例如 Xcode 的 `~/Library/Developer/CoreDevice/DeviceFS`：它是模拟器/设备文件系统的虚拟挂载，显示几十 GB 但不占本盘空间，不要当成清理项。二次深入查看时同样用 `du -x`。
- **Windows**：扫 user_profile、appdata_local、appdata_roaming、temp、downloads、program_files(_x86)、dev_caches，用 `os.scandir` 算大小；`system.disks` 含所有盘符。
- **Linux**：扫 home、`.cache`、`.local/share`、downloads、`/var`、`/tmp`、dev_caches（pip/uv/cargo/npm/go/docker/snap 等），用 `du` 算大小，不跳过挂载点（ZFS 数据集、btrfs 子卷和本盘同池）；`system.disks` 来自 GNU `df`，按 ZFS 池或设备合并，主盘是装着 `/` 的那个（解析失败时降级为根分区信息）。

输出 JSON：`system`（系统/磁盘信息，含 `apfs_container` 容器全貌、`system_overhead` 基础系统保留卷开销、`disk_name` 主盘名 + `disks` 全部盘）+ `groups`（各组子目录大小，已降序、过滤 50MB 以下）。多线程并发处理，macOS 通常 30~90 秒完成；Windows 同次扫描复用子目录统计，避免重复遍历。顶层分组存在父子包含关系，不能直接相加；可释放空间还受硬链接、压缩和回收站保留影响。读取 `warnings`，把其中没读全的路径写进分析结果的 `denied`（报告只渲染 `denied`，不渲染 `warnings`）；被跳过的挂载点在 `summary.overview` 或对话摘要里说明。读不到的目录标 `denied`，需在报告里列出并提示遗漏体量。

Windows 使用 `py -3` 或 `python`；在 PowerShell 用 `py -3 "$STORAGE_SKILL_DIR/scripts/scan.py" | Out-File -Encoding utf8 storage_scan.json`，后续 JSON 读取支持 UTF-8 BOM。PowerShell 同样先设置 `$STORAGE_SKILL_DIR` 为实际绝对目录。

### Step 2 分析与分级

先看 `system.os` 判断系统，读对应的数据布局参考：macOS 读 [references/macos.md](references/macos.md)，Windows 读 [references/windows.md](references/windows.md)，Linux 读 [references/linux.md](references/linux.md)（讲该系统东西存哪、怎么辨认、归哪一级）。然后读 `storage_scan.json` 做这几件事：

1. **挑 Top 5** 占用大户，判定类型（系统资产/应用本体/应用数据/应用缓存/开发缓存/用户文件/媒体内容/下载内容/虚拟机镜像/回收站/其他）。
2. **识别"神秘大目录"**：UUID 命名的 Container、不明的隐藏目录，要追查它属于哪个 App、装的是什么（例如某 97GB 的 UUID Container 实为 Bilibili 离线视频缓存）。必要时 `ls`/`du` 深入一层看清楚，但仍只读。
3. **三级分类 = 清理决策清单，不是全盘点。** 只把"存在'要不要动它'这个决策"的项放进三灯；日常在用的正常应用、操作系统本身、海量零碎小文件没有清理决策，不进三灯，它们落在磁盘条的蓝色"数据卷其他"里。判定标准：
   - 🟢 **可自动清理**：纯缓存、临时文件、安装包残留、明确可再生且不影响功能、不丢用户数据（pip/uv/npm/Xcode DerivedData 等开发缓存、浏览器缓存）。
   - 🟡 **需人工判断**：含用户数据或有判断成本（离线视频、文档、项目代码 node_modules、聊天记录、设计稿）。
     - 每项给内容画像 + 能照着做的处置路径（应用内清理 / 系统工具 / 文件管理器手动审查，三选最合适的写具体，不凑句数）+ 风险提示。
     - 所有橙灯项在服务模式下自动有「在访达/资源管理器/文件管理器打开」按钮，让用户跳过去自己审查删。
     - 该项有一个核实过、删了不破坏 App 的安全子路径时（如 B站离线视频的 `.Downloads` 目录、旧备份目录），给它 `trash_paths` → 网页出现「移到废纸篓」按钮。橙灯只准移废纸篓（可逆），绝不给"直接删除"。App 托管又无安全子路径的（Chrome/微信）只给打开按钮、不给 `trash_paths`。
     - 按钮下方会自动写明注意事项（打开只查看不删、移废纸篓可逆需清空才释放等）。某项在文件管理器里是 App 内部格式、不方便手动挑选时，给它一个 `open_note` 字段做客观说明（会显示在注意事项里）。口吻要中性、像产品说明：直接描述"这里是什么结构、为什么不好手动删、想精细操作该去哪"，不要写成"我发现/提醒注意/看着像没视频"这种暴露排查过程的话。
   - 🔴 **谨慎清理（有决策但不建议手删）**：用户可能想动、但建议别手删的具体项——重复安装的应用、想卸载的大应用、运行中应用的核心数据等。
     - 每项给"为什么不建议手删" + `indirect_release` 写**具体卸载步骤**（自带卸载器 / 启动台长按 / 右键移废纸篓 / AppCleaner 清残留 / App Store 可重装等，要可照做不是空话）。
     - 应用项给 `app_paths`（真实 `.app` 绝对路径数组）→ 网页出现「在文件管理器打开（去卸载）」按钮，定位到 App 让用户自己正规卸载。
     - 红灯不给删除/卸载按钮：应用在系统目录、可能要管理员密码、可能有自带卸载器和残留，后台代删不稳妥。
     - 纯系统文件、APFS 快照不要单独列红卡（没有清理决策），归蓝色即可；系统层面的释放技巧（重启释 swap、Time Machine 快照策略、可清除空间自动回收）写进 `summary.long_term` 长期建议。

不要把项目、git worktree（包括 `.git` 指针文件）、项目依赖或整个开发工具目录当作缓存。Windows 二次查看大小也要排除 junction/symlink，不能只看体积或目录名判断可删。pnpm store 优先 `pnpm store prune`，Go 模块缓存优先 `go clean -modcache`；不提供整个 store、global 或工具安装根目录的删除按钮。硬链接不因删除另一条链接就失效，但也不能把逻辑大小当作一定可释放的空间。

每个 🟢 项要给：预估释放空间、清理前需关闭的进程、可一键复制的清理命令（用移到废纸篓或 App 自身清理入口的安全方式，谨慎用 `rm`；如用 `rm` 必须是明确的缓存子目录）。

**大小字段写干净**：`size` / `size_estimate` 用"约 14 GB""合计约 8.6 GB"即可——"约"已表示估算，不要再加"（估算）"，重复且不专业（模板也会自动去掉这种冗余括号）。可再生属性已由分级标题和按钮说明覆盖，别塞进大小字段。

### Step 3 生成交互报告

把分析结果以 UTF-8 写成 analysis JSON（schema 见 `scripts/build_report.py` 顶部注释）。其中 `system` 把扫描结果里的 `system` 对象原样照抄，不删字段：磁盘总览和多盘列表靠里面的 `disk_name` 和 `disks` 渲染，删了多盘就显示不出来。Windows PowerShell 不用默认 ANSI 写文件，用 `Set-Content -Encoding utf8` 或 Python 的 `encoding="utf-8"`；已有中文变成问号的 JSON 必须从原内容重生成，换字体无法恢复丢失字符。

**🟢 项必须带 `trash_paths`**（具体可删的绝对路径数组，区别于人类可读的 `path` 展示字段）——这是网页删除按钮的前提，漏了按钮就不出现。

**被符号链接引用的目录加 `clear_contents: true`**：清理目标被别的路径以符号链接指着时（如 `~/.cache` → `~/.dev-cache/cache`），给该项加 `"clear_contents": true`，服务端只清空目录里的内容、保留目录本身，链接不会悬空；配套命令也只清内容（如 `find <dir> -mindepth 1 -delete`），不给整目录删除或移废纸篓。判断方法：`ls -ld <路径>` 看是不是 symlink，或 `realpath <路径>` 与展示路径不一致。

**默认用一键删除模式（`server.py`）打开报告**，因为这个 skill 的核心价值就是网页上能直接清理：
```bash
python3 "$STORAGE_SKILL_DIR/scripts/server.py" storage_analysis.json   # 自动开浏览器，Ctrl+C 停，闲置 30 分钟自动退出
```
`server.py` 起在 127.0.0.1 + 随机端口 + 随机 token。🟢 项给「移到废纸篓」(可逆) +「直接删除」(不可逆)；🟡 项给「在访达打开」+（有安全子路径时）「移到废纸篓」。每个删除批次前后各取一次 `df`，响应里带 `measured_freed_kb`，页面在按钮旁显示实测释放量——注意与 du 估算区分：APFS 克隆/硬链接只共享块，删一份副本释放远小于逻辑体积，实测值才是真相；移废纸篓要清空后才释放，实测会显示 ~0；后台有其他写入时实测可能为负，如实展示即可。**安全模型——三套白名单，权限从严到宽**：`rm` 只允许绿灯 `trash_paths`；`trash` 允许绿灯+橙灯 `trash_paths`（橙灯永远不能 rm）；`open`（在文件管理器打开，非破坏性）允许上述全部 + 橙灯真实 `path`。删除请求校验整个批次，限制在用户目录内，拒绝主目录、数据根目录、链接和项目/worktree；应用安装目录仅允许打开。所有请求 Host 校验，操作请求还校验 token，每次点击浏览器先 confirm。osascript/SHFileOperationW 入废纸篓，macOS 首次弹访达自动化授权点允许即可。

仅当用户明确只想要一份可分享/留存的只读文件时，才用静态模式（无删除按钮，因为 `file://` 打开的页面碰不到文件系统）：
```bash
python3 "$STORAGE_SKILL_DIR/scripts/build_report.py" storage_analysis.json storage-report.html
```

**排障：网页上没有删除/移废纸篓按钮** = 要么开的是静态报告（改用 `server.py`），要么 🟢 项漏了 `trash_paths`（补上重启服务）。

报告阅读流（固定顺序）：磁盘总览卡片（容量 + 进度条 + 三色容量 pills + 系统信息，纯数据）→ 占用排行 Top5 → 执行建议 → 🟢🟡🔴 三级可折叠卡片（命令一键复制）→ 长期优化建议。即"现状 → 诊断 → 处方 → 操作 → 预防"。

注意 `summary.overview` 要写成一句话洞察（直接说最大占用是什么、能释放多少），不要重复总/已用/可用数字——那些已在卡片大数字里显示。overview 渲染在"执行建议"小节开头作引子（普通文字），紧接着是 `summary.priority` 优先级清单。

磁盘进度条把"已用"拆成分段：绿(可自动清)+橙(需手动)+红(已识别的不建议动项)+蓝(数据卷其他，自动取 已用−绿−橙−红−系统卷 的余量)+紫(macOS 系统保留卷：Preboot/快照/VM/Recovery)，余下为可用(灰底)。`summary.tier_stats` 的 green / yellow / red 三个值都要以可解析的 GB 数字开头（如 "约 27.8 GB"），脚本从中取数算分段；蓝色段和"数据卷其他"pill 由模板自动算余量。如果存在 APFS 容器信息，还会展开显示各卷角色的容量 chip。

注意：对 APFS CoW 克隆副本（如 Chrome `code_sign_clone` 集群），其在 `du` 统计下呈现为逻辑大小，但由于与宿主 App 共享物理存储块，删除副本仅释放差分块。此类项在分析中应标明 `CoW 块共享`，不要把逻辑大小计入绿灯的预估可释放空间中。

pills 只渲染解析出的纯数字（如"约 5.5 GB"），不显示数据里的附注，所以 tier_stats 三个值写干净的数字即可，别加"仅已识别项/系统未计"这类道歉式说明——系统文件本来就归在蓝色段，红色只放你能量化的 🔴 项（重复应用、可卸载大应用等），量不准的系统文件/快照自然落到蓝色。

宿主的沙箱不允许绑定本地端口时，先按宿主的流程申请；申请不到就改用静态模式出报告，并告诉用户这次为什么没有删除按钮。

使用可终止的托管执行会话启动服务，记录进程和地址；工具等待超时不代表服务失败，先核实已有进程，不重复启动。任务结束时停止本次服务并核实端口释放；只有用户要继续使用页面才保留并说明 30 分钟空闲退出。

### Step 4 对话里给摘要

报告生成后，在对话里用一段话给结论先行的摘要：总可释放估算、最该先清的 2-3 项、风险最高的一项。细节让用户看网页。

## 依赖与运行前提

- 全部脚本是 **Python 3 标准库**，零第三方依赖（不用 pip install）。
- **macOS** 需要 Python 3；先检查 `python3 --version`。`du`、`diskutil`、`osascript` 由系统提供。
- **Windows** 默认没装 Python——需先装 Python 3，且命令多为 `python` 或 `py -3`（不是 `python3`）。本 skill 命令示例写的是 `python3`，在 Windows 上自动改用 `python` / `py -3`。
- **Linux** 自带 python3、`du`；磁盘信息用 GNU `df`（BusyBox/Alpine 的 df 不支持时降级为根分区信息）；移废纸篓需 `gio`（GNOME 自带）或 `trash-cli`，打开文件夹需 `xdg-open`。
- 本 skill 是 **agent 驱动**：扫描出数据后由当前 Agent 做分级分析，不是双击即用的独立 App。

## 平台状态

- **macOS**：完整实现并实测（扫描 / 报告 / 一键删除全验证过）。
- **Windows**：代码已写（`scan.py` 的 `scan_windows`、`server.py` 的 `_trash_windows` 走 `SHFileOperationW`），包含社区 Windows 真机反馈对应的修复；自动化验证见仓库 CI，回收站桌面交互仍需按当前机器核实。首次在 Windows 跑要核对：目标目录路径、`os.scandir` 大小、回收站删除是否正常。多盘符已支持（主盘分段条 + 其他盘列表）。
- **Linux**：适配新增（`scan_linux` + `gio trash` / `xdg-open`）。**仅在 Ubuntu 26.04.1 LTS + GNOME + ZFS 单机实测**（扫描 / 报告 / 服务模式 / `POST → gio trash → 回收站` 链路验证过）；依赖 GNU coreutils、GIO 或 trash-cli、xdg-open。扫描目标含 Debian 系路径（`~/snap` 等，无 snap 的发行版自动跳过）；`references/linux.md` 的清理示例已标注 Debian/Ubuntu 与 Fedora/Arch 的写法差异；KDE/XFCE、无桌面、Fedora/Arch/Alpine、非 ZFS 文件系统均未实机测过；磁盘汇总对 ext4、btrfs、ZFS 和外接盘的 `df` 输出有回归测试。

## 长期优化建议素材（写进报告 summary.long_term）

- 定期清理：`brew cleanup`、Xcode DerivedData、浏览器缓存
- 可视化工具：DaisyDisk、GrandPerspective、OmniDiskSweeper
- 大文件归档到外置盘 / iCloud / NAS；macOS「系统设置 > 通用 > 储存空间」的优化选项
- Linux：`sudo apt autoremove && sudo apt clean`（Fedora：`dnf clean all`；Arch：`pacman -Sc`）、`journalctl --vacuum-size=200M`、清 snap 旧版本、清 `~/.cache`
