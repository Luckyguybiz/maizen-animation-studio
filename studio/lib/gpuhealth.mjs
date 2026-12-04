// Здоровье видеокарты для регулятора мест очереди (server.mjs, governor). Координатор 03.12.2026: ночью ролик 10 шёл
// в Blender одним процессом, а регулятор поднял места до 2 и 3. Видеокарта к тому времени уже падала: в 06:29 шквал
// nvlddmkm 153 (сброс драйвера, TDR), WHEA 17 (исправленная ошибка PCIe на порту видеокарты), синий экран. В 08:26
// снова WHEA 17 и «GPU is lost». nvidia-smi при этом не отвечал, и регулятор считал молчание «спокойно».
// Теперь три правила:
//  - nvidia-smi молчит: видеокарты нет, место одно и не прибавляется;
//  - ночью (STUDIO_GPU_NIGHT, по умолчанию 23-10) потолок 1 место: ночной рендер идёт один;
//  - в журнале System за последние SICK_H часов есть nvlddmkm 153 или WHEA-Logger 17: потолок 1 место.
import { execFile } from 'node:child_process';
import { slotCap } from './gpuq.mjs';

export const SICK_H = Math.max(1, Number(process.env.STUDIO_GPU_SICK_HOURS) || 6);
const EVERY_MS = 5 * 60000;
let sick = { at: 0, events: [] };

/** часы ночи «23-10»: [начало, конец) по местному времени */
export function nightHours() {
  const m = /^(\d{1,2})-(\d{1,2})$/.exec(String(process.env.STUDIO_GPU_NIGHT || '23-10'));
  return m ? [Number(m[1]) % 24, Number(m[2]) % 24] : [23, 10];
}
export function isNight(d = new Date()) {
  const [a, b] = nightHours(), h = d.getHours();
  return a === b ? false : a < b ? h >= a && h < b : h >= a || h < b;
}

/** свежие сбои видеокарты из журнала System (кэш на 5 минут): [{ at, what }] */
export function gpuFaults() {
  if (Date.now() - sick.at < EVERY_MS) return Promise.resolve(sick.events);
  const q = `*[System[((Provider[@Name='nvlddmkm'] and EventID=153) or (Provider[@Name='Microsoft-Windows-WHEA-Logger'] and EventID=17)) and TimeCreated[timediff(@SystemTime) <= ${SICK_H * 3600000}]]]`;
  return new Promise((res) => execFile('wevtutil', ['qe', 'System', `/q:${q}`, '/c:20', '/rd:true', '/f:xml'], { windowsHide: true, timeout: 15000, maxBuffer: 4 << 20 }, (e, out) => {
    const events = [];
    if (!e) {
      for (const ev of String(out).split('<Event ').slice(1)) {
        const at = /SystemTime='([^']+)'/.exec(ev)?.[1], p = /Provider Name='([^']+)'/.exec(ev)?.[1], id = /<EventID[^>]*>(\d+)</.exec(ev)?.[1];
        if (at) events.push({ at, what: `${p === 'nvlddmkm' ? 'nvlddmkm' : 'WHEA'} ${id}` });
      }
    }
    sick = { at: Date.now(), events };   // журнал не прочитался: сбоев не видно, остальные правила держат
    res(events);
  }));
}

/** потолок мест сейчас и почему: { max, why } (why пусто, когда потолок обычный) */
export async function slotCeiling(gpu, normalMax) {
  const cap = slotCap();
  if (cap < normalMax) {
    const r = await slotCeiling(gpu, cap);
    return r.why ? r : { max: cap, why: `потолок мест ${cap} (studio/machine.json, gpu.maxSlots)` };
  }
  if (!gpu) return { max: 1, why: 'nvidia-smi не отвечает: видеокарты нет' };
  const f = await gpuFaults();
  if (f.length) return { max: 1, why: `сбои видеокарты за ${SICK_H} ч: ${f.length} (последний ${f[0].what} в ${new Date(f[0].at).toLocaleTimeString('ru-RU')})` };
  if (isNight()) return { max: 1, why: `ночь (${nightHours().join('-')}): ночной рендер идёт один` };
  return { max: normalMax, why: '' };
}
