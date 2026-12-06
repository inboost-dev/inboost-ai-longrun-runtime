# InBoost LongRun Community — High-ROI L0 MCP Protocol (Zero Hooks)

Use native `rg`/`sed`/file reads for fast code exploration, and call `inboost-longrun` MCP tools at these 3 high-ROI anchor points:
1. **Start of task (Turn 1):** Call `l0_env_probe()` once for compact manifests, git branch, virtualenvs, and test runners (replaces `which`/`ls` chains).
2. **Running tests:** Call `l0_run_test(command)` for anti-idle timeboxing and crushed failure summaries instead of noisy logs.
3. **Before final response:** Call `l0_verify_syntax()` (omit `file_path` to auto-check all modified code files in one call) and `l0_verify_edit_scope()` (auto-reads `git diff`).
