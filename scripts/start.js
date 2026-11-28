// `npm start`: launches the RAFIK server and opens it in the browser.
//   npm start            start the app (http://localhost:8000)
//   npm test             run the test suite
//   npm run reset        reset the fictional demo data, then start
//   npm run voice-check  check the ElevenLabs key and save a voice sample
const net = require("net");
const { spawn, exec } = require("child_process");
const { ROOT, IS_WIN, VENV_PY, log, fail, fs, path } = require("./common");
const { setup } = require("./setup");

const args = process.argv.slice(2);
if (!fs.existsSync(VENV_PY)) { log("First run: setting things up ..."); setup(); }

function freePort(start) {
  return new Promise(resolve => {
    const tryPort = p => {
      const srv = net.createServer();
      srv.once("error", () => tryPort(p + 1));
      srv.once("listening", () => srv.close(() => resolve(p)));
      srv.listen(p, "127.0.0.1");
    };
    tryPort(start);
  });
}

function openBrowser(url) {
  if (process.env.RAFIK_NO_BROWSER) return;
  const cmd = IS_WIN ? `start "" "${url}"` : process.platform === "darwin" ? `open "${url}"` : `xdg-open "${url}"`;
  exec(cmd, () => {});
}

async function main() {
  if (args.includes("--voice")) {
    const p = spawn(VENV_PY, ["-m", "app.voice"], { cwd: ROOT, stdio: "inherit" });
    p.on("exit", code => process.exit(code || 0));
    return;
  }
  if (args.includes("--test")) {
    const p = spawn(VENV_PY, ["-m", "pytest", "-q"], { cwd: ROOT, stdio: "inherit" });
    p.on("exit", code => process.exit(code));
    return;
  }
  if (args.includes("--reset")) {
    const db = path.join(ROOT, "data", "rafik.db");
    if (fs.existsSync(db)) { fs.unlinkSync(db); log("Demo data reset."); }
  }
  const port = await freePort(Number(process.env.PORT) || 8000);
  const url = `http://localhost:${port}`;
  log(`Starting RAFIK on ${url}  (press Ctrl+C to stop)`);
  const env = Object.assign({}, process.env, { PYTHONUTF8: "1", PYTHONIOENCODING: "utf-8" });
  const srv = spawn(VENV_PY, ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", String(port)], { cwd: ROOT, stdio: "inherit", env });
  let opened = false;
  const poll = setInterval(() => {
    const s = net.connect(port, "127.0.0.1", () => {
      s.end();
      if (!opened) {
        opened = true; clearInterval(poll);
        log(`RAFIK is running: ${url}`);
        log(`  Amira (patient):   ${url}/patient?token=demo-amira`);
        log(`  Karim (patient):   ${url}/patient?token=demo-karim`);
        log(`  Clinician:         ${url}/clinician?token=demo-clinician`);
        openBrowser(url);
      }
    });
    s.on("error", () => {});
  }, 500);
  srv.on("exit", code => { clearInterval(poll); if (code) fail(`The server stopped (exit code ${code}). Try: npm install`); process.exit(0); });
  for (const sig of ["SIGINT", "SIGTERM"]) process.on(sig, () => { srv.kill(); process.exit(0); });
}
main();
