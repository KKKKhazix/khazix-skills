#!/usr/bin/env python3
"""Zero-dependency static linter, AST undefined-name checker, and schema verifier for agent-cast.

Usage:
  python3 tests/lint_agent_cast.py
"""
from __future__ import annotations

import ast
import builtins
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ROOT = REPO_ROOT / "agent-cast"
sys.path.insert(0, str(ROOT))
import cast  # noqa: E402

SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|CLAUDE_CODE_OAUTH_TOKEN\s*=\s*\S+)"
)
KNOWN_FLAGS = {
    "--project", "--title", "--tree", "--all", "--global",
    "--me", "--to", "--resume", "--first", "--order", "--for", "--model", "--effort",
    "--env-file", "--allow-dirty", "--force", "--diff",
    "--acp", "--output-format", "--print-timeout", "--conversation", "--settings",
    "--permission-mode", "--skip-git-repo-check",
    "--no-optional-locks", "--porcelain", "--no-pager", "--depth",
}
BUILTIN_NAMES = set(dir(builtins)) | {"__name__", "__file__", "__doc__", "__package__", "__spec__"}


def _collect_bound_names(node: ast.AST) -> set[str]:
    """Collect names bound directly within a scope (excluding nested function/class bodies)."""
    bound: set[str] = set()

    def walk_scope(n: ast.AST) -> None:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            bound.add(n.name)
            return
        if isinstance(n, ast.ClassDef):
            bound.add(n.name)
            return
        if isinstance(n, ast.Lambda):
            return
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            bound.add(n.id)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            bound.add(n.name)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for alias in n.names:
                bound.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(n, ast.NamedExpr):
            if isinstance(n.target, ast.Name):
                bound.add(n.target.id)
        elif isinstance(n, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            # Walrus expressions inside comprehensions bind in the enclosing scope
            for sub in ast.walk(n):
                if isinstance(sub, ast.NamedExpr) and isinstance(sub.target, ast.Name):
                    bound.add(sub.target.id)
            return
        for child in ast.iter_child_nodes(n):
            walk_scope(child)

    for child in ast.iter_child_nodes(node):
        walk_scope(child)
    return bound


def _check_scope_undefined(
    node: ast.AST, visible: set[str], filename: str, errors: list[str]
) -> None:
    """Recursively verify every Name(Load) in functions/comprehensions resolves to a bound name."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        params = {
            a.arg
            for a in list(node.args.posonlyargs)
            + list(node.args.args)
            + list(node.args.kwonlyargs)
            + ([node.args.vararg] if node.args.vararg else [])
            + ([node.args.kwarg] if node.args.kwarg else [])
        }
        # Evaluate defaults/annotations in enclosing scope; body in new scope
        for d in list(node.args.defaults) + [x for x in node.args.kw_defaults if x is not None]:
            _check_scope_undefined(d, visible, filename, errors)
        local_vis = visible | params | _collect_bound_names(node)
        for stmt in node.body:
            _check_scope_undefined(stmt, local_vis, filename, errors)
        return

    if isinstance(node, ast.ClassDef):
        for base in node.bases:
            _check_scope_undefined(base, visible, filename, errors)
        class_vis = visible | _collect_bound_names(node)
        for stmt in node.body:
            _check_scope_undefined(stmt, class_vis, filename, errors)
        return

    if isinstance(node, ast.Lambda):
        params = {
            a.arg
            for a in list(node.args.posonlyargs)
            + list(node.args.args)
            + list(node.args.kwonlyargs)
            + ([node.args.vararg] if node.args.vararg else [])
            + ([node.args.kwarg] if node.args.kwarg else [])
        }
        _check_scope_undefined(node.body, visible | params, filename, errors)
        return

    if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
        comp_vis = set(visible)
        for gen in node.generators:
            _check_scope_undefined(gen.iter, comp_vis, filename, errors)
            for sub in ast.walk(gen.target):
                if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                    comp_vis.add(sub.id)
            for cond in gen.ifs:
                _check_scope_undefined(cond, comp_vis, filename, errors)
        if isinstance(node, ast.DictComp):
            _check_scope_undefined(node.key, comp_vis, filename, errors)
            _check_scope_undefined(node.value, comp_vis, filename, errors)
        else:
            _check_scope_undefined(node.elt, comp_vis, filename, errors)
        return

    if isinstance(node, ast.AnnAssign):
        # Skip stringified/future-annotations type expressions; check value only
        if node.value is not None:
            _check_scope_undefined(node.value, visible, filename, errors)
        return

    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
        if node.id not in visible:
            errors.append(f"{filename}:{node.lineno} undefined name `{node.id}`")
        return

    for child in ast.iter_child_nodes(node):
        _check_scope_undefined(child, visible, filename, errors)


def check_undefined_names(py_path: Path, errors: list[str]) -> None:
    source = py_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(py_path))
    rel = str(py_path.relative_to(REPO_ROOT))
    top_vis = BUILTIN_NAMES | _collect_bound_names(tree)
    for stmt in tree.body:
        _check_scope_undefined(stmt, top_vis, rel, errors)


def check_cast_ast(errors: list[str]) -> None:
    src_path = ROOT / "cast.py"
    source = src_path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(source, filename=str(src_path))
    except SyntaxError as err:
        errors.append(f"cast.py syntax error: {err}")
        return

    # 2. Forbid tempfile.mktemp
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "mktemp":
            errors.append(f"cast.py:{node.lineno} uses deprecated tempfile.mktemp; use mkstemp/NamedTemporaryFile")

    # 3. Forbid bare open() calls outside `with` statements.
    with_open_ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.With):
            for item in node.items:
                if isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name) and item.context_expr.func.id == "open":
                    with_open_ids.add(id(item.context_expr))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open":
            if id(node) not in with_open_ids:
                errors.append(f"cast.py:{node.lineno} bare open() outside `with` context manager")

    # 4. Every subcommand in cast.COMMANDS must be documented in cast.__doc__
    doc = cast.__doc__ or ""
    for cmd in cast.COMMANDS:
        if not re.search(rf"\bcast\.py\s+{re.escape(cmd)}\b", doc):
            errors.append(f"cast.py docstring missing CLI usage for command `{cmd}`")

    # 5. Undefined-name check across cast.py and agent-cast test/lint scripts (prevents dead-branch NameError)
    check_undefined_names(src_path, errors)
    for test_py in (REPO_ROOT / "tests" / "test_agent_cast.py", Path(__file__).resolve()):
        if test_py.is_file():
            check_undefined_names(test_py, errors)

    # 6. Guard against bare `test --me` without value in runtime guidance
    if re.search(r"test\s+--me(?![ \t]+\S)", source):
        errors.append("cast.py contains bare `test --me` without a member argument")

    # 7. Secret scan across code and registry files as well
    for data_file in (src_path, ROOT / "agents.json"):
        if SECRET_RE.search(data_file.read_text(encoding="utf-8")):
            errors.append(f"{data_file.relative_to(ROOT)}: potential secret/token detected")


def check_agents_json(errors: list[str]) -> set[str]:
    try:
        specs = cast.load_agents_registry(str(ROOT / "agents.json"))
    except cast.Fail as err:
        errors.append(str(err))
        return set()
    return {s["id"] for s in specs}


def check_scenes(errors: list[str], known_agent_ids: set[str]) -> None:
    scenes_dir = ROOT / "scenes"
    if not scenes_dir.is_dir():
        errors.append("scenes/ directory missing")
        return
    seen_no: dict[int, str] = {}
    scene_files = sorted(scenes_dir.glob("*.md"))
    if not scene_files:
        errors.append("scenes/ has no .md files")
        return
    for path in scene_files:
        name = path.stem
        text = path.read_text(encoding="utf-8")
        try:
            spec = cast.parse_scene_text(name, text)
        except cast.Fail as err:
            errors.append(f"{path.relative_to(ROOT)}: {err}")
            continue
        if spec["no"] != 99:
            if spec["no"] in seen_no:
                errors.append(f"{path.relative_to(ROOT)}: duplicate scene `no: {spec['no']}` (already used by {seen_no[spec['no']]})")
            seen_no[spec["no"]] = name
        for member_id in spec["prefer"]:
            if known_agent_ids and member_id not in known_agent_ids:
                errors.append(f"{path.relative_to(ROOT)}: `prefer` references unknown agent id `{member_id}`")
        if spec["say"] and "{who}" not in spec["say"]:
            errors.append(f"{path.relative_to(ROOT)}: `say` should include `{{who}}` placeholder")


def check_markdown_files(errors: list[str]) -> None:
    skill_path = ROOT / "SKILL.md"
    if not skill_path.is_file():
        errors.append("SKILL.md missing")
        return
    skill_text = skill_path.read_text(encoding="utf-8")
    fm = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", skill_text, re.S)
    if not fm:
        errors.append("SKILL.md missing YAML frontmatter")
    else:
        head = fm.group(1)
        meta: dict[str, str] = {}
        for line in head.splitlines():
            if ":" in line:
                k, _, v = line.partition(":")
                meta[k.strip()] = v.strip()
        if meta.get("name") != "agent-cast":
            errors.append(f"SKILL.md frontmatter `name` must be `agent-cast` (got {meta.get('name')!r})")
        if not meta.get("description"):
            errors.append("SKILL.md frontmatter `description` must be non-empty")

    if not (REPO_ROOT / "LICENSE").is_file():
        errors.append("LICENSE missing")

    readme = ROOT / "README.md"
    md_files = [p for p in [skill_path, readme] if p.is_file()]
    md_files += sorted((ROOT / "scenes").glob("*.md")) if (ROOT / "scenes").is_dir() else []
    md_files += sorted((ROOT / "references").glob("*.md")) if (ROOT / "references").is_dir() else []

    for md in md_files:
        text = md.read_text(encoding="utf-8")
        rel = md.relative_to(ROOT)
        if SECRET_RE.search(text):
            errors.append(f"{rel}: potential secret/token detected")
        for link in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
            if link.startswith(("http://", "https://", "#", "mailto:", "file://")):
                continue
            target = (md.parent / link.split("#")[0]).resolve()
            if not target.exists():
                errors.append(f"{rel}: broken relative link `{link}`")
        for cmd in re.findall(r"`(?:python3?\s+\S*cast\.py\s+|cast\.py\s+)([a-z][a-z0-9-]*)", text):
            if cmd not in cast.COMMANDS:
                errors.append(f"{rel}: references unknown cast.py subcommand `{cmd}`")
        for flag in re.findall(r"(?<![A-Za-z0-9-])(--[a-z][a-zA-Z0-9-]*)", text):
            if flag not in KNOWN_FLAGS:
                errors.append(f"{rel}: references unknown CLI flag `{flag}`")


def main() -> int:
    errors: list[str] = []
    check_cast_ast(errors)
    known_ids = check_agents_json(errors)
    check_scenes(errors, known_ids)
    check_markdown_files(errors)
    if errors:
        for err in errors:
            print(f"[lint FAIL] {err}", file=sys.stderr)
        return 1
    print(f"[lint OK] all static/schema checks passed ({len(known_ids)} agents, {len(list((ROOT / 'scenes').glob('*.md')))} scenes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
