# InBoost LongRun Distribution (`v1.0.0`)

This repository is the prebuilt binary, npm, and PyPI distribution channel for **InBoost LongRun Community Edition v1.0.0 (BSL 1.1)**.

Canonical Go source code, tests, CI workflows, and Sigstore-attested releases live at:
https://github.com/inboost-dev/inboost-longrun

## Install

### Option 1: npm

```bash
npm install -g inboost-longrun
```

Also published as `inboost-ai-longrun`, `@inboost-pro/inboost-longrun`, and `@inboost-pro/inboost-ai-longrun`.

### Option 2: pip

```bash
pip install inboost-longrun
```

Also published as `inboost-ai-longrun`.

### Option 3: Homebrew (macOS & Linux)

```bash
brew install inboost-dev/tap/inboost-longrun
```

### Option 4: GitHub Releases with SHA256 verification

On macOS and Linux, run the installer from [the v1.0.0 release](https://github.com/inboost-dev/inboost-longrun/releases/tag/v1.0.0) or from this repository:

```bash
./install.sh
```

On Windows PowerShell, `install.ps1` downloads `inboost-longrun-community-windows-x86_64.zip` and `SHA256SUMS` from `https://github.com/inboost-dev/inboost-longrun/releases/download/v1.0.0/`, verifies the SHA256 hash before extracting, and installs into `%LOCALAPPDATA%\inboost-longrun\bin`:

```powershell
.\install.ps1
```

## Connect to Claude Code or Codex

After installing `inboost-longrun`, register it over stdio:

```bash
# Claude Code
claude mcp add --transport stdio --scope user inboost-longrun -- inboost-longrun

# Codex CLI
codex mcp add inboost-longrun -- inboost-longrun
```

For read-only mode (disables `l0_run_test` so no shell test commands can run):

```bash
claude mcp add --transport stdio --scope user inboost-longrun -- inboost-longrun --read-only
```

Setup guides for Antigravity (`agy`), VS Code Copilot, Cursor, and GitHub Actions live in the canonical repository:
- [Antigravity Setup](https://github.com/inboost-dev/inboost-longrun/blob/main/docs/AGY_SETUP.md)
- [GitHub Actions & Copilot Setup](https://github.com/inboost-dev/inboost-longrun/blob/main/docs/GITHUB_ACTIONS_SETUP.md)
- [MCP Client Examples](https://github.com/inboost-dev/inboost-longrun/tree/main/examples/mcp)

## What is inside

`inboost-longrun` exposes 9 passive L0 MCP tools over stdio (plus matching CLI subcommands) with zero hooks and zero network calls:

- `l0_env_probe` (`env`) — workspace languages, manifests, and test runners
- `l0_search_code` (`search`) — workspace search skipping `.git`, `node_modules`, and virtualenvs
- `l0_view_outline` (`outline`) — Go/Python AST or structural outline
- `l0_read_slice` (`read`) — bounded line-range or symbol read
- `l0_run_test` (`run`) — test runner that keeps failure frames and shortens noisy logs
- `l0_clean_test_log` (`clean`) — log compressor for saved output or stdin
- `l0_verify_syntax` (`check`) — local syntax check for `.py`, `.go`, `.rs`, `.json`, `.js`
- `l0_verify_edit_scope` (`scope`) — git diff line count and hygiene check
- `l0_savings_report` (`report`) — active session call and byte-savings counter

## Supply-Chain & Security Properties

- **Static Go stdlib binaries (`CGO_ENABLED=0`)**: zero external Go runtime dependencies.
- **Zero `postinstall` hooks**: npm tarballs and PyPI wheels ship the 5 platform binaries directly inside the package and run nothing at install time.
- **Sigstore provenance**: binaries in `bin/` and on GitHub Releases are extracted directly from the `v1.0.0` release built and attested via `actions/attest-build-provenance` in `inboost-dev/inboost-longrun`.
- **Offline by default**: zero telemetry, zero license-server calls, zero outbound network requests.
- **Security policy**: see [SECURITY.md](https://github.com/inboost-dev/inboost-longrun/blob/main/SECURITY.md) and [SECURITY_REVIEW.md](https://github.com/inboost-dev/inboost-longrun/blob/main/docs/SECURITY_REVIEW.md).

## License

InBoost LongRun Community Edition `v1.0.0` is licensed under the **Business Source License 1.1** ([LICENSE](https://github.com/inboost-dev/inboost-longrun/blob/main/LICENSE)), converting to **MIT** on **2029-12-06**.

- Free for internal engineering teams, CI pipelines, solo developers, researchers, and academic use.
- External IDE plugins may only invoke a copy that the user installed separately, or ship under a commercial license (`inbound@inboost.pro`).
- Commercial licenses are only required prior to 2029-12-06 if you offer a hosted multi-tenant SaaS/API service, bundle `inboost-longrun` inside a commercial product, or embed it in an external IDE plugin.
