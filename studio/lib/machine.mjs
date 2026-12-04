// Ограничение нагрузки на компьютер (studio/machine.json). Причина: 25.11.2026 в 22:42 и 26.11.2026 в 02:51 компьютер
// резко выключился под пиковой нагрузкой (Kernel-Power 41, без дампа): одновременно шли рендеры, постановка, проверки
// планов и модель. Правило: одна тяжёлая задача на машину, и та на части ядер.
//   limitSelf()           этот процесс и всё, что он запустит дальше, идут на доле логических процессоров (cpu.share)
//                         с пониженным приоритетом: потомки наследуют и то, и другое. Зовёт очередь gpu.mjs перед
//                         запуском задачи, поэтому под ограничением всё дерево задачи: render-blocky, Chrome, ffmpeg, модель.
//   heavyOutside(pids)    тяжёлые деревья процессов (node, python, ffmpeg, chrome, модель) вне очереди: для предупреждения.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFile, execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const FILE = path.join(path.dirname(path.dirname(fileURLToPath(import.meta.url))), 'machine.json');
const DEFAULTS = { cpu: { share: 0.5, prefer: 'efficient', cores: null, priority: 'BelowNormal' }, outside: { percent: 8, everyMinutes: 10 }, models: { onlyWhenQueueEmpty: true, openai: false }, gpu: { maxSlots: 8 } };
export function machineConfig() {
  let j = {};
  try { j = JSON.parse(fs.readFileSync(FILE, 'utf8')); } catch { /* файла нет или он испорчен: значения по умолчанию */ }
  return { cpu: { ...DEFAULTS.cpu, ...(j.cpu || {}) }, outside: { ...DEFAULTS.outside, ...(j.outside || {}) }, models: { ...DEFAULTS.models, ...(j.models || {}) }, gpu: { ...DEFAULTS.gpu, ...(j.gpu || {}) } };
}
/** номера логических процессоров для задач очереди */
export function cpuCores(cfg = machineConfig()) {
  const n = os.cpus().length;
  if (Array.isArray(cfg.cpu.cores) && cfg.cpu.cores.length) return [...new Set(cfg.cpu.cores.map(Number).filter((i) => Number.isInteger(i) && i >= 0 && i < n))].sort((a, b) => a - b);
  const share = Math.min(1, Math.max(0.1, Number(cfg.cpu.share) || 0.5)), count = Math.max(2, Math.min(n, Math.round(n * share)));
  const all = Array.from({ length: n }, (_, i) => i);
  return cfg.cpu.prefer === 'performance' ? all.slice(0, count) : all.slice(n - count);
}
const PRIORITIES = { Idle: os.constants.priority.PRIORITY_LOW, BelowNormal: os.constants.priority.PRIORITY_BELOW_NORMAL, Normal: os.constants.priority.PRIORITY_NORMAL };
/** Ограничить этот процесс (и всех, кого он запустит после вызова). Возвращает строку для журнала; не вышло: строка с причиной.
 *  MAIZEN_NO_LIMIT=1 отключает (только для замеров самого ограничения). */
export function limitSelf() {
  if (process.env.MAIZEN_NO_LIMIT === '1') return 'ограничение нагрузки отключено (MAIZEN_NO_LIMIT)';
  const cfg = machineConfig(), cores = cpuCores(cfg), n = os.cpus().length, said = [];
  try { os.setPriority(process.pid, PRIORITIES[cfg.cpu.priority] ?? PRIORITIES.BelowNormal); said.push(`приоритет ${cfg.cpu.priority}`); } catch (e) { said.push(`приоритет не поставлен (${e.code || e.message})`); }
  if (cores.length < n) {
    if (process.platform === 'win32') {
      let mask = 0n;
      for (const i of cores) mask |= 1n << BigInt(i);
      try {
        execFileSync('powershell', ['-NoProfile', '-Command', `(Get-Process -Id ${process.pid}).ProcessorAffinity = [IntPtr]${mask.toString()}`], { windowsHide: true, timeout: 15000, stdio: 'ignore' });
        said.push(`ядра ${cores[0]}-${cores[cores.length - 1]} (${cores.length} из ${n})`);
      } catch (e) { said.push(`ядра не ограничены (${String(e.message).split('\n')[0].slice(0, 80)})`); }
    } else said.push('ядра не ограничены (не Windows)');
  }
  return `нагрузка ограничена: ${said.join(', ')}`;
}

/** Ограничить уже идущие деревья процессов (корни `roots`: номера процессов): те же ядра и приоритет, что у limitSelf.
 *  Для задач, которые стартовали до ограничения или мимо очереди. Возвращает, скольким процессам поставлено. */
function limitScript(roots) {
  const cfg = machineConfig(), cores = cpuCores(cfg);
  let mask = 0n;
  for (const i of cores) mask |= 1n << BigInt(i);
  const prio = ['Idle', 'BelowNormal', 'Normal'].includes(cfg.cpu.priority) ? cfg.cpu.priority : 'BelowNormal';
  const ps = `$roots = @(${roots.map(Number).filter((n) => n > 0).join(',')}); $kids = @{}; Get-CimInstance Win32_Process | ForEach-Object { $pp = [int]$_.ParentProcessId; if (-not $kids.ContainsKey($pp)) { $kids[$pp] = @() }; $kids[$pp] += [int]$_.ProcessId }; $all = New-Object System.Collections.Generic.List[int]; $all.AddRange([int[]]$roots); for ($i = 0; $i -lt $all.Count; $i++) { foreach ($k in $kids[$all[$i]]) { if ($k -and -not $all.Contains($k)) { $all.Add($k) } } }; $n = 0; foreach ($id in $all) { try { $p = Get-Process -Id $id -ErrorAction Stop; $p.ProcessorAffinity = [IntPtr]${mask.toString()}; $p.PriorityClass = '${prio}'; $n++ } catch { } }; $n`;
  return ps;
}
export function limitTree(roots) {
  if (process.platform !== 'win32' || !roots.length) return 0;
  try { return Number(execFileSync('powershell', ['-NoProfile', '-Command', limitScript(roots)], { encoding: 'utf8', windowsHide: true, timeout: 60000 }).trim()) || 0; } catch { return 0; }
}
/** то же, не останавливая процесс (для сервера студии) */
export function limitTreeAsync(roots) {
  if (process.platform !== 'win32' || !roots.length) return Promise.resolve(0);
  return new Promise((resolve) => execFile('powershell', ['-NoProfile', '-Command', limitScript(roots)], { encoding: 'utf8', windowsHide: true, timeout: 60000 }, (err, out) => resolve(err ? 0 : Number(String(out).trim()) || 0)));
}

/** Тяжёлые деревья процессов вне очереди. `managed`: номера процессов билетов очереди (сами билеты и их run.mjs).
 *  Один запрос к счётчикам Windows (готовая загрузка в процентах одного ядра), около секунды. Ответ: [{ pid, name, cmd,
 *  percent (всего процессора), procs }] тех, что берут не меньше cfg.outside.percent. */
const OUTSIDE_PS = "$c = @{}; Get-CimInstance Win32_Process | ForEach-Object { $c[[int]$_.ProcessId] = $_.CommandLine }; Get-CimInstance Win32_PerfFormattedData_PerfProc_Process | Where-Object { $_.IDProcess -gt 4 } | ForEach-Object { [pscustomobject]@{ p = [int]$_.IDProcess; pp = [int]$_.CreatingProcessID; n = $_.Name; c = [int]$_.PercentProcessorTime; l = $c[[int]$_.IDProcess] } } | ConvertTo-Json -Compress";
const rowsOf = (out) => { try { const j = JSON.parse(out || '[]'); return Array.isArray(j) ? j : [j]; } catch { return []; } };
export function heavyOutside(managed = new Set(), cfg = machineConfig()) {
  if (process.platform !== 'win32') return [];
  try { return outsideOf(rowsOf(execFileSync('powershell', ['-NoProfile', '-Command', OUTSIDE_PS], { encoding: 'utf8', windowsHide: true, timeout: 30000, maxBuffer: 1 << 26 })), managed, cfg); } catch { return []; }
}
/** то же, не останавливая процесс (для сервера студии) */
export function heavyOutsideAsync(managed = new Set(), cfg = machineConfig()) {
  if (process.platform !== 'win32') return Promise.resolve([]);
  return new Promise((resolve) => execFile('powershell', ['-NoProfile', '-Command', OUTSIDE_PS], { encoding: 'utf8', windowsHide: true, timeout: 30000, maxBuffer: 1 << 26 }, (err, out) => resolve(err ? [] : outsideOf(rowsOf(out), managed, cfg))));
}
function outsideOf(rows, managed, cfg) {
  const by = new Map(rows.map((r) => [r.p, r])), kids = new Map();
  for (const r of rows) { if (!by.has(r.pp) || r.pp === r.p) continue; if (!kids.has(r.pp)) kids.set(r.pp, []); kids.get(r.pp).push(r.p); }
  const HEAVY = /^(node|python|pythonw|ffmpeg|ffprobe|chrome|msedge|llama-server|bash|sh)(#\d+)?$/i;
  const inQueue = (pid) => { const seen = new Set(); for (let cur = pid; cur && by.has(cur) && !seen.has(cur); cur = by.get(cur).pp) { if (managed.has(cur)) return true; seen.add(cur); } return false; };
  const n = os.cpus().length, out = [], done = new Set();
  for (const r of rows) {
    if (!HEAVY.test(r.n) || done.has(r.p)) continue;
    // корень дерева: выше нет процесса того же рода
    let root = r;
    for (let cur = by.get(r.pp), seen = new Set([r.p]); cur && !seen.has(cur.p) && HEAVY.test(cur.n); cur = by.get(cur.pp)) { root = cur; seen.add(cur.p); }
    if (done.has(root.p)) continue;
    // (задача очереди внутри этого дерева, например оболочка сессии запустила gpu.mjs: её ветка не в счёт)
    const tree = [root.p];
    for (let i = 0; i < tree.length; i++) for (const k of kids.get(tree[i]) || []) if (!tree.includes(k) && !managed.has(k)) tree.push(k);
    for (const p of tree) done.add(p);
    if (inQueue(root.p) || tree.includes(process.pid)) continue;
    const percent = tree.reduce((s, p) => s + (by.get(p)?.c || 0), 0) / n;
    // (окна браузера и приложения владельца не задачи студии: их дерево начинается не с node, python или ffmpeg)
    if (/^(chrome|msedge)/i.test(root.n)) continue;
    // (что именно грузит: самый тяжёлый процесс дерева, а не оболочка сессии, из которой его запустили)
    const top = tree.map((p) => by.get(p)).filter(Boolean).sort((x, y) => (y.c || 0) - (x.c || 0))[0] || root;
    if (percent >= cfg.outside.percent) out.push({ pid: root.p, name: top.n.replace(/#\d+$/, ''), cmd: String(top.l || root.l || '').slice(0, 300), percent: Math.round(percent * 10) / 10, procs: tree.length });
  }
  return out.sort((a, b) => b.percent - a.percent);
}
