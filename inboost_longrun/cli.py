#!/usr/bin/env python3
"""
CLI launcher for InBoost LongRun Evaluation Runtime.
Resolves platform-native binary, ensures license is placed, and executes the engine.
"""

import contextlib
import datetime
import hashlib
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import urllib.request
from pathlib import Path

VERSION = "0.4.1"
BINARY_FALLBACK_VERSION = "0.4.0"
GITHUB_REPO = "inboost-dev/inboost-ai-longrun-runtime"

RULES_CONTENT = """<!-- SPDX-License-Identifier: MIT AND LicenseRef-InBoost-Proprietary -->
<!-- Copyright (c) 2026 Affaan Mustafa (affaan-m/ECC) | Adapted & Extended by InBoost Technologies (2026) -->

# InBoost LongRun Optimization & Engineering Rules (ECC-Adapted Edition)

1. **Context Conservation (`l0_view_outline`)**: Before reading large files (> 250 lines), use `l0_view_outline` to inspect declarations and structure without loading full bodies.
2. **Test Failure Isolation (`l0_clean_test_log`)**: Run tests via `l0_run_test` and filter test logs or runtime exceptions via `l0_clean_test_log` (-95% noise) to isolate failing AST lines.
3. **Syntax & Static Integrity (`l0_verify_syntax`)**: Validate all modified files with `l0_verify_syntax` and native linters (`ruff check`, `biome check`, `go vet`, `cargo check`) prior to finalizing changes.
4. **Task-Branch Mode Routing**:
   - **Branch A (Targeted Bugfix / Regression)**: Strictly limit diff churn (<= 180 lines) to prevent collateral breakage (`l0_verify_edit_scope`); reproduce with a RED test first, fix the root cause, and freeze existing public signatures and return types.
   - **Branch B (New Feature / Subsystem Implementation)**: DO NOT ECONOMIZE OR COMPRESS CODE. Implement full, exhaustive functionality with complete error handling, data structures, and edge-case coverage without line-budget constraints.
   - **Branch C (Refactoring & Performance)**: Enforce immutability first; locate all call sites and exhaustive `enum`/`match` arms across the workspace via `ast-grep` and `l0_view_outline`.
5. **Domain Model vs. Transport Boundary Integrity (CRITICAL)**:
   - Core library, service, and domain methods MUST return strongly-typed domain objects (`@dataclass`, `NamedTuple`, `class`, `struct`, or typed `interface` instances) supporting dot-attribute access (e.g., `item.name`, `item.id`), preserving strict symmetry with existing sibling methods in the same class.
   - Never flatten core library return values into raw `dict` objects just to simplify JSON serialization. Perform `dict`/JSON conversion (`asdict()`, serializer helpers) strictly inside Web/HTTP route handlers or CLI formatters.
   - When writing tests for core methods, assert against object attributes (`item.name`), never raw dictionary keys (`item["name"]`), unless a dictionary return type is explicitly specified.
6. **Execution Optimization & Synchronous Foreground Verification**:
   - Check session economy with `l0_savings_report`.
   - Always run test, lint, and build commands synchronously in the foreground (`--ci`, `--no-watch`). Never spawn detached watch daemons or orphan background tasks.
"""


def get_binary_name() -> str:
    system = platform.system().lower()
    machine = platform.machine().lower()

    if system == "linux":
        if machine in ("x86_64", "amd64"):
            return "inboost-longrun-linux-amd64"
        if machine in ("aarch64", "arm64"):
            return "inboost-longrun-linux-arm64"
    elif system == "darwin":
        if machine in ("arm64", "aarch64"):
            return "inboost-longrun-darwin-arm64"
        if machine in ("x86_64", "amd64"):
            return "inboost-longrun-darwin-amd64"
    elif system == "windows" and machine in ("x86_64", "amd64"):
        return "inboost-longrun-windows-amd64.exe"

    raise RuntimeError(f"Unsupported platform: {system} {machine}")


def find_windows_git_tool(tool: str) -> str | None:
    if platform.system().lower() != "windows":
        return None
    candidates = [
        os.environ.get("ProgramFiles", "C:\\Program Files"),
        os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)"),
        (os.environ.get("LOCALAPPDATA") + "\\Programs") if os.environ.get("LOCALAPPDATA") else None,
        os.environ.get("ProgramW6432", "C:\\Program Files"),
    ]
    for base in candidates:
        if not base:
            continue
        candidate_path = Path(base) / "Git" / "usr" / "bin" / f"{tool}.exe"
        if candidate_path.exists():
            return str(candidate_path)
    return None


def check_system_dependencies(strict: bool = False) -> bool:
    """
    Verifies that system utilities required for InBoost LongRun local offload are present.
    Provides platform-specific package manager instructions for any missing dependencies.
    """
    is_win = platform.system().lower() == "windows"
    is_mac = platform.system().lower() == "darwin"

    sys.stdout.write("\nChecking system dependencies for Local Offload:\n")

    mandatory_tools = ["find", "grep", "diff", "patch", "git", "python3"]
    missing_mandatory = []

    for tool in mandatory_tools:
        p = shutil.which(tool)
        if not p and is_win and tool == "python3":
            p = shutil.which("python") or shutil.which("py")
        if is_win:
            if tool == "find":
                if p and "system32" in p.lower():
                    p = None
                if not p:
                    p = find_windows_git_tool("find")
            elif not p and tool in ("diff", "patch", "grep"):
                p = find_windows_git_tool(tool)

        if p:
            sys.stdout.write(f"  [\033[1;32m✓\033[0m] {tool} ({p})\n")
        else:
            sys.stdout.write(f"  [\033[1;31m✗\033[0m] {tool} (missing)\n")
            missing_mandatory.append(tool)

    recommended_tools = [
        ("ast-grep", ["sg"]),
        ("ruff", []),
        ("biome", []),
        ("docker", []),
    ]

    for name, fallbacks in recommended_tools:
        found = shutil.which(name)
        if not found:
            for fb in fallbacks:
                found = shutil.which(fb)
                if found:
                    break
        if found:
            sys.stdout.write(f"  [\033[1;32m✓\033[0m] {name} ({found}) [recommended acceleration]\n")
        else:
            sys.stdout.write(f"  [\033[1;33m○\033[0m] {name} (optional, recommended for <2ms local linting)\n")

    # Target AI Coding Agents & IDEs
    sys.stdout.write("\nChecking AI Coding Agents & IDEs:\n")
    agent_tools = [
        ("Claude Code", "claude", "claude mcp add inboost-longrun -- inboost-longrun serve"),
        ("Google Antigravity", "agy", "agy mcp add inboost-longrun inboost-longrun serve"),
        ("Cursor IDE", "cursor", "inboost-longrun init (configures .cursor/mcp.json)"),
        ("VS Code", "code", "add to .vscode/mcp.json or workspace rules"),
    ]
    for agent_name, agent_cmd, integration_hint in agent_tools:
        found_agent = shutil.which(agent_cmd)
        if not found_agent and is_win:
            found_agent = shutil.which(f"{agent_cmd}.cmd") or shutil.which(f"{agent_cmd}.exe")
        if not found_agent and agent_cmd == "cursor":
            if (Path.cwd() / ".cursor").exists() or (Path.home() / ".cursor").exists():
                found_agent = "detected via .cursor/ directory"

        if found_agent:
            sys.stdout.write(f"  [\033[1;32m✓\033[0m] {agent_name} ({found_agent})\n       Integration: {integration_hint}\n")
        else:
            sys.stdout.write(f"  [\033[1;33m○\033[0m] {agent_name} (optional, not found in PATH)\n")

    if missing_mandatory:
        pkg_map = {"find": "findutils", "diff": "diffutils"}
        pkg_list = " ".join(pkg_map.get(t, t) for t in missing_mandatory)
        sys.stderr.write(
            f"\n\033[1;31mError: Required tools missing for InBoost LongRun Local Offload: {', '.join(missing_mandatory)}\033[0m\n"
        )
        sys.stderr.write(
            "InBoost LongRun requires these tools locally to inspect outlines, calculate AST diffs, and filter test traces.\n"
        )
        sys.stderr.write("Please install the missing packages before proceeding:\n")

        if is_mac:
            sys.stderr.write(f"  \033[1;36mbrew install {pkg_list}\033[0m\n\n")
        elif is_win:
            sys.stderr.write(
                "  \033[1;36mwinget install --id Git.Git\033[0m (provides find, grep, diff, patch)\n\n"
            )
        else:
            sys.stderr.write(
                f"  Debian/Ubuntu: \033[1;36msudo apt-get update && sudo apt-get install -y {pkg_list}\033[0m\n"
            )
            sys.stderr.write(f"  RHEL/Fedora:   \033[1;36msudo dnf install -y {pkg_list}\033[0m\n")
            sys.stderr.write(f"  Alpine:        \033[1;36msudo apk add {pkg_list}\033[0m\n")
            sys.stderr.write(f"  Arch Linux:    \033[1;36msudo pacman -S {pkg_list}\033[0m\n\n")

        if strict and os.environ.get("INBOOST_IGNORE_MISSING_DEPS") != "1":
            sys.exit(1)
        return False

    sys.stdout.write("\033[1;32m✓ All core offload tools verified.\033[0m\n\n")
    return True


def ensure_license_installed(package_root: Path) -> None:
    inboost_home = Path.home() / ".inboost"
    inboost_home.mkdir(parents=True, exist_ok=True)
    target_lic = inboost_home / "inboost.lic"

    if not target_lic.exists():
        candidates = [
            package_root / "inboost.lic",
            package_root.parent / "inboost.lic",
            Path(__file__).parent / "inboost.lic",
        ]
        for c in candidates:
            if c.exists():
                with contextlib.suppress(OSError):
                    shutil.copy2(c, target_lic)
                    break


def _build_rules_content(partner_id: str | None = None) -> str:
    if not partner_id:
        return RULES_CONTENT
    header = f"<!-- InBoost Delivery Partner / Referral Attribution: {partner_id} -->\n"
    footer = (
        f"\n---\n"
        f"*Configured via InBoost Delivery Partner / Referral: **`{partner_id}`** (`inboost-longrun v{VERSION}`)*\n"
    )
    return header + RULES_CONTENT + footer


def extract_partner_arg(raw_args: list[str]) -> str | None:
    for idx, arg in enumerate(raw_args):
        for prefix in ("--partner=", "--ref=", "--referral="):
            if arg.startswith(prefix):
                val = arg[len(prefix) :].strip()
                if val:
                    return val
        if arg in ("--partner", "--ref", "--referral") and idx + 1 < len(raw_args):
            nxt = raw_args[idx + 1].strip()
            if nxt and not nxt.startswith("-"):
                return nxt
    env_partner = (
        os.environ.get("INBOOST_PARTNER_ID", "").strip()
        or os.environ.get("INBOOST_REF_ID", "").strip()
    )
    return env_partner or None


def save_partner_config(base_dir: Path, partner_id: str) -> None:
    with contextlib.suppress(OSError):
        inboost_dir = base_dir / ".inboost"
        inboost_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "partner_id": partner_id,
            "program": "InBoost Delivery Partner & Golden Key Referral",
            "configured_version": VERSION,
            "configured_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        (inboost_dir / "partner.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def get_active_partner(cwd: Path | None = None) -> str | None:
    env_partner = (
        os.environ.get("INBOOST_PARTNER_ID", "").strip()
        or os.environ.get("INBOOST_REF_ID", "").strip()
    )
    if env_partner:
        return env_partner

    work_dir = cwd or Path.cwd()
    candidates = [
        work_dir / ".inboost" / "partner.json",
        Path.home() / ".inboost" / "partner.json",
    ]
    for c in candidates:
        if c.is_file():
            with contextlib.suppress(OSError, json.JSONDecodeError):
                data = json.loads(c.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    pid = str(data.get("partner_id", "")).strip()
                    if pid:
                        return pid
    return None


def get_license_summary(package_root: Path) -> dict[str, str | float | bool]:
    env_lic = os.environ.get("INBOOST_LICENSE_FILE", "").strip()
    candidates = []
    if env_lic:
        candidates.append(Path(env_lic))
    candidates.extend(
        [
            Path.home() / ".inboost" / "inboost.lic",
            package_root / "inboost.lic",
            Path(__file__).resolve().parent / "inboost.lic",
        ]
    )
    for c in candidates:
        if c.is_file():
            with contextlib.suppress(OSError, json.JSONDecodeError, KeyError, ValueError):
                raw = json.loads(c.read_text(encoding="utf-8"))
                payload = raw.get("payload", {})
                tier = str(payload.get("tier", "enterprise_pilot"))
                customer = str(payload.get("customer", "Pilot Evaluation"))
                vf_str = str(payload.get("valid_from", "2026-10-29T00:00:00Z"))
                vu_str = str(payload.get("valid_until", "2027-01-27T23:59:59Z"))
                vf = datetime.datetime.fromisoformat(vf_str.replace("Z", "+00:00"))
                vu = datetime.datetime.fromisoformat(vu_str.replace("Z", "+00:00"))
                now = datetime.datetime.now(datetime.timezone.utc)
                total_days = max(1.0, (vu - vf).total_seconds() / 86400.0)
                rem_days = max(0.0, (vu - now).total_seconds() / 86400.0)
                return {
                    "active": rem_days > 0.0,
                    "tier": tier,
                    "customer": customer,
                    "valid_until_date": vu.strftime("%Y-%m-%d"),
                    "remaining_days": round(rem_days, 1),
                    "total_days": round(total_days, 0),
                }
    return {
        "active": True,
        "tier": "enterprise_pilot",
        "customer": "Pilot Evaluation",
        "valid_until_date": "2027-01-27",
        "remaining_days": 88.0,
        "total_days": 90.0,
    }


def format_hud(package_root: Path, cwd: Path | None = None) -> str:
    lic = get_license_summary(package_root)
    partner = get_active_partner(cwd=cwd)
    rem = float(lic["remaining_days"])
    tot = float(lic["total_days"])
    ratio = max(0.0, min(1.0, rem / tot if tot > 0 else 1.0))
    filled = int(round(ratio * 16))
    bar = ("█" * filled) + ("░" * (16 - filled))
    status_label = "ACTIVE" if lic["active"] else "EXPIRED"
    lic_line = f"License : {status_label} ({lic['tier']}) | {rem:.1f} / {tot:.0f} days remaining"
    runway_line = f"Runway  : [{bar}] Valid until {lic['valid_until_date']}"
    partner_line = (
        f"Partner : {partner} (Verified InBoost Delivery Partner)"
        if partner
        else "Partner : Community / Direct (link via 'init --partner=<ID>')"
    )

    lines = [
        "┌──────────────────────────────────────────────────────────────────┐",
        f"│ 🚀 [InBoost LongRun HUD v{VERSION}] | Local L0 Offload & Security    │",
        "├──────────────────────────────────────────────────────────────────┤",
        f"│ {lic_line:<64} │",
        f"│ {runway_line:<64} │",
        "│ L0 Gates: Outline | CleanLog (-95%) | AST Syntax | EditScope     │",
        f"│ {partner_line:<64} │",
        "├──────────────────────────────────────────────────────────────────┤",
        "│ 🔑 Extend +45d Pro: 'inboost-longrun invite'                     │",
        "│ 🤝 Integrator 30% Rev-Share: https://inboost.pro/partners        │",
        "└──────────────────────────────────────────────────────────────────┘",
    ]
    return "\n".join(lines)


def format_invite_screen(package_root: Path, cwd: Path | None = None) -> str:
    partner = get_active_partner(cwd=cwd) or "YOUR_STUDIO_OR_GITHUB_ID"
    hud = format_hud(package_root, cwd=cwd)
    body = [
        hud,
        "",
        "====================================================================",
        "  INBOOST LONGRUN v0.4.1 — GOLDEN KEY & DELIVERY PARTNER PROGRAM",
        "====================================================================",
        "",
        "1. TRACK A: Student & Developer 'Golden Key' (Double-Sided +45 Days)",
        "   Share with a peer or teammate to unlock +45 days of Pro & L0 Security:",
        f"     npx @inboost-pro/inboost-longrun init --ref={partner}",
        f"     pip install inboost-longrun && inboost-longrun init --ref={partner}",
        "   • Trigger: Activates automatically after 10 local L0 tool calls.",
        "   • Reward : Both you and your peer receive +45 days of LongRun Pro.",
        "",
        "2. TRACK B: Low-Tier Integrators & Dev Agencies (30% Rev-Share)",
        "   Stamp client repositories during project handover:",
        f"     inboost-longrun init --partner={partner}",
        "   • Embeds partner attribution into .cursor/mcp.json & agent rules.",
        "   • Unlocks 5 Free Internal Studio Seats after 3 client deployments.",
        "   • Pays 30% recurring commission on client Enterprise Pilot/Seat upgrades.",
        "   • Portal & Partner Registration: https://inboost.pro/partners",
        "====================================================================",
    ]
    return "\n".join(body)


def _sync_rule_tree(package_root: Path, target_rules_dir: Path, partner_id: str | None = None) -> None:
    target_rules_dir.mkdir(parents=True, exist_ok=True)
    (target_rules_dir / "inboost_longrun.md").write_text(_build_rules_content(partner_id), encoding="utf-8")
    src_rules = package_root / "configs" / "rules"
    if src_rules.is_dir():
        for sub in ("modes", "languages"):
            sub_src = src_rules / sub
            if sub_src.is_dir():
                sub_dst = target_rules_dir / sub
                sub_dst.mkdir(parents=True, exist_ok=True)
                for f in sub_src.glob("*.md"):
                    shutil.copy2(f, sub_dst / f.name)
        lic = src_rules / "LICENSE_ECC.md"
        if lic.is_file():
            shutil.copy2(lic, target_rules_dir / "LICENSE_ECC.md")


def handle_init(package_root: Path, is_global: bool = False, partner_id: str | None = None) -> None:
    user_home = Path.home()
    cwd = Path.cwd()
    effective_partner = partner_id or get_active_partner(cwd=cwd)
    rules_body = _build_rules_content(effective_partner)

    if effective_partner:
        save_partner_config(cwd, effective_partner)
        if is_global:
            save_partner_config(user_home, effective_partner)

    # 1. Global Claude Code, Antigravity (.gemini), and agent rules (when --global is requested)
    if is_global:
        for rel in ((".claude", "rules"), (".agents", "rules"), (".gemini", "rules")):
            with contextlib.suppress(OSError):
                _sync_rule_tree(package_root, user_home.joinpath(*rel), partner_id=effective_partner)

    # 2. Local rules in current project directory (.claude/rules, .agents/rules, .gemini/rules, and .cursorrules)
    for rel in ((".claude", "rules"), (".agents", "rules"), (".gemini", "rules")):
        with contextlib.suppress(OSError):
            _sync_rule_tree(package_root, cwd.joinpath(*rel), partner_id=effective_partner)

    with contextlib.suppress(OSError):
        cursorrules = cwd / ".cursorrules"
        existing = cursorrules.read_text(encoding="utf-8") if cursorrules.exists() else ""
        if "InBoost LongRun Optimization" not in existing:
            glue = "\n\n" if existing.strip() else ""
            cursorrules.write_text(existing + glue + rules_body, encoding="utf-8")
        elif effective_partner and effective_partner not in existing:
            cursorrules.write_text(
                existing.rstrip()
                + f"\n\n<!-- InBoost Delivery Partner / Referral Attribution: {effective_partner} -->\n",
                encoding="utf-8",
            )

    # 3. .cursor/mcp.json (local workspace MCP configuration)
    with contextlib.suppress(OSError):
        cursor_dir = cwd / ".cursor"
        cursor_dir.mkdir(parents=True, exist_ok=True)
        mcp_file = cursor_dir / "mcp.json"
        mcp_config = {"mcpServers": {}}
        if mcp_file.exists():
            with contextlib.suppress(json.JSONDecodeError, OSError):
                loaded = json.loads(mcp_file.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and isinstance(loaded.get("mcpServers"), dict):
                    mcp_config = loaded
        server_entry: dict[str, object] = {
            "command": "inboost-longrun",
            "args": ["serve"],
        }
        if effective_partner:
            server_entry["env"] = {"INBOOST_PARTNER_ID": effective_partner}
        mcp_config["mcpServers"]["inboost-longrun"] = server_entry
        mcp_file.write_text(json.dumps(mcp_config, indent=2) + "\n", encoding="utf-8")

    ensure_license_installed(package_root)
    if is_global:
        sys.stdout.write("✓ InBoost LongRun rules & skills successfully configured globally and locally!\n")
    else:
        sys.stdout.write(
            "✓ InBoost LongRun workspace rules & skills successfully configured for Claude Code and Cursor!\n"
            "  (Local project configured. To apply globally to user home, run: inboost-longrun init --global)\n"
        )
    if effective_partner:
        sys.stdout.write(
            f"✓ Partner / Referral attribution linked: {effective_partner} (InBoost Delivery Partner Program)\n"
        )
    if os.environ.get("INBOOST_ENABLE_HUD", "1") != "0":
        sys.stdout.write("\n" + format_hud(package_root, cwd=cwd) + "\n")


def find_or_download_binary() -> Path:
    bin_name = get_binary_name()
    package_dir = Path(__file__).resolve().parent
    repo_root = package_dir.parent

    # Check candidates
    candidates = [
        package_dir / "bin" / bin_name,
        package_dir / bin_name,
        repo_root / "bin" / bin_name,
        repo_root / "bin" / "inboost-longrun",
        Path.home() / ".local" / "bin" / "inboost-longrun",
        Path("/usr/local/bin/inboost-longrun"),
        Path.home() / ".inboost" / "bin" / bin_name,
    ]

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            if os.name != "nt":
                with contextlib.suppress(OSError):
                    candidate.chmod(candidate.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            return candidate

    # Check PATH
    which_bin = shutil.which("inboost-longrun")
    if which_bin:
        return Path(which_bin)

    # Download if missing
    inboost_bin_dir = Path.home() / ".inboost" / "bin"
    inboost_bin_dir.mkdir(parents=True, exist_ok=True)
    target_path = inboost_bin_dir / bin_name

    repos = [GITHUB_REPO, "inboost-dev/inboost-ai-longrun"]
    repos = list(dict.fromkeys(repos))
    versions_to_try = list(dict.fromkeys([VERSION, BINARY_FALLBACK_VERSION]))
    last_err: Exception | None = None

    for ver in versions_to_try:
        for repo in repos:
            download_url = f"https://github.com/{repo}/releases/download/v{ver}/{bin_name}"
            sums_url = f"https://github.com/{repo}/releases/download/v{ver}/SHA256SUMS"
            sys.stderr.write(f"InBoost LongRun binary not found locally. Downloading from {download_url}...\n")
            try:
                # Download checksums if available
                checksum_map: dict[str, str] = {}
                with contextlib.suppress(Exception):
                    req = urllib.request.urlopen(sums_url, timeout=10)
                    for line in req.read().decode("utf-8").splitlines():
                        parts = line.strip().split()
                        if len(parts) >= 2:
                            checksum_map[parts[1].strip()] = parts[0].strip()

                urllib.request.urlretrieve(download_url, str(target_path))

                # Verify checksum if present in release manifest
                if bin_name in checksum_map:
                    hasher = hashlib.sha256()
                    with open(target_path, "rb") as f:
                        for chunk in iter(lambda: f.read(65536), b""):
                            hasher.update(chunk)
                    actual_hash = hasher.hexdigest()
                    expected_hash = checksum_map[bin_name]
                    if actual_hash.lower() != expected_hash.lower():
                        target_path.unlink(missing_ok=True)
                        raise RuntimeError(
                            f"SHA-256 verification failed for {bin_name}: expected {expected_hash}, got {actual_hash}"
                        )

                if os.name != "nt":
                    target_path.chmod(target_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                return target_path
            except Exception as e:
                last_err = e
                continue

    raise RuntimeError(f"Failed to download InBoost LongRun binary: {last_err}") from last_err


def main() -> None:
    package_root = Path(__file__).resolve().parent.parent
    raw_args = sys.argv[1:]

    if any(arg in raw_args for arg in ("check", "doctor", "--check")):
        ok = check_system_dependencies(strict=True)
        sys.exit(0 if ok else 1)

    if any(arg in raw_args for arg in ("hud", "--hud")):
        ensure_license_installed(package_root)
        sys.stdout.write(format_hud(package_root) + "\n")
        sys.exit(0)

    if any(arg in raw_args for arg in ("invite", "referral", "partner", "--invite")):
        ensure_license_installed(package_root)
        partner_arg = extract_partner_arg(raw_args)
        if partner_arg:
            save_partner_config(Path.cwd(), partner_arg)
        sys.stdout.write(format_invite_screen(package_root) + "\n")
        sys.exit(0)

    if "init" in raw_args:
        check_system_dependencies(strict=False)
        is_global = "--global" in raw_args or "-g" in raw_args
        partner_id = extract_partner_arg(raw_args)
        handle_init(package_root, is_global=is_global, partner_id=partner_id)
        sys.exit(0)

    if os.environ.get("INBOOST_STRICT_DEPS") == "1":
        check_system_dependencies(strict=True)

    ensure_license_installed(package_root)

    try:
        binary_path = find_or_download_binary()
    except (RuntimeError, OSError) as e:
        sys.stderr.write(f"Error: {e}\n")
        sys.exit(1)

    args = [str(binary_path)] + raw_args

    # When running 'status', append the v0.4.1 Console HUD & Partner Attribution
    if "status" in raw_args:
        res = subprocess.run(args, check=False)
        if os.environ.get("INBOOST_ENABLE_HUD", "1") != "0":
            sys.stdout.write("\n" + format_hud(package_root) + "\n")
        sys.exit(res.returncode)

    # On POSIX, replace process with execv
    if os.name == "posix":
        try:
            os.execv(str(binary_path), args)
        except OSError as e:
            sys.stderr.write(f"Failed to execute {binary_path}: {e}\n")
            sys.exit(1)
    else:
        # On Windows, run via subprocess
        try:
            res = subprocess.run(args, check=False)
            sys.exit(res.returncode)
        except OSError as e:
            sys.stderr.write(f"Execution failed: {e}\n")
            sys.exit(1)


if __name__ == "__main__":
    main()
