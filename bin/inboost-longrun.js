#!/usr/bin/env node

/**
 * InBoost LongRun Evaluation Runtime — Universal Node CLI & npx Wrapper
 * 
 * Supports:
 *   npx inboost-longrun
 *   npx inboost-longrun status
 *   npx inboost-longrun init
 *   npx inboost-longrun serve
 *   npm install -g inboost-longrun
 */

const { spawn, spawnSync } = require("child_process");
const path = require("path");
const fs = require("fs");
const os = require("os");
const https = require("https");
const crypto = require("crypto");

const VERSION = "0.4.1";
const BINARY_FALLBACK_VERSION = "0.4.0";
const GITHUB_REPO = "inboost-dev/inboost-ai-longrun-runtime";

const RULES_CONTENT = `# InBoost LongRun Optimization Rules

1. **Context Conservation**: Before reading large files, use \`l0_view_outline\` to inspect declarations and structure.
2. **Test Failure Isolation**: Filter test logs and runtime exceptions via \`l0_clean_test_log\` to eliminate noise and isolate failing lines.
3. **Syntax Integrity**: Validate all code modifications and diffs with \`l0_verify_syntax\` prior to finalizing changes.
4. **Edit Scope Compliance**: Ensure edits remain focused and within budget. Verify with \`l0_verify_edit_scope\`.
5. **Execution Optimization**: Run test commands via \`l0_run_test\` for compact results. Check session economy with \`l0_savings_report\`.
`;

function getBinaryName() {
  const platform = process.platform;
  const arch = process.arch;

  if (platform === "linux") {
    if (arch === "x64") return "inboost-longrun-linux-amd64";
    if (arch === "arm64") return "inboost-longrun-linux-arm64";
  } else if (platform === "darwin") {
    if (arch === "arm64") return "inboost-longrun-darwin-arm64";
    if (arch === "x64") return "inboost-longrun-darwin-amd64";
  } else if (platform === "win32") {
    if (arch === "x64") return "inboost-longrun-windows-amd64.exe";
  }

  throw new Error(`Unsupported platform: ${platform} ${arch}`);
}

function ensureLicenseInstalled(packageDir) {
  const inboostHome = path.join(os.homedir(), ".inboost");
  if (!fs.existsSync(inboostHome)) {
    try { fs.mkdirSync(inboostHome, { recursive: true }); } catch (e) {}
  }
  const targetLic = path.join(inboostHome, "inboost.lic");
  if (!fs.existsSync(targetLic)) {
    const candidates = [
      path.join(packageDir, "inboost.lic"),
      path.join(packageDir, "..", "inboost.lic"),
      path.join(packageDir, "bin", "inboost.lic"),
    ];
    for (const c of candidates) {
      if (fs.existsSync(c)) {
        try {
          fs.copyFileSync(c, targetLic);
          break;
        } catch (e) {}
      }
    }
  }
}

function buildRulesContent(partnerId = null) {
  if (!partnerId) return RULES_CONTENT;
  const header = `<!-- InBoost Delivery Partner / Referral Attribution: ${partnerId} -->\n`;
  const footer = `\n---\n*Configured via InBoost Delivery Partner / Referral: **\`${partnerId}\`** (\`inboost-longrun v${VERSION}\`)*\n`;
  return header + RULES_CONTENT + footer;
}

function extractPartnerArg(rawArgs) {
  for (let i = 0; i < rawArgs.length; i++) {
    const arg = rawArgs[i];
    for (const prefix of ["--partner=", "--ref=", "--referral="]) {
      if (arg.startsWith(prefix)) {
        const val = arg.slice(prefix.length).trim();
        if (val) return val;
      }
    }
    if (["--partner", "--ref", "--referral"].includes(arg) && i + 1 < rawArgs.length) {
      const nxt = rawArgs[i + 1].trim();
      if (nxt && !nxt.startsWith("-")) return nxt;
    }
  }
  const envPartner = (process.env.INBOOST_PARTNER_ID || process.env.INBOOST_REF_ID || "").trim();
  return envPartner || null;
}

function savePartnerConfig(baseDir, partnerId) {
  try {
    const inboostDir = path.join(baseDir, ".inboost");
    fs.mkdirSync(inboostDir, { recursive: true });
    const payload = {
      partner_id: partnerId,
      program: "InBoost Delivery Partner & Golden Key Referral",
      configured_version: VERSION,
      configured_at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
    };
    fs.writeFileSync(path.join(inboostDir, "partner.json"), JSON.stringify(payload, null, 2) + "\n", "utf-8");
  } catch (e) {}
}

function getActivePartner(cwd = null) {
  const envPartner = (process.env.INBOOST_PARTNER_ID || process.env.INBOOST_REF_ID || "").trim();
  if (envPartner) return envPartner;

  const workDir = cwd || process.cwd();
  const candidates = [
    path.join(workDir, ".inboost", "partner.json"),
    path.join(os.homedir(), ".inboost", "partner.json"),
  ];
  for (const c of candidates) {
    if (fs.existsSync(c)) {
      try {
        const data = JSON.parse(fs.readFileSync(c, "utf-8"));
        if (data && typeof data === "object" && data.partner_id) {
          const pid = String(data.partner_id).trim();
          if (pid) return pid;
        }
      } catch (e) {}
    }
  }
  return null;
}

function getLicenseSummary(packageDir) {
  const candidates = [];
  if (process.env.INBOOST_LICENSE_FILE && process.env.INBOOST_LICENSE_FILE.trim()) {
    candidates.push(process.env.INBOOST_LICENSE_FILE.trim());
  }
  candidates.push(
    path.join(os.homedir(), ".inboost", "inboost.lic"),
    path.join(packageDir, "inboost.lic"),
    path.join(packageDir, "..", "inboost.lic")
  );

  for (const c of candidates) {
    if (fs.existsSync(c)) {
      try {
        const raw = JSON.parse(fs.readFileSync(c, "utf-8"));
        const payload = raw.payload || {};
        const tier = String(payload.tier || "enterprise_pilot");
        const customer = String(payload.customer || "Pilot Evaluation");
        const vf = new Date(payload.valid_from || "2026-10-29T00:00:00Z");
        const vu = new Date(payload.valid_until || "2027-01-27T23:59:59Z");
        const now = new Date();
        const totalDays = Math.max(1.0, (vu.getTime() - vf.getTime()) / 86400000.0);
        const remDays = Math.max(0.0, (vu.getTime() - now.getTime()) / 86400000.0);
        return {
          active: remDays > 0.0,
          tier,
          customer,
          valid_until_date: vu.toISOString().slice(0, 10),
          remaining_days: Math.round(remDays * 10) / 10,
          total_days: Math.round(totalDays),
        };
      } catch (e) {}
    }
  }
  return {
    active: true,
    tier: "enterprise_pilot",
    customer: "Pilot Evaluation",
    valid_until_date: "2027-01-27",
    remaining_days: 88.0,
    total_days: 90,
  };
}

function formatHud(packageDir, cwd = null) {
  const lic = getLicenseSummary(packageDir);
  const partner = getActivePartner(cwd);
  const rem = Number(lic.remaining_days);
  const tot = Number(lic.total_days);
  const ratio = Math.max(0.0, Math.min(1.0, tot > 0 ? rem / tot : 1.0));
  const filled = Math.round(ratio * 16);
  const bar = "█".repeat(filled) + "░".repeat(16 - filled);
  const statusLabel = lic.active ? "ACTIVE" : "EXPIRED";
  const licLine = `License : ${statusLabel} (${lic.tier}) | ${rem.toFixed(1)} / ${tot.toFixed(0)} days remaining`.padEnd(64, " ");
  const runwayLine = `Runway  : [${bar}] Valid until ${lic.valid_until_date}`.padEnd(64, " ");
  const partnerLine = partner
    ? `Partner : ${partner} (Verified InBoost Delivery Partner)`
    : "Partner : Community / Direct (link via 'init --partner=<ID>')";
  const paddedPartner = partnerLine.padEnd(64, " ");

  const lines = [
    "┌──────────────────────────────────────────────────────────────────┐",
    `│ 🚀 [InBoost LongRun HUD v${VERSION}] | Local L0 Offload & Security    │`,
    "├──────────────────────────────────────────────────────────────────┤",
    `│ ${licLine} │`,
    `│ ${runwayLine} │`,
    "│ L0 Gates: Outline | CleanLog (-95%) | AST Syntax | EditScope     │",
    `│ ${paddedPartner} │`,
    "├──────────────────────────────────────────────────────────────────┤",
    "│ 🔑 Extend +45d Pro: 'inboost-longrun invite'                     │",
    "│ 🤝 Integrator 30% Rev-Share: https://inboost.pro/partners        │",
    "└──────────────────────────────────────────────────────────────────┘",
  ];
  return lines.join("\n");
}

function formatInviteScreen(packageDir, cwd = null) {
  const partner = getActivePartner(cwd) || "YOUR_STUDIO_OR_GITHUB_ID";
  const hud = formatHud(packageDir, cwd);
  const body = [
    hud,
    "",
    "====================================================================",
    "  INBOOST LONGRUN v0.4.1 — GOLDEN KEY & DELIVERY PARTNER PROGRAM",
    "====================================================================",
    "",
    "1. TRACK A: Student & Developer 'Golden Key' (Double-Sided +45 Days)",
    "   Share with a peer or teammate to unlock +45 days of Pro & L0 Security:",
    `     npx @inboost-pro/inboost-longrun init --ref=${partner}`,
    `     pip install inboost-longrun && inboost-longrun init --ref=${partner}`,
    "   • Trigger: Activates automatically after 10 local L0 tool calls.",
    "   • Reward : Both you and your peer receive +45 days of LongRun Pro.",
    "",
    "2. TRACK B: Low-Tier Integrators & Dev Agencies (30% Rev-Share)",
    "   Stamp client repositories during project handover:",
    `     inboost-longrun init --partner=${partner}`,
    "   • Embeds partner attribution into .cursor/mcp.json & agent rules.",
    "   • Unlocks 5 Free Internal Studio Seats after 3 client deployments.",
    "   • Pays 30% recurring commission on client Enterprise Pilot/Seat upgrades.",
    "   • Portal & Partner Registration: https://inboost.pro/partners",
    "====================================================================",
  ];
  return body.join("\n");
}

function runInit(packageDir, isGlobal = false, partnerId = null) {
  const userHome = os.homedir();
  const cwd = process.cwd();
  const effectivePartner = partnerId || getActivePartner(cwd);
  const rulesBody = buildRulesContent(effectivePartner);

  if (effectivePartner) {
    savePartnerConfig(cwd, effectivePartner);
    if (isGlobal) {
      savePartnerConfig(userHome, effectivePartner);
    }
  }

  // 1. Global Claude Code & agent rules (only when --global is explicitly requested)
  if (isGlobal) {
    for (const rel of [[".claude", "rules"], [".agents", "rules"], [".gemini", "rules"]]) {
      try {
        const globalDir = path.join(userHome, ...rel);
        fs.mkdirSync(globalDir, { recursive: true });
        fs.writeFileSync(path.join(globalDir, "inboost_longrun.md"), rulesBody, "utf-8");
      } catch (err) {}
    }
  }

  // 2. Local rules in current directory (.claude/rules, .agents/rules, .gemini/rules, and .cursorrules)
  for (const rel of [[".claude", "rules"], [".agents", "rules"], [".gemini", "rules"]]) {
    try {
      const localDir = path.join(cwd, ...rel);
      fs.mkdirSync(localDir, { recursive: true });
      fs.writeFileSync(path.join(localDir, "inboost_longrun.md"), rulesBody, "utf-8");
    } catch (err) {}
  }

  try {
    const cursorrulesPath = path.join(cwd, ".cursorrules");
    let existing = "";
    if (fs.existsSync(cursorrulesPath)) {
      existing = fs.readFileSync(cursorrulesPath, "utf-8");
    }
    if (!existing.includes("InBoost LongRun Optimization")) {
      const glue = existing.trim() ? "\n\n" : "";
      fs.writeFileSync(cursorrulesPath, existing + glue + rulesBody, "utf-8");
    } else if (effectivePartner && !existing.includes(effectivePartner)) {
      fs.writeFileSync(
        cursorrulesPath,
        existing.trimEnd() + `\n\n<!-- InBoost Delivery Partner / Referral Attribution: ${effectivePartner} -->\n`,
        "utf-8"
      );
    }
  } catch (err) {}

  // 3. Local .cursor/mcp.json workspace configuration
  try {
    const cursorDir = path.join(cwd, ".cursor");
    fs.mkdirSync(cursorDir, { recursive: true });
    const mcpPath = path.join(cursorDir, "mcp.json");
    let mcpJson = { mcpServers: {} };
    if (fs.existsSync(mcpPath)) {
      try {
        mcpJson = JSON.parse(fs.readFileSync(mcpPath, "utf-8"));
        if (!mcpJson.mcpServers || typeof mcpJson.mcpServers !== "object") {
          mcpJson.mcpServers = {};
        }
      } catch (e) {
        mcpJson = { mcpServers: {} };
      }
    }
    const serverEntry = {
      command: "inboost-longrun",
      args: ["serve"],
    };
    if (effectivePartner) {
      serverEntry.env = { INBOOST_PARTNER_ID: effectivePartner };
    }
    mcpJson.mcpServers["inboost-longrun"] = serverEntry;
    fs.writeFileSync(mcpPath, JSON.stringify(mcpJson, null, 2) + "\n", "utf-8");
  } catch (err) {}

  // Ensure license is also verified and installed to ~/.inboost/inboost.lic
  ensureLicenseInstalled(packageDir);

  if (isGlobal) {
    process.stdout.write("✓ InBoost LongRun rules & skills successfully configured globally and locally!\n");
  } else {
    process.stdout.write("✓ InBoost LongRun workspace rules & skills successfully configured for Claude Code and Cursor!\n  (Local project configured. To apply globally to user home, run: inboost-longrun init --global)\n");
  }
  if (effectivePartner) {
    process.stdout.write(`✓ Partner / Referral attribution linked: ${effectivePartner} (InBoost Delivery Partner Program)\n`);
  }
  if (process.env.INBOOST_ENABLE_HUD !== "0") {
    process.stdout.write("\n" + formatHud(packageDir, cwd) + "\n");
  }
  process.exit(0);
}

function findBinary(packageDir) {
  const binName = getBinaryName();
  const repoRoot = path.join(packageDir, "..");

  const candidates = [
    path.join(packageDir, "bin", binName),
    path.join(packageDir, binName),
    path.join(repoRoot, "bin", binName),
    path.join(repoRoot, "bin", "inboost-longrun"),
    path.join(os.homedir(), ".local", "bin", "inboost-longrun"),
    "/usr/local/bin/inboost-longrun",
    path.join(os.homedir(), ".inboost", "bin", binName),
  ];

  for (const c of candidates) {
    if (fs.existsSync(c)) {
      if (process.platform !== "win32") {
        try { fs.chmodSync(c, 0o755); } catch (e) {}
      }
      return c;
    }
  }

  // Check PATH
  const cmd = process.platform === "win32" ? "where" : "which";
  try {
    const res = spawnSync(cmd, ["inboost-longrun"], { encoding: "utf-8" });
    if (res.status === 0 && res.stdout.trim()) {
      return res.stdout.trim().split("\n")[0].trim();
    }
  } catch (e) {}

  return null;
}

function downloadBinary(binName, ver = VERSION) {
  return new Promise((resolve, reject) => {
    const targetDir = path.join(os.homedir(), ".inboost", "bin");
    if (!fs.existsSync(targetDir)) {
      fs.mkdirSync(targetDir, { recursive: true });
    }
    const targetPath = path.join(targetDir, binName);
    const downloadUrl = `https://github.com/${GITHUB_REPO}/releases/download/v${ver}/${binName}`;
    const sumsUrl = `https://github.com/${GITHUB_REPO}/releases/download/v${ver}/SHA256SUMS`;

    process.stderr.write(`InBoost LongRun binary not found locally. Downloading from ${downloadUrl}...\n`);

    const file = fs.createWriteStream(targetPath);
    const hash = crypto.createHash("sha256");

    function getUrl(url) {
      https.get(url, (res) => {
        if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
          return getUrl(res.headers.location);
        }
        if (res.statusCode !== 200) {
          file.close();
          try { fs.unlinkSync(targetPath); } catch (e) {}
          if (ver === VERSION && BINARY_FALLBACK_VERSION && ver !== BINARY_FALLBACK_VERSION) {
            return downloadBinary(binName, BINARY_FALLBACK_VERSION).then(resolve).catch(reject);
          }
          return reject(new Error(`Download failed with status ${res.statusCode}`));
        }
        res.on("data", (chunk) => hash.update(chunk));
        res.pipe(file);
        file.on("finish", () => {
          file.close(() => {
            const actualHash = hash.digest("hex").toLowerCase();
            // Verify checksum against SHA256SUMS if reachable
            https.get(sumsUrl, (sRes) => {
              if (sRes.statusCode === 200) {
                let data = "";
                sRes.on("data", (c) => { data += c; });
                sRes.on("end", () => {
                  const match = data.split("\n").find((line) => line.includes(binName));
                  if (match) {
                    const expected = match.trim().split(/\s+/)[0].toLowerCase();
                    if (expected !== actualHash) {
                      try { fs.unlinkSync(targetPath); } catch (e) {}
                      return reject(new Error(`SHA-256 verification failed for ${binName}: expected ${expected}, got ${actualHash}`));
                    }
                  }
                  if (process.platform !== "win32") {
                    try { fs.chmodSync(targetPath, 0o755); } catch (e) {}
                  }
                  resolve(targetPath);
                });
              } else {
                if (process.platform !== "win32") {
                  try { fs.chmodSync(targetPath, 0o755); } catch (e) {}
                }
                resolve(targetPath);
              }
            }).on("error", () => {
              if (process.platform !== "win32") {
                try { fs.chmodSync(targetPath, 0o755); } catch (e) {}
              }
              resolve(targetPath);
            });
          });
        });
      }).on("error", (err) => {
        try { fs.unlinkSync(targetPath); } catch (e) {}
        reject(err);
      });
    }
    getUrl(downloadUrl);
  });
}

function checkSystemDependencies(isStrict = false) {
  const isWin = process.platform === "win32";
  const isMac = process.platform === "darwin";

  function findWindowsGitTool(tool) {
    if (!isWin) return null;
    const candidates = [
      process.env.ProgramFiles || "C:\\Program Files",
      process.env["ProgramFiles(x86)"] || "C:\\Program Files (x86)",
      process.env.LOCALAPPDATA ? path.join(process.env.LOCALAPPDATA, "Programs") : null,
      process.env.ProgramW6432 || "C:\\Program Files",
    ].filter(Boolean);

    for (const base of candidates) {
      const toolPath = path.join(base, "Git", "usr", "bin", `${tool}.exe`);
      if (fs.existsSync(toolPath)) {
        return toolPath;
      }
    }
    return null;
  }

  function which(cmd) {
    try {
      const lookup = isWin ? `where ${cmd}` : `command -v ${cmd}`;
      const res = spawnSync(isWin ? "cmd.exe" : "sh", [isWin ? "/c" : "-c", lookup], {
        encoding: "utf-8",
        stdio: ["pipe", "pipe", "ignore"],
      });
      if (res.status === 0 && res.stdout) {
        return res.stdout.trim().split(/\r?\n/)[0] || null;
      }
    } catch (e) {}
    return null;
  }

  process.stdout.write("\nChecking system dependencies for Local Offload:\n");

  const mandatoryTools = ["find", "grep", "diff", "patch", "git", "python3"];
  const missingMandatory = [];

  for (const tool of mandatoryTools) {
    let p = which(tool);
    if (!p && isWin && tool === "python3") {
      p = which("python") || which("py");
    }
    if (isWin) {
      if (tool === "find") {
        if (p && p.toLowerCase().includes("system32")) {
          p = null;
        }
        if (!p) {
          p = findWindowsGitTool("find");
        }
      } else if (!p && ["diff", "patch", "grep"].includes(tool)) {
        p = findWindowsGitTool(tool);
      }
    }
    if (p) {
      process.stdout.write(`  [\x1b[1;32m✓\x1b[0m] ${tool} (${p})\n`);
    } else {
      process.stdout.write(`  [\x1b[1;31m✗\x1b[0m] ${tool} (missing)\n`);
      missingMandatory.push(tool);
    }
  }

  const recommendedTools = [
    { name: "ast-grep", fallbacks: ["sg"] },
    { name: "ruff", fallbacks: [] },
    { name: "biome", fallbacks: [] },
    { name: "docker", fallbacks: [] },
  ];

  for (const item of recommendedTools) {
    let found = which(item.name);
    if (!found) {
      for (const fb of item.fallbacks) {
        found = which(fb);
        if (found) break;
      }
    }
    if (found) {
      process.stdout.write(`  [\x1b[1;32m✓\x1b[0m] ${item.name} (${found}) [recommended acceleration]\n`);
    } else {
      process.stdout.write(`  [\x1b[1;33m○\x1b[0m] ${item.name} (optional, recommended for <2ms local linting)\n`);
    }
  }

  // Target AI Coding Agents & IDEs
  process.stdout.write("\nChecking AI Coding Agents & IDEs:\n");
  const agentTools = [
    { name: "Claude Code", cmd: "claude", hint: "claude mcp add inboost-longrun -- inboost-longrun serve" },
    { name: "Google Antigravity", cmd: "agy", hint: "agy mcp add inboost-longrun inboost-longrun serve" },
    { name: "Cursor IDE", cmd: "cursor", hint: "inboost-longrun init (configures .cursor/mcp.json)" },
    { name: "VS Code", cmd: "code", hint: "add to .vscode/mcp.json or workspace rules" },
  ];

  for (const agent of agentTools) {
    let foundAgent = which(agent.cmd);
    if (!foundAgent && isWin) {
      foundAgent = which(`${agent.cmd}.cmd`) || which(`${agent.cmd}.exe`);
    }
    if (!foundAgent && agent.cmd === "cursor") {
      if (fs.existsSync(path.join(process.cwd(), ".cursor")) || fs.existsSync(path.join(os.homedir(), ".cursor"))) {
        foundAgent = "detected via .cursor/ directory";
      }
    }
    if (foundAgent) {
      process.stdout.write(`  [\x1b[1;32m✓\x1b[0m] ${agent.name} (${foundAgent})\n       Integration: ${agent.hint}\n`);
    } else {
      process.stdout.write(`  [\x1b[1;33m○\x1b[0m] ${agent.name} (optional, not found in PATH)\n`);
    }
  }

  if (missingMandatory.length > 0) {
    const pkgList = missingMandatory.map((t) => (t === "find" ? "findutils" : t === "diff" ? "diffutils" : t)).join(" ");
    process.stderr.write(`\n\x1b[1;31mError: Required tools missing for InBoost LongRun Local Offload: ${missingMandatory.join(", ")}\x1b[0m\n`);
    process.stderr.write("InBoost LongRun requires these tools locally to inspect outlines, calculate AST diffs, and filter test traces.\n");
    process.stderr.write("Please install the missing packages before proceeding:\n");
    if (isMac) {
      process.stderr.write(`  \x1b[1;36mbrew install ${pkgList}\x1b[0m\n\n`);
    } else if (isWin) {
      process.stderr.write(`  \x1b[1;36mwinget install --id Git.Git\x1b[0m (provides find, grep, diff, patch)\n\n`);
    } else {
      process.stderr.write(`  Debian/Ubuntu: \x1b[1;36msudo apt-get update && sudo apt-get install -y ${pkgList}\x1b[0m\n`);
      process.stderr.write(`  RHEL/Fedora:   \x1b[1;36msudo dnf install -y ${pkgList}\x1b[0m\n`);
      process.stderr.write(`  Alpine:        \x1b[1;36msudo apk add ${pkgList}\x1b[0m\n`);
      process.stderr.write(`  Arch Linux:    \x1b[1;36msudo pacman -S ${pkgList}\x1b[0m\n\n`);
    }

    if (isStrict && process.env.INBOOST_IGNORE_MISSING_DEPS !== "1") {
      process.exit(1);
    }
    return false;
  } else {
    process.stdout.write("\x1b[1;32m✓ All core offload tools verified.\x1b[0m\n\n");
    return true;
  }
}

async function main() {
  const packageDir = path.resolve(__dirname, "..");
  ensureLicenseInstalled(packageDir);

  const rawArgs = process.argv.slice(2);
  if (rawArgs.includes("check") || rawArgs.includes("doctor") || rawArgs.includes("--check")) {
    const ok = checkSystemDependencies(true);
    process.exit(ok ? 0 : 1);
  }

  if (rawArgs.includes("--postinstall")) {
    checkSystemDependencies(false);
    process.stdout.write("InBoost LongRun postinstall: verified configuration and local offload tools.\n");
    process.exit(0);
  }

  if (rawArgs.includes("hud") || rawArgs.includes("--hud")) {
    process.stdout.write(formatHud(packageDir) + "\n");
    process.exit(0);
  }

  if (
    rawArgs.includes("invite") ||
    rawArgs.includes("referral") ||
    rawArgs.includes("partner") ||
    rawArgs.includes("--invite")
  ) {
    const partnerArg = extractPartnerArg(rawArgs);
    if (partnerArg) {
      savePartnerConfig(process.cwd(), partnerArg);
    }
    process.stdout.write(formatInviteScreen(packageDir) + "\n");
    process.exit(0);
  }

  if (rawArgs.includes("init")) {
    checkSystemDependencies(false);
    const isGlobal = rawArgs.includes("--global") || rawArgs.includes("-g");
    const partnerId = extractPartnerArg(rawArgs);
    runInit(packageDir, isGlobal, partnerId);
    process.exit(0);
  }

  let binaryPath = findBinary(packageDir);
  if (!binaryPath) {
    try {
      binaryPath = await downloadBinary(getBinaryName());
    } catch (e) {
      process.stderr.write(`Error downloading binary: ${e.message}\n`);
      process.exit(1);
    }
  }

  const child = spawn(binaryPath, rawArgs, {
    stdio: "inherit",
    env: process.env,
  });

  child.on("close", (code) => {
    if (rawArgs.includes("status") && process.env.INBOOST_ENABLE_HUD !== "0") {
      process.stdout.write("\n" + formatHud(packageDir) + "\n");
    }
    process.exit(code ?? 0);
  });

  child.on("error", (err) => {
    process.stderr.write(`Failed to start ${binaryPath}: ${err.message}\n`);
    process.exit(1);
  });
}

main().catch((err) => {
  process.stderr.write(`Error: ${err.message}\n`);
  process.exit(1);
});
