# Changelog

All notable changes to the InBoost LongRun Evaluation Runtime will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

## [0.4.2] - 2026-11-03

### Changed
- **Legal & License Alignment**: Synchronized with democratic LongRun Evaluation License Agreement v1.1 (90-day evaluation, 30 tasks/day quota, Delaware AAA arbitration).
- **Package Identifiers**: Declared explicit package identifiers (`@inboost-pro/inboost-longrun`, `inboost-longrun`, `inboost-ai-longrun`) in `LICENSE_EVALUATION.md` and `THIRD_PARTY_NOTICES.md`.
- **IP Protection & Skills De-Branding**: Sanitized all managed SWE skill descriptors and directory names to neutral terms (`bugfix-surgical`, `feature-architect`, `domain-contract-guard`, `polyglot-verifier`).

### Security
- **Distribution Boundary Guard**: Added `MANIFEST.in` explicitly pruning internal benchmarks, test suites, and temporary run directories from release tarballs and wheels.

---

## [0.4.1] - 2026-10-31

### Added
- **In-Terminal Telemetry & License HUD (`inboost-longrun hud` & `status`)**:
  - Added box-drawn 68-column Console HUD displaying active 90-day evaluation license runway, progress bar, active L0 verification gates, and verified Delivery Partner attribution.
  - Integrated automatic HUD rendering into `inboost-longrun init` and `inboost-longrun status` (configurable via `INBOOST_ENABLE_HUD=0`).
- **Partner & Golden Key Referral Attribution (`--partner=<ID>`, `--ref=<ID>`, `inboost-longrun invite`)**:
  - Added `--partner=<ID>` and `--ref=<ID>` flags to `inboost-longrun init` (and `INBOOST_PARTNER_ID` / `INBOOST_REF_ID` environment variable support) across both Python (`inboost_longrun/cli.py`) and Node.js (`bin/inboost-longrun.js`) CLI launchers.
  - Persists partner metadata to `.inboost/partner.json`, injects `INBOOST_PARTNER_ID` into `.cursor/mcp.json`, and stamps partner attribution into generated agent rules (`.claude/rules/`, `.agents/rules/`, `.gemini/rules/`, `.cursorrules`).
  - Added `inboost-longrun invite` command displaying Track A (Student & Peer *Golden Key* `+45d Pro` extension) and Track B (B2B Delivery Partner `30% Rev-Share` & 5 free studio seats).
- **ECC-Adapted Task-Branch & Polyglot Rules Engine (`configs/rules/`)**:
  - Imported and adapted software engineering guardrails from `affaan-m/ECC` (Everything Claude Code, MIT License) integrated with InBoost L0 Runtime tools (`l0_view_outline`, `l0_clean_test_log`, `l0_verify_syntax`, `l0_verify_edit_scope`, `l0_run_test`).
  - Sorted operational rule profiles by task mode (`modes/01_core_l0_acceleration.md`, `modes/02_bug_fixing.md`, `modes/03_new_feature.md`, `modes/04_refactoring_performance.md`, `modes/05_security_verification.md`) and language stack (`languages/python.md`, `golang.md`, `typescript.md`, `rust.md`, `web_api.md`).
  - Enforced strict **Domain Model vs. Transport Boundary Integrity** (`@dataclass`/`NamedTuple`/`struct` attribute contracts in core APIs vs. `dict`/JSON adapters at HTTP/CLI boundaries).
- **Legal & Open-Source Attribution Compliance**:
  - Added root `THIRD_PARTY_NOTICES.md` and `configs/rules/LICENSE_ECC.md` containing full MIT License attribution (`Copyright (c) 2026 Affaan Mustafa`).
  - Added Section 2.3 (*Third-Party Open-Source Components & Attributions*) to `LICENSE_EVALUATION.md` delineating MIT-adapted rule templates from proprietary InBoost L0 binaries.

---

## [0.4.0] - 2026-10-29

### Added
- **Multi-Architecture Native Binaries**: Pre-compiled standalone binaries for Linux (x86_64, aarch64), macOS (Apple Silicon arm64, Intel x86_64, universal launcher), and Windows (x86_64 PE32+).
- **90-Day Pilot Evaluation License**: Extended evaluation runway with embedded license activation and verification engine.
- **AST Syntax Pre-Validation (`l0_verify_syntax`)**: Local Python AST parser validating edit syntax on host CPU prior to file persistence.
- **Automated SHA-256 Integrity Verification**: Cryptographic checksum verification for all runtime binaries and distribution archives via `SHA256SUMS`.
- **Cross-Platform MCP Engine**: Turnkey JSON-RPC stdio support for Claude Code, Cursor, and Google Antigravity (`agy`).

### Packaging & Distribution
- **PyPI Release**: Published `inboost-longrun` and `inboost-ai-longrun` v0.4.0 wheels.
- **npm Release**: Published `@inboost-pro/inboost-longrun`, `@inboost-pro/inboost-ai-longrun`, `inboost-longrun`, and `inboost-ai-longrun` v0.4.0 packages.
- **Turnkey Installers**: Universal POSIX `install.sh` and Windows PowerShell `install.ps1` with dependency validation and automated MCP registration.

---

## [0.4.0-rc1] - 2026-10-25

### Added
- **Complete SWE-bench Verified N=500 Benchmark Milestone**:
  - Reached **90.20% Pass@1 (451 / 500 tasks resolved)** under official SWE-bench Verified Docker evaluation (50 cohorts x 10 tasks) with Google Antigravity (`agy`, Gemini 3.8 Flash High, `--effort low`).
  - Achieved **+9.40% absolute (+11.63% relative)** improvement over Google Antigravity Bare Baseline (**80.80%**, 404 / 500 resolved), rescuing **+47 net tasks**.
  - **100% Elimination of 0-Byte Surrender Diffs**: Reduced agent surrender from 9.40% (47 / 500) to **0.00% (0 / 500)** via Synthesis Ultimatum guardrails.
  - **Zero Regressions**: 0 tasks regressed from Bare Pass to LongRun Fail across all 500 tasks.
- **Turnkey Benchmark Reproducibility & Auditing Tools**:
  - Added `benchmarks/scripts/reproduce_cohort.sh`: Single-command turnkey runner for any cohort (1 to 50) with automatic preflight environment validation, parallel execution, and Docker evaluation.
  - Added `benchmarks/scripts/audit_swebench_500.py`: Instant offline verification tool (<100ms, 0 LLM tokens, 0 Docker containers) performing cross-cohort audit of all 500 predictions, syntax checks, patch lengths, and Docker resolution parity.
  - Added `benchmarks/scripts/export_swebench_submission.py`: Generates official submission bundle (`inboost_longrun_agy_all_preds.jsonl`, `bare_agy_all_preds.jsonl`, and metadata YAMLs) adhering to SWE-bench submission standards (`swebench.com/submit.html`).

### Changed
- **Flat Enterprise Seat Subscription Economics**:
  - Replaced legacy per-ticket synthetic token cost estimations (`MODEL_PRICING`) across all evaluation tools, comparisons, and documentation with flat enterprise seat subscription licensing ($150/developer/month).
  - Emphasized core hardware economics: 100% local CPU execution (<15ms, <50MB RAM) requiring **$0.00 GPU CAPEX**.
- **Benchmark Suite Pruning & Hardening**:
  - Pruned 8 legacy and flaky scripts from `benchmarks/scripts/` (`rerun_flaky_9.py`, `rerun_bare_flaky_9.py`, `sample_random_cohort25.py`, `plan_all_500_cohorts.py`, `pull_all_missing.py`, `capture_agy_telemetry_cohorts.py`, `cohort_manager.py`, `check_exact_task_count.py`).
  - Retained exactly 10 robust, verified evaluation tools and updated documentation in `benchmarks/README.md`.
- **Test Suite Robustness**:
  - Hardened `tests/run_tests.sh` to enforce execution permissions on local binary wrappers across all host configurations.
  - Updated `tests/test_agent_integrations.py` to decouple agent connectivity testing from host-specific ambient user configurations.

---

## [0.3.0] - 2026-10-19

### Added
- **Pre-Flight System Dependency Diagnostics (`doctor` / `check`)**:
  - Automated pre-flight validation of essential offload utilities (`find`, `grep`, `diff`, `patch`, `git`, `python3`).
  - Native package manager installation hints for missing tools across macOS (`brew`), Debian/Ubuntu (`apt`), RHEL/Fedora (`dnf`), Alpine (`apk`), Arch Linux (`pacman`), openSUSE (`zypper`), and Windows (`winget install --id Git.Git`).
  - Non-blocking discovery of AI Coding Agents (`Claude Code`, `Google Antigravity`, `Cursor`, `VS Code`).
  - Support for `INBOOST_IGNORE_MISSING_DEPS=1` bypass flag.
- **Claude Code 2.1.x & Google Antigravity Certification**:
  - Full compatibility and integration testing with **Claude Code 2.1.296** via MCP (`claude mcp add -s user inboost-longrun -- inboost-longrun serve`).
  - Full compatibility and integration testing with **Google Antigravity (`agy` 1.4.2)**.
  - Added dedicated integration test suite `tests/test_agent_integrations.py` validating MCP handshake, tool discovery, and runtime execution.
- **L0 Local AST Syntax Verification (`l0_verify_syntax`)**:
  - Pre-save Python AST validation (`ast.parse`) running entirely on local CPU (<1ms).
  - Intercepts syntax errors, unclosed delimiters, and broken indentation before files are saved or passed to Docker test runners.
- **Traceback Noise Elimination (`l0_clean_test_log`)**:
  - Crushes verbose test framework outputs (-90% prompt noise) while isolating root cause assertions and failing AST lines.
- **Benchmark Scaling & Docker Verification**:
  - Scaled uniform stratified SWE-bench Verified benchmark runner up to 300 tasks (Cohorts 1–30).
  - Full parity evaluation under isolated official SWE-bench Docker containers.

### Changed
- Bumped runtime version to `0.3.0` across npm (`inboost-longrun`, `inboost-ai-longrun`), PyPI (`inboost-longrun`, `inboost-ai-longrun`), and standalone distribution binaries.
- Updated installation scripts (`install.sh`, `install.ps1`) with hardened dependency verification and automatic `PATH` persistence.

### Security & Privacy
- **100% Local CPU Execution**: All outline inspection, syntax parsing, and trace filtering routines run on local CPU without external network transmission.
- **Zero Secret Exposure**: Automatic sanitization of credentials, sensitive tokens, and proprietary paths.

---

## [0.2.1] - 2026-10-18

### Added
- Initial public evaluation release of InBoost LongRun multi-platform runtime.
- Multi-architecture binary distribution for Linux (x86_64, ARM64), macOS (Apple Silicon, Intel), and Windows.
- Standard 6-tool Model Context Protocol (MCP) server interface (`l0_view_outline`, `l0_clean_test_log`, `l0_verify_syntax`, `l0_verify_edit_scope`, `l0_run_test`, `l0_savings_report`).
- Support for Claude Code and Cursor IDE rules injection (`inboost-longrun init`).
