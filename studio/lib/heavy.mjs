// Тяжёлая команда студии идёт только через очередь (studio/bin/gpu.mjs, одно место): одна тяжёлая задача на машину
// (решение координатора 26.11.2026 после двух резких отключений компьютера под пиковой нагрузкой). Команда, запущенная
// мимо очереди, сама встаёт в неё и повторяет себя внутри билета; там она получает ограничение нагрузки
// (studio/machine.json: часть ядер, пониженный приоритет).
//   if (viaQueue({ label: 'сверка планов на движке' })) await new Promise(() => {});   // первой строкой работы
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const GPU = path.join(path.dirname(path.dirname(fileURLToPath(import.meta.url))), 'bin', 'gpu.mjs');
/** Уже внутри билета очереди: false, работай. Иначе ставит эту же команду в очередь и возвращает true (процесс выйдет с
 *  кодом задачи, когда она кончится): вызывающий дальше ничего не делает. MAIZEN_NO_QUEUE=1 отключает (только для
 *  проверок самой очереди). */
export function viaQueue({ label, stage = 'check', scene, session, maxWait, weight } = {}) {
  if (process.env.MAIZEN_GPU_TICKET || process.env.MAIZEN_NO_QUEUE === '1') return false;
  const args = [GPU, 'run', '--label', String(label || path.basename(process.argv[1])).slice(0, 120), '--stage', stage, '--no-progress'];
  if (scene) args.push('--scene', scene);
  if (session || process.env.MAIZEN_SESSION) args.push('--session', session || process.env.MAIZEN_SESSION);
  if (maxWait) args.push('--max-wait', String(maxWait));
  // (weight: сколько мест очереди занять; больше числа мест значит «вся машина»: задача идёт только когда не идёт ни одна
  // другая, и пока она идёт, другие не стартуют)
  if (weight) args.push('--weight', String(weight));
  args.push('--', process.execPath, ...process.execArgv, process.argv[1], ...process.argv.slice(2));
  const child = spawn(process.execPath, args, { stdio: 'inherit', windowsHide: true });
  child.on('close', (code) => process.exit(code ?? 1));
  child.on('error', () => process.exit(127));
  return true;
}
