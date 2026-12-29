#!/usr/bin/env node
/* Cross-platform launcher.  node scripts/dev.cjs backend | all */
const { spawn, spawnSync } = require('child_process');
const fs = require('fs'); const path = require('path'); const http = require('http');
const root = path.resolve(__dirname, '..');
const PORT = process.env.BACKEND_PORT || '8000';
const mode = process.argv[2] || 'backend';

function findPython() {
  const venv = process.platform === 'win32' ? path.join(root, '.venv', 'Scripts', 'python.exe') : path.join(root, '.venv', 'bin', 'python');
  const cands = [venv, ...(process.platform === 'win32' ? ['python', 'py'] : ['python3', 'python'])];
  for (const c of cands) { if (c === venv && !fs.existsSync(c)) continue; const r = spawnSync(c, ['--version']); if (r.status === 0) return c; }
  return null;
}
const py = findPython();
if (!py) { console.error('\n[GDAnalyzer] Python 3.10+ was not found. Install it from https://www.python.org/downloads/ and tick "Add to PATH".\n'); process.exit(1); }

const chk = spawnSync(py, ['-c', 'import fastapi, uvicorn, jwt, pydantic, email_validator, multipart, vaderSentiment, pandas, fpdf, openpyxl'], { cwd: root, encoding: 'utf8' });
if (chk.status !== 0) {
  console.error('\n[GDAnalyzer] Backend packages are missing. Run this once, then try again:\n\n    ' + py + ' -m pip install -r backend/requirements.txt\n');
  console.error((chk.stderr || '').split('\n').filter(Boolean).slice(-1)[0] || ''); process.exit(1);
}

console.log(`[GDAnalyzer] Starting backend with ${py} on http://127.0.0.1:${PORT}  (database: backend/data/history.db, created automatically)`);
const be = spawn(py, ['-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', PORT], { cwd: root, stdio: 'inherit' });
be.on('exit', (code) => { if (code) console.error(`\n[GDAnalyzer] Backend stopped with code ${code}. Read the error above.`); process.exit(code || 0); });

function waitHealthy(tries = 40) {
  return new Promise((resolve, reject) => {
    const tick = (n) => http.get({ host: '127.0.0.1', port: PORT, path: '/api/health' }, (r) => { r.resume(); r.statusCode === 200 ? resolve() : retry(n); })
      .on('error', () => retry(n));
    const retry = (n) => (n <= 0 ? reject(new Error('Backend did not become healthy')) : setTimeout(() => tick(n - 1), 500));
    tick(tries);
  });
}
if (mode === 'all') {
  waitHealthy().then(() => {
    console.log('[GDAnalyzer] Backend is healthy. Starting frontend on http://localhost:3000 ...');
    const npx = process.platform === 'win32' ? 'npx.cmd' : 'npx';
    const fe = spawn(npx, ['vite', '--port=3000', '--host=127.0.0.1'], { cwd: root, stdio: 'inherit', env: { ...process.env, BACKEND_URL: `http://127.0.0.1:${PORT}` }, shell: process.platform === 'win32' });
    fe.on('exit', () => { be.kill(); process.exit(0); });
  }).catch((e) => { console.error('[GDAnalyzer] ' + e.message); be.kill(); process.exit(1); });
}
process.on('SIGINT', () => { be.kill(); process.exit(0); });
