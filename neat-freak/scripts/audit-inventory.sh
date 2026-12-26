#!/usr/bin/env bash
# Read-only inventory for neat-freak. Prints metadata and paths only.

set -euo pipefail
export GIT_OPTIONAL_LOCKS=0

usage() {
  echo "usage: $0 <project-root>" >&2
  exit 64
}

[[ $# -eq 1 ]] || usage
[[ -d "$1" ]] || { echo "[ERR] project root is not a directory: $1" >&2; exit 66; }

PROJECT_ROOT="$(CDPATH= cd -- "$1" && pwd -P)"
SEEN_RULE_FILES=$'\n'

section() {
  printf '\n## %s\n' "$1"
}

# Bash 3 on macOS can split UTF-8 bytes in %q output. Use a single-line, tab-safe representation.
field() {
  local value="$1"
  value=${value//\\/\\\\}
  value=${value//$'\t'/\\t}
  value=${value//$'\n'/\\n}
  value=${value//$'\r'/\\r}
  value=${value//$'\033'/\\033}
  printf '%s' "$value"
}

print_path() {
  local file="$1" state
  field "$file"
  if [[ -L "$file" ]]; then
    if [[ -e "$file" ]]; then state=valid; else state=broken; fi
    local target
    target="$(readlink "$file" && printf .)"
    printf '\tsymlink='
    field "${target%$'\n'.}"
    printf '\tstate=%s' "$state"
  fi
  printf '\n'
}

describe_rule_file() {
  local file="$1"
  case "$SEEN_RULE_FILES" in
    *$'\n'"$file"$'\n'*) return ;;
  esac
  SEEN_RULE_FILES+="$file"$'\n'
  if [[ -L "$file" || -f "$file" ]]; then print_path "$file"; fi
}

printf '# neat-freak inventory v3\n'
printf 'project_root='; print_path "$PROJECT_ROOT"
printf 'generated_at=%s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')"

section "platform-directories"
# Common agent home dirs; nonexistent ones are skipped silently.
for dir in "$HOME/.agents" "$HOME/.claude" "$HOME/.codex" "$HOME/.cursor" "$HOME/.gemini" \
  "$HOME/.qoder" "$HOME/.trae" "$HOME/.iflow" "$HOME/.codebuddy"; do
  [[ -d "$dir" ]] && printf '%s\n' "$dir"
done

section "other-agent-rule-artifacts"
# Platform-specific rule forms at the project root (existence only).
for rel in .claude/rules .claude/skills .agents/skills .github/copilot-instructions.md .github/instructions .cursorrules .windsurfrules .cursor/rules .qoder .trae .iflow; do
  [[ -e "$PROJECT_ROOT/$rel" || -L "$PROJECT_ROOT/$rel" ]] && print_path "$PROJECT_ROOT/$rel"
done
true

section "git"
if git -C "$PROJECT_ROOT" rev-parse --show-toplevel >/dev/null 2>&1; then
  GIT_ROOT="$(git -C "$PROJECT_ROOT" rev-parse --show-toplevel)"
  printf 'git_root=%s\n' "$GIT_ROOT"
  printf 'branch=%s\n' "$(git -C "$PROJECT_ROOT" branch --show-current 2>/dev/null || true)"
  printf 'head=%s\n' "$(git -C "$PROJECT_ROOT" rev-parse --verify --quiet HEAD || echo unborn)"
  printf 'status_entries=%s\n' "$(git -C "$PROJECT_ROOT" status --porcelain=v1 | wc -l | tr -d ' ')"
  printf 'worktrees=%s\n' "$(git -C "$PROJECT_ROOT" worktree list --porcelain | awk '$1 == "worktree" {n++} END {print n+0}')"
else
  printf 'git_root=none\n'
fi

section "rule-chain-candidates"
cursor="$PROJECT_ROOT"
while :; do
  for rel in AGENTS.override.md AGENTS.md CLAUDE.md CLAUDE.local.md .claude/CLAUDE.md GEMINI.md; do
    describe_rule_file "$cursor/$rel"
  done
  [[ "$cursor" == "/" ]] && break
  parent="$(dirname "$cursor")"
  [[ "$parent" == "$cursor" ]] && break
  cursor="$parent"
done
for file in \
  "$HOME/.codex/AGENTS.override.md" \
  "$HOME/.codex/AGENTS.md" \
  "$HOME/.claude/CLAUDE.md" \
  "$HOME/.gemini/GEMINI.md"; do
  describe_rule_file "$file"
done

# One recursive pass. Classify paths, not contents. Directory links are never traversed.
section "project-candidates"
find "$PROJECT_ROOT" \
  \( -name .git -o -name node_modules -o -name .next -o -name dist -o -name build -o -name .venv -o -name venv -o -name __pycache__ -o -name target -o -name vendor -o -name .turbo -o -name .cache \) -prune \
  -o \( -type f -o -type l \) \
  \( -iname '*.md' -o -iname '*.mdx' -o -iname '*.mdc' -o -name .cursorrules -o -name .windsurfrules \
     -o -path '*/.github/workflows/*.yml' -o -path '*/.github/workflows/*.yaml' -o -name '*.prompt' \) -print0 \
  | while IFS= read -r -d '' file; do
      rel="/${file#"$PROJECT_ROOT"/}"
      case "$rel" in
        */fixtures/*|*/__fixtures__/*|*/examples/*|*/samples/*) kind=fixture ;;
        */archive/*|*/archives/*|*/归档/*|*/历史/*) kind=archive ;;
        */AGENTS.md|*/AGENTS.override.md|*/CLAUDE.md|*/CLAUDE.local.md|*/GEMINI.md|*/SKILL.md|\
        */.github/workflows/*|*/.github/copilot-instructions.md|*/.github/instructions/*|\
        */.claude/rules/*|*/.cursor/rules/*|*/.cursorrules|*/.windsurfrules|*/.agents/skills/*|\
        */.claude/skills/*|*/prompts/*|*/.claude/commands/*|*.prompt|*.prompt.md|*.mdc) kind=rule ;;
        *) kind=document ;;
      esac
      case "$file" in
        *.[mM][dD]|*.[mM][dD][xX]) md=1 ;;
        *) md=0 ;;
      esac
      printf '%s\t%s\t' "$md" "$kind"
      print_path "$file"
    done \
  | LC_ALL=C sort \
  | LC_ALL=C awk -F '\t' '{ n += $1; print substr($0, 3) } END { print "\n## project-markdown-count"; print n+0 }'

section "root-entries"
shopt -s dotglob nullglob
for file in "$PROJECT_ROOT"/*; do print_path "$file"; done
