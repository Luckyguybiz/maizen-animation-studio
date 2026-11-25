// Окна консоли (заметка владельца 26.11.2026: «на главном экране постоянно всплывают чёрные окна»).
//
// Откуда окно. Фоновые процессы студии (сервер, сторож моделей, сторож проброса, финальный рендер) запускаются
// оторванными от консоли (detached: true). Консольная программа (ffprobe, ffmpeg, python, node, taskkill, ssh),
// которую такой процесс запускает без { windowsHide: true }, получает НОВОЕ окно консоли, и Windows показывает его
// поверх всего (окно Windows Terminal). 26.11.2026 сторож моделей раз в 35 секунд спрашивал у ffprobe длину каждого
// ролика: 10-15 окон за проход.
//
// Замер ловушкой studio/tools/console-watch.py (сколько окон открывает один запуск):
//   оторванный node -> программа без windowsHide (stdio любой)                 1 окно
//   оторванный node -> программа с windowsHide                                0
//   оторванный node -> python или node с windowsHide -> их программы без него 0 (скрытая консоль наследуется)
//   сессия Claude (Bash или PowerShell) -> node -> программа без windowsHide  0
// Значит правило одно: КАЖДЫЙ запуск из Node прячет окно, потому что тот же код завтра позовут из фонового процесса.
// Python отдельной правки не требует, пока его самого запускают спрятанным (все запуски студии такие).
// Окно, которое должно быть видно (окно самой студии), помечается явно: windowsHide: false.
//
// Этот файл ищет запуски без windowsHide. Зовут: studio/tools/nowindow-check.mjs (все инструменты, код 3) и
// studio/bin/roles.mjs check (файлы, которые сессия собирается коммитить).
import fs from 'node:fs';

const JS_CALL = /(?<![.\w$])(?:(?:child_process|cp)\.)?(spawn|spawnSync|execFile|execFileSync|execSync|exec|fork)\s*\(/g;

/** the text of a call from its opening bracket to the matching closing one (strings and template literals skipped) */
function callText(src, open) {
  let depth = 0, q = null;
  for (let i = open; i < src.length; i++) {
    const c = src[i];
    if (q) {
      if (c === '\\') { i++; continue; }
      if (c === q) q = null;
      continue;
    }
    if (c === '"' || c === "'" || c === '`') { q = c; continue; }
    if (c === '(' || c === '[' || c === '{') depth++;
    else if (c === ')' || c === ']' || c === '}') { depth--; if (depth === 0) return src.slice(open, i + 1); }
  }
  return src.slice(open, open + 2000);
}
const lineOf = (src, at) => src.slice(0, at).split('\n').length;
/** code without the comments of whole lines: a call named in a comment is not a call */
const noLineComments = (src) => src.split('\n').map((l) => (l.trimStart().startsWith('//') ? '' : l)).join('\n');

/** spawns of a Node file that do not say what to do with the console window: [{ line, what }] */
export function windowIssues(file, text = null) {
  if (!/\.(mjs|cjs|js|ts)$/.test(file)) return [];
  let src;
  try { src = text ?? fs.readFileSync(file, 'utf8'); } catch { return []; }
  if (!/child_process/.test(src)) return [];
  const code = noLineComments(src), out = [];
  for (const m of code.matchAll(JS_CALL)) {
    const call = callText(code, m.index + m[0].length - 1);
    // (options handed over as a variable are looked up by name: `spawn(cmd, args, opts)` with `const opts = { ... windowsHide ... }`)
    const named = [...call.matchAll(/[,(]\s*([A-Za-z_$][\w$]*)\s*\)$/g)].map((x) => x[1]);
    const viaName = named.some((n) => new RegExp(`\\b${n.replace(/\$/g, '\\$')}\\b[^;]{0,400}windowsHide`).test(code));
    if (!/windowsHide/.test(call) && !viaName) out.push({ line: lineOf(code, m.index), what: `${m[1]}(...) без windowsHide: true` });
  }
  return out;
}
