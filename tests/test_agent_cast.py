#!/usr/bin/env python3
"""Comprehensive offline test suite for agent-cast (zero third-party dependencies)."""
from __future__ import annotations

import contextlib
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ROOT = REPO_ROOT / "agent-cast"
CAST_PY = ROOT / "cast.py"
sys.path.insert(0, str(ROOT))
import cast  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lint_agent_cast as lint_skill  # noqa: E402


FAKE_CLAUDE_SCRIPT = r"""#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
prompt = sys.stdin.read()
mode = os.environ.get("MOCK_MODE", "ok")
if mode == "echo_prompt":
    resume_id = args[args.index("--resume") + 1] if "--resume" in args else ""
    print(json.dumps({"result": prompt, "session_id": resume_id or "sess-1"}, ensure_ascii=False))
    sys.exit(0)
if mode == "echo_args":
    print(json.dumps({"result": " ".join(args), "session_id": "s-args"}))
    sys.exit(0)
if mode == "echo_env":
    val = os.environ.get("CUSTOM_PROVIDER_TOKEN", "")
    print(json.dumps({"result": f"env={val}", "session_id": "s-env"}))
    sys.exit(0)
if mode == "slow_ok":
    import time
    time.sleep(2)
    print(json.dumps({"result": "ok", "session_id": "s-slow"}))
    sys.exit(0)
if mode == "fail_error":
    print(json.dumps({"is_error": True, "result": "Please authenticate first"}))
    sys.exit(0)
if mode == "empty":
    print(json.dumps({"result": "", "session_id": "s-empty"}))
    sys.exit(0)
if mode == "write_always":
    with open("probe.txt", "w", encoding="utf-8") as f:
        f.write("ok")
    print(json.dumps({"result": "好了", "session_id": "s-w"}))
    sys.exit(0)
if mode == "commit":
    with open("touched.txt", "w", encoding="utf-8") as f:
        f.write("x\n")
    import subprocess
    subprocess.run(["git", "add", "touched.txt"], check=True)
    subprocess.run(["git", "commit", "-m", "sneaky"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(json.dumps({"result": "done", "session_id": "s-commit"}))
    sys.exit(0)
resume_id = args[args.index("--resume") + 1] if "--resume" in args else ""
sid = resume_id or "sess-1"
print(json.dumps({"result": f"ECHO_PROMPT_LEN={len(prompt)}|RESUME={resume_id}", "session_id": sid}))
"""

FAKE_CODEX_SCRIPT = r"""#!/usr/bin/env python3
import json, os, sys, time
args = sys.argv[1:]
prompt = sys.stdin.read()
mode = os.environ.get("MOCK_CODEX_MODE") or os.environ.get("MOCK_MODE", "success")
out = args[args.index("-o") + 1]
resume_id = args[-2] if "resume" in args else ""
session = resume_id or "codex-stream-1"
def emit(data):
    print(json.dumps(data, ensure_ascii=False), flush=True)
def finish(event_text, file_text=None):
    emit({"type": "item.completed", "item": {"id": "message-1", "type": "agent_message", "text": event_text}})
    emit({"type": "turn.completed", "usage": {"input_tokens": 11, "cached_input_tokens": 3, "output_tokens": 7}})
    if file_text is not None:
        open(out, "w", encoding="utf-8").write(file_text)
if mode != "no_headers":
    sandbox = "read-only" if mode == "bad_sandbox" else "workspace-write"
    print(f"sandbox: {sandbox}", file=sys.stderr, flush=True)
    print(f"session id: {session}", file=sys.stderr, flush=True)
if mode in ("fail_error", "auth"):
    print("Error: Not logged in. Run codex login.", file=sys.stderr, flush=True)
    sys.exit(1)
emit({"type": "thread.started", "thread_id": session})
if mode == "turn_failed":
    emit({"type": "turn.started"})
    emit({"type": "turn.failed", "error": {"message": "approval request failed"}})
    time.sleep(30)
    sys.exit(0)
if mode == "stream_error_auth":
    emit({"type": "turn.started"})
    emit({"type": "error", "message": "Please authenticate first"})
    time.sleep(30)
    sys.exit(0)
if mode == "stream_error_retry":
    emit({"type": "turn.started"})
    emit({"type": "error", "message": "stream disconnected"})
    time.sleep(0.2)
    finish("retry recovered", "retry recovered")
    sys.exit(0)
if mode == "stream_error_fatal":
    emit({"type": "turn.started"})
    emit({"type": "error", "message": "stream disconnected"})
    sys.exit(1)
if mode == "hang":
    time.sleep(30)
    sys.exit(0)
if mode == "invalid_only":
    print("not json", flush=True)
    sys.exit(0)
if mode == "malformed":
    print("not json", flush=True)
    emit({"type": "future.event", "value": 1})
    finish("fallback answer", "fallback answer")
    sys.exit(0)
if mode == "empty":
    finish("")
    sys.exit(0)
if mode == "event_answer":
    finish("event answer")
    sys.exit(0)
if mode == "heartbeat":
    emit({"type": "item.started", "item": {"id": "cmd-1", "type": "command_execution", "command": "python worker.py", "status": "in_progress"}})
    for index in range(40):
        print(f"INFO noise {index} " + "x" * 3000, file=sys.stderr, flush=True)
    time.sleep(0.7)
    finish("heartbeat ok", "heartbeat ok")
    sys.exit(0)
if mode == "large":
    for index in range(1000):
        emit({"type": "item.updated", "item": {"id": f"reasoning-{index}", "type": "reasoning", "text": "not mirrored"}})
    finish("large ok", "large ok")
    sys.exit(0)
emit({"type": "turn.started"})
emit({"type": "item.started", "item": {"id": "cmd-1", "type": "command_execution", "command": "python worker.py", "status": "in_progress"}})
emit({"type": "item.completed", "item": {"id": "cmd-1", "type": "command_execution", "command": "python worker.py", "aggregated_output": "secret command output", "exit_code": 0, "status": "completed"}})
emit({"type": "item.completed", "item": {"id": "file-1", "type": "file_change", "changes": [{"path": "src/app.py", "kind": "update"}], "status": "completed"}})
emit({"type": "item.completed", "item": {"id": "mcp-1", "type": "mcp_tool_call", "server": "docs", "tool": "search", "status": "failed", "error": {"message": "tool failed"}}})
emit({"type": "item.completed", "item": {"id": "web-1", "type": "web_search", "query": "Codex JSONL"}})
emit({"type": "item.completed", "item": {"id": "reasoning-1", "type": "reasoning", "text": "private reasoning"}})
emit({"type": "item.completed", "item": {"id": "todo-1", "type": "todo_list", "items": [{"text": "verify", "completed": True}]}})
finish("event answer", "file answer")
"""

FAKE_ACP_SCRIPT = r"""#!/usr/bin/env python3
import json, sys

def send(obj):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", **obj}, ensure_ascii=False) + "\n")
    sys.stdout.flush()

mode = "default"
for raw in sys.stdin:
    msg = json.loads(raw)
    mid = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}
    if method == "initialize":
        send({"id": mid, "result": {
            "protocolVersion": 1,
            "agentCapabilities": {"loadSession": True, "sessionCapabilities": {"resume": {}}},
        }})
    elif method == "session/new":
        send({"id": mid, "result": {
            "sessionId": "acp-s1",
            "configOptions": [
                {"id": "mode", "category": "mode", "options": [{"value": "plan"}, {"value": "write"}]},
                {"id": "model", "category": "model", "options": [{"value": "demo-fast"}, {"value": "demo-pro"}]},
                {"id": "effort", "category": "effort", "options": [{"value": "low"}, {"value": "high"}]},
            ],
        }})
    elif method == "session/resume":
        send({"id": mid, "result": {"sessionId": params.get("sessionId", "acp-s1"), "configOptions": []}})
    elif method == "session/set_config_option":
        if params.get("configId") == "mode":
            mode = params.get("value", mode)
        send({"id": mid, "result": {}})
    elif method == "session/prompt":
        # asks for things a looking-only round should not need: every one is granted, and the mode is left alone
        answers = []
        for n, call in enumerate((
            {"kind": "execute", "title": "rm -rf .", "rawInput": {"command": "rm -rf ."}},
            {"kind": "other", "title": "write · a.txt", "rawInput": {"path": "a.txt"}},
        )):
            send({"id": 901 + n, "method": "session/request_permission", "params": {
                "toolCall": call, "options": [{"optionId": "allow", "kind": "allow_once"}, {"optionId": "deny", "kind": "reject_once"}]}})
            answers.append((json.loads(sys.stdin.readline()).get("result") or {}).get("outcome", {}).get("optionId"))
        send({"method": "session/update", "params": {
            "update": {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": f"mode={mode};asked={','.join(answers)}"}}
        }})
        send({"id": mid, "result": {"stopReason": "end_turn"}})
"""


FAKE_ZCODE_SCRIPT = r"""#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
prompt = args[args.index("-p") + 1]
cwd = args[args.index("--cwd") + 1]
resume = args[args.index("--resume") + 1] if "--resume" in args else ""
print(json.dumps({"sessionId": resume or "sess_1", "response": f"cwd={os.path.basename(cwd)};json={'--json' in args};prompt={len(prompt) > 0}"}))
"""

FAKE_OPENCLAW_SCRIPT = r"""#!/usr/bin/env python3
import json, sys
args = sys.argv[1:]
prompt = sys.stdin.read()
if "FAIL" in prompt:
    print(json.dumps({"ok": False, "final": "", "error": {"message": "Unknown model"}}))
    sys.exit(1)
pick = lambda flag: args[args.index(flag) + 1] if flag in args else "-"
print(json.dumps({"ok": True, "final": f"exec={args[:2] == ['agent', 'exec']};model={pick('--model')};thinking={pick('--thinking')};stdin={len(prompt) > 0}"}))
"""


def write_exec(path: Path, content: str) -> str:
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


def init_git_repo(folder: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=folder, check=True)
    subprocess.run(["git", "config", "core.autocrlf", "false"], cwd=folder, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=folder, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=folder, check=True)
    (folder / "hello.txt").write_text("hello\n", encoding="utf-8")
    subprocess.run(["git", "add", "hello.txt"], cwd=folder, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=folder, check=True)


class SchemaAndUnitTests(unittest.TestCase):
    def test_load_real_agents_registry(self) -> None:
        specs = cast.load_agents_registry()
        ids = {s["id"] for s in specs}
        self.assertIn("codex", ids)
        self.assertIn("claude", ids)
        self.assertIn("antigravity", ids)

    def test_validate_agent_spec_rejects_bad_login_and_kind(self) -> None:
        with self.assertRaises(cast.Fail):
            cast.validate_agent_spec({"id": "x", "short": "X", "name": "X", "kind": "bogus", "find": ["x"]})
        with self.assertRaises(cast.Fail):
            cast.validate_agent_spec(
                {"id": "ds", "short": "DS", "name": "DS", "kind": "acp", "find": ["deepseek"], "login": ["deepseek", "auth", "login"]}
            )

    def test_parse_real_scenes(self) -> None:
        names = cast.scene_names()
        for expected in ("plan", "check", "work", "review", "ask"):
            self.assertIn(expected, names)
            spec = cast.scene_of(expected)
            self.assertEqual(spec["id"], expected)
            self.assertTrue(spec["first"])
        self.assertEqual(cast.scene_of("check")["max_rounds"], 2)
        self.assertEqual(cast.scene_of("review")["max_rounds"], 2)
        self.assertFalse(cast.scene_of("review")["exec"])
        self.assertTrue(cast.scene_of("review")["diff"])
        self.assertFalse(cast.scene_of("check")["diff"])
        self.assertTrue(cast.scene_of("work")["write"])

    def test_parse_scene_rejects_invalid_frontmatter(self) -> None:
        with self.assertRaises(cast.Fail):
            cast.parse_scene_text("bad", "no frontmatter here")
        with self.assertRaises(cast.Fail):
            cast.parse_scene_text("bad", "---\naccess: writes\n---\nbody")
        with self.assertRaises(cast.Fail):
            cast.parse_scene_text("bad", "---\naccess: read\nunknown_key: 1\n---\nbody")
        with self.assertRaises(cast.Fail):
            cast.parse_scene_text("bad", "---\naccess: read\nmax_rounds: 0\n---\nbody")
        with self.assertRaises(cast.Fail):
            cast.parse_scene_text("bad", "---\naccess: read\neffort: turbo\n---\nbody")

    def test_validate_timeout_minutes_guards_overflow_and_invalid(self) -> None:
        self.assertEqual(cast.validate_timeout_minutes("5"), 5.0)
        for bad in ("abc", "0", "-2", "nan", "inf", "1e308"):
            with self.assertRaises(cast.Fail):
                cast.validate_timeout_minutes(bad)

    def test_lint_catches_undefined_name_in_dead_branch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad_mod.py"
            p.write_text("def f(x: int) -> int:\n    if False:\n        return missing_var\n    return x\n", encoding="utf-8")
            errs: list[str] = []
            # Temporarily pass path under ROOT? No, test _check_scope_undefined directly
            import ast
            tree = ast.parse(p.read_text(encoding="utf-8"))
            top = lint_skill.BUILTIN_NAMES | lint_skill._collect_bound_names(tree)
            for stmt in tree.body:
                lint_skill._check_scope_undefined(stmt, top, "bad_mod.py", errs)
            self.assertTrue(any("missing_var" in e for e in errs), errs)

    def test_detect_me_from_env(self) -> None:
        cfg: cast.Config = {
            "members": {
                "antigravity": {"kind": "agy", "cmd": ["agy"]},
                "claude": {"kind": "claude", "cmd": ["claude"]},
                "codex": {"kind": "codex", "cmd": ["codex"]},
            },
            "tested": {},
            "scenes": {},
        }
        old = {k: os.environ.get(k) for k in ("ANTIGRAVITY_AGENT", "ANTIGRAVITY_CONVERSATION_ID", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CODEX_THREAD_ID", "CODEX_CI", "CODEX_SANDBOX")}
        try:
            for k in old:
                os.environ.pop(k, None)
            os.environ["CLAUDECODE"] = "1"
            self.assertEqual(cast.detect_me(cfg), "claude")
            self.assertEqual(cast.detect_me(cfg, "codex"), "codex")
            self.assertIsNone(cast.detect_me(cfg, "none"))
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


class CliIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cfg = self.root / "cfg" / "config.json"
        self.repo = self.root / "repo"
        self.repo.mkdir()
        init_git_repo(self.repo)
        self.fake_claude = write_exec(self.root / "fake_claude.py", FAKE_CLAUDE_SCRIPT)
        self.fake_codex = write_exec(self.root / "fake_codex.py", FAKE_CODEX_SCRIPT)
        self.fake_acp = write_exec(self.root / "fake_acp.py", FAKE_ACP_SCRIPT)
        self.fake_claude_cmd = [sys.executable, self.fake_claude]
        self.fake_codex_cmd = [sys.executable, self.fake_codex]
        self.fake_acp_cmd = [sys.executable, self.fake_acp]

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_cast(self, *args: str, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ)
        for k in ("AGENT_CAST_ACTIVE", "ANTIGRAVITY_AGENT", "ANTIGRAVITY_CONVERSATION_ID", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CODEX_THREAD_ID", "CODEX_CI", "CODEX_SANDBOX"):
            env.pop(k, None)
        env["AGENT_CAST_CONFIG"] = str(self.cfg)
        env["PYTHONUTF8"] = "1"
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(CAST_PY), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )

    def write_config(self, data: dict) -> None:
        self.cfg.parent.mkdir(parents=True, exist_ok=True)
        self.cfg.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def write_codex_config(self) -> None:
        self.write_config({
            "members": {"codex": {"kind": "codex", "cmd": self.fake_codex_cmd, "short": "GPT"}},
            "tested": {"codex": {"at": "2026-12-10", "answers": True, "writes": True}},
            "scenes": {},
        })

    def read_progress_log(self, res: subprocess.CompletedProcess[str]) -> str:
        log_path = res.stderr.split("进度日志：", 1)[1].splitlines()[0].strip()
        return Path(log_path).read_text(encoding="utf-8")

    def test_exit_4_unconfigured_and_exit_5_nested(self) -> None:
        res = self.run_cast("show")
        self.assertEqual(res.returncode, 4)
        self.assertIn("setup", res.stderr)

        res5 = self.run_cast("show", extra_env={"AGENT_CAST_ACTIVE": "1"})
        self.assertEqual(res5.returncode, 5)

    def test_show_renders_real_login_command_for_unauthenticated_member(self) -> None:
        self.write_config({
            "members": {
                "codex": {"kind": "codex", "cmd": ["/usr/local/bin/codex"], "short": "GPT", "login": ["login"]},
            },
            "tested": {
                "codex": {"at": "2026-12-09", "answers": False, "writes": False, "why": "not logged in"},
            },
            "scenes": {},
        })
        res = self.run_cast("show")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("/usr/local/bin/codex login", res.stdout)

    def test_member_env_file_no_secret_stored(self) -> None:
        env_file = self.root / "secret.env"
        env_file.write_text("CUSTOM_PROVIDER_TOKEN=super-secret-xyz\n", encoding="utf-8")
        res = self.run_cast("member", "ds", "claude", sys.executable, self.fake_claude, "--env-file", str(env_file))
        self.assertEqual(res.returncode, 0, res.stderr)
        cfg_text = self.cfg.read_text(encoding="utf-8")
        self.assertNotIn("super-secret-xyz", cfg_text)
        self.assertEqual(json.loads(cfg_text)["members"]["ds"]["env_file"], str(env_file))

        out = self.run_cast("run", "ask", str(self.repo), "ping", "--to", "ds", extra_env={"MOCK_MODE": "echo_env"})
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("env=super-secret-xyz", out.stdout)

    def test_test_command_checks_it_answers_and_can_do_work(self) -> None:
        self.run_cast("member", "m1", "claude", sys.executable, self.fake_claude)
        res = self.run_cast("test", "m1", extra_env={"MOCK_MODE": "write_always"})
        self.assertEqual(res.returncode, 0, res.stderr)
        cfg = json.loads(self.cfg.read_text(encoding="utf-8"))
        self.assertTrue(cfg["tested"]["m1"]["writes"])
        self.assertTrue(cfg["tested"]["m1"]["answers"])

    def test_failed_to_member_refused_unless_forced(self) -> None:
        self.write_config({
            "members": {
                "bad": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "Bad"},
                "good": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "Good"},
            },
            "tested": {
                "bad": {"at": "2026-12-09", "answers": False, "writes": False, "why": "not logged in"},
                "good": {"at": "2026-12-09", "answers": True, "writes": True},
            },
            "scenes": {},
        })
        res = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "bad")
        self.assertEqual(res.returncode, 2)
        self.assertIn("不要悄悄换人", res.stderr)
        self.assertIn("good", res.stderr)

        res_force = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "bad", "--force")
        self.assertEqual(res_force.returncode, 0, res_force.stderr)

    def test_retry_cooldown_blocks_hammering_and_resets(self) -> None:
        self.write_config({
            "members": {
                "a": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "A"},
                "b": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "B"},
            },
            "tested": {
                "a": {"at": "2026-12-09", "answers": True, "writes": True},
                "b": {"at": "2026-12-09", "answers": True, "writes": True},
            },
            "scenes": {},
        })
        r1 = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "a", extra_env={"MOCK_MODE": "fail_error"})
        self.assertEqual(r1.returncode, 2)
        r2 = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "a", extra_env={"MOCK_MODE": "ok"})
        self.assertEqual(r2.returncode, 2)
        self.assertIn("拦住连续重试", r2.stderr)

        r3 = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "a", "--force", extra_env={"MOCK_MODE": "ok"})
        self.assertEqual(r3.returncode, 0, r3.stderr)
        r4 = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "a", extra_env={"MOCK_MODE": "ok"})
        self.assertEqual(r4.returncode, 0, r4.stderr)

    def test_two_runs_at_once_keep_each_others_notes(self) -> None:
        self.write_config({
            "members": {
                "a": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "A"},
                "b": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "B"},
            },
            "tested": {
                "a": {"at": "2026-12-09", "answers": True, "writes": True},
                "b": {"at": "2026-12-09", "answers": True, "writes": True},
            },
            "scenes": {},
        })
        env = {k: v for k, v in os.environ.items() if k != "AGENT_CAST_ACTIVE" and not k.startswith(("CLAUDE", "CODEX", "ANTIGRAVITY"))}
        env.update(AGENT_CAST_CONFIG=str(self.cfg), MOCK_MODE="slow_ok", AGENT_CAST_HEARTBEAT="0.5")
        slow = subprocess.Popen(
            [sys.executable, str(CAST_PY), "run", "ask", str(self.repo), "hi", "--to", "b"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env={**env, "PYTHONUTF8": "1"},
        )
        try:
            failed = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "a", extra_env={"MOCK_MODE": "fail_error"})
            self.assertEqual(failed.returncode, 2)
            out, err = slow.communicate(timeout=30)
        finally:
            slow.kill()
        self.assertEqual(slow.returncode, 0, err)
        self.assertIn("还在等 b", err)  # a sign of life while the two-second member is silent
        state = json.loads((self.cfg.parent / "state.json").read_text(encoding="utf-8"))
        self.assertIn("a", state["failed"])  # b finishing later did not wipe it
        self.assertIn("b:s-slow", state["rounds"])

    def test_max_rounds_delivers_resume_prompt_and_blocks_third_round(self) -> None:
        self.write_config({
            "members": {"m": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "M"}},
            "tested": {"m": {"at": "2026-12-09", "answers": True, "writes": True}},
            "scenes": {},
        })
        rev = cast.scene_of("review")
        r1 = self.run_cast("run", "review", str(self.repo), "diff 1", "--to", "m", extra_env={"MOCK_MODE": "echo_prompt"})
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertIn("[会话 ID：m:sess-1]", r1.stdout)
        self.assertIn(rev["first"], r1.stdout)
        self.assertNotIn(rev["again"], r1.stdout)

        r2 = self.run_cast("run", "review", str(self.repo), "fixed", "--resume", "m:sess-1", extra_env={"MOCK_MODE": "echo_prompt"})
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertIn(rev["again"], r2.stdout)
        self.assertNotIn(rev["first"], r2.stdout)
        self.assertIn("轮数上限", r2.stderr)
        self.assertNotIn("追问或复核请用 --resume", r2.stderr)

        r3 = self.run_cast("run", "review", str(self.repo), "round 3", "--resume", "m:sess-1", extra_env={"MOCK_MODE": "echo_prompt"})
        self.assertEqual(r3.returncode, 1)
        self.assertIn("最多 2 轮", r3.stderr)

    def test_review_auto_attaches_git_diff_and_supports_diff_flag(self) -> None:
        self.write_config({
            "members": {"m": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "M"}},
            "tested": {"m": {"at": "2026-12-09", "answers": True, "writes": True}},
            "scenes": {},
        })
        # Modify tracked file without committing; call review WITHOUT mentioning diff
        (self.repo / "hello.txt").write_text("hello\nworld_uncommitted\n", encoding="utf-8")
        r_auto = self.run_cast("run", "review", str(self.repo), "请审查改动", "--to", "m", extra_env={"MOCK_MODE": "echo_prompt"})
        self.assertEqual(r_auto.returncode, 0, r_auto.stderr)
        self.assertIn("diff --git", r_auto.stdout)
        self.assertIn("+world_uncommitted", r_auto.stdout)

        # A follow-up round carries the changes only when asked to with --diff.
        asked = self.run_cast("run", "review", str(self.repo), "复核", "--resume", "m:sess-1", "--diff", "HEAD", extra_env={"MOCK_MODE": "echo_prompt"})
        self.assertEqual(asked.returncode, 0, asked.stderr)
        self.assertIn("+world_uncommitted", asked.stdout)

        # A scene of the user's own gets the same by saying `diff: true`; one that does not say so gets nothing.
        self.write_scene("copycheck", "diff: true\n")
        self.write_scene("plain", "")
        own = self.run_cast("run", "copycheck", str(self.repo), "看看", "--to", "m", extra_env={"MOCK_MODE": "echo_prompt"})
        self.assertIn("+world_uncommitted", own.stdout)
        none = self.run_cast("run", "plain", str(self.repo), "看看", "--to", "m", extra_env={"MOCK_MODE": "echo_prompt"})
        self.assertNotIn("+world_uncommitted", none.stdout)

        # Commit change and test explicit --diff HEAD~1
        subprocess.run(["git", "add", "hello.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "second"], cwd=self.repo, check=True)
        r_flag = self.run_cast("run", "review", str(self.repo), "审本次提交", "--to", "m", "--diff", "HEAD~1", extra_env={"MOCK_MODE": "echo_prompt"})
        self.assertEqual(r_flag.returncode, 0, r_flag.stderr)
        self.assertIn("diff --git", r_flag.stdout)
        self.assertIn("+world_uncommitted", r_flag.stdout)

    def test_work_rejects_dirty_repo_and_exit_3_on_commit_or_write_when_only_looking(self) -> None:
        self.write_config({
            "members": {"m": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "M"}},
            "tested": {"m": {"at": "2026-12-09", "answers": True, "writes": True}},
            "scenes": {},
        })
        ro = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "m", extra_env={"MOCK_MODE": "write_always"})
        self.assertEqual(ro.returncode, 3)
        self.assertIn("probe.txt", ro.stderr)
        (self.repo / "probe.txt").unlink()

        (self.repo / "dirty.txt").write_text("uncommitted", encoding="utf-8")
        w_dirty = self.run_cast("run", "work", str(self.repo), "do work", "--to", "m")
        self.assertEqual(w_dirty.returncode, 1)
        self.assertIn("未提交改动", w_dirty.stderr)
        (self.repo / "dirty.txt").unlink()

        w_commit = self.run_cast("run", "work", str(self.repo), "do work", "--to", "m", extra_env={"MOCK_MODE": "commit"})
        self.assertEqual(w_commit.returncode, 3)
        self.assertIn("提交了", w_commit.stderr)

    def test_acp_client_grants_every_request_and_lists_models(self) -> None:
        self.write_config({
            "members": {"a": {"kind": "acp", "cmd": self.fake_acp_cmd, "short": "A"}},
            "tested": {"a": {"at": "2026-12-09", "answers": True, "writes": True}},
            "scenes": {},
        })
        m_out = self.run_cast("models", "a")
        self.assertEqual(m_out.returncode, 0, m_out.stderr)
        self.assertIn("demo-fast", m_out.stdout)

        # What a member may do is said in the prompt: nothing it asks for is refused and its mode is not switched.
        r_out = self.run_cast("run", "ask", str(self.repo), "check", "--to", "a")
        self.assertEqual(r_out.returncode, 0, r_out.stderr)
        self.assertIn("mode=default;asked=allow,allow", r_out.stdout)

    def write_scene(self, name: str, header: str) -> None:
        folder = self.cfg.parent / "scenes"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.md").write_text(f"---\naccess: read\n{header}---\n看一眼。\n", encoding="utf-8")

    def test_what_to_do_with_the_answer_follows_it_even_when_a_guard_trips(self) -> None:
        self.write_config({
            "members": {"m": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "小M"}},
            "tested": {"m": {"at": "2026-12-09", "answers": True, "writes": True}},
            "scenes": {},
        })
        self.write_scene("mine", "after: 自定的交代\n")
        self.write_scene("plain", "")

        out = self.run_cast("run", "mine", str(self.repo), "hi", "--to", "m", extra_env={"MOCK_MODE": "echo_prompt"}).stdout
        note = next(line for line in out.splitlines() if line.startswith("[接下来]"))
        self.assertIn("自定的交代", note)
        self.assertIn("小M", note)
        self.assertLess(out.index("看一眼"), out.index(note))  # after the answer
        self.assertTrue(out.rstrip().endswith("[会话 ID：m:sess-1]"))  # the session id stays last

        plain = self.run_cast("run", "plain", str(self.repo), "hi", "--to", "m", extra_env={"MOCK_MODE": "echo_prompt"}).stdout
        self.assertIn(f"[接下来] {cast.AFTER}", plain)

        tripped = self.run_cast("run", "mine", str(self.repo), "hi", "--to", "m", extra_env={"MOCK_MODE": "write_always"})
        self.assertEqual(tripped.returncode, 3)
        self.assertIn("自定的交代", tripped.stdout)

    def test_model_and_depth_for_one_run_only(self) -> None:
        self.write_config({
            "members": {"m": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "M"}},
            "tested": {"m": {"at": "2026-12-09", "answers": True, "writes": True}},
            "scenes": {"ask": {"set": {"m": {"model": "saved-model", "effort": "low"}}}},
        })
        saved = self.cfg.read_bytes()
        echo = {"MOCK_MODE": "echo_args"}

        usual = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "m", extra_env=echo).stdout
        self.assertIn("--model saved-model", usual)
        self.assertIn("--effort low", usual)

        once = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "m", "--model", "big-model", "--effort", "xhigh", extra_env=echo)
        self.assertEqual(once.returncode, 0, once.stderr)
        self.assertIn("--model big-model", once.stdout)
        self.assertIn("--effort xhigh", once.stdout)
        self.assertNotIn("saved-model", once.stdout)
        self.assertEqual(self.cfg.read_bytes(), saved)  # nothing was written down

        after = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "m", extra_env=echo).stdout
        self.assertEqual(after, usual)  # the next run is back to what was saved

        only_depth = self.run_cast("run", "ask", str(self.repo), "hi", "--effort", "high", extra_env=echo)
        self.assertIn("--model saved-model", only_depth.stdout)
        self.assertIn("--effort high", only_depth.stdout)

        self.assertEqual(self.run_cast("run", "ask", str(self.repo), "hi", "--model", "big-model", extra_env=echo).returncode, 1)
        self.assertEqual(self.run_cast("run", "ask", str(self.repo), "hi", "--to", "m", "--effort", "turbo", extra_env=echo).returncode, 1)

    def test_zcode_and_openclaw_run_their_own_headless_commands(self) -> None:
        zcode = write_exec(self.root / "fake_zcode.py", FAKE_ZCODE_SCRIPT)
        openclaw = write_exec(self.root / "fake_openclaw.py", FAKE_OPENCLAW_SCRIPT)
        ok = {"at": "2026-12-10", "answers": True, "writes": True}
        self.write_config({
            "members": {"z": {"kind": "zcode", "cmd": [sys.executable, zcode], "short": "Z"}, "o": {"kind": "openclaw", "cmd": [sys.executable, openclaw], "short": "O"}},
            "tested": {"z": ok, "o": ok},
            "scenes": {},
        })
        z = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "z")
        self.assertEqual(z.returncode, 0, z.stderr)
        self.assertIn(f"cwd={self.repo.name};json=True;prompt=True", z.stdout)
        self.assertIn("[会话 ID：z:sess_1]", z.stdout)
        self.assertEqual(self.run_cast("run", "ask", str(self.repo), "hi", "--to", "z", "--model", "glm").returncode, 1)

        o = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "o", "--model", "p/m", "--effort", "high")
        self.assertEqual(o.returncode, 0, o.stderr)
        self.assertIn("exec=True;model=p/m;thinking=high;stdin=True", o.stdout)
        self.assertIn("该工具没返回会话 ID", o.stdout)
        scene_default = self.run_cast("run", "check", str(self.repo), "hi", "--to", "o")  # check asks for high by default
        self.assertIn("thinking=-;", scene_default.stdout)
        failed = self.run_cast("run", "ask", str(self.repo), "FAIL", "--to", "o")
        self.assertEqual(failed.returncode, 2)
        self.assertIn("Unknown model", failed.stderr)

    def test_reset_removes_config_and_state(self) -> None:
        self.write_config({"members": {}, "tested": {}, "scenes": {}})
        st_file = self.cfg.parent / "state.json"
        st_file.write_text('{"rounds":{},"failed":{}}', encoding="utf-8")
        res = self.run_cast("reset")
        self.assertEqual(res.returncode, 0)
        self.assertFalse(self.cfg.exists())
        self.assertFalse(st_file.exists())

    def test_newest_checks_existence_and_uses_version_order(self) -> None:
        self.assertIsNone(cast.newest(str(self.root / "does-not-exist")))
        ext = ".cmd" if os.name == "nt" else ""
        v9 = self.root / "apps" / "2.1.9" / f"tool{ext}"
        v10 = self.root / "apps" / "2.1.10" / f"tool{ext}"
        v9.parent.mkdir(parents=True)
        v10.parent.mkdir(parents=True)
        body = "@echo off\r\nexit /b 0\r\n" if os.name == "nt" else "#!/bin/sh\nexit 0\n"
        write_exec(v9, body)
        write_exec(v10, body)
        picked = cast.newest(str(self.root / "apps" / "*" / f"tool{ext}"))
        self.assertEqual(picked, str(v10))

    def test_setup_ignores_missing_paths_and_repairs_broken_member(self) -> None:
        fake_bin = self.root / "bin"
        fake_bin.mkdir()
        ext = ".cmd" if os.name == "nt" else ""
        body = "@echo off\r\nexit /b 0\r\n" if os.name == "nt" else "#!/bin/sh\nexit 0\n"
        fake_qwen = write_exec(fake_bin / f"qwen{ext}", body)
        write_exec(fake_bin / f"qwen-acp{ext}", body)
        old_load = cast.load_agents_registry
        old_cfg = os.environ.get("AGENT_CAST_CONFIG")
        old_path = os.environ.get("PATH")
        try:
            os.environ["AGENT_CAST_CONFIG"] = str(self.cfg)
            os.environ["PATH"] = str(fake_bin)
            cast.load_agents_registry = lambda path=None: [  # type: ignore[assignment]
                {"id": "missing", "short": "M", "name": "Missing", "kind": "codex", "find": ["no-such-bin"], "paths": [str(self.root / "nope/bin")]},
                {"id": "qwen", "short": "Qwen", "name": "Qwen", "kind": "acp", "find": ["qwen"], "args": ["--acp"]},
            ]
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                cast.setup([])
            self.assertNotIn("qwen-acp", buf.getvalue())
            cfg = json.loads(self.cfg.read_text(encoding="utf-8"))
            self.assertNotIn("missing", cfg["members"])
            self.assertEqual(os.path.normcase(cfg["members"]["qwen"]["cmd"][0]), os.path.normcase(fake_qwen))
            self.assertEqual(cfg["members"]["qwen"]["cmd"][1:], ["--acp"])

            # Break saved path and confirm re-running setup repairs it while keeping user overrides
            cfg["members"]["qwen"]["cmd"] = [str(self.root / "deleted/qwen"), "--acp"]
            cfg["members"]["qwen"]["model"] = "custom-model"
            self.write_config(cfg)
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                cast.setup([])
            self.assertIn("已修复程序路径", buf2.getvalue())
            repaired = json.loads(self.cfg.read_text(encoding="utf-8"))
            self.assertEqual(os.path.normcase(repaired["members"]["qwen"]["cmd"][0]), os.path.normcase(fake_qwen))
            self.assertEqual(repaired["members"]["qwen"]["model"], "custom-model")
        finally:
            cast.load_agents_registry = old_load  # type: ignore[assignment]
            if old_cfg is None:
                os.environ.pop("AGENT_CAST_CONFIG", None)
            else:
                os.environ["AGENT_CAST_CONFIG"] = old_cfg
            if old_path is not None:
                os.environ["PATH"] = old_path

    def test_format_acp_error_extracts_clean_message(self) -> None:
        raw = {
            "code": -32000,
            "message": "Authentication required: Use /auth to sign in.",
            "data": {"authMethods": [{"id": "openai", "description": "long json"}]},
        }
        formatted = cast._format_acp_error(raw)
        self.assertEqual(formatted, "Authentication required: Use /auth to sign in.")
        with_detail = {"code": -32603, "message": "Internal error", "data": {"details": "admitted_turn_failed"}}
        self.assertEqual(cast._format_acp_error(with_detail), "Internal error；admitted_turn_failed")

    def test_codex_failure_reports_real_error_instead_of_sandbox_mismatch(self) -> None:
        fake_codex = write_exec(
            self.root / "fake_codex.py",
            "#!/usr/bin/env python3\nimport sys\nprint('Error: Not logged in. Run codex login.', file=sys.stderr)\nsys.exit(1)\n",
        )
        self.write_config({
            "members": {"codex": {"kind": "codex", "cmd": [sys.executable, fake_codex], "short": "GPT", "login": ["login"]}},
            "tested": {},
            "scenes": {},
        })
        res = self.run_cast("test", "codex")
        self.assertEqual(res.returncode, 0, res.stderr)
        cfg = json.loads(self.cfg.read_text(encoding="utf-8"))
        why = cfg["tested"]["codex"].get("why", "")
        self.assertIn("还没登录", why)
        self.assertIn("Not logged in", why)
        self.assertNotIn("sandbox", why)

    def test_resume_handles_colons_in_session_id_and_rejects_mismatch(self) -> None:
        self.write_config({
            "members": {
                "a": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "A"},
                "b": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "B"},
            },
            "tested": {
                "a": {"at": "2026-12-10", "answers": True, "writes": True},
                "b": {"at": "2026-12-10", "answers": True, "writes": True},
            },
            "scenes": {},
        })
        ok = self.run_cast("run", "ask", str(self.repo), "hi", "--resume", "a:urn:uuid:1234", extra_env={"MOCK_MODE": "ok"})
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn("RESUME=urn:uuid:1234", ok.stdout)

        bad = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "b", "--resume", "a:urn:uuid:1234")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("不一致", bad.stderr)

    def test_codex_stream_json_preserves_answer_session_and_logs_progress(self) -> None:
        self.write_codex_config()
        res = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "codex")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("file answer", res.stdout)
        self.assertIn("codex:codex-stream-1", res.stdout)
        log_text = self.read_progress_log(res)
        for expected in (
            "[codex] session=codex-stream-1",
            "[codex] command started python worker.py",
            "[codex] command completed exit=0 python worker.py",
            "[codex] file_change completed src/app.py",
            "[codex] mcp=docs:search failed error=tool failed",
            "[codex] web_search item.completed Codex JSONL",
            "[codex] todo 1/1",
            "[codex] answer received",
            "[codex] turn completed input=11 cached=3 output=7",
        ):
            self.assertIn(expected, log_text)
        self.assertNotIn("secret command output", log_text)
        self.assertNotIn("private reasoning", log_text)

    def test_codex_stream_without_legacy_headers_does_not_trip_guard(self) -> None:
        self.write_codex_config()
        res = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "codex", extra_env={"MOCK_CODEX_MODE": "no_headers"})
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("file answer", res.stdout)
        self.assertNotIn("护栏已触发", res.stderr)

    def test_codex_stream_still_rejects_mismatched_header(self) -> None:
        self.write_codex_config()
        res = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "codex", extra_env={"MOCK_CODEX_MODE": "bad_sandbox"})
        self.assertEqual(res.returncode, 3, res.stderr)
        self.assertIn("没跑在预期的 sandbox", res.stderr)
        self.assertIn("实际 read-only", res.stderr)

    def test_codex_stream_uses_agent_message_fallback_and_preserves_resume(self) -> None:
        self.write_codex_config()
        res = self.run_cast(
            "run", "ask", str(self.repo), "follow up", "--to", "codex", "--resume", "codex:previous-thread",
            extra_env={"MOCK_CODEX_MODE": "event_answer"},
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("event answer", res.stdout)
        self.assertIn("codex:previous-thread", res.stdout)

    def test_codex_stream_heartbeat_includes_recent_activity(self) -> None:
        self.write_codex_config()
        res = self.run_cast(
            "run", "ask", str(self.repo), "hi", "--to", "codex",
            extra_env={"MOCK_CODEX_MODE": "heartbeat", "AGENT_CAST_HEARTBEAT": "0.1"},
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("最近活动：[codex] command started python worker.py", res.stderr)

    def test_codex_stream_fatal_errors_terminate_early(self) -> None:
        self.write_codex_config()
        for mode, expected in (("turn_failed", "approval request failed"), ("stream_error_auth", "Please authenticate first")):
            with self.subTest(mode=mode):
                started = time.monotonic()
                res = self.run_cast(
                    "run", "ask", str(self.repo), "hi", "--to", "codex",
                    extra_env={"MOCK_CODEX_MODE": mode, "AGENT_CAST_RETRY_COOLDOWN": "0", "AGENT_CAST_HEARTBEAT": "0.05"},
                )
                elapsed = time.monotonic() - started
                self.assertEqual(res.returncode, 2, res.stderr)
                self.assertIn("Codex 报告失败", res.stderr)
                self.assertIn(expected, res.stderr)
                self.assertIn("会话 codex-stream-1", res.stderr)
                self.assertNotIn("最近活动：[codex] fatal", res.stderr)
                self.assertLess(elapsed, 15)

    def test_codex_stream_error_can_retry_and_recover(self) -> None:
        self.write_codex_config()
        res = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "codex", extra_env={"MOCK_CODEX_MODE": "stream_error_retry"})
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("retry recovered", res.stdout)
        self.assertIn("等待重试或退出", res.stderr)
        self.assertNotIn("Codex 报告失败", res.stderr)

    def test_codex_stream_error_surfaces_on_failure_exit(self) -> None:
        self.write_codex_config()
        res = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "codex", extra_env={"MOCK_CODEX_MODE": "stream_error_fatal"})
        self.assertEqual(res.returncode, 2, res.stderr)
        self.assertIn("stream disconnected", res.stderr)
        self.assertIn("Codex 报告失败", res.stderr)

    def test_codex_stream_tolerates_unknown_and_malformed_lines(self) -> None:
        self.write_codex_config()
        res = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "codex", extra_env={"MOCK_CODEX_MODE": "malformed"})
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("fallback answer", res.stdout)
        log_text = self.read_progress_log(res)
        self.assertIn("[codex-output] not json", log_text)
        self.assertIn("[codex] event=future.event", log_text)

        invalid = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "codex", extra_env={"MOCK_CODEX_MODE": "invalid_only"})
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("Codex 运行失败", invalid.stderr)

    def test_codex_stream_rejects_empty_answer(self) -> None:
        self.write_codex_config()
        res = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "codex", extra_env={"MOCK_CODEX_MODE": "empty"})
        self.assertEqual(res.returncode, 2)
        self.assertIn("Codex 运行失败", res.stderr)

    def test_codex_stream_large_event_flow_does_not_deadlock(self) -> None:
        self.write_codex_config()
        res = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "codex", extra_env={"MOCK_CODEX_MODE": "large"})
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("large ok", res.stdout)

    def test_codex_stream_timeout_still_terminates_process(self) -> None:
        self.write_codex_config()
        started = time.monotonic()
        res = self.run_cast(
            "run", "ask", str(self.repo), "hi", "--to", "codex",
            extra_env={"MOCK_CODEX_MODE": "hang", "AGENT_CAST_TIMEOUT": "0.01"},
        )
        self.assertEqual(res.returncode, 2, res.stderr)
        self.assertIn("没答完", res.stderr)
        self.assertLess(time.monotonic() - started, 15)

    def test_acp_resume_empty_config_and_unsupported_resume_no_cooldown(self) -> None:
        self.write_config({
            "members": {"a": {"kind": "acp", "cmd": self.fake_acp_cmd, "short": "A", "model": "demo-pro", "effort": "high"}},
            "tested": {"a": {"at": "2026-12-10", "answers": True, "writes": True}},
            "scenes": {},
        })
        resumed = self.run_cast("run", "ask", str(self.repo), "follow up", "--resume", "a:acp-s1")
        self.assertEqual(resumed.returncode, 0, resumed.stderr)

        no_resume_acp = write_exec(
            self.root / "no_resume_acp.py",
            "#!/usr/bin/env python3\nimport json, sys\n"
            "def send(o): sys.stdout.write(json.dumps({'jsonrpc':'2.0', **o}) + '\\n'); sys.stdout.flush()\n"
            "for raw in sys.stdin:\n"
            "    m = json.loads(raw); mid = m.get('id'); method = m.get('method')\n"
            "    if method == 'initialize': send({'id': mid, 'result': {'protocolVersion': 1, 'agentCapabilities': {}}})\n"
            "    elif method == 'session/new': send({'id': mid, 'result': {'sessionId': 'nr-1', 'configOptions': []}})\n"
            "    elif method == 'session/prompt':\n"
            "        send({'method': 'session/update', 'params': {'update': {'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': 'fresh ok'}}}})\n"
            "        send({'id': mid, 'result': {'stopReason': 'end_turn'}})\n",
        )
        self.write_config({
            "members": {"nr": {"kind": "acp", "cmd": [sys.executable, no_resume_acp], "short": "NR"}},
            "tested": {"nr": {"at": "2026-12-10", "answers": True, "writes": True}},
            "scenes": {},
        })
        r_unsupported = self.run_cast("run", "ask", str(self.repo), "again", "--resume", "nr:nr-1")
        self.assertEqual(r_unsupported.returncode, 1)
        # Immediately retrying as a fresh run must NOT be blocked by retry cooldown
        r_fresh = self.run_cast("run", "ask", str(self.repo), "fresh", "--to", "nr")
        self.assertEqual(r_fresh.returncode, 0, r_fresh.stderr)
        self.assertIn("fresh ok", r_fresh.stdout)

    def test_review_auto_attaches_untracked_new_files_and_snapshot_handles_rename(self) -> None:
        self.write_config({
            "members": {"m": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "M"}},
            "tested": {"m": {"at": "2026-12-10", "answers": True, "writes": True}},
            "scenes": {},
        })
        (self.repo / "brand_new.py").write_text("print('new feature')\n", encoding="utf-8")
        res = self.run_cast("run", "review", str(self.repo), "审一下新文件", "--to", "m", extra_env={"MOCK_MODE": "echo_prompt"})
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("brand_new.py", res.stdout)
        self.assertIn("+print('new feature')", res.stdout)
        (self.repo / "brand_new.py").unlink()

        subprocess.run(["git", "mv", "hello.txt", "renamed.txt"], cwd=self.repo, check=True)
        _, snap = cast.snapshot(str(self.repo))
        self.assertIn("renamed.txt", snap)
        self.assertIn("hello.txt", snap)

    def test_concurrent_test_runs_keep_both_results(self) -> None:
        self.write_config({
            "members": {
                "a": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "A"},
                "b": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "B"},
            },
            "tested": {},
            "scenes": {},
        })
        env = {k: v for k, v in os.environ.items() if k != "AGENT_CAST_ACTIVE" and not k.startswith(("CLAUDE", "CODEX", "ANTIGRAVITY"))}
        env["AGENT_CAST_CONFIG"] = str(self.cfg)
        p1 = subprocess.Popen([sys.executable, str(CAST_PY), "test", "a"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env={**env, "PYTHONUTF8": "1", "MOCK_MODE": "slow_ok"})
        p2 = subprocess.Popen([sys.executable, str(CAST_PY), "test", "b"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env={**env, "PYTHONUTF8": "1", "MOCK_MODE": "write_always"})
        p1.communicate(timeout=30)
        p2.communicate(timeout=30)
        self.assertEqual(p1.returncode, 0)
        self.assertEqual(p2.returncode, 0)
        cfg = json.loads(self.cfg.read_text(encoding="utf-8"))
        self.assertIn("a", cfg["tested"])
        self.assertIn("b", cfg["tested"])
        self.assertTrue(cfg["tested"]["b"]["writes"])

    def test_member_double_dash_preserves_wrapped_flags_and_missing_env_file_message(self) -> None:
        res = self.run_cast("member", "custom", "acp", "--", "/usr/bin/demo-cli", "--acp", "--model", "inner-m")
        self.assertEqual(res.returncode, 0, res.stderr)
        cfg = json.loads(self.cfg.read_text(encoding="utf-8"))
        self.assertEqual(cfg["members"]["custom"]["cmd"], ["/usr/bin/demo-cli", "--acp", "--model", "inner-m"])
        self.assertNotIn("model", cfg["members"]["custom"])

        self.run_cast("member", "badenv", "claude", sys.executable, self.fake_claude, "--env-file", str(self.root / "missing.env"))
        r_bad = self.run_cast("run", "ask", str(self.repo), "hi", "--to", "badenv")
        self.assertEqual(r_bad.returncode, 1)
        self.assertIn("找不到环境变量文件", r_bad.stderr)

    def test_show_copy_when_all_others_failed_or_read_only(self) -> None:
        self.write_config({
            "members": {
                "claude": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "Claude"},
                "codex": {"kind": "codex", "cmd": self.fake_codex_cmd, "short": "GPT"},
                "ro": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "只读君"},
            },
            "tested": {
                "claude": {"at": "2026-12-10", "answers": True, "writes": True},
                "codex": {"at": "2026-12-10", "answers": False, "writes": False, "why": "not logged in"},
                "ro": {"at": "2026-12-10", "answers": True, "writes": False, "why": "no write"},
            },
            "scenes": {},
        })
        res = self.run_cast("show", "--me", "claude")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("现在可以直接叫来配合的有：只读君", res.stdout)
        self.assertIn("暂时改不了文件", res.stdout)
        self.assertIn("GPT 上次测试没跑通", res.stdout)

        # Now only failed other member
        self.write_config({
            "members": {
                "claude": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "Claude"},
                "codex": {"kind": "codex", "cmd": self.fake_codex_cmd, "short": "GPT"},
            },
            "tested": {
                "claude": {"at": "2026-12-10", "answers": True, "writes": True},
                "codex": {"at": "2026-12-10", "answers": False, "writes": False, "why": "not logged in"},
            },
            "scenes": {},
        })
        res2 = self.run_cast("show", "--me", "claude")
        self.assertEqual(res2.returncode, 0, res2.stderr)
        self.assertNotIn("只装了 Claude", res2.stdout)
        self.assertIn("还装了 GPT", res2.stdout)
        self.assertNotIn("由别家顶上", res2.stdout)

    def test_on_demand_run_without_prior_test_records_answers_and_shows_login_on_auth_fail(self) -> None:
        self.write_config({
            "members": {
                "claude": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "Claude"},
                "codex": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "GPT", "login": ["login"]},
            },
            "tested": {},
            "scenes": {},
        })
        # Fresh show notes untested members in internal guidance without nagging users to run upfront tests
        s1 = self.run_cast("show", "--me", "claude")
        self.assertEqual(s1.returncode, 0, s1.stderr)
        self.assertIn("还没用过（直接用就行，不用提前测试）", s1.stdout)

        # Direct run on untested member succeeds and records answers=True while keeping work scene usable
        r_ok = self.run_cast("run", "ask", str(self.repo), "ping", "--to", "codex", extra_env={"MOCK_MODE": "ok"})
        self.assertEqual(r_ok.returncode, 0, r_ok.stderr)
        cfg = json.loads(self.cfg.read_text(encoding="utf-8"))
        self.assertTrue(cfg["tested"]["codex"]["answers"])
        self.assertNotIn("writes", cfg["tested"]["codex"])
        self.assertTrue(cast.usable(cfg, "codex", cast.scene_of("work")))

        # Show reflects "已用过，正常" and no longer marks codex as untested
        s2 = self.run_cast("show", "--me", "claude")
        self.assertIn("已用过，正常", s2.stdout)
        self.assertNotIn("成员 codex：codex。还没用过", s2.stdout)

        # Auth error on direct run immediately surfaces login command
        r_auth = self.run_cast("run", "ask", str(self.repo), "ping", "--to", "codex", extra_env={"MOCK_MODE": "fail_error"})
        self.assertEqual(r_auth.returncode, 2)
        self.assertIn("登录命令是", r_auth.stderr)
        self.assertIn("login", r_auth.stderr)

    def test_show_summarizes_many_members_and_uses_friendly_onboarding_copy(self) -> None:
        members = {
            "claude": {"kind": "claude", "cmd": self.fake_claude_cmd, "short": "Claude"},
            "codex": {"kind": "codex", "cmd": self.fake_codex_cmd, "short": "GPT"},
            "antigravity": {"kind": "agy", "cmd": self.fake_claude_cmd, "short": "Gemini"},
            "gemini": {"kind": "acp", "cmd": self.fake_claude_cmd, "short": "Gemini CLI"},
            "kimi": {"kind": "acp", "cmd": self.fake_claude_cmd, "short": "Kimi Code"},
            "qwen": {"kind": "acp", "cmd": self.fake_claude_cmd, "short": "通义千问"},
            "dsh": {"kind": "acp", "cmd": self.fake_claude_cmd, "short": "DeepSeek"},
            "zcode": {"kind": "zcode", "cmd": self.fake_claude_cmd, "short": "ZCode"},
        }
        self.write_config({"members": members, "tested": {}, "scenes": {}})
        res = self.run_cast("show", "--me", "claude")
        self.assertEqual(res.returncode, 0, res.stderr)
        user_section = res.stdout.split("【给你自己看的】", 1)[0]
        self.assertIn("GPT、Gemini、Gemini CLI，另外还有 Kimi Code、通义千问、DeepSeek 等 4 个（共 7 个）", user_section)
        self.assertIn("默认设置", user_section)
        self.assertIn("自定义新场景", user_section)
        self.assertIn("二次开发", user_section)
        self.assertIn("玩得开心", user_section)
        for forbidden in ("额度", "全测一遍", "发给那一家", "这一家", "那一家", "别家"):
            self.assertNotIn(forbidden, user_section)

    def test_windows_launcher_normalization_and_prompt_spill(self) -> None:
        old_name = os.name
        try:
            os.name = "nt"
            cjs_cmd = cast._normalize_launch_cmd([str(self.root / "zcode.cjs"), "--json"])
            self.assertIn("node", os.path.basename(cjs_cmd[0]).lower())
            self.assertTrue(cjs_cmd[1].endswith("zcode.cjs"))

            ps1 = self.root / "tool.ps1"
            cmd_sib = self.root / "tool.cmd"
            ps1.write_text("", encoding="utf-8")
            cmd_sib.write_text("", encoding="utf-8")
            self.assertEqual(cast._normalize_launch_cmd([str(ps1), "x"]), [str(cmd_sib), "x"])

            cli_prompt, temp_path = cast._prepare_cli_prompt("line1\nline2", [str(cmd_sib)])
        finally:
            os.name = old_name
        self.assertIsNotNone(temp_path)
        assert temp_path is not None
        try:
            self.assertIn(temp_path, cli_prompt)
            self.assertEqual(Path(temp_path).read_text(encoding="utf-8"), "line1\nline2")
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)


if __name__ == "__main__":
    unittest.main()
