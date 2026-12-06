#!/usr/bin/env bash
# Installer for InBoost LongRun Community Edition (BSL 1.1).
# Pure lightweight 9-tool passive L0 MCP server & CLI (zero hooks, zero telemetry, zero skills/ edits).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_NAME="inboost-longrun"
BIN_DIR=""
IDE=""
SCOPE="project"
PROJECT_DIR="$(pwd)"
DO_RULES=1
DO_MCP=1
READ_ONLY=0
DRY_RUN=0
UNINSTALL=0

usage() {
  cat <<'EOF'
InBoost LongRun Community Edition Installer (Zero Hooks, Pure L0 MCP)

Usage:
  ./install.sh [OPTIONS]

Options:
  --bin-dir <dir>        Binary install directory (default: ~/.local/bin)
  --ide <name>           Configure IDE: claude | codex | antigravity | all
  --global               Install/uninstall rules & Claude MCP globally (~/.claude)
  --project <dir>        Target project directory (default: current directory)
  --read-only            Register MCP server with --read-only (disables l0_run_test)
  --no-rules             Skip installing concise InBoost L0 guidance rules
  --no-mcp               Skip automatic MCP server registration
  --dry-run              Show planned changes without modifying files
  --uninstall            Remove binary, unregister MCP, and clean inboost-longrun rules/legacy hooks
  -h, --help             Show this help
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --bin-dir)
      [ "$#" -ge 2 ] || { echo "Error: --bin-dir requires a value" >&2; exit 2; }
      BIN_DIR="$2"; shift 2 ;;
    --ide)
      [ "$#" -ge 2 ] || { echo "Error: --ide requires a value" >&2; exit 2; }
      IDE="$2"; shift 2 ;;
    --global) SCOPE="global"; shift ;;
    --project)
      [ "$#" -ge 2 ] || { echo "Error: --project requires a value" >&2; exit 2; }
      PROJECT_DIR="$2"; shift 2 ;;
    --no-rules) DO_RULES=0; shift ;;
    --no-mcp) DO_MCP=0; shift ;;
    --read-only) READ_ONLY=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [ -z "$BIN_DIR" ]; then
  BIN_DIR="${HOME}/.local/bin"
fi
case "$BIN_DIR" in
  -*) echo "Error: --bin-dir cannot start with '-': $BIN_DIR" >&2; exit 2 ;;
esac
case "$PROJECT_DIR" in
  -*) echo "Error: --project cannot start with '-': $PROJECT_DIR" >&2; exit 2 ;;
esac
if [ -n "$IDE" ]; then
  case "$IDE" in
    claude|codex|antigravity|agy|all) ;;
    *) echo "Unknown IDE '$IDE'. Use: claude, codex, antigravity, or all" >&2; exit 2 ;;
  esac
fi

DEST_BIN="$BIN_DIR/$BIN_NAME"

detect_source_binary() {
  os="$(uname -s)"
  arch="$(uname -m)"
  for base_dir in "$SCRIPT_DIR" "$SCRIPT_DIR/dist"; do
    case "$os" in
      Linux)
        case "$arch" in
          x86_64|amd64)
            if [ -x "$base_dir/$BIN_NAME" ]; then echo "$base_dir/$BIN_NAME"; return 0; fi
            if [ -x "$base_dir/$BIN_NAME-linux-amd64" ]; then echo "$base_dir/$BIN_NAME-linux-amd64"; return 0; fi
            ;;
          aarch64|arm64)
            if [ -x "$base_dir/$BIN_NAME-linux-arm64" ]; then echo "$base_dir/$BIN_NAME-linux-arm64"; return 0; fi
            if [ "$base_dir" = "$SCRIPT_DIR" ] && [ -x "$base_dir/$BIN_NAME" ]; then echo "$base_dir/$BIN_NAME"; return 0; fi
            ;;
        esac
        ;;
      Darwin)
        case "$arch" in
          arm64|aarch64)
            if [ -x "$base_dir/$BIN_NAME-darwin-arm64" ]; then echo "$base_dir/$BIN_NAME-darwin-arm64"; return 0; fi
            if [ "$base_dir" = "$SCRIPT_DIR" ] && [ -x "$base_dir/$BIN_NAME" ]; then echo "$base_dir/$BIN_NAME"; return 0; fi
            ;;
          x86_64|amd64)
            if [ -x "$base_dir/$BIN_NAME-darwin-amd64" ]; then echo "$base_dir/$BIN_NAME-darwin-amd64"; return 0; fi
            if [ "$base_dir" = "$SCRIPT_DIR" ] && [ -x "$base_dir/$BIN_NAME" ]; then echo "$base_dir/$BIN_NAME"; return 0; fi
            ;;
        esac
        ;;
    esac
  done
  if [ -x "$DEST_BIN" ]; then
    echo "$DEST_BIN"
    return 0
  fi
  if command -v "$BIN_NAME" >/dev/null 2>&1; then
    command -v "$BIN_NAME"
    return 0
  fi
  echo "Error: No compatible binary found in $SCRIPT_DIR (or in $DEST_BIN / PATH) for $os/$arch" >&2
  exit 1
}

remove_legacy_json_hooks() {
  target_file="$1"
  if [ "$DRY_RUN" = "1" ]; then
    echo "[DRY-RUN] Would remove any legacy inboost-longrun hooks from $target_file (preserving all other keys/hooks)"
    return 0
  fi
  [ -f "$target_file" ] || return 0
  if ! command -v python3 >/dev/null 2>&1; then
    echo "[WARN] python3 not found; skipping legacy hook cleanup in $target_file" >&2
    return 0
  fi
  python3 - "$target_file" <<'PY'
import json, os, pathlib, shutil, sys, tempfile, time

target = pathlib.Path(sys.argv[1])
raw = target.read_text(encoding="utf-8")
try:
    data = json.loads(raw)
except Exception as exc:
    print(f"[WARN] Invalid JSON in {target}; refusing to overwrite: {exc}", file=sys.stderr)
    sys.exit(0)

if not isinstance(data, dict) or "hooks" not in data or not isinstance(data["hooks"], dict):
    sys.exit(0)

changed = False
hooks = data["hooks"]

def is_inboost_hook(entry):
    if not isinstance(entry, dict):
        return False
    cmd = str(entry.get("command", ""))
    if "inboost-longrun" in cmd:
        return True
    for sub in entry.get("hooks", []) if isinstance(entry.get("hooks"), list) else []:
        if isinstance(sub, dict) and "inboost-longrun" in str(sub.get("command", "")):
            return True
    return False

for ev in list(hooks.keys()):
    entries = hooks.get(ev)
    if not isinstance(entries, list):
        continue
    new_entries = []
    for item in entries:
        if is_inboost_hook(item):
            if isinstance(item, dict) and isinstance(item.get("hooks"), list):
                inner = [sub for sub in item["hooks"] if not is_inboost_hook(sub)]
                if inner:
                    updated_item = dict(item)
                    updated_item["hooks"] = inner
                    new_entries.append(updated_item)
                    changed = True
                else:
                    changed = True
            else:
                changed = True
        else:
            new_entries.append(item)
    if new_entries:
        hooks[ev] = new_entries
    else:
        hooks.pop(ev, None)
if changed:
    real_target = target.resolve() if target.is_symlink() else target
    bak = target.with_name(f"{target.name}.bak.{int(time.time())}.{os.getpid()}")
    shutil.copy2(real_target, bak)
    if not hooks and "hooks" in data:
        del data["hooks"]
    fd, tmp_path = tempfile.mkstemp(dir=str(real_target.parent), prefix=f".{real_target.name}.tmp.")
    try:
        shutil.copymode(real_target, tmp_path)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(data, indent=2) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, real_target)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
    print(f"[OK] Removed legacy inboost-longrun hooks from {target}")
PY
}

manage_agents_md() {
  target_file="$1"
  action="$2"
  start_mark="<!-- inboost-longrun:rules:start -->"
  end_mark="<!-- inboost-longrun:rules:end -->"
  rules_src="$SCRIPT_DIR/inboost_rules.md"

  if [ "$DRY_RUN" = "1" ]; then
    echo "[DRY-RUN] Would $action marker-scoped rules block in $target_file"
    return 0
  fi

  if [ "$action" = "remove" ]; then
    if [ -f "$target_file" ] && grep -qF "$start_mark" "$target_file"; then
      if ! command -v python3 >/dev/null 2>&1; then
        echo "[WARN] python3 not found; cannot automatically remove rules block from $target_file" >&2
        return 0
      fi
      python3 - "$target_file" "$start_mark" "$end_mark" <<'PY'
import os, pathlib, re, shutil, sys, tempfile, time
p = pathlib.Path(sys.argv[1])
txt = p.read_text(encoding="utf-8")
new_txt = re.sub(rf"\n?{re.escape(sys.argv[2])}.*?{re.escape(sys.argv[3])}\n?", "", txt, flags=re.S)
if new_txt != txt:
    real_p = p.resolve() if p.is_symlink() else p
    bak = p.with_name(f"{p.name}.bak.{int(time.time())}.{os.getpid()}")
    shutil.copy2(real_p, bak)
    fd, tmp_path = tempfile.mkstemp(dir=str(real_p.parent), prefix=f".{real_p.name}.tmp.")
    try:
        shutil.copymode(real_p, tmp_path)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(new_txt)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, real_p)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
    print(f"[OK] Removed InBoost rules block from {p}")
else:
    print(f"[WARN] Start marker found without matching end marker in {p}; left untouched", file=sys.stderr)
PY
    fi
    return 0
  fi

  [ "$DO_RULES" = "1" ] && [ -f "$rules_src" ] || return 0
  mkdir -p -- "$(dirname "$target_file")"
  if [ -f "$target_file" ] && grep -qF "$start_mark" "$target_file"; then
    echo "[OK] Rules already present in $target_file"
    return 0
  fi
  if [ -f "$target_file" ]; then
    cp -- "$target_file" "$target_file.bak.$(date +%s).$$"
  fi
  target_dir="$(dirname -- "$target_file")"
  tmp_md="$(mktemp "$target_dir/.agents.tmp.XXXXXX")"
  if [ -f "$target_file" ]; then
    cp -- "$target_file" "$tmp_md"
  else
    chmod 0644 "$tmp_md"
  fi
  {
    printf "\n%s\n" "$start_mark"
    cat -- "$rules_src"
    printf "%s\n" "$end_mark"
  } >> "$tmp_md"
  mv -f -- "$tmp_md" "$target_file"
  echo "[OK] Installed marker-scoped rules -> $target_file"
}

if [ "$UNINSTALL" = "1" ]; then
  if [ "$DRY_RUN" = "1" ]; then
    echo "[DRY-RUN] Would remove $DEST_BIN and clean inboost-longrun MCP/rules/legacy hook entries (scoped to --ide='${IDE:-all}', scope='${SCOPE}')"
    exit 0
  fi
  if [ -e "$DEST_BIN" ] || [ -L "$DEST_BIN" ]; then
    rm -f -- "$DEST_BIN"
    echo "[OK] Removed binary $DEST_BIN"
  fi
  should_clean_ide() {
    local target="$1"
    [ -z "$IDE" ] || [ "$IDE" = "all" ] || [ "$IDE" = "$target" ] || { [ "$target" = "antigravity" ] && [ "$IDE" = "agy" ]; }
  }
  if should_clean_ide "claude"; then
    if command -v claude >/dev/null 2>&1; then
      if [ "$SCOPE" = "global" ]; then
        claude mcp remove --scope user inboost-longrun >/dev/null 2>&1 || true
      else
        (cd -- "$PROJECT_DIR" 2>/dev/null && claude mcp remove inboost-longrun >/dev/null 2>&1) || true
      fi
    fi
    if [ "$SCOPE" = "global" ]; then
      remove_legacy_json_hooks "${HOME}/.claude/settings.json"
      rm -f -- "${HOME}/.claude/rules/inboost_longrun.md"
    else
      remove_legacy_json_hooks "$PROJECT_DIR/.claude/settings.json"
      rm -f -- "$PROJECT_DIR/.claude/rules/inboost_longrun.md"
    fi
  fi
  if should_clean_ide "codex"; then
    if command -v codex >/dev/null 2>&1; then
      codex mcp remove inboost-longrun >/dev/null 2>&1 || true
    fi
    remove_legacy_json_hooks "$PROJECT_DIR/.codex/hooks.json"
    if [ "$SCOPE" = "global" ]; then
      manage_agents_md "${HOME}/.codex/AGENTS.md" "remove"
    else
      manage_agents_md "$PROJECT_DIR/AGENTS.md" "remove"
    fi
  fi
  if should_clean_ide "antigravity"; then
    if command -v agy >/dev/null 2>&1; then
      agy mcp remove inboost-longrun >/dev/null 2>&1 || true
    fi
    remove_legacy_json_hooks "$PROJECT_DIR/.agents/hooks.json"
    rm -f -- "$PROJECT_DIR/.agents/rules/inboost_longrun.md"
  fi
  exit 0
fi

SRC_BIN="$(detect_source_binary)"
if [ "$SRC_BIN" = "$DEST_BIN" ] || [ "$SRC_BIN" -ef "$DEST_BIN" ]; then
  if [ "$DRY_RUN" = "1" ]; then
    echo "[DRY-RUN] Would keep existing binary $DEST_BIN"
  else
    "$DEST_BIN" version >/dev/null || { echo "Error: binary verification failed for $DEST_BIN" >&2; exit 1; }
    echo "[OK] Using existing binary $DEST_BIN"
    "$DEST_BIN" version
  fi
elif [ "$DRY_RUN" = "1" ]; then
  echo "[DRY-RUN] Would install $SRC_BIN -> $DEST_BIN (chmod 0755)"
else
  mkdir -p -- "$BIN_DIR"
  tmp_bin="$(mktemp "$BIN_DIR/.${BIN_NAME}.tmp.XXXXXX")"
  trap 'rm -f "${tmp_bin:-}"' EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  cp -- "$SRC_BIN" "$tmp_bin"
  chmod 0755 "$tmp_bin"
  "$tmp_bin" version >/dev/null || { echo "Error: binary verification failed for $SRC_BIN" >&2; exit 1; }
  mv -f -- "$tmp_bin" "$DEST_BIN"
  trap - EXIT INT TERM
  echo "[OK] Installed $BIN_NAME -> $DEST_BIN"
  "$DEST_BIN" version
fi

case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) echo "[NOTE] Add $BIN_DIR to PATH if needed: export PATH=\"$BIN_DIR:\$PATH\"" ;;
esac

[ -n "$IDE" ] || exit 0

install_rule_file() {
  local src="$1"
  local dst="$2"
  if [ "$DRY_RUN" = "1" ]; then
    echo "[DRY-RUN] Would copy $(basename "$src") -> $dst"
    return 0
  fi
  mkdir -p -- "$(dirname "$dst")"
  if [ -f "$dst" ] && ! cmp -s -- "$src" "$dst"; then
    cp -- "$dst" "$dst.bak.$(date +%s).$$"
  fi
  local tmp_rule
  tmp_rule="$(mktemp "$(dirname "$dst")/.inboost_rule.tmp.XXXXXX")"
  cp -- "$src" "$tmp_rule"
  chmod 0644 "$tmp_rule"
  mv -f -- "$tmp_rule" "$dst"
  echo "[OK] Installed rules -> $dst"
}

configure_claude() {
  local mcp_args=("$DEST_BIN")
  local mcp_display="$DEST_BIN"
  if [ "$READ_ONLY" = "1" ]; then
    mcp_args+=("--read-only")
    mcp_display="$DEST_BIN --read-only"
  fi
  if [ "$DO_MCP" = "1" ]; then
    if [ "$DRY_RUN" = "1" ]; then
      if [ "$SCOPE" = "global" ]; then
        echo "[DRY-RUN] Would run: claude mcp add --scope user inboost-longrun -- $mcp_display"
      else
        echo "[DRY-RUN] Would run in $PROJECT_DIR: claude mcp add inboost-longrun -- $mcp_display"
      fi
    elif command -v claude >/dev/null 2>&1; then
      if [ "$SCOPE" = "global" ]; then
        claude mcp remove --scope user inboost-longrun >/dev/null 2>&1 || true
        if claude mcp add --scope user inboost-longrun -- "${mcp_args[@]}" >/dev/null 2>&1 || { [ "$READ_ONLY" = "0" ] && claude mcp add --scope user inboost-longrun "$DEST_BIN" >/dev/null 2>&1; }; then
          echo "[OK] Registered Claude Code MCP (user scope): inboost-longrun"
        else
          echo "[WARN] Failed to auto-register Claude Code MCP; run manually: claude mcp add --scope user inboost-longrun -- $mcp_display" >&2
        fi
      else
        (cd -- "$PROJECT_DIR" && claude mcp remove inboost-longrun >/dev/null 2>&1) || true
        if (cd -- "$PROJECT_DIR" && (claude mcp add inboost-longrun -- "${mcp_args[@]}" >/dev/null 2>&1 || { [ "$READ_ONLY" = "0" ] && claude mcp add inboost-longrun "$DEST_BIN" >/dev/null 2>&1; })); then
          echo "[OK] Registered Claude Code MCP in $PROJECT_DIR: inboost-longrun"
        else
          echo "[WARN] Failed to auto-register Claude Code MCP; run manually in $PROJECT_DIR: claude mcp add inboost-longrun -- $mcp_display" >&2
        fi
      fi
    else
      if [ "$SCOPE" = "global" ]; then
        echo "[INFO] Claude Code MCP command: claude mcp add --scope user inboost-longrun -- $mcp_display"
      else
        echo "[INFO] Claude Code MCP command (in $PROJECT_DIR): claude mcp add inboost-longrun -- $mcp_display"
      fi
    fi
  fi
  if [ "$DO_RULES" = "1" ] && [ -f "$SCRIPT_DIR/inboost_rules.md" ]; then
    if [ "$SCOPE" = "global" ]; then
      install_rule_file "$SCRIPT_DIR/inboost_rules.md" "${HOME}/.claude/rules/inboost_longrun.md"
    else
      install_rule_file "$SCRIPT_DIR/inboost_rules.md" "$PROJECT_DIR/.claude/rules/inboost_longrun.md"
    fi
  fi
}

configure_codex() {
  local mcp_args=("$DEST_BIN")
  local mcp_display="$DEST_BIN"
  if [ "$READ_ONLY" = "1" ]; then
    mcp_args+=("--read-only")
    mcp_display="$DEST_BIN --read-only"
  fi
  if [ "$DO_MCP" = "1" ]; then
    if [ "$DRY_RUN" = "1" ]; then
      echo "[DRY-RUN] Would run: codex mcp add inboost-longrun -- $mcp_display"
    elif command -v codex >/dev/null 2>&1; then
      codex mcp remove inboost-longrun >/dev/null 2>&1 || true
      if codex mcp add inboost-longrun -- "${mcp_args[@]}" >/dev/null 2>&1; then
        echo "[OK] Registered Codex MCP: inboost-longrun"
      else
        echo "[WARN] Failed to auto-register Codex MCP; run manually: codex mcp add inboost-longrun -- $mcp_display" >&2
      fi
    else
      echo "[INFO] Codex MCP command: codex mcp add inboost-longrun -- $mcp_display"
    fi
  fi
  if [ "$SCOPE" = "global" ]; then
    manage_agents_md "${HOME}/.codex/AGENTS.md" "install"
  else
    manage_agents_md "$PROJECT_DIR/AGENTS.md" "install"
  fi
}

configure_antigravity() {
  local mcp_args=("$DEST_BIN")
  local mcp_display="$DEST_BIN"
  if [ "$READ_ONLY" = "1" ]; then
    mcp_args+=("--read-only")
    mcp_display="$DEST_BIN --read-only"
  fi
  if [ "$DO_MCP" = "1" ]; then
    if [ "$DRY_RUN" = "1" ]; then
      echo "[DRY-RUN] Would run: agy mcp add inboost-longrun -- $mcp_display"
    elif command -v agy >/dev/null 2>&1; then
      agy mcp remove inboost-longrun >/dev/null 2>&1 || true
      if agy mcp add inboost-longrun -- "${mcp_args[@]}" >/dev/null 2>&1 || { [ "$READ_ONLY" = "0" ] && agy mcp add inboost-longrun "${mcp_args[@]}" >/dev/null 2>&1; }; then
        echo "[OK] Registered Antigravity MCP: inboost-longrun"
      else
        echo "[WARN] Failed to auto-register Antigravity MCP; run manually: agy mcp add inboost-longrun -- $mcp_display" >&2
      fi
    else
      echo "[INFO] Antigravity MCP command: agy mcp add inboost-longrun $mcp_display"
    fi
  fi
  if [ "$DO_RULES" = "1" ]; then
    rules_file="$SCRIPT_DIR/inboost_rules_cli.md"
    [ -f "$rules_file" ] || rules_file="$SCRIPT_DIR/inboost_rules.md"
    if [ -f "$rules_file" ]; then
      install_rule_file "$rules_file" "$PROJECT_DIR/.agents/rules/inboost_longrun.md"
    fi
  fi
}

case "$IDE" in
  claude) configure_claude ;;
  codex) configure_codex ;;
  antigravity|agy) configure_antigravity ;;
  all) configure_claude; configure_codex; configure_antigravity ;;
  *) echo "Unknown IDE '$IDE'. Use: claude, codex, antigravity, or all" >&2; exit 2 ;;
esac
