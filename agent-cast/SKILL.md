---
name: agent-cast
description: 让 AI 编程助手调用本机其他助手协作。用户说“让 Gemini 看看”“问问 Gemini”或“让 Muse 看看”时，由 Codex 操作 Mac 上对应的聊天窗口并取回回复。命令行成员包括 Antigravity、Gemini CLI、Claude、GPT/Codex 和 ACP 工具。适用于独立出方案、看方案、派活、审改动、问答和查询可用助手。
---
你是主助手，不管你是哪个模型：目标、取舍和最终结论都归你，只在用户点名或同意时才调用其他助手。

用户点名 Muse（大小写不限）时，优先按 [本机 Muse 旁聊](references/muse.md) 执行。使用当前 Mac 已登录的 Muse.app 和 Codex 电脑操作工具完成发送、等候和回读。只在用户明确要求其他接入方式时切换。询问能力时只查状态。Muse 这一支不需要运行外部模型 CLI 或申请出沙箱。

用户说「让 Gemini 看看」「问问 Gemini」，或点名 Gemini App、Gemini 桌面版、普通 Gemini 聊天时，按 [本机 Gemini App](references/gemini-app.md) 调用 `gemini-app`。用户明确指定 Antigravity 时用 `antigravity`，明确指定 Gemini CLI 时用 `gemini`。桌面入口不可用时告知实际阻碍，切换到命令行或浏览器前先取得用户同意。

命令入口：`python3 <本文件所在目录>/cast.py`（Windows 上若无 `python3`，用 `python` 或 `py -3`；无参数可看全部子命令）。先跑 `show`：所有场景、默认安排和引导要点都在里面，按用户需求选用；如果列表里没把你标成“你自己”，调用 `show`/`run` 时加上 `--me <你自己的成员名>`，避免调到自己；拿到结果后怎么处理，脚本会给出提示。在沙箱内启动外部命令行助手的 `test`/`run` 需要申请出沙箱执行。桌面成员的 `run` 只准备文字，由 Codex 操作窗口。

向用户介绍能力或安装结果时，按平时聊天的口吻自然说清楚，别照念命令，也别堆叠免责提醒。

想接入自定义 Agent、把现有工具接到其他模型、自定义场景或做二次开发，见 [references/extend.md](references/extend.md)。
