#!/usr/bin/env python3
"""Publish InBoost LongRun npm tarballs and PyPI wheels without exposing tokens."""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "1.0.0"
REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_NPM_DIR = REPO_ROOT / "dist_npm"
DIST_PYPI_DIR = REPO_ROOT / "dist_pypi"

NPM_TARBALLS = [
    f"inboost-longrun-{VERSION}.tgz",
    f"inboost-ai-longrun-{VERSION}.tgz",
    f"inboost-pro-inboost-longrun-{VERSION}.tgz",
    f"inboost-pro-inboost-ai-longrun-{VERSION}.tgz",
]

PYPI_WHEELS = [
    f"inboost_longrun-{VERSION}-py3-none-any.whl",
    f"inboost_ai_longrun-{VERSION}-py3-none-any.whl",
]

SECRET_RE = re.compile(r"(npm_[A-Za-z0-9_=-]+|pypi-[A-Za-z0-9_-]+|_authToken=\S+)")


def load_tokens() -> tuple[str | None, str | None]:
    env_vars: dict[str, str] = {}
    env_path = Path.home() / ".env"
    if env_path.is_file():
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            env_vars[key.strip()] = val.strip().strip('"').strip("'")
    npm_token = os.environ.get("NPM_TOKEN") or env_vars.get("NPM_TOKEN")
    pypi_token = os.environ.get("PYPI_API_TOKEN") or env_vars.get("PYPI_API_TOKEN")
    return npm_token, pypi_token


def sanitize_output(text: str, secrets: list[str]) -> str:
    cleaned = SECRET_RE.sub("[REDACTED]", text)
    for secret in secrets:
        if secret:
            cleaned = cleaned.replace(secret, "[REDACTED]")
            if len(secret) >= 8:
                cleaned = cleaned.replace(secret[:8], "[REDACTED]")
    return cleaned


def resolve_twine_cmd() -> list[str]:
    twine_bin = shutil.which("twine")
    if twine_bin:
        return [twine_bin]
    local_twine = Path.home() / ".local" / "bin" / "twine"
    if local_twine.is_file():
        return [str(local_twine)]
    return [sys.executable, "-m", "twine"]


def publish_npm(npm_token: str | None, dry_run: bool) -> int:
    print("==================================================")
    print(f"Publishing {len(NPM_TARBALLS)} npm packages (dry_run={dry_run})...")
    print("==================================================")
    tarballs = [DIST_NPM_DIR / name for name in NPM_TARBALLS]
    for path in tarballs:
        if not path.is_file():
            print(f"  ✗ Missing tarball: {path.name}", file=sys.stderr)
            return 1

    if dry_run:
        for path in tarballs:
            print(f"  [dry-run] would publish {path.name} with --access public")
        return 0

    if not npm_token:
        print("  ✗ NPM_TOKEN is missing from environment and ~/.env", file=sys.stderr)
        return 1

    tmp_dir = Path("/dev/shm") if Path("/dev/shm").is_dir() else Path(tempfile.gettempdir())
    fd, cfg_name = tempfile.mkstemp(prefix=".npmrc-", dir=str(tmp_dir))
    cfg_path = Path(cfg_name)
    failures = 0
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(f"//registry.npmjs.org/:_authToken={npm_token}\n")

        npm_cache = tempfile.mkdtemp(prefix="inboost-npm-pub-cache-")
        try:
            env = os.environ.copy()
            env["NPM_CONFIG_USERCONFIG"] = str(cfg_path)
            env["npm_config_cache"] = npm_cache
            for path in tarballs:
                print(f"Publishing {path.name}...")
                res = subprocess.run(
                    ["npm", "publish", str(path), "--access", "public"],
                    cwd=REPO_ROOT,
                    env=env,
                    capture_output=True,
                    text=True,
                )
                if res.returncode == 0:
                    print(f"  ✓ Published {path.name}")
                else:
                    failures += 1
                    msg = sanitize_output((res.stdout + "\n" + res.stderr).strip(), [npm_token])
                    print(f"  ✗ Failed {path.name} (exit {res.returncode}): {msg}", file=sys.stderr)
        finally:
            shutil.rmtree(npm_cache, ignore_errors=True)
    finally:
        cfg_path.unlink(missing_ok=True)
    return 1 if failures else 0


def publish_pypi(pypi_token: str | None, dry_run: bool) -> int:
    print("\n==================================================")
    print(f"Publishing {len(PYPI_WHEELS)} PyPI wheels (dry_run={dry_run})...")
    print("==================================================")
    wheels = [DIST_PYPI_DIR / name for name in PYPI_WHEELS]
    for path in wheels:
        if not path.is_file():
            print(f"  ✗ Missing wheel: {path.name}", file=sys.stderr)
            return 1

    twine_cmd = resolve_twine_cmd()
    check_res = subprocess.run(
        [*twine_cmd, "check", *[str(p) for p in wheels]],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if check_res.returncode != 0:
        print(f"  ✗ twine check failed:\n{check_res.stdout}\n{check_res.stderr}", file=sys.stderr)
        return 1
    print("  ✓ twine check passed")

    if dry_run:
        for path in wheels:
            print(f"  [dry-run] would upload {path.name} via twine (--skip-existing)")
        return 0

    if not pypi_token:
        print("  ✗ PYPI_API_TOKEN is missing from environment and ~/.env", file=sys.stderr)
        return 1

    env = os.environ.copy()
    env["TWINE_USERNAME"] = "__token__"
    env["TWINE_PASSWORD"] = pypi_token
    env["TWINE_NON_INTERACTIVE"] = "1"

    failures = 0
    for path in wheels:
        print(f"Publishing {path.name}...")
        res = subprocess.run(
            [*twine_cmd, "upload", "--skip-existing", str(path)],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            print(f"  ✓ Published {path.name}")
        else:
            failures += 1
            msg = sanitize_output((res.stdout + "\n" + res.stderr).strip(), [pypi_token])
            print(f"  ✗ Failed {path.name} (exit {res.returncode}): {msg}", file=sys.stderr)
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish npm and PyPI packages safely.")
    parser.add_argument("--dry-run", action="store_true", help="Validate artifacts without uploading")
    parser.add_argument("--npm-only", action="store_true", help="Publish only npm packages")
    parser.add_argument("--pypi-only", action="store_true", help="Publish only PyPI packages")
    args = parser.parse_args()

    npm_token, pypi_token = load_tokens()
    rc = 0
    if not args.pypi_only:
        rc |= publish_npm(npm_token, args.dry_run)
    if not args.npm_only:
        rc |= publish_pypi(pypi_token, args.dry_run)
    return 1 if rc else 0


if __name__ == "__main__":
    raise SystemExit(main())
