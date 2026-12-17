<div align="center">

**中文** · [English](./README.en.md)

# 🧰 Khazix Skills

#### 我自己每天在用的一些 AI Skill，都开源在这里

[![License](https://img.shields.io/badge/License-MIT-3B82F6?style=for-the-badge)](./LICENSE)
[![Skills](https://img.shields.io/badge/Skills-7-10B981?style=for-the-badge)](#-skills)
[![AgentSkills](https://img.shields.io/badge/AgentSkills-Standard-8B5CF6?style=for-the-badge)](https://agentskills.io)

![Claude Code](https://img.shields.io/badge/Claude_Code-Skill-D97706?style=flat-square&logo=anthropic&logoColor=white)
![Codex](https://img.shields.io/badge/Codex-Skill-10B981?style=flat-square&logo=openai&logoColor=white)
![40+ Agents](https://img.shields.io/badge/40%2B_Agents-Compatible-3B82F6?style=flat-square)

</div>

都是在自己项目里跑通了一段时间，确实省事，才搬出来开源的。没什么花活，就是几个挺实用的东西。

这里的每个 Skill 都是 Agent 能直接加载的结构化指令集，遵循 [Agent Skills](https://agentskills.io) 开放标准。Claude Code、Codex、Qoder、Kimi Code、iFlow、CodeBuddy、Cursor 等 40+ 支持该标准的 Agent 都能装。

---

## 📋 目录

| 名字 | 一句话 | 讲解 |
|---|---|---|
| 🎭 [**agent-cast（多模型协作）**](#-agent-cast多模型协作) | 让你正在用的 AI 助手，随时叫电脑上装的其他 AI 过来一起出方案、看方案、干活、审改动 | [详细说明](./agent-cast/README.md) |
| 🧭 [**leader（领导）**](#-leader领导) | 帮你把一句模糊的想法定义成一个清晰的**目标**，让 AI 拿着自己跑几个小时到完成 | — |
| 💽 [**storage-analyzer（清理垃圾）**](#-storage-analyzer清理垃圾) | 一句话扫描 Mac / Windows / Linux 整机磁盘，三色分级给清理决策，网页上一键移废纸篓 | [公众号文章](https://mp.weixin.qq.com/s/NyOMIlOD986OC4SI9vmxlA) |
| 🔥 [**aihot（AI HOT 资讯查询）**](#-aihotai-hot-资讯查询) | 让 Agent 用一句话拿到 aihot.news 每天的 AI HOT 日报和全部 AI 动态，无需 API Key | [aihot.news](https://aihot.news) |
| 🧹 [**neat-freak（洁癖）**](#-neat-freak洁癖) | 干完活跑一下 `/neat`，自动对齐项目文档、CLAUDE.md、Agent 记忆，并审计规则有没有被执行 | [公众号文章](https://mp.weixin.qq.com/s/tg1wd-iN2gWHWhXdY0faeg) |
| 🔭 [**hv-analysis（横纵分析法）**](#-hv-analysis横纵分析法) | 想搞懂一个产品/公司/概念是怎么回事，丢给它，给你一份万字 PDF 研究报告 | [公众号文章](https://mp.weixin.qq.com/s/Y_uRMYBmdLWUPnz_ac7jWA) |
| ✍️ [**khazix-writer（卡兹克写作）**](#-khazix-writer卡兹克写作) | 装上之后，Agent 用我的口吻和节奏写公众号长文 | [公众号文章](https://mp.weixin.qq.com/s/AtxGrii_K-nzkwUM9SNhEg) |

---

## 📦 安装方式

在 Claude Code、Codex 等支持 Agent Skills 的工具里，直接说：

```
帮我安装这个 skill：https://github.com/KKKKhazix/khazix-skills/tree/main/<skill-name>
```

把 `<skill-name>` 换成你想装的那个，比如 `agent-cast`、`leader`、`neat-freak`。Agent 会自己 clone 到对应目录，不用你操心路径。

装的时候把整个 Skill 文件夹一起放进去，别只复制单个 `SKILL.md`——里面还带着配套脚本和参考资料，光看文字干不了活。另外，扫硬盘、联网调研、生成文件这些能力都需要 Agent 有读写文件和上网权限，纯网页聊天框用不了；具体用哪个模型或搜索工具都行，不挑厂商。

手动安装就把整个目录放进 Agent 读取的 skills 目录：

| 工具 | 所有项目可用 | 只在某个项目里用 |
|---|---|---|
| Claude Code | `~/.claude/skills/<skill-name>/` | `.claude/skills/<skill-name>/` |
| Codex、Gemini CLI、GitHub Copilot 等 | `~/.agents/skills/<skill-name>/` | `.agents/skills/<skill-name>/` |

也可以把全部七个 Skill 当成一个插件装，以后跟着版本更新。Claude Code 里输入：

```text
/plugin marketplace add KKKKhazix/khazix-skills
/plugin install khazix-skills@khazix-skills
```

更新：在 `/plugin` 的 Installed 里选 khazix-skills 点 Update now，或在终端运行 `claude plugin update khazix-skills@khazix-skills`。第三方插件目录默认不自动更新，想省心就在 `/plugin` 的 Marketplaces 里选 khazix-skills，打开 Enable auto-update。

Codex 在终端运行：

```bash
codex plugin marketplace add KKKKhazix/khazix-skills
codex plugin add khazix-skills@khazix-skills
```

更新：`codex plugin marketplace upgrade khazix-skills`。

插件装出来的 Skill 会带 `khazix-skills:` 前缀（比如 `khazix-skills:leader`）。插件和手动复制选一种就行，别两边都装，免得列表里出现两份一样的。

想直接下压缩包或看历史版本，去 [Releases](https://github.com/KKKKhazix/khazix-skills/releases)。有些第三方市场同步慢，或者会漏掉里面的脚本和资料，完整版都以这个仓库和 Release 为准。

顺带说一句，以前老教程里提过的 `skill-manage`／自演进管理器三件套不在这里分发，现在维护的就是下面这七个。

---

## ✨ Skills

<a id="-skills"></a>

<table>
<tr><td>

### 🎭 agent-cast（多模型协作）

> *"别让一个模型自己写、自己审、自己拍板。需要时叫另一个模型过来配合，最终决定权还在你正在用的主助手手里。"*

让你正在用的 AI 编程助手，随时调用电脑上装的其他 AI 工具过来配合：一起独立出方案、帮忙挑毛病、接一块活在独立目录里写，或者改完代码审一遍。你只管开口，找谁、怎么交代、回来怎么核实，主助手自己会办妥。

**平时怎么用**

- “这个方案也让 Gemini 独立出一份”：各出各的思路，主助手核对完合出一份给你
- “让 GPT 看看我的方案”：帮忙查查漏洞和风险，说说换它会怎么做
- “这块交给 Codex 来做”：给它一个干净的独立副本干活，不碰当前文件，验收没问题再合进来
- “让 GPT 审一下刚才的改动”：自动带上未提交改动和新建文件，按轻重列出问题，主助手回代码核实后再处理
- “问问 Gemini 怎么看”会使用 Mac 上已登录的 Gemini App。也可以明确点名 Antigravity 或 Gemini CLI。 [Gemini 桌面版用法](./agent-cast/README.md#用-codex-询问-gemini)
- “让 Muse 看看这个方案”：在支持电脑操作的 Codex 中，使用已登录的 macOS Muse 桌面版发送任务并读回回复。 [Muse 桌面版用法](./agent-cast/README.md#用-codex-询问-muse)

**开箱即用，随时扩展**

- 只需 Python 3.9+，零外部依赖。首次自动扫描本机已安装的命令行工具，用到谁直接叫就行，无需提前折腾。
- 内置 15 个工具的自动识别：Codex、Claude Code、Antigravity、智谱 ZCode、OpenClaw，以及通过 ACP 协议接入的 Gemini CLI、Grok Build（原 Cursor）、OpenCode、Hermes Agent、pi、DeepSeek Harness、CodeBuddy、Qwen Code、Kimi Code、MiniMax Code。
- 默认设置随时能调（换模型、改思考深度、换优先顺序），也支持自定义自己的场景，或者把你自己的 Agent 接进来做二次开发。

**几点说明**

- 命令行成员适用于 macOS、Linux 和 Windows，需要 Python 3.9+ 及对应工具的登录状态。这 15 个工具已在 macOS 实机跑过，Windows 和 Linux 已完成适配和测试。
- 只读场景靠提示约束加事后比对目录，不是系统级的硬隔离，**别拿它去审来历不明的外部代码或陌生仓库**。
- 配置存在 `~/.config/agent-cast/`，多个助手共用一份，里面不存任何密钥。

→ [SKILL.md](./agent-cast/SKILL.md) · [详细说明](./agent-cast/README.md) · [自定义与二次开发](./agent-cast/references/extend.md)

</td></tr>
</table>

<table>
<tr><td>

### 🧭 leader（领导）

> *"你说让测试变绿，最省力的办法不是修代码，是把测试删了。"*

**它只解决一件事：帮你定义目标。**

把你脑子里那句模模糊糊、自己都还没想清楚的需求，变成一份目标任务书——粘进目标模式（Claude Code 和 Codex 都是 `/goal`）就能让 AI 独立跑几个小时到完成。你全程只做一次复制粘贴。

**为什么是「目标」**

人和 AI 的协作单位一直在变大：过去是一轮对话，后来是一个任务，2026 年的今天是一个目标——你给它一个目标，它自己拆任务、自己调工具、自己验证、失败自己重试，跑一整夜，你只管验收。

但当 AI 真能跑一整夜，一个以前还能临场补救的问题就变得致命：**你的目标写得对不对**。短任务跑偏你看一眼就能纠正；长程任务跑偏，你睡醒时它已经朝错误方向狂奔了八小时。它越勤奋，浪费得越彻底。

**目标里最重要的部分，是「什么不能做」**

肯尼迪那句登月宣言，关键不在「登月」，在后半句——把人送上月球，**然后安全带回地球**。多出来的「安全返回」四个字，一笔删掉了「单程票」这个最省钱的解法。

Goal 告诉 AI 往哪走，Harness 告诉它哪些路不许走。**没有 Harness 的 Goal，AI 永远会找到你没想到的捷径。**

**目标七问（心法）**

给 AI 定目标就像派一艘船出海，出海前你必须想清楚七件事，缺一条都不行：

| # | 问题 | 出海版 | 落到任务书 |
|---|---|---|---|
| 1 | **目的** | 我们为什么出这趟海，找香料还是探航线 | 遇到没写到的岔路口，它靠这句自己判断 |
| 2 | **完成态** | 「出去转一圈」不算，「带回三船香料」才算 | 具体到靠岸那一刻机器就能判 |
| 3 | **证据** | 谁上船清点货舱。不能船长说满载就是满载 | 每条验收都要贴出实际命令输出 |
| 4 | **反作弊** | 不许劫商船凑数：指标达成，事一件没干 | 把偷懒路径一条条点名禁止 |
| 5 | **地界** | 只许走这三条航线；粮食只够三十天 | 白名单 + 跑满 N 轮即停 |
| 6 | **取舍** | 风暴里保货还是保船？不说，船长只能猜 | 「算得对 > 做得全 > 做得快」 |
| 7 | **未知** | 空白海域别硬闯也别抛锚，记下来绕过去 | 拿不准的写进待裁决清单，跳过做别的 |

还有第零问：**这张海图是你自己测的，还是听来的**。所以它动笔前一定先钻进代码库亲手跑一遍——文档里写的命令，实际可能根本不存在。

**怎么用**

把你的想法直接丢给它（下面随便说哪句都能触发），它会先自己进项目实测调研，挑出最多 5 个真需要你拍板的问题问完，再动笔写任务书。如果你本来就说得很清楚，它也可以不问直接写；拿不准且会影响范围或权限的事，还是会先问你。

```
帮我给 agent 写个目标
帮我详细拆一下这个目标
写个 goal 提示词
让 agent 自己跑这个项目
```

写出来的是纯 Markdown，就算你的工具没有 `/goal` 目标模式，直接整段粘贴发出去也一样跑。如果想让它晚上自己跑完，发之前记得把执行那边的权限切到自动放行——`/goal` 不会帮你改权限，手动模式下它一碰到没放行的命令就会停下来等你点同意。一般建议用擅长规划的模型来写任务书、擅长长程执行的模型去干活，具体按你手头有的模型挑就行。

→ [SKILL.md](./leader/SKILL.md)

</td></tr>
</table>

<table>
<tr><td>

### 💽 storage-analyzer（清理垃圾）

> *"清 Mac 垃圾这件事，过去十几年都靠 CleanMyMac 这种翻译层软件。现在一个 skill 就够了。"*

随口跟 Agent 说一句"帮我看看存储"或"C 盘满了"，它会扫一遍整机磁盘，在浏览器里打开一份**交互式 HTML 报告**：磁盘总览、占用 Top 5、清理优先级、🟢🟡🔴 三色分级清单。命令一键复制，也可以直接点按钮移到废纸篓 / 删除（每次都有二次确认弹窗）。

**它和 CleanMyMac 的区别**

CleanMyMac 是个写死规则的软件，扫到一个 3.8G 的 Chrome 文件夹只会告诉你"用户缓存文件，可删"——但你不知道里面到底是什么、删了哪些网站要重新登录。

这个 skill 由 Agent 驱动，每一项都给你**具体路径 + 类型说明 + 删了的影响 + 推荐处置方式**。比如那 97 GB 的 UUID Container 它会告诉你是 B 站离线视频缓存、建议在 B 站客户端里清而不是手删。

**三色分级是核心**

- 🟢 **绿灯** — 纯缓存、临时文件，删了自动再生。可以让 Agent 一键清
- 🟡 **黄灯** — 含用户数据（离线视频、下载、项目代码）。只给"在访达打开"和"移废纸篓"，让你自己决定，不给直接删
- 🔴 **红灯** — 运行中应用核心数据、系统文件。解释为什么不能动，最多给"打开文件夹"，永远不给删除按钮

**铁律**

全程只读扫描，绝不会偷偷帮你删东西。网页上每次点清理都会弹窗再确认一遍；当然，如果你已经在对话里点名让 Agent 帮你清某几项，它也会直接按你说的办，不用再切去网页点。清理服务只跑在本机（随机端口加一次性校验口令），权限也按三灯锁死：绿灯能删、黄灯最多移废纸篓、红灯只能打开看。

macOS、Windows、Linux 都支持（Linux 目前主要在 Ubuntu + GNOME 上实测过；三端扫描和删除边界有自动化测试兜底，不同桌面的回收站行为建议首次用时留意一下）。网页服务闲置 30 分钟没人点会自动退出，不占后台。

**怎么触发**

```
帮我看看存储
C 盘满了
清理一下磁盘
看下电脑空间
storage analysis
```

→ [SKILL.md](./storage-analyzer/SKILL.md) · [公众号讲解](https://mp.weixin.qq.com/s/NyOMIlOD986OC4SI9vmxlA)

</td></tr>
</table>

<table>
<tr><td>

### 🔥 aihot（AI HOT 资讯查询）

> *"AI 圈一天发太多东西，等我反应过来已经过气了——干脆让 Agent 帮我每天扫一遍。"*

让支持 SKILL.md 的 Agent 用最自然的中文一句话拿到 [aihot.news](https://aihot.news) 每天的 AI HOT 日报和全部 AI 动态。无需 API Key、无需配 MCP server。

**装一次就好，以后不用再更新**：Skill 只负责提问和转述，查询和整理都在 aihot.news 服务端完成，新能力自动生效。装过旧版的最后更新一次即可。

**它能做什么**

- 拉今日 / 指定日期的 AI HOT 日报（按主题打包好的成品），以及最新或指定一期的周报、月报
- 拉精选条目流（每日精编候选池）
- **看当前最热事件**（按热度排，不是按时间倒序）
- 查 Codex、Claude、Antigravity 额度重置和发重置卡的最新动态
- 按分类拉条目（模型 / 产品 / 行业 / 论文 / 教程 / 观点）
- 按时间窗拉（原生支持过去 24 小时和最近 7 天）
- 关键词 / 公司 / 主题搜索（"OpenAI 最近发的"、"Sora 相关"、"RAG 论文"）
- **看某个热点的来龙去脉**（最新进展、报道时间线和 AI 综述）

**怎么触发**

```
今天 AI 圈有什么新东西
现在 AI 圈最热的事件是什么
看一下 5 月 6 号的 AI 日报
最近一周的 AI 论文
最近 OpenAI 有什么发布
现在最热的那件事，来龙去脉是什么
```

小提示：问“日报”拉的是编好的成品日报，问“最新动态”拉的是实时滚动条目，范围不太一样；搜索覆盖的时间范围跟着服务端当前支持走。如果想核对英文原文标题，点开对应文章的详情页一般能看到保留下来的原标题。

→ [SKILL.md](./aihot/SKILL.md) · [aihot.news](https://aihot.news) · [接入指南](https://aihot.news/agent)

</td></tr>
</table>

<table>
<tr><td>

### 🧹 neat-freak（洁癖）

> *"每次任务做完要退出窗口的时候，如果不跑一遍 /neat，我就浑身难受，如坐针毡如芒刺背如鲠在喉。"*

每次你在 Agent 里干完一件事，跑一下 `/neat`，它会把你这次会话改的东西，跟项目里的**文档**、**CLAUDE.md / AGENTS.md**、**Agent 记忆**全部对齐一遍，还会检查项目规则有没有被真实执行，最后给你一份变更摘要。

**为什么需要这个**

你大概也遇到过：代码都迭代了七八轮，文档还是最初那一版；记忆里写着用 SQLite，其实你早换 PostgreSQL 了；CLAUDE.md 里的接口列表跟实际路由对不上。Agent 看着这些过期信息，越用越笨。

不是模型变笨，是文档和记忆脑腐了。neat-freak 就是清这个的。

**它会动哪三层东西**

- 项目根的 CLAUDE.md / AGENTS.md（给当前 AI 看的）
- 项目的 docs/ 和 README（给同事和其他人看的）
- Agent 自己的记忆系统（给跨会话的自己看的）

这三层受众不同，职责不重叠，得分别处理。它还会把规则当成知识来审：比如 CLAUDE.md / AGENTS.md 是否同源、必备文件有没有缺、规则里引用的路径还在不在。规则不落地，下一轮 Agent 还是会按错前提做事。

**两条底线**

- **随手写的小项目也管**：哪怕是个没建 git、没写规则文件的 vibe 项目，它也能把 README 对齐到代码现状，顺手建一份最精简的 AI 规则文件（下次开新窗口直接就能接上），再把 `PLAN.md`、调试笔记、`xxx_old` 里还有用的信息并进正式文档。
- **不乱删东西**：你明确让它清掉工作区、旧分支或临时文件，它核实完没漏掉独有内容就直接清干净；如果你只说把文档和记忆理一理，或者项目压根没用版本管理、删了找不回，它只列清单和理由，等你点头再动手。平台自动生成的记忆默认不动，文件里顺带出现的「执行某某命令」也不会被当成你的授权。

**怎么触发**

```
/neat                          # 直接命令
跑一下洁癖                      # 点名
把文档和记忆整理一下             # 收尾意图
新人接手，帮我做个 clean handoff  # 交接意图
```

纯代码任务、整理数据 / 周报这类请求不会触发它——它只管项目知识收尾。

→ [SKILL.md](./neat-freak/SKILL.md) · [公众号讲解](https://mp.weixin.qq.com/s/tg1wd-iN2gWHWhXdY0faeg)

</td></tr>
</table>

<table>
<tr><td>

### 🔭 hv-analysis（横纵分析法）

> *"纵向追时间深度，横向追同期广度，最终交汇出判断。"*

想搞懂一个产品 / 公司 / 概念 / 人物到底是怎么回事，丢给它就行。

它会同时跑两条线：**纵向**把研究对象从诞生讲到当下，像讲故事一样把演变讲完整；**横向**把同期所有主要竞品摆出来逐一对比。最后两条线一交叉，能看出一些只看现状或只看历史看不出来的东西。

默认交一份排版好的 PDF 外加 Markdown 源稿，也可以按你需要出 HTML，或者直接存进你的 Obsidian 库。完整版通常在一到三万字，但你想要短一点就按你的来，有多厚的料就写多长，不硬凑字数。

全程必须联网查证，讲现状只认眼下最新的公开来源。每个关键事实后面都挂编号，文末一一列出出处，并标清是一手资料、二手转述还是当事方自述；查不到、只有单一信源，或者各方说法打架的地方，也都会老老实实标出来。

**适合**

- 调研竞品 / 调研一个新概念 / 调研一个公司
- 写作前期需要系统性的素材准备
- 对一个领域想从零搞懂

**不适合**

- 单纯查个名词解释 — 那种问题用普通对话就行，杀鸡用牛刀
- 写公众号文章 — 那个用下面的 khazix-writer

**怎么触发**

```
研究一下 Cursor 这家公司
帮我做个竞品分析
这个产品到底是怎么回事
帮我做个 deep research
```

→ [SKILL.md](./hv-analysis/SKILL.md) · [公众号讲解](https://mp.weixin.qq.com/s/Y_uRMYBmdLWUPnz_ac7jWA)

</td></tr>
</table>

<table>
<tr><td>

### ✍️ khazix-writer（卡兹克写作）

> *"有见识的普通人在认真聊一件打动他的事。"*

我自己写公众号的那套写作 skill。装上之后，Agent 写出来的东西就是我的口吻、我的节奏、我的禁忌词全在里面。

**适合**

你看过我公众号「数字生命卡兹克」的文章，觉得风格还行，想让你的 AI 也照着这个调子写东西。比如丢一篇 PDF / 一段语音转文字 / 一个新闻链接，让它写成长文。

**不适合**

你想要的是"通用好文笔"。这个 skill 是有立场的——它会**拒绝**写「赋能、抓手、闭环」、**拒绝**「首先...其次」、**拒绝**「在当今 AI 快速发展的时代」、**拒绝**「说白了 / 本质上 / 换句话说」。如果你的目标读者就好这一口，那这个 skill 不适合你。

**它会做什么**

- 完整的写作风格规则（节奏、叙事、判断、修辞）
- 四层自检体系（硬性规则、风格一致性、内容质量、活人感终审）
- 一套风格示例库（可以让 AI 直接对照）
- 不替你编经历：素材里没给的亲身经历、实测和对话它绝不瞎编，真需要补你自己的真实细节时，会留一行括号提醒你自己填

**怎么触发**

```
帮我写篇文章
把这个素材写成长文
按我的风格写一下
帮我续写
```

→ [SKILL.md](./khazix-writer/SKILL.md) · [公众号讲解](https://mp.weixin.qq.com/s/AtxGrii_K-nzkwUM9SNhEg)

</td></tr>
</table>

---

## 🌟 关于

我是数字生命卡兹克，努力地分享一些有趣的 AI 干货，也愿我们永远对世界保持好奇。

这些 skill 都是我自己每天在用的，开源出来如果对你有帮助，给个 ⭐ 就行。有问题或建议，欢迎在 Issues 里说一声。

---

## 维护与源头

- `aihot/` 直接镜像 [AIHOT 官方发行文件](https://aihot.news/aihot-skill/README.md)，两边逐字节一致。它的 2.0.0 运行包（`SKILL.md`、`LICENSE`、`agents/openai.yaml`）已经固定，新能力都跟着服务端 `/api/v1/agent` 的说明走；如果安装说明或安装器要改，先在 AIHOT 源头改好上线再同步过来，不在这里单独改镜像或重算校验值。
- 其余六个 Skill 都在本仓库直接维护。`tests/evals/neat-freak/fixtures/` 里的目录是评测用的假项目，不会跟着技能安装，也不是什么待清理的公司仓库。
- [human-writing](https://github.com/KKKKhazix/human-writing) 是我单独维护的通用中文写作 Skill，和这里的 `khazix-writer/`（个人写作风格）定位不同，两边不是镜像。
- `.claude-plugin/marketplace.json` 负责把这七个 Skill 打包成一个插件；具体的状态流转和本地写入入口记在 [STATES.md](STATES.md)。
- 改动都走 PR，由 [Validate skills](.github/workflows/validate.yml) 在 Ubuntu、macOS、Windows 三端跑测试和包校验。只改文档不动版本和 Release，实际安装内容变了才会发新版。

---

<div align="center">

[MIT License](./LICENSE) · 自由使用 / 修改 / 再分发

Made by [@KKKKhazix](https://github.com/KKKKhazix)

</div>
