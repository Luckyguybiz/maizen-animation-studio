// Ресурсы машины для студии: видеокарта (nvidia-smi), процессор, память, диски, сеть и тяжёлые задачи по списку
// процессов. Один процесс nvidia-smi с повтором раз в 2 с и один процесс PowerShell (список процессов, их командные
// строки, видеопамять и загрузка GPU по процессам, счётчики сети). Сам замер собирается здесь раз в 2 с; история за
// 10 минут хранится в памяти сервера.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { DATA, readJson } from './common.mjs';

const RES_DIR = path.join(DATA, 'resources');
const INTERVAL_FILE = path.join(RES_DIR, 'interval.txt');
const SCRIPT_FILE = path.join(RES_DIR, 'sampler.ps1');
const HISTORY_MS = 10 * 60 * 1000;
const STEP_MS = 2000;
export const DISKS = ['C:', 'D:', 'E:'];
export const C_WARN_BYTES = 5 * 1024 ** 3;
/** виды задач, которые занимают место очереди GPU, если идут мимо неё */
const BUSY_KINDS = new Set(['render', 'tts', 'music', 'videogen', 'motion', 'upscale', 'skins', 'asr', 'python']);

// ------------------------------------------------------------------ PowerShell: процессы, GPU по процессам, сеть
const PS = String.raw`
param([int]$ParentPid = 0)
$ErrorActionPreference = 'SilentlyContinue'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$T = [string][char]9
$NL = [string][char]10
$known = @{}
$iv = 2
$k = 0
function Clean([string]$s) { if ($null -eq $s) { return '' } return ($s -replace '[\t\r\n]', ' ') }
while ($true) {
  # сервер студии закрылся: замерщик выходит сам
  if ($ParentPid -gt 0 -and -not (Get-Process -Id $ParentPid -ErrorAction SilentlyContinue)) { exit }
  $t0 = [DateTime]::UtcNow
  try { $v = [int]([IO.File]::ReadAllText('__INTERVAL__').Trim()); if ($v -ge 1 -and $v -le 60) { $iv = $v } } catch { }
  $sb = [Text.StringBuilder]::new()
  [void]$sb.Append('@@S').Append($T).Append([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()).Append($NL)
  $procs = Get-Process
  $alive = @{}
  $new = New-Object System.Collections.Generic.List[int]
  foreach ($p in $procs) {
    $alive[$p.Id] = $p.ProcessName
    $cpu = $p.CPU; if ($null -eq $cpu) { $cpu = -1 }
    [void]$sb.Append('P').Append($T).Append($p.Id).Append($T).Append((Clean $p.ProcessName)).Append($T).Append([Math]::Round([double]$cpu, 2).ToString([Globalization.CultureInfo]::InvariantCulture)).Append($T).Append($p.WorkingSet64).Append($NL)
    if (-not $known.ContainsKey($p.Id) -or $known[$p.Id] -ne $p.ProcessName) { $new.Add($p.Id) }
  }
  if ($new.Count -gt 0) {
    if ($new.Count -gt 150) { $q = Get-CimInstance Win32_Process -Property ProcessId,ParentProcessId,CommandLine,CreationDate,ExecutablePath }
    else { $q = Get-CimInstance Win32_Process -Filter (($new | ForEach-Object { 'ProcessId=' + $_ }) -join ' OR ') -Property ProcessId,ParentProcessId,CommandLine,CreationDate,ExecutablePath }
    foreach ($w in $q) {
      $cd = ''; if ($w.CreationDate) { $cd = $w.CreationDate.ToUniversalTime().ToString('o') }
      [void]$sb.Append('C').Append($T).Append($w.ProcessId).Append($T).Append($w.ParentProcessId).Append($T).Append($cd).Append($T).Append((Clean $w.ExecutablePath)).Append($T).Append((Clean $w.CommandLine)).Append($NL)
    }
    foreach ($id in $new) { if ($alive.ContainsKey($id)) { $known[$id] = $alive[$id] } }
  }
  foreach ($id in @($known.Keys)) { if (-not $alive.ContainsKey($id)) { $known.Remove($id) } }
  foreach ($m in (Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -Property Name,DedicatedUsage,SharedUsage)) {
    if ($m.Name -match '^pid_(\d+)_') { [void]$sb.Append('GM').Append($T).Append($Matches[1]).Append($T).Append($m.DedicatedUsage).Append($T).Append($m.SharedUsage).Append($NL) }
  }
  if ($k % 2 -eq 0) {
    [void]$sb.Append('GE*').Append($NL)
    foreach ($e in (Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -Property Name,UtilizationPercentage -Filter 'UtilizationPercentage > 0')) {
      if ($e.Name -match '^pid_(\d+)_.*engtype_(.+)$') { [void]$sb.Append('GE').Append($T).Append($Matches[1]).Append($T).Append($Matches[2]).Append($T).Append($e.UtilizationPercentage).Append($NL) }
    }
  }
  foreach ($n in (Get-CimInstance Win32_PerfRawData_Tcpip_NetworkInterface -Property Name,BytesReceivedPersec,BytesSentPersec)) {
    [void]$sb.Append('N').Append($T).Append((Clean $n.Name)).Append($T).Append($n.BytesReceivedPersec).Append($T).Append($n.BytesSentPersec).Append($NL)
  }
  [void]$sb.Append('@@E').Append($NL)
  [Console]::Out.Write($sb.ToString())
  [Console]::Out.Flush()
  $k++
  $el = ([DateTime]::UtcNow - $t0).TotalMilliseconds
  Start-Sleep -Milliseconds ([int][Math]::Max(250, $iv * 1000 - $el))
}
`.replace('__INTERVAL__', INTERVAL_FILE.replace(/'/g, "''"));

// ------------------------------------------------------------------ понятные имена процессов
/** что за процесс: вид работы и имя для человека. heavy: тяжёлая задача (видна в «что идёт на машине») */
export function classify(p) {
  const name = String(p.name || '').toLowerCase();
  const cmd = String(p.cmd || '');
  const lc = cmd.toLowerCase();
  const exe = String(p.exe || '').toLowerCase();
  // оболочки (bash, PowerShell, cmd) несут чужие команды строкой: по ним не судим, судим по их детям
  if (/^(bash|sh|zsh|dash|pwsh|powershell|cmd|conhost|wsl|wslhost|mintty|openconsole|windowsterminal|tmux)$/.test(name)) {
    if (/-file\s+"?[^"]*download-models\.ps1/i.test(cmd)) return { kind: 'download', title: 'загрузка моделей (download-models.ps1)', heavy: true, gpu: false };
    return null;
  }
  if (/\bhf(\.exe)?["]?\s+download|huggingface-cli|hf_transfer|snapshot_download|aria2c/.test(lc)) return { kind: 'download', title: 'загрузка моделей', heavy: true, gpu: false };
  const planOf = () => { const m = /([^\\/"\s]+)[\\/]plan[^\\/"\s]*\.json/i.exec(cmd) || /([^\\/"\s]+)\.json/i.exec(cmd); return m ? m[1] : ''; };
  if (/render-blocky/.test(lc)) {
    const check = /\s--check\b/.test(lc) || /\s--sizes\b/.test(lc);
    const stills = /\s--stills\b/.test(lc);
    const what = check ? 'проверка плана' : stills ? 'кадры' : /\s--master\b/.test(lc) ? 'мастер' : /\s--final\b/.test(lc) ? 'чистовой рендер' : 'рендер';
    return { kind: 'render', title: `${what}${planOf() ? ': ' + planOf() : ''}`, heavy: true, gpu: !check };
  }
  if (/render-episode|render-stills|merge-acts|tools[\\/]cartoon\.ts/.test(lc)) return { kind: 'render', title: `рендер движка${planOf() ? ': ' + planOf() : ''}`, heavy: true, gpu: true };
  if (/cartoon-studio\.ts/.test(lc)) return { kind: 'tool', title: 'студия мультфильма движка', heavy: false };
  if ((name === 'chrome' || name === 'msedge' || name === 'chrome-headless-shell') && /--headless/.test(lc)) return { kind: 'render', title: 'Chrome без окна (рисует кадры)', heavy: true, gpu: true };
  if (/ace-?step|acestep/.test(lc)) return { kind: 'music', title: 'музыка ACE-Step', heavy: true, gpu: true };
  if (/moss.?sound|soundeffect/.test(lc)) return { kind: 'music', title: 'звуки MOSS', heavy: true, gpu: true };
  if (/whisper|qwen3?.?asr|faster_whisper|get-asr|\basr\b/.test(lc)) return { kind: 'asr', title: 'распознавание речи', heavy: true, gpu: true };
  if (/qwen.?3?.?tts|qwen_tts|make-voices|voxcpm|espeech|fish.?speech|s2.?pro|cosyvoice|\btts\b|[\\/]ai-voice[\\/]/.test(lc) && /python|uv|\.py\b/.test(lc + ' ' + name)) return { kind: 'tts', title: `озвучка${/voxcpm/.test(lc) ? ' VoxCPM' : /espeech/.test(lc) ? ' ESpeech' : /fish|s2.?pro/.test(lc) ? ' Fish' : ' Qwen3-TTS'}`, heavy: true, gpu: true };
  if (/kimodo|hy-?motion|local_infer\.py/.test(lc)) return { kind: 'motion', title: 'движения (Kimodo, HY-Motion)', heavy: true, gpu: true };
  if (/comfyui|comfy[\\/]main\.py/.test(lc)) return { kind: 'videogen', title: 'ComfyUI (Wan, видео)', heavy: true, gpu: true };
  if (/realesrgan|esrgan/.test(lc)) return { kind: 'upscale', title: 'апскейл Real-ESRGAN', heavy: true, gpu: true };
  // сама игра (лаунчер CurseForge, Mojang, .minecraft): это не наша задача, но видеокарту она занимает
  if (/^javaw?$/.test(name) && /minecraft|curseforge|mojang/.test(lc + ' ' + String(exe || '').toLowerCase())) return { kind: 'game', title: 'игра Minecraft (запущена на компьютере)', heavy: true, gpu: true };
  if (/mcskin|gepo/.test(lc) && !/^javaw?$/.test(name)) return { kind: 'skins', title: 'скины Gepo MCSkin', heavy: true, gpu: true };
  if (/^llama-(server|cli)$/.test(name) || /llama-server|llama\.cpp|koboldcpp|ollama|vllm/.test(lc + ' ' + exe)) {
    const alias = /--alias\s+"?([^"\s]+)/.exec(cmd)?.[1] || /[\\/]([^\\/]+)\.gguf/i.exec(cmd)?.[1] || '';
    return { kind: 'llm', title: `LLM${alias ? ' ' + alias : ''}`, heavy: true, gpu: true };
  }
  if (name === 'ffmpeg') return { kind: 'ffmpeg', title: 'ffmpeg (видео, звук)', heavy: true, gpu: /nvenc|cuda|h264_nvenc|hevc_nvenc/.test(lc) };
  if (/studio[\\/]bin[\\/]run\.mjs/.test(lc)) return { kind: 'wrapper', title: 'run.mjs', heavy: false };
  if (/studio[\\/]bin[\\/]gpu\.mjs/.test(lc)) return { kind: 'wrapper', title: 'очередь GPU', heavy: false };
  if (/studio[\\/]server\.mjs/.test(lc)) return { kind: 'studio', title: 'сервер студии', heavy: false };
  if (name === 'python' || name === 'pythonw' || name === 'uv') return { kind: 'python', title: `Python${/([\w-]+)\.py\b/.exec(cmd)?.[1] ? ': ' + /([\w-]+)\.py\b/.exec(cmd)[1] : ''}`, heavy: false };
  return null;
}

const APP_NAMES = {
  dwm: 'Windows (рабочий стол)', explorer: 'Проводник', msedge: 'Edge', chrome: 'Chrome', claude: 'Claude', 'mine-imator': 'Mine-imator',
  java: 'Java (Minecraft)', javaw: 'Java (Minecraft)', steam: 'Steam', steamwebhelper: 'Steam', discord: 'Discord', telegram: 'Telegram',
  'nvidia overlay': 'NVIDIA Overlay', chatgpt: 'ChatGPT', antigravity: 'Antigravity', node: 'Node.js', python: 'Python', outline: 'Outline',
  msedgewebview2: 'Edge WebView', searchhost: 'Поиск Windows', avpui: 'Kaspersky', code: 'VS Code',
};
export function friendly(p, cls) {
  if (cls) return cls.title;
  const n = String(p.name || '').toLowerCase();
  if (n === 'msedge' && /edge-profile/i.test(p.cmd || '') && /studio/i.test(p.cmd || '')) return 'окно студии';
  if (n === 'java' && /minecraft|curseforge/i.test(p.cmd || p.exe || '')) return 'Minecraft';
  return APP_NAMES[n] || p.name || `pid ${p.pid}`;
}

// ------------------------------------------------------------------ сборщик
export function createResources({ log = () => {}, clients = () => 0, pidInfo = () => new Map(), managedPids = () => new Set(), onSample = () => {} } = {}) {
  fs.mkdirSync(RES_DIR, { recursive: true });
  const st = {
    procs: new Map(),        // pid -> { pid, name, cpu, ws, ppid, cmd, exe, created }
    info: new Map(),         // pid -> { ppid, cmd, exe, created } (командные строки живут дольше одного замера)
    cpuPrev: new Map(),      // pid -> { cpu, t }
    cpuRate: new Map(),      // pid -> доля одного ядра
    gpuMem: new Map(), gpuShared: new Map(), gpuEng: new Map(),
    net: null, netPrev: null, netRate: { rx: 0, tx: 0 },
    psAt: 0, gpu: null, gpuAt: 0, osPrev: null,
    history: [], last: null, interval: 0,
  };
  const ncpu = os.cpus().length || 1;
  let stopped = false;

  // ---- PowerShell
  let ps = null, psBuf = '', block = null;
  function setInterval2(sec) {
    if (st.interval === sec) return;
    st.interval = sec;
    try { fs.writeFileSync(INTERVAL_FILE, String(sec)); } catch { /* */ }
  }
  function startPs() {
    if (stopped) return;
    try { fs.writeFileSync(SCRIPT_FILE, '\uFEFF' + PS.replace(/\r?\n/g, '\r\n')); } catch (e) { log(`ресурсы: не записан ${SCRIPT_FILE}: ${e.message}`); }
    setInterval2(clients() > 0 ? 2 : 6);
    const exe = path.join(process.env.SystemRoot || 'C:\\Windows', 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe');
    ps = spawn(fs.existsSync(exe) ? exe : 'powershell.exe', ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', SCRIPT_FILE, '-ParentPid', String(process.pid)], { windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] });
    ps.stdout.setEncoding('utf8');
    ps.stdout.on('data', (chunk) => {
      psBuf += chunk;
      let nl;
      while ((nl = psBuf.indexOf('\n')) >= 0) { const line = psBuf.slice(0, nl).replace(/\r$/, ''); psBuf = psBuf.slice(nl + 1); onPsLine(line); }
    });
    ps.stderr.on('data', () => {});
    ps.on('exit', (code) => { ps = null; if (!stopped) { log(`ресурсы: PowerShell вышел (${code}), перезапуск через 10 с`); setTimeout(startPs, 10000).unref(); } });
    ps.on('error', (e) => log(`ресурсы: PowerShell не запустился: ${e.message}`));
  }
  function onPsLine(line) {
    if (line.startsWith('@@S')) { block = { t: Number(line.split('\t')[1]) || Date.now(), P: [], C: [], GM: [], GE: null, N: [] }; return; }
    if (!block) return;
    if (line === '@@E') { applyBlock(block); block = null; return; }
    if (line === 'GE*') { block.GE = []; return; }
    const parts = line.split('\t');
    const tag = parts[0];
    if (tag === 'P') block.P.push(parts);
    else if (tag === 'C') block.C.push(parts);
    else if (tag === 'GM') block.GM.push(parts);
    else if (tag === 'GE' && block.GE) block.GE.push(parts);
    else if (tag === 'N') block.N.push(parts);
  }
  function applyBlock(b) {
    const t = b.t;
    for (const c of b.C) {
      const [, pid, ppid, created, exe, ...cmd] = c;
      st.info.set(Number(pid), { ppid: Number(ppid) || 0, created: created || null, exe: exe || '', cmd: cmd.join(' ') });
    }
    const procs = new Map();
    for (const p of b.P) {
      const pid = Number(p[1]), cpu = Number(p[3]), ws = Number(p[4]) || 0;
      const inf = st.info.get(pid) || {};
      procs.set(pid, { pid, name: p[2], cpu, ws, ...inf });
      if (cpu >= 0) {
        const prev = st.cpuPrev.get(pid);
        if (prev && t > prev.t) st.cpuRate.set(pid, Math.max(0, (cpu - prev.cpu) / ((t - prev.t) / 1000)));
        st.cpuPrev.set(pid, { cpu, t });
      }
    }
    for (const pid of [...st.cpuPrev.keys()]) if (!procs.has(pid)) { st.cpuPrev.delete(pid); st.cpuRate.delete(pid); st.info.delete(pid); }
    st.procs = procs;
    st.gpuMem = new Map(); st.gpuShared = new Map();
    for (const g of b.GM) { const pid = Number(g[1]); st.gpuMem.set(pid, (st.gpuMem.get(pid) || 0) + (Number(g[2]) || 0)); st.gpuShared.set(pid, (st.gpuShared.get(pid) || 0) + (Number(g[3]) || 0)); }
    if (b.GE) {
      const eng = new Map();
      for (const g of b.GE) { const pid = Number(g[1]), v = Number(g[3]) || 0; const cur = eng.get(pid) || { max: 0, by: {} }; cur.by[g[2]] = (cur.by[g[2]] || 0) + v; cur.max = Math.max(cur.max, cur.by[g[2]]); eng.set(pid, cur); }
      st.gpuEng = eng;
    }
    let rx = 0, tx = 0;
    for (const n of b.N) { rx += Number(n[2]) || 0; tx += Number(n[3]) || 0; }
    if (b.N.length) {
      if (st.netPrev && t > st.netPrev.t && rx >= st.netPrev.rx && tx >= st.netPrev.tx) st.netRate = { rx: (rx - st.netPrev.rx) / ((t - st.netPrev.t) / 1000), tx: (tx - st.netPrev.tx) / ((t - st.netPrev.t) / 1000) };
      st.netPrev = { rx, tx, t };
    }
    st.psAt = t;
  }

  // ---- nvidia-smi
  let smi = null, smiBuf = '';
  const SMI_FIELDS = ['name', 'utilization.gpu', 'utilization.memory', 'memory.used', 'memory.total', 'temperature.gpu', 'power.draw', 'power.limit', 'fan.speed', 'clocks.sm', 'pstate'];
  function startSmi() {
    if (stopped) return;
    smi = spawn('nvidia-smi', [`--query-gpu=${SMI_FIELDS.join(',')}`, '--format=csv,noheader,nounits', '-lms', String(STEP_MS)], { windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] });
    smi.stdout.setEncoding('utf8');
    smi.stdout.on('data', (chunk) => {
      smiBuf += chunk;
      let nl;
      while ((nl = smiBuf.indexOf('\n')) >= 0) { const line = smiBuf.slice(0, nl).trim(); smiBuf = smiBuf.slice(nl + 1); if (line) onSmi(line); }
    });
    smi.stderr.on('data', () => {});
    smi.on('error', (e) => { smi = null; log(`ресурсы: nvidia-smi не запустился: ${e.message}`); });
    smi.on('exit', () => { smi = null; if (!stopped) setTimeout(startSmi, 15000).unref(); });
  }
  function onSmi(line) {
    const v = line.split(',').map((x) => x.trim());
    if (v.length < SMI_FIELDS.length) return;
    const n = (x) => { const y = Number(x); return Number.isFinite(y) ? y : null; };
    st.gpu = { name: v[0], util: n(v[1]), memUtil: n(v[2]), used: n(v[3]) != null ? n(v[3]) * 1048576 : null, total: n(v[4]) != null ? n(v[4]) * 1048576 : null, temp: n(v[5]), power: n(v[6]), powerLimit: n(v[7]), fan: n(v[8]), clock: n(v[9]), pstate: v[10] };
    st.gpuAt = Date.now();
  }

  // ---- процессор, память, диски (Node)
  function cpuNow() {
    const cs = os.cpus();
    let idle = 0, total = 0;
    for (const c of cs) { const tm = c.times; idle += tm.idle; total += tm.user + tm.nice + tm.sys + tm.idle + tm.irq; }
    const prev = st.osPrev; st.osPrev = { idle, total };
    if (!prev || total <= prev.total) return null;
    return Math.max(0, Math.min(100, 100 * (1 - (idle - prev.idle) / (total - prev.total))));
  }
  function disks() {
    return DISKS.map((d) => {
      try { const s = fs.statfsSync(d + '\\'); return { drive: d, free: s.bavail * s.bsize, total: s.blocks * s.bsize }; } catch { return { drive: d, missing: true }; }
    });
  }

  // ---- задачи: дерево процессов, тяжёлые корни, ресурсы поддеревьев
  function jobsNow() {
    const procs = st.procs;
    const kids = new Map();
    for (const p of procs.values()) { if (!p.ppid || !procs.has(p.ppid) || p.ppid === p.pid) continue; if (!kids.has(p.ppid)) kids.set(p.ppid, []); kids.get(p.ppid).push(p.pid); }
    const ai = readJson(path.join(DATA, 'ai-server.json'), null);
    const cls = new Map();
    for (const p of procs.values()) {
      let c = classify(p);
      if (ai?.pid && p.pid === Number(ai.pid)) c = { kind: 'llm', title: `LLM ${ai.id || ''}`.trim(), heavy: true, gpu: true, viaStudio: true };
      if (!c && (st.gpuMem.get(p.pid) || 0) > 1.5 * 1024 ** 3 && /python|node/i.test(p.name)) c = { kind: 'python', title: `${p.name}: много видеопамяти`, heavy: true, gpu: true };
      if (c) cls.set(p.pid, c);
    }
    const ancestors = (pid) => { const out = []; let cur = procs.get(pid)?.ppid; const seen = new Set([pid]); while (cur && procs.has(cur) && !seen.has(cur)) { out.push(cur); seen.add(cur); cur = procs.get(cur).ppid; } return out; };
    const subtree = (pid) => { const out = [pid]; for (let i = 0; i < out.length; i++) for (const k of kids.get(out[i]) || []) if (!out.includes(k)) out.push(k); return out; };
    const info = pidInfo();
    const managed = managedPids();
    const jobs = [];
    for (const [pid, c] of cls) {
      if (!c.heavy) continue;
      const anc = ancestors(pid);
      if (anc.some((a) => cls.get(a)?.heavy)) continue;   // часть задачи выше по дереву
      const tree = subtree(pid);
      const p = procs.get(pid);
      let cpu = 0, ws = 0, vram = 0, gutil = 0, gpuUse = c.gpu;
      const kinds = new Set([c.kind]);
      for (const k of tree) {
        const q = procs.get(k); if (!q) continue;
        cpu += st.cpuRate.get(k) || 0; ws += q.ws || 0; vram += st.gpuMem.get(k) || 0; gutil = Math.max(gutil, st.gpuEng.get(k)?.max || 0);
        const kc = cls.get(k); if (kc?.heavy) kinds.add(kc.kind);
      }
      // сессия: из события run.mjs/gpu.mjs с этим номером процесса выше по дереву, или --session в командной строке предка
      let who = null;
      for (const a of [pid, ...anc]) { const x = info.get(a); if (x) { who = x; break; } }
      if (!who) for (const a of anc) { const m = /--session\s+(?:"([^"]+)"|(\S+))/.exec(procs.get(a)?.cmd || ''); if (m) { who = { session: m[1] || m[2] }; break; } }
      const inQueue = [pid, ...anc].some((a) => managed.has(a));
      // занята ли видеокарта: по виду задачи или по замеру (видеопамять, загрузка движков GPU)
      if (vram > 256 * 1048576 || gutil >= 5) gpuUse = true;
      const busyGpu = !inQueue && BUSY_KINDS.has(c.kind) && (c.kind === 'render' ? c.gpu : (vram > 512 * 1048576 || gutil >= 10));
      jobs.push({
        pid, kind: c.kind, title: c.title, kinds: [...kinds], gpu: !!gpuUse, name: p.name, cmd: (p.cmd || '').slice(0, 400), started: p.created || null,
        cpu: Math.round((cpu / ncpu) * 1000) / 10, cpuCores: Math.round(cpu * 10) / 10, ram: ws, vram, gpuUtil: gutil, procs: tree.length,
        session: who?.session || null, stage: who?.stage || null, scene: who?.scene || null, run: who?.run || null, inQueue, busyGpu, viaStudio: !!c.viaStudio,
      });
    }
    jobs.sort((a, b) => (b.gpu - a.gpu) || (b.vram - a.vram) || (b.cpu - a.cpu));
    return jobs;
  }
  function gpuProcs() {
    const out = [];
    for (const [pid, bytes] of st.gpuMem) {
      const p = st.procs.get(pid);
      const util = st.gpuEng.get(pid)?.max || 0;
      // рабочий стол Windows (dwm) счётчик показывает больше всей видеопамяти: в списке он только путает
      if (!p || p.name === 'dwm' || (bytes < 64 * 1048576 && util < 1)) continue;
      const c = classify(p);
      out.push({ pid, name: p.name, title: friendly(p, c), kind: c?.kind || 'app', vram: bytes, util, cmd: (p.cmd || '').slice(0, 300) });
    }
    return out.sort((a, b) => b.vram - a.vram).slice(0, 14);
  }
  function topCpu() {
    const out = [];
    for (const [pid, rate] of st.cpuRate) {
      if (rate < 0.05) continue;
      const p = st.procs.get(pid); if (!p || p.name === 'Idle') continue;
      out.push({ pid, name: p.name, title: friendly(p, classify(p)), cpu: Math.round((rate / ncpu) * 1000) / 10, ram: p.ws });
    }
    return out.sort((a, b) => b.cpu - a.cpu).slice(0, 8);
  }

  function sample() {
    const now = Date.now();
    setInterval2(clients() > 0 ? 2 : 6);
    const cpu = cpuNow();
    const total = os.totalmem(), free = os.freemem();
    const gpu = st.gpu && now - st.gpuAt < 15000 ? st.gpu : null;
    const ds = disks();
    const procsFresh = now - st.psAt < 30000;
    const s = {
      t: new Date(now).toISOString(),
      cpu: cpu != null ? Math.round(cpu * 10) / 10 : null, cores: ncpu,
      ram: { used: total - free, total },
      gpu, disks: ds,
      net: procsFresh ? { rx: Math.round(st.netRate.rx), tx: Math.round(st.netRate.tx) } : null,
      warnings: [],
      procsAt: st.psAt ? new Date(st.psAt).toISOString() : null,
      jobs: procsFresh ? jobsNow() : [], gpuProcs: procsFresh ? gpuProcs() : [], topCpu: procsFresh ? topCpu() : [],
    };
    const c = ds.find((d) => d.drive === 'C:');
    if (c && !c.missing && c.free < C_WARN_BYTES) s.warnings.push({ kind: 'disk', drive: 'C:', text: `на диске C: свободно ${(c.free / 1024 ** 3).toFixed(1)} ГБ (меньше 5 ГБ)` });
    for (const d of ds) if (!d.missing && d.drive !== 'C:' && d.free < 20 * 1024 ** 3) s.warnings.push({ kind: 'disk', drive: d.drive, text: `на диске ${d.drive} свободно ${(d.free / 1024 ** 3).toFixed(1)} ГБ` });
    if (gpu?.used != null && gpu.total && gpu.used / gpu.total > 0.92) s.warnings.push({ kind: 'vram', text: `видеопамять почти вся занята: ${(gpu.used / 1024 ** 3).toFixed(1)} из ${(gpu.total / 1024 ** 3).toFixed(1)} ГБ` });
    if (gpu?.temp != null && gpu.temp >= 83) s.warnings.push({ kind: 'temp', text: `видеокарта горячая: ${gpu.temp} °C` });
    if (total && (total - free) / total > 0.92) s.warnings.push({ kind: 'ram', text: `оперативная память почти вся занята` });
    st.last = s;
    st.history.push({ t: now, cpu: s.cpu, ram: s.ram.used, gpu: gpu?.util ?? null, vram: gpu?.used ?? null, temp: gpu?.temp ?? null, power: gpu?.power ?? null, rx: s.net?.rx ?? null, tx: s.net?.tx ?? null });
    while (st.history.length && now - st.history[0].t > HISTORY_MS) st.history.shift();
    onSample(s);
  }

  startSmi();
  startPs();
  const timer = setInterval(sample, STEP_MS);
  timer.unref();
  setTimeout(sample, 1200).unref();

  return {
    latest: () => st.last,
    history: () => st.history,
    snapshot: () => ({ latest: st.last, history: st.history, stepMs: STEP_MS, historyMs: HISTORY_MS, ramTotal: os.totalmem(), vramTotal: st.gpu?.total ?? null }),
    stop() { stopped = true; clearInterval(timer); try { ps?.kill(); } catch { /* */ } try { smi?.kill(); } catch { /* */ } },
  };
}
