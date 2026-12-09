# agent-cast

让你正在用的 AI 助手，需要时去找你电脑上装的另一家 AI 帮忙：一起出方案、挑毛病，或者分一块活给它做。

你只管开口。找谁、怎么交代、回来怎么核实，它来办。

要找来帮忙的那一家，得先在这台电脑上装好它的程序并登录。只在网页上用的不行。

## 你可以这样说

- “这个方案也让 Gemini 出一份”：它不看手上的方案，自己另写一份；你的助手对照核实后，合出一份给你。
- “请 GPT 看看我的方案”：它当顾问，查查有没有说错或漏掉的地方、指出风险，说说换它会怎么做。
- “这块派给 GPT 做”：你的助手另备一份副本给它做，不碰你现在的文件；验收没问题再合进来。
- “让 GPT 审一下刚才的改动”：它把问题按轻重列出来，你的助手逐条核实后再处理。
- “问问 Gemini 怎么看”：遇到卡壳或拿不准的地方，听听另一家的想法。
- “让 GPT 和 Gemini 都看看我的方案”：两家同时看、互相不知道对方说了什么；你的助手把两份对照核实后一起告诉你。

Claude、GPT、Gemini，谁是你手上正在用的都行，电脑上装的其余几家就能当帮手。Kimi Code、通义千问、DeepSeek Harness、ZCode、MiniMax、CodeBuddy 等国产助手，Hermes、OpenClaw、pi 这些开源助手，也都能接。只装了一家也能用：它会另开一段全新的对话，让同一家再看一遍。

## 安装

对你正在用的助手说下面这句话就行（打不开链接时，也可以去 [Releases](https://github.com/KKKKhazix/khazix-skills/releases) 下载 `agent-cast` 独立包，把文件夹交给它）：

```text
帮我安装这个 skill：https://github.com/KKKKhazix/khazix-skills/tree/main/agent-cast
```

各家放 skill 的位置不一样：Claude Code 在 `~/.claude/skills/`，Codex 在 `~/.agents/skills/`，Antigravity 在 `~/.gemini/config/skills/`。让哪一家当你手上的助手，就让那一家装一次；几家都想用，推荐先放进 `~/.agents/skills/agent-cast`，再用软链接挂到其他几家的目录，以后更新一份就行，设置本来也是几家共用的。

习惯自己动手的话，直接把 `agent-cast` 目录放进 `~/.agents/skills/agent-cast`，再按需挂给正在用的助手：

```bash
git clone --depth 1 https://github.com/KKKKhazix/khazix-skills.git /tmp/khazix-skills \
  && mkdir -p ~/.agents/skills \
  && cp -R /tmp/khazix-skills/agent-cast ~/.agents/skills/agent-cast \
  && rm -rf /tmp/khazix-skills
# 如果也用 Claude Code：
mkdir -p ~/.claude/skills && ln -sfn ~/.agents/skills/agent-cast ~/.claude/skills/agent-cast
# 如果也用 Antigravity：
mkdir -p ~/.gemini/config/skills && ln -sfn ~/.agents/skills/agent-cast ~/.gemini/config/skills/agent-cast
```

装好以后它要是说找不到这个 skill，新开一段对话再试。

## 第一次用

挑上面任何一句直接说给它听就行。第一次它会先花不到 1 秒扫描你电脑上装了哪几家（不花任何额度），不用你回答问题：

- **如果你带着一件事来的**（比如“让 GPT 审一下刚才的改动”）：扫完直接把你的事交给那一家去办，不打扰电脑里其他没用到的助手，也不多花别的额度。
- **如果你先来了解怎么用**（比如“看看我电脑上能找哪些 AI 帮忙”）：扫完直接告诉你找到了哪几家、以后可以怎么说、每种情况默认找谁；你想一次把所有装过的助手全测一遍时，说一声“帮我全部试跑一下”就行（会花几十秒和一点点各家额度）。

中间你的助手可能会请你允许它运行一个脚本，点允许就行。

真用到哪一家没跑通时，它会直接告诉你原因。多半是那个程序还没登录：你去登录好，回来说一句“Gemini 登录好了，再试一次”就行。

## 想改就说

- “现在是怎么安排的？”
- “以后审改动默认找 Gemini。”
- “出方案的时候，让 Gemini 用最强的模型，想仔细一点。”
- “这次让 Gemini 用最强的模型看一下。”（只管这一次，以后的安排不变）
- “Gemini 有哪些模型能选？”
- “我新装了某某，帮我加上。”
- “帮我把装好的助手全测一遍。” / “Gemini 登录好了，重测一下。”
- “帮我重置这个工具的设置。”

平时不用管模型，各家会自己用默认的；以后出了新模型，也不用你手动改。

## 要知道的几件事

- **要花额度，也要等。** 每找一次都会扣那一家账号的额度。一般等几分钟，复杂的可能要几十分钟；等的时候，你可以继续让手上的助手干别的。不想等了，说一声就能停。
- **内容会发给对方。** 你交出去的任务和它看到的文件，都会传给那一家，涉及敏感内容自己留意。
- **别家靠交代办事，不是硬隔离。** 除了“派活”，都会在任务里交代它只看不改，并在结束后比对项目目录有没有文件变动；但在执行过程中不会拦住对方申请的操作，事后也只检查当前项目目录。**不要拿它来审来历不明的外部代码或陌生仓库**。派活时，由你的助手另备一份副本交给它，做完验收没问题再合回来。
- **拿主意的始终是你手上的助手。** 别家提的每一条，它都会对照实际文件核实一遍，再告诉你结论，以及哪些出自别家。
- **留意各家账号规则。** 这样自动调用是否符合你所用账号的服务条款，请自己确认。
- **不想用了**，让你的助手把这个 skill 删掉就行；想连设置一起清干净，顺便让它把 `~/.config/agent-cast/` 也删掉。

## 支持哪些助手（技术说明）

- 电脑上要有 Python 3.9 或更新的版本，不用装别的东西。设置和你自己加的场景存在 `~/.config/agent-cast/`。
- 内置了 15 家助手的自动识别（均于 2026 年 12 月在 macOS 上实测通过，登记在 `agents.json` 里，装了就能自动认出来）：
  - **直接调命令行**：Codex、Claude Code、Antigravity（这三家互相做主助手或帮手都跑通过）、智谱 ZCode（命令行在桌面应用里，先装好 ZCode 应用）、OpenClaw（每次都是新的一轮，接不上上一轮）。
  - **走通用 ACP 协议**（脚本自带轻量客户端）：Gemini CLI、Grok Build（原 Cursor）、OpenCode、Hermes Agent、pi（需另装转接程序 `pi-acp`）、DeepSeek Harness、CodeBuddy、Qwen Code、Kimi Code、MiniMax Code。没在名单里的新助手，说一句“我新装了某某，帮我加上”也能接。
- OpenCode、CodeBuddy 可以换用 DeepSeek、GLM 等模型；DeepSeek Harness、ZCode、Kimi Code、Grok Build、Hermes、pi、OpenClaw 填上自己的模型 API 密钥就能用，不用登录它们的账号。
- 目前在 macOS 上完整实测过；Linux 依赖相同，基本可用但未完整实测；Windows 暂未支持。

想接没登记过的助手、把 Claude Code 之类接到国产模型上、加自己的场景，或者想改这个工具本身，看 [references/extend.md](references/extend.md)。

## 它怎么和别家配合（技术细节）

- **能做什么靠交代，不靠锁。** 每一家都按它平时干活的方式运行，不切换特殊模式、不拦它申请的操作。只看不改、不提交、不再往下派这些要求，写在交给它的任务最前面。
- **事后核对。** 只让看的那一轮，前后会比对目录，有文件变了就报出来；派出去干活的要是提交了，也会报出来。目录里有没提交的改动时，派活前会先拦住，让你的助手给它一个干净的独立目录。
- **不让它白跑、乱跑。** 被派出去的助手不能再往下派；会自动跳过你手上正在用的这一家；审改动忘了带改动内容，会自动补上；同一家刚失败过，几分钟内不再找它；看方案和审改动最多两轮。
- **指定了模型的，会核对是不是真的跑在那个模型上**（Codex）；别家是模型名对不上就不开始。
- **设置里不存任何密钥。** 要给某一家单独配登录信息时，写在一个你自己保管的文件里，设置里只记这个文件在哪。

## 协议

本项目采用 [MIT 协议](LICENSE) 开源。
