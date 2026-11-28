// `npm install` runs this: creates a private Python environment in .venv and installs RAFIK's packages.
const { ROOT, VENV, VENV_PY, log, fail, findPython, run, fs, path, PYTHON_HELP } = require("./common");

function setup() {
  if (process.env.VERCEL) { log("On Vercel: Python packages are installed by Vercel itself."); return; }
  if (!fs.existsSync(VENV_PY)) {
    const py = findPython();
    if (!py) fail(PYTHON_HELP);
    log(`Using Python ${py.version}. Creating a private environment in .venv ...`);
    if (!run(py.cmd, [...py.pre, "-m", "venv", VENV])) fail("Could not create the Python environment (.venv).");
  }
  log("Installing RAFIK's Python packages (first time takes a minute) ...");
  if (!run(VENV_PY, ["-m", "pip", "install", "--disable-pip-version-check", "-q", "--upgrade", "pip"])) log("pip upgrade skipped.");
  if (!run(VENV_PY, ["-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", path.join(ROOT, "requirements.txt")]))
    fail("Installing the Python packages failed. Check your internet connection and run: npm install");
  const env = path.join(ROOT, ".env");
  if (!fs.existsSync(env) && fs.existsSync(path.join(ROOT, ".env.example"))) {
    fs.copyFileSync(path.join(ROOT, ".env.example"), env);
    log("Created .env (no keys: demo mode). Add your Anthropic or Twilio keys there later if you want.");
  }
  log("Setup done. Now run:  npm start");
}

if (require.main === module) setup();
module.exports = { setup };
