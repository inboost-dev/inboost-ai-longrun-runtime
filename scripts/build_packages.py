#!/usr/bin/env python3
"""Build self-contained, maximally compatible npm (.tgz) and PyPI (.whl) packages.

Zero external Python build dependencies, zero postinstall scripts, and all 5
static Go binaries bundled (Linux x86_64/arm64, macOS arm64/amd64, Windows x64/arm64).
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
VERSION = "1.0.0"
BIN_DIR = ROOT_DIR / "bin"
NPM_OUT_DIR = ROOT_DIR / "dist_npm"
PYPI_OUT_DIR = ROOT_DIR / "dist_pypi"

REQUIRED_BINARIES = [
    "inboost-longrun-linux-amd64",
    "inboost-longrun-linux-arm64",
    "inboost-longrun-darwin-arm64",
    "inboost-longrun-darwin-amd64",
    "inboost-longrun-windows-amd64.exe",
]

NPM_PACKAGES = [
    ("inboost-longrun", "AI Agent Development Tools: offline 9-tool passive L0 MCP server & CLI (zero hooks)"),
    ("inboost-ai-longrun", "AI Agent Development Tools: offline 9-tool passive L0 MCP server & CLI (alias package)"),
    ("@inboost-pro/inboost-longrun", "AI Agent Development Tools: offline 9-tool passive L0 MCP server & CLI (scoped package)"),
    ("@inboost-pro/inboost-ai-longrun", "AI Agent Development Tools: offline 9-tool passive L0 MCP server & CLI (scoped alias package)"),
]

PYPI_PACKAGES = [
    ("inboost-longrun", "AI Agent Development Tools: offline 9-tool passive L0 MCP server & CLI (zero hooks)"),
    ("inboost-ai-longrun", "AI Agent Development Tools: offline 9-tool passive L0 MCP server & CLI (alias package)"),
]

NODE_BIN_WRAPPER = """#!/usr/bin/env node
"use strict";

const { spawnSync } = require("child_process");
const fs = require("fs");
const path = require("path");

function resolveBinaryName() {
  const p = process.platform;
  const a = process.arch;
  if (p === "linux") {
    if (a === "x64") return "inboost-longrun-linux-amd64";
    if (a === "arm64") return "inboost-longrun-linux-arm64";
  } else if (p === "darwin") {
    if (a === "arm64") return "inboost-longrun-darwin-arm64";
    if (a === "x64") return "inboost-longrun-darwin-amd64";
  } else if (p === "win32") {
    if (a === "x64" || a === "arm64") return "inboost-longrun-windows-amd64.exe";
  }
  throw new Error(`Unsupported platform/arch for inboost-longrun: ${p}/${a}`);
}

const binPath = path.join(__dirname, resolveBinaryName());
if (!fs.existsSync(binPath)) {
  console.error(`inboost-longrun binary missing at ${binPath}`);
  process.exit(1);
}

if (process.platform !== "win32") {
  try {
    fs.accessSync(binPath, fs.constants.X_OK);
  } catch {
    try {
      fs.chmodSync(binPath, 0o755);
    } catch {}
  }
}

const res = spawnSync(binPath, process.argv.slice(2), {
  stdio: "inherit",
});
if (res.error) {
  console.error(`Failed to run ${binPath}: ${res.error.message}`);
  process.exit(1);
}
if (res.signal) {
  process.kill(process.pid, res.signal);
  process.exit(1);
}
process.exit(res.status === null ? 1 : res.status);
"""

PY_CLI_LAUNCHER = """from __future__ import annotations

import hashlib
import os
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


def _resolve_binary_name() -> str:
    sys_name = platform.system().lower()
    machine = platform.machine().lower()
    if sys_name == "linux":
        if machine in ("x86_64", "amd64"):
            return "inboost-longrun-linux-amd64"
        if machine in ("aarch64", "arm64"):
            return "inboost-longrun-linux-arm64"
    elif sys_name == "darwin":
        if machine in ("arm64", "aarch64"):
            return "inboost-longrun-darwin-arm64"
        if machine in ("x86_64", "amd64"):
            return "inboost-longrun-darwin-amd64"
    elif sys_name == "windows":
        if machine in ("x86_64", "amd64", "arm64", "aarch64"):
            return "inboost-longrun-windows-amd64.exe"
    raise RuntimeError(f"Unsupported platform/arch for inboost-longrun: {sys_name}/{machine}")


def _ensure_executable_copy(bin_path: Path) -> Path:
    if os.name == "nt" or os.access(bin_path, os.X_OK):
        return bin_path
    try:
        mode = bin_path.stat().st_mode
        bin_path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    except OSError:
        pass
    if os.access(bin_path, os.X_OK):
        return bin_path

    digest = hashlib.sha256(bin_path.read_bytes()).hexdigest()[:16]
    cache_root = Path(os.environ.get("XDG_CACHE_HOME") or (Path.home() / ".cache")) / "inboost-longrun" / "bin"
    cached_bin = cache_root / f"{digest}-{bin_path.name}"
    if not (cached_bin.is_file() and os.access(cached_bin, os.X_OK)):
        try:
            cache_root.mkdir(parents=True, exist_ok=True)
        except OSError:
            cache_root = Path(tempfile.gettempdir()) / "inboost-longrun-bin"
            cache_root.mkdir(parents=True, exist_ok=True)
            cached_bin = cache_root / f"{digest}-{bin_path.name}"
        if not (cached_bin.is_file() and os.access(cached_bin, os.X_OK)):
            fd, tmp_name = tempfile.mkstemp(prefix=".tmp-", dir=str(cache_root))
            tmp_path = Path(tmp_name)
            try:
                with os.fdopen(fd, "wb") as dst, bin_path.open("rb") as src:
                    shutil.copyfileobj(src, dst)
                tmp_path.chmod(0o755)
                os.replace(tmp_path, cached_bin)
            except BaseException:
                tmp_path.unlink(missing_ok=True)
                raise
    return cached_bin


def main() -> int:
    bin_path = Path(__file__).resolve().parent / "bin" / _resolve_binary_name()
    if not bin_path.is_file():
        sys.stderr.write(f"inboost-longrun binary missing at {bin_path}\\n")
        return 1

    exec_path = _ensure_executable_copy(bin_path)
    argv = [str(exec_path)] + sys.argv[1:]
    if os.name != "nt":
        os.execv(str(exec_path), argv)
    return subprocess.call(argv)


if __name__ == "__main__":
    raise SystemExit(main())
"""


def read_community_version() -> str:
    return VERSION


def write_sha256sums(directory: pathlib.Path, filenames: list[str]) -> None:
    lines = []
    for name in sorted(filenames):
        digest = hashlib.sha256((directory / name).read_bytes()).hexdigest()
        lines.append(f"{digest}  {name}")
    (directory / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_npm_packages(version: str) -> list[pathlib.Path]:
    shutil.rmtree(NPM_OUT_DIR, ignore_errors=True)
    NPM_OUT_DIR.mkdir(parents=True, exist_ok=True)
    built: list[pathlib.Path] = []

    with tempfile.TemporaryDirectory(prefix="inboost-npm-stage-") as tmp:
        tmp_path = pathlib.Path(tmp)
        stage = tmp_path / "pkg"
        npm_cache = tmp_path / "npm-cache"
        npm_cache.mkdir(parents=True, exist_ok=True)
        bin_dir = stage / "bin"
        bin_dir.mkdir(parents=True, exist_ok=True)

        wrapper_path = bin_dir / "inboost-longrun.js"
        wrapper_path.write_text(NODE_BIN_WRAPPER, encoding="utf-8")
        wrapper_path.chmod(0o755)

        for bin_name in REQUIRED_BINARIES:
            dst = bin_dir / bin_name
            shutil.copy2(BIN_DIR / bin_name, dst)
            dst.chmod(0o755)

        for doc_name in ("LICENSE", "NOTICE", "GO_LICENSE", "README.md"):
            shutil.copy2(ROOT_DIR / doc_name, stage / doc_name)

        for pkg_name, desc in NPM_PACKAGES:
            pkg_json = {
                "name": pkg_name,
                "version": version,
                "description": desc,
                "license": "BUSL-1.1",
                "author": "InBoost Technologies <inbound@inboost.pro>",
                "homepage": "https://github.com/inboost-dev/inboost-longrun#readme",
                "repository": {
                    "type": "git",
                    "url": "git+https://github.com/inboost-dev/inboost-longrun.git",
                },
                "bugs": {
                    "url": "https://github.com/inboost-dev/inboost-longrun/issues",
                },
                "bin": {
                    "inboost-longrun": "./bin/inboost-longrun.js",
                    "inboost-ai-longrun": "./bin/inboost-longrun.js",
                },
                "files": [
                    "bin",
                    "LICENSE",
                    "NOTICE",
                    "GO_LICENSE",
                    "README.md",
                ],
                "engines": {
                    "node": ">=16.0.0",
                },
                "keywords": [
                    "claude-code",
                    "codex",
                    "mcp",
                    "ai-agents",
                    "ast",
                    "test-crusher",
                    "inboost",
                ],
                "publishConfig": {
                    "access": "public",
                },
            }
            (stage / "package.json").write_text(json.dumps(pkg_json, indent=2) + "\n", encoding="utf-8")
            npm_env = os.environ.copy()
            npm_env["npm_config_cache"] = str(npm_cache)
            res = subprocess.run(
                ["npm", "pack", "--offline", "--cache", str(npm_cache), "--pack-destination", str(NPM_OUT_DIR)],
                cwd=stage,
                env=npm_env,
                capture_output=True,
                text=True,
                check=True,
            )
            tgz_name = res.stdout.strip().splitlines()[-1]
            tgz_path = NPM_OUT_DIR / tgz_name
            built.append(tgz_path)
            print(f"  ✓ npm: {tgz_path.name} ({tgz_path.stat().st_size / (1024 * 1024):.2f} MB)")

    write_sha256sums(NPM_OUT_DIR, [p.name for p in built])
    return built


def _wheel_record_hash(data: bytes) -> str:
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode("ascii")
    return f"sha256={digest},{len(data)}"


def build_pypi_wheels(version: str) -> list[pathlib.Path]:
    shutil.rmtree(PYPI_OUT_DIR, ignore_errors=True)
    PYPI_OUT_DIR.mkdir(parents=True, exist_ok=True)
    built: list[pathlib.Path] = []
    readme_body = (ROOT_DIR / "README.md").read_text(encoding="utf-8")

    fixed_dt = (2026, 12, 6, 0, 0, 0)

    for pkg_name, desc in PYPI_PACKAGES:
        dist_name = pkg_name.replace("-", "_")
        wheel_name = f"{dist_name}-{version}-py3-none-any.whl"
        wheel_path = PYPI_OUT_DIR / wheel_name
        dist_info = f"{dist_name}-{version}.dist-info"

        files: list[tuple[str, bytes, int]] = [
            ("inboost_longrun/__init__.py", f'__version__ = "{version}"\n'.encode("utf-8"), 0o100644),
            ("inboost_longrun/__main__.py", b"from .cli import main\nraise SystemExit(main())\n", 0o100644),
            ("inboost_longrun/cli.py", PY_CLI_LAUNCHER.encode("utf-8"), 0o100755),
        ]
        for bin_name in REQUIRED_BINARIES:
            files.append((f"inboost_longrun/bin/{bin_name}", (BIN_DIR / bin_name).read_bytes(), 0o100755))

        metadata = "\n".join([
            "Metadata-Version: 2.1",
            f"Name: {pkg_name}",
            f"Version: {version}",
            f"Summary: {desc}",
            "Home-page: https://github.com/inboost-dev/inboost-longrun",
            "Author: InBoost Technologies",
            "Author-email: inbound@inboost.pro",
            "License: BUSL-1.1",
            "Project-URL: Homepage, https://github.com/inboost-dev/inboost-longrun",
            "Project-URL: Repository, https://github.com/inboost-dev/inboost-longrun",
            "Project-URL: Issues, https://github.com/inboost-dev/inboost-longrun/issues",
            "Keywords: claude-code,codex,mcp,ai-agents,ast,test-crusher,inboost",
            "Classifier: Development Status :: 5 - Production/Stable",
            "Classifier: Intended Audience :: Developers",
            "Classifier: Topic :: Software Development :: Quality Assurance",
            "Classifier: Programming Language :: Python :: 3",
            "Classifier: Operating System :: POSIX :: Linux",
            "Classifier: Operating System :: MacOS",
            "Classifier: Operating System :: Microsoft :: Windows",
            "Requires-Python: >=3.8",
            "Description-Content-Type: text/markdown",
            "",
            readme_body,
        ]).encode("utf-8")

        wheel_meta = "\n".join([
            "Wheel-Version: 1.0",
            "Generator: inboost-longrun-pack (1.0.0)",
            "Root-Is-Purelib: true",
            "Tag: py3-none-any",
            "",
        ]).encode("utf-8")

        entry_points = "\n".join([
            "[console_scripts]",
            "inboost-ai-longrun = inboost_longrun.cli:main",
            "inboost-longrun = inboost_longrun.cli:main",
            "",
        ]).encode("utf-8")

        files.extend([
            (f"{dist_info}/METADATA", metadata, 0o100644),
            (f"{dist_info}/WHEEL", wheel_meta, 0o100644),
            (f"{dist_info}/entry_points.txt", entry_points, 0o100644),
            (f"{dist_info}/licenses/LICENSE", (ROOT_DIR / "LICENSE").read_bytes(), 0o100644),
            (f"{dist_info}/licenses/NOTICE", (ROOT_DIR / "NOTICE").read_bytes(), 0o100644),
            (f"{dist_info}/licenses/GO_LICENSE", (ROOT_DIR / "GO_LICENSE").read_bytes(), 0o100644),
        ])

        record_lines = [f"{rel},{_wheel_record_hash(data)}" for rel, data, _ in files]
        record_path = f"{dist_info}/RECORD"
        record_lines.append(f"{record_path},,")
        files.append((record_path, ("\n".join(record_lines) + "\n").encode("utf-8"), 0o100644))

        with zipfile.ZipFile(wheel_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for rel, data, mode in files:
                zi = zipfile.ZipInfo(rel, date_time=fixed_dt)
                zi.create_system = 3
                zi.external_attr = (mode & 0xFFFF) << 16
                zf.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED)

        built.append(wheel_path)
        print(f"  ✓ pypi: {wheel_path.name} ({wheel_path.stat().st_size / (1024 * 1024):.2f} MB)")

    write_sha256sums(PYPI_OUT_DIR, [p.name for p in built])
    twine_bin = shutil.which("twine") or str(pathlib.Path.home() / ".local/bin/twine")
    if pathlib.Path(twine_bin).is_file():
        subprocess.run([twine_bin, "check", *[str(p) for p in built]], check=True)
    return built


def main() -> int:
    version = read_community_version()
    for bin_name in REQUIRED_BINARIES:
        p = BIN_DIR / bin_name
        if not p.is_file():
            raise SystemExit(f"Missing binary {p}. Populate bin/ first.")

    print(f"Building maximally compatible npm & PyPI packages for v{version}...")
    build_npm_packages(version)
    build_pypi_wheels(version)
    print(f"✓ Packages ready in {NPM_OUT_DIR} and {PYPI_OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
