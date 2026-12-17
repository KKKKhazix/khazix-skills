# agent-cast

让你正在用的 AI 编程助手，随时叫电脑上装的其他 AI 过来配合：一起独立出方案、帮着挑毛病、接一块活去写，或者改完代码审一遍。

你只管像平时一样开口。找谁、怎么交代、回来怎么核对，主助手自己会处理好。

命令行成员需要先安装并登录对应的命令行工具。在 Mac 上也可以通过 Codex 使用 Muse 或 Gemini 桌面版。

## 用 Codex 询问 Muse

在 Mac 上登录 `/Applications/Muse.app`，并使用有电脑操作能力的 Codex。直接说「让 Muse 看看这个方案，找出最可能影响报名率的两个问题」。Codex 默认新建旁聊，只发送本次指定的文字，用任务标记核对回复，再把结果带回来。消息会保存在你的 Muse 账号里。

点名 Muse 可以问问题、独立出方案、评估方案、审阅指定的代码改动。桌面模式只请求文字回复。终端运行 `cast.py run ask . - --to muse` 从标准输入准备消息，返回 `pending_desktop`。实际发送和读取依赖 Codex 操作可见的 Muse 窗口。详见 [旁聊流程](references/muse.md)。

## 用 Codex 询问 Gemini

在 Mac 上登录 `/Applications/Gemini.app`，并使用有电脑操作能力的 Codex。直接说「让 Gemini 看看这个方案」。Codex 会在 Gemini App 中发起新对话，核对收到的回复并带回来。终端用 `cast.py run ask . - --to gemini-app` 准备桌面消息。要使用命令行成员，可以明确点名 Antigravity 或 Gemini CLI。详见 [Gemini App 的收发流程](references/gemini-app.md)。

## 平时怎么用

直接按日常说话的方式提需求就行：

- **“这个方案也让 Gemini 独立出一份”** — Codex 在 Mac 上的 Gemini App 新开对话，收回独立方案后再汇总。
- **“让 GPT 看看我的方案”** — 帮忙查查漏洞和风险，说说换它会怎么做。
- **“这块交给 Codex 来做”** — 给它一个干净的独立副本干活，不碰你当前的文件，验收没问题再合进来。
- **“让 GPT 审一下刚才的改动”** — 自动带上未提交的改动，按轻重列出问题，主助手回代码核实后再处理。
- **“问问 Gemini 怎么看”** — 卡壳或拿不准时，随口听听另一个模型的意见。
- **“让 GPT 和 Gemini 都看看我的方案”** — 两个模型同时独立看，互不干扰，主助手对照核实后一起汇报。

无论你主力用的是 Claude Code、Codex 还是 Antigravity，电脑上装的其他工具都能随时叫来配合。国产工具（Kimi Code、通义千问、DeepSeek Harness、ZCode、MiniMax、CodeBuddy）和开源工具（OpenCode、Hermes、OpenClaw、pi）也一样支持。哪怕电脑上只装了一个工具，它也会另开一段全新对话换个视角再查一遍。

## 安装

在 GitHub 打开希望安装的版本，然后把该版本的 `agent-cast` 目录链接交给 Codex。安装 Fork 或开发分支时，请提供仓库名和完整分支名。安装上游主分支可使用下面这句话。

```text
帮我安装这个 skill：https://github.com/KKKKhazix/khazix-skills/tree/main/agent-cast
```

如果你想同时在多个工具里用，推荐放在 `~/.agents/skills/agent-cast`，再用软链接挂给其他工具，以后更新一份就行，配置本身也是共用的：

```bash
git clone --depth 1 https://github.com/KKKKhazix/khazix-skills.git /tmp/khazix-skills \
  && mkdir -p ~/.agents/skills \
  && cp -R /tmp/khazix-skills/agent-cast ~/.agents/skills/agent-cast \
  && rm -rf /tmp/khazix-skills

# Claude Code
mkdir -p ~/.claude/skills && ln -sfn ~/.agents/skills/agent-cast ~/.claude/skills/agent-cast

# Antigravity（如果尚未在 skills.json 里指向 ~/.agents/skills）
mkdir -p ~/.gemini/config/skills && ln -sfn ~/.agents/skills/agent-cast ~/.gemini/config/skills/agent-cast
```

装好后如果当前对话还没识别到，新开一段对话再试就行。

第一次用时，脚本会自动花不到 1 秒扫描你电脑上装了哪些工具，不用手动填路径，也不用提前挨个测试，用到谁直接叫就行。如果某个工具还没登录，照提示登一下再试就可以了。

## 改设置、自定义场景和二次开发

装完不是固定的，怎么顺手怎么调：

**1. 随时改默认设置和模型**

直接跟助手说就能改，平时不指定时各工具会用自己的默认模型，厂商换代也不用折腾：

- “看看现在默认都是怎么安排的”
- “以后审改动默认找 Gemini”
- “出方案时让 Gemini 用最强的模型，想仔细一点”
- “这次让 GPT 用最强的模型看一下”（只管这一次，不改默认）
- “看看 Gemini 有哪些模型能选”
- “帮我重置 agent-cast 的设置”

**2. 自定义你自己的场景**

内置了出方案、看方案、派活、审改动、随便问五个场景。你也可以在 `~/.config/agent-cast/scenes/` 下放一个自己的 Markdown 文件，比如加一个“审文案”或“查安全”的专属场景，以后升级 skill 也不会被覆盖。

**3. 接入自己的 Agent 或做二次开发**

如果你有自己写的 Agent、没在内置列表里的命令行工具，或者想把 Claude Code / OpenCode 接到国产模型和其他接口上，只要说一声“我装了某某，帮我接进来”，或者直接按 [references/extend.md](references/extend.md) 里的说明扩进去就行。

## 支持哪些工具

只需 Python 3.9+，没有任何第三方依赖。配置和自定义场景存在 `~/.config/agent-cast/`，里面不存密钥。

内置 15 个工具的自动识别（2026 年 12 月于 macOS 实测通过，登记在 `agents.json`）：

- **直接调用命令行**：Codex、Claude Code、Antigravity、智谱 ZCode（需先装好桌面应用）、OpenClaw（每次新开一轮，不支持续聊）
- **通过 ACP 协议接入**（内置轻量客户端）：Gemini CLI、Grok Build（原 Cursor）、OpenCode、Hermes Agent、pi（需另装 `pi-acp`）、DeepSeek Harness、CodeBuddy、Qwen Code、Kimi Code、MiniMax Code

目前在 macOS 上完整实测过全部 15 个工具；已做 Windows 与 Linux 跨平台适配并通过三端自动化测试（Windows 11 实机核验过扫描、启动与超时清理，各工具真机账号调用欢迎反馈；Windows 若无 `python3`，助手会自动改用 `python` 或 `py -3`）。

## 机制与边界（技术说明）

- **主助手负责核实和拍板**：另一个模型返回的结论都当作线索，主助手会对照真实代码核实后再采纳。
- **只读约束靠提示词 + 事后比对**：调用时按工具平时的运行方式启动，在任务最前面写明只看不改、不提交、不再转派，并在结束后比对目录有没有文件变动；它不是系统级硬隔离，**不要拿来审来历不明的外部代码或陌生仓库**。
- **派活前检查干净目录**：当前工作区有未提交改动时会拦住，由主助手先准备独立的干净副本交给对方，改完验收后再合并。
- **防空转与防递归**：被派出的子助手禁止继续往下派；自动跳过当前正在使用的主助手；审改动会自动附上未提交的变更和新建文件；看方案与审改动默认最多两轮；某个工具失败后会短时间冷却避免反复撞墙。
- **配置里不存密钥**：需要单独配置接口密钥或长期凭据时，写在自己保管的环境文件里，配置只记录文件路径。

不想用了直接让助手删掉这个 skill 目录即可；想连配置一起清干净，顺便删掉 `~/.config/agent-cast/`。

## 协议

本项目采用 [MIT 协议](../LICENSE) 开源。玩得开心！
