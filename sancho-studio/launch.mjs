// Sancho Studio native desktop launcher (Windows & macOS, zero black console windows)
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PORT = Number(process.env.SANCHO_STUDIO_PORT || 4848);
const URL = `http://127.0.0.1:${PORT}`;
const SERVER_ONLY = process.argv.includes('--server-only');

async function isAlive() {
  try {
    const r = await fetch(`${URL}/api/health`, { signal: AbortSignal.timeout(900) });
    return r.ok;
  } catch {
    return false;
  }
}

async function ensureServer() {
  if (await isAlive()) return true;
  const child = spawn(process.execPath, [path.join(__dirname, 'server.mjs')], {
    cwd: __dirname,
    detached: true,
    stdio: 'ignore',
    windowsHide: true,
  });
  child.unref();
  for (let i = 0; i < 40; i++) {
    await new Promise((r) => setTimeout(r, 150));
    if (await isAlive()) return true;
  }
  return false;
}

function findAppBrowser() {
  if (process.platform === 'win32') {
    const cands = [
      'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
      'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
      'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
      'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
      path.join(process.env.LOCALAPPDATA || '', 'Google\\Chrome\\Application\\chrome.exe'),
    ];
    return cands.find((p) => p && fs.existsSync(p)) || null;
  }
  if (process.platform === 'darwin') {
    const cands = [
      '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
      '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    ];
    return cands.find((p) => fs.existsSync(p)) || null;
  }
  return null;
}

const ok = await ensureServer();
if (!ok) {
  console.error('Sancho Studio server did not start on ' + URL);
  process.exit(1);
}
console.log('SANCHO_STUDIO_ONLINE ' + URL);

if (!SERVER_ONLY) {
  const browser = findAppBrowser();
  const profileDir = path.join(os.homedir(), '.sancho-studio-app-profile');
  if (browser) {
    const child = spawn(browser, [
      `--app=${URL}`,
      '--window-size=1460,920',
      `--user-data-dir=${profileDir}`,
      '--no-first-run',
      '--no-default-browser-check',
    ], {
      detached: true,
      stdio: 'ignore',
      windowsHide: false,
    });
    child.unref();
  } else if (process.platform === 'win32') {
    spawn('cmd.exe', ['/c', 'start', '', URL], { detached: true, stdio: 'ignore', windowsHide: true }).unref();
  } else {
    spawn('open', [URL], { detached: true, stdio: 'ignore' }).unref();
  }
}
