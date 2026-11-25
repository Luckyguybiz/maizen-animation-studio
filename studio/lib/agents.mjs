// Кто работает в сессии: какая программа (Claude Code, Codex, ...), модель, подписка, система и компьютер.
// Сессия сообщает это сама: node studio/bin/session.mjs hello --session "ИМЯ" --model ... (bin/session.mjs).
// Хранится в studio/data/agents.json: { "<имя сессии>": { tool, app, model, account, plan, os, host, profile, updated } }.
// Почта подписки целиком не хранится и не показывается: только первые буквы и домен.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { DATA, readJson, writeJsonAtomic } from './common.mjs';

export const AGENTS_FILE = path.join(DATA, 'agents.json');
const FIELDS = ['tool', 'app', 'model', 'account', 'plan', 'os', 'host', 'profile', 'role', 'what'];   // role: роль из studio/roles.json, what: над чем (ролик, части)

export function loadAgents() {
  const v = readJson(AGENTS_FILE, null);
  return v && typeof v === 'object' && !Array.isArray(v) ? v : {};
}

/** почта без середины: lu***@gmail.com */
export function maskEmail(email) {
  const m = /^([^@]+)@(.+)$/.exec(String(email || '').trim());
  if (!m) return '';
  return `${m[1].slice(0, 2)}***@${m[2]}`;
}

const OS_RU = { win32: 'Windows', darwin: 'macOS', linux: 'Linux' };
const PLAN_RU = { claude_max: 'Claude Max', claude_pro: 'Claude Pro', claude_team: 'Claude Team', claude_enterprise: 'Claude Enterprise' };

/** что видно само: система, компьютер, профиль Claude Code и его подписка (из файла профиля, без почты целиком) */
export function detect(env = process.env) {
  const out = { os: `${OS_RU[process.platform] || process.platform} ${os.release().split('.')[0] === '10' && process.platform === 'win32' ? (Number(os.release().split('.')[2]) >= 22000 ? '11' : '10') : ''}`.trim(), host: os.hostname() };
  if (env.CLAUDECODE || env.CLAUDE_CODE_ENTRYPOINT) {
    out.tool = 'Claude Code';
    out.app = env.CLAUDE_CODE_DESKTOP_APP_VERSION ? 'приложение Claude' : env.CLAUDE_CODE_ENTRYPOINT === 'cli' ? 'терминал' : (env.CLAUDE_CODE_ENTRYPOINT || '');
    const dir = env.CLAUDE_CONFIG_DIR || path.join(os.homedir(), '.claude');
    out.profile = path.basename(dir) === '.claude' ? 'основной' : path.basename(dir);
    const cfg = readJson(env.CLAUDE_CONFIG_DIR ? path.join(dir, '.claude.json') : path.join(os.homedir(), '.claude.json'), null);
    const acc = cfg?.oauthAccount;
    if (acc) {
      out.account = maskEmail(acc.emailAddress);
      out.plan = PLAN_RU[acc.organizationType] || acc.organizationType || '';
    }
  }
  return out;
}

/** запись о сессии: названное в opts поверх того, что видно само */
export function hello(session, opts = {}, env = process.env) {
  if (!session) throw new Error('нужно имя сессии: --session "ИМЯ"');
  const all = loadAgents();
  const seen = detect(env);
  // another tool named (a local model, Codex): the Claude Code profile and subscription of the caller are not its own
  if (typeof opts.tool === 'string' && opts.tool.trim() && opts.tool.trim() !== seen.tool) for (const k of ['tool', 'app', 'account', 'plan', 'profile']) delete seen[k];
  const rec = { ...(all[session] || {}), ...seen };
  for (const k of FIELDS) if (typeof opts[k] === 'string' && opts[k].trim()) rec[k] = opts[k].trim().slice(0, 80);
  if (rec.account && rec.account.includes('@') && !rec.account.includes('***')) rec.account = maskEmail(rec.account);
  rec.updated = new Date().toISOString();
  all[session] = rec;
  fs.mkdirSync(DATA, { recursive: true });
  writeJsonAtomic(AGENTS_FILE, all);
  return rec;
}

/** одна строка для показа: «Claude Code · claude-fable-5-2 · Claude Max lu***@gmail.com · Windows 11, DESKTOP» */
export function agentLine(a) {
  if (!a) return '';
  return [a.tool, a.model, [a.plan, a.account].filter(Boolean).join(' '), [a.os, a.host].filter(Boolean).join(', ')].filter(Boolean).join(' · ');
}
