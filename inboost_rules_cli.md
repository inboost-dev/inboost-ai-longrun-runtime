# InBoost LongRun Community — High-ROI L0 CLI Protocol (Zero Hooks)

Use native `rg`/targeted line-range reads for fast code exploration, and run `inboost-longrun` via terminal at these 3 high-ROI anchor points:
1. **Start of task (Turn 1):** Run `inboost-longrun env .` once for compact manifests, git branch, virtualenvs, and test runners (replaces `which`/`ls` chains).
2. **Running tests:** Run `inboost-longrun run <test_command>` for anti-idle timeboxing and crushed failure summaries instead of noisy logs.
3. **Before final response:** Run `inboost-longrun check --changed . && inboost-longrun scope .` to verify syntax across all modified code files and diff budget.
