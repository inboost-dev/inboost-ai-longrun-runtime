# Third-Party Open-Source Software Notices & Attributions

This document contains third-party copyright notices, license terms, and attributions for open-source materials adapted, referenced, or bundled within **InBoost AI LongRun** and **InBoost AI Proxy**.

---

## 1. Intellectual Property & Package Identity Notice

The proprietary native binary runtime, L0 AST acceleration engine, cryptographic licensing envelope (`inboost.lic`), and MCP protocol servers of the following packages are the intellectual property of **InBoost Technologies / InBoost Team** (`Copyright (c) 2026 InBoost Team. All rights reserved.`):

* **npm Package:** `@inboost-pro/inboost-longrun`
* **PyPI Packages:** `inboost-longrun`, `inboost-ai-longrun`
* **Native Binaries:** `inboost-longrun` (Linux x86_64/arm64, macOS Apple Silicon/Intel, Windows x86_64)
* **Related Inference Gateway:** `inboost-ai-proxy` (PyPI)

Certain markdown agent rule templates, language-specific engineering guidelines, and modular parsing dependencies distributed or bundled with the software incorporate open-source works as identified below.

---

## 2. Everything Claude Code (`affaan-m/ECC`)

* **Upstream Project:** [https://github.com/affaan-m/everything-claude-code](https://github.com/affaan-m/everything-claude-code) (`affaan-m/ECC`)
* **Scope of Adaptation:** Markdown engineering rule templates in `configs/rules/modes/` and `configs/rules/languages/`, adapted and extended for the InBoost L0 Runtime Engine (`l0_view_outline`, `l0_clean_test_log`, `l0_verify_syntax`, `l0_verify_edit_scope`, `l0_run_test`) and Task-Branch Mode Routing (`bug_fixing`, `new_feature`, `refactoring`, `security`).
* **Copyright:** `Copyright (c) 2026 Affaan Mustafa`
* **License:** MIT License

```text
MIT License

Copyright (c) 2026 Affaan Mustafa

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## 3. Agent Tool Parser (`agent-tool-parser`)

* **Upstream Project:** [https://github.com/inboost-dev/agent-tool-parser](https://github.com/inboost-dev/agent-tool-parser)
* **Package Identifiers:** `agent-tool-parser` (PyPI, crates.io)
* **Scope:** Zero-dependency high-speed dual-engine streaming tool call extraction core (Rust + pure-Python fallback) utilized within the InBoost runtime for tool call canonicalization.
* **Copyright:** `Copyright (c) 2026 InBoost Open Source Contributors`
* **License:** Apache License 2.0 / MIT Dual License

```text
Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
```
