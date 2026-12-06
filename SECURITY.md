# Security Policy & Guarantees

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `1.0.x` | Yes |
| `< 1.0` | No |

## Core Security Guarantees

1. **Zero Binary Network & Zero Telemetry**: The `inboost-longrun` Go binary (`CGO_ENABLED=0` stdlib only) makes zero outbound network requests and never collects code, prompts, or usage telemetry. Note: `l0_run_test` / `inboost-longrun run` executes user- or agent-requested local test commands via the local shell under your IDE/CLI approval policy.
2. **Secret-Path Guard**: `inboost-longrun` canonicalizes paths (resolving symlinks and relative segments) and refuses to inspect `.env*`, SSH keys, `.aws`, `.kube`, `.docker`, `.azure`, `.gcloud`, `.config/gh`, `.codex/auth.json`, `.claude/.credentials.json`, `.npmrc`, `.pypirc`, `.netrc`, `.git-credentials`, `credentials*.json`, `secrets.*`, `/proc/*`, `/sys/*`, and `.pem`/`.key`/`.p12`/`.pfx`/`.jks`/`.kdbx`/`.tfstate*` across all file-reading, search, outline, syntax-checking, and log-cleaning tools. (Note: this is a path-based denylist, not an OS filesystem sandbox.)
3. **Non-Destructive Installer (`install.sh`)**:
   - Installs strictly into user space (`~/.local/bin` by default; no `sudo` / root access).
   - Never touches IDE `skills/` directories.
   - Creates timestamped `.bak` backups and uses atomic writes before removing legacy hook entries or updating `AGENTS.md`, and safely skips malformed JSON without overwriting.
   - Supports `--dry-run`, `--no-mcp`, `--no-rules`, and `--uninstall` (including best-effort MCP server unregistration).
   - Never configures `--dangerously-bypass-hook-trust` or `--dangerously-bypass-approvals-and-sandbox`.

## Reporting a Vulnerability

Please report security issues privately via **GitHub Security Advisories** (Private Vulnerability Reporting) on this repository or by email to **security@inboost.pro** with reproduction steps and affected commit/version.

- **Acknowledgement:** Within 3 business days.
- **Triage & Remediation Target:** Critical/High issues prioritized within 7–14 days, following a 90-day Coordinated Vulnerability Disclosure (CVD) window.
- **Safe Harbor:** We will not pursue legal action against researchers who conduct good-faith security testing without accessing third-party data or disrupting public infrastructure.
