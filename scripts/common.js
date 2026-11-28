// Helpers shared by setup.js and start.js. No npm dependencies.
const { spawnSync } = require("child_process");
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
const IS_WIN = process.platform === "win32";
const VENV = path.join(ROOT, ".venv");
const VENV_PY = IS_WIN ? path.join(VENV, "Scripts", "python.exe") : path.join(VENV, "bin", "python");

function log(msg) { console.log(`\x1b[36m[rafik]\x1b[0m ${msg}`); }
function fail(msg) { console.error(`\n\x1b[31m[rafik] ${msg}\x1b[0m\n`); process.exit(1); }

// Returns [command, extraArgs] for a Python >= 3.10, or null.
function findPython() {
  const candidates = IS_WIN
    ? [["py", ["-3"]], ["python", []], ["python3", []]]
    : [["python3", []], ["python", []]];
  for (const [cmd, pre] of candidates) {
    const r = spawnSync(cmd, [...pre, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"], { encoding: "utf8" });
    if (r.status === 0 && /^\d+\.\d+/.test((r.stdout || "").trim())) {
      const [maj, min] = r.stdout.trim().split(".").map(Number);
      if (maj === 3 && min >= 10) return { cmd, pre, version: r.stdout.trim() };
      log(`Found Python ${r.stdout.trim()} (${cmd}), but RAFIK needs 3.10 or newer.`);
    }
  }
  return null;
}

function run(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, Object.assign({ stdio: "inherit", cwd: ROOT }, opts));
  return r.status === 0;
}

const PYTHON_HELP = IS_WIN
  ? "Python 3.10 or newer is needed and was not found.\n" +
    "  Install it with:   winget install Python.Python.3.12\n" +
    "  or download it from https://www.python.org/downloads/ (tick \"Add python.exe to PATH\").\n" +
    "  Then close this window, open a new one, and run:  npm install"
  : "Python 3.10 or newer is needed and was not found. Install it (https://www.python.org/downloads/), then run: npm install";

module.exports = { ROOT, IS_WIN, VENV, VENV_PY, log, fail, findPython, run, fs, path, PYTHON_HELP };
