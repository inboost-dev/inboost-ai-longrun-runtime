#!/usr/bin/env node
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
