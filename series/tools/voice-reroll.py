"""Хриплые дубли одного голоса: найти замером и перезаказать, оставив самый чистый дубль из нескольких.

    python series/tools/voice-reroll.py --voice jj --dry              # только замер и список, сервис не вызывается
    python series/tools/voice-reroll.py --voice jj --why "почему перезаказ" [--below 7] [--takes 1] [--limit N] [--approved "слова владельца"]

Зачем (25.11.2026): замер всех реплик фильма показал, что у JJ 90 реплик из 199 грубее порога 7 дБ, у сестры 12 из 115,
у Майки 11 из 138. Голос один, дубли разные: чистые 12-21 дБ, хриплые 2-3 дБ. voice-eleven.py из трёх дублей берёт
самый быстрый, чистоту он не смотрит.

Что делает без --dry: для каждой реплики голоса с чистотой тона ниже --below заказывает --takes новых дублей тем же
голосом, той же моделью и с теми же настройками (скорость 1.0, правило владельца C2), меряет каждый и берёт самый чистый,
если он чище старого не меньше чем на 3 дБ, не лепет и не длиннее старого больше чем на 30%. Старый дубль уходит в
E:/ai-voice/work/ep1/takes/_before-reroll, новый встаёт на его место, takes.json получает новые длину и время букв.
После этого фильм надо собрать заново (python series/tools/film.py): длина реплик меняется.

Запускать только с согласия владельца: это тратит символы его аккаунта (около длины текста реплики на каждый дубль).
Заказ идёт через ворота студии (studio/tools/eleven_gate.py, voice-eleven.tts): перезаказ это повторный дубль, поэтому
без --why "причина" не запускается; лимиты studio/budget.json, отказ ворот останавливает проход. По умолчанию один новый
дубль на реплику (правило владельца о бюджете 25.11.2026), больше только --takes N.
Ключ берётся из окружения (ELEVENLABS_API_KEY), нигде не пишется. Нужен numpy (python из E:/ai-voice/.venv или hf-env).

Чистота тона: отношение гармоник к шуму (HNR) по автокорреляции громких кадров, медиана по реплике. Оценка грубая,
но хриплые и чистые дубли она разводит уверенно (2-3 дБ против 12-21).
"""
import base64
import importlib.util
import json
import os
import re
import shutil
import sys
import time
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('voice_eleven', os.path.join(HERE, 'voice-eleven.py'))
VE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(VE)
BACKUP = VE.TAKES + '/_before-reroll'
REPORT = os.path.join(VE.VOICE, 'reroll-report.json')


def load_wav(f):
    with wave.open(f) as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(n)
    if sw != 2:
        return None, sr
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x, sr


def hnr(x, sr):
    """медиана отношения гармоник к шуму по громким кадрам, дБ; None, если реплика слишком короткая"""
    n, hop = 2048, 512
    if x is None or len(x) < n * 2:
        return None
    win = np.hanning(n)
    wa = np.correlate(win, win, 'full')[n - 1:]
    wa = wa / wa[0]
    frames = np.array([x[i:i + n] * win for i in range(0, len(x) - n, hop)])
    rms = np.sqrt((frames ** 2).mean(axis=1))
    loud = rms > 0.25 * rms.max()
    lo, hi = int(sr / 600), int(sr / 90)
    vals = []
    for fr in frames[loud]:
        ac = np.fft.irfft(np.abs(np.fft.rfft(fr, 2 * n)) ** 2)[:n]
        r = ac / (ac[0] + 1e-12) / (wa + 1e-12)
        p = r[lo:hi].max()
        if 0.3 < p < 0.999:
            vals.append(10 * np.log10(p / (1 - p)))
    return float(np.median(vals)) if len(vals) >= 5 else None


def pcm_hnr(pcm):
    return hnr(np.frombuffer(pcm, dtype=np.int16).astype(np.float64) / 32768, VE.RATE)


def texts(takes):
    """ключ дубля -> текст реплики: по плану фильма (render/film.json, иначе film-draft.json), то есть ровно те дубли,
    что звучат в фильме; у реплики в плане записан файл дубля, по файлу находится ключ в takes.json"""
    render = os.path.join(os.path.dirname(VE.VOICE), 'render')
    plan = next((p for p in (os.path.join(render, 'film.json'), os.path.join(render, 'film-draft.json')) if os.path.exists(p)), None)
    if not plan:
        sys.exit('нет плана фильма: series/episode1/render/film.json')
    key_of = {os.path.normcase(os.path.normpath(t['file'])): k for k, t in takes.items() if t.get('file')}
    out = {}
    for line in json.load(open(plan, encoding='utf-8')).get('lines', []):
        k = key_of.get(os.path.normcase(os.path.normpath(line['voice']))) if line.get('voice') else None
        if k and line.get('text'):
            out[k] = line['text']
    return out


def main():
    a = sys.argv[1:]
    voice = a[a.index('--voice') + 1] if '--voice' in a else 'jj'
    below = float(a[a.index('--below') + 1]) if '--below' in a else 7.0
    n_takes = int(a[a.index('--takes') + 1]) if '--takes' in a else 1
    limit = int(a[a.index('--limit') + 1]) if '--limit' in a else None
    seed0 = int(a[a.index('--seed') + 1]) if '--seed' in a else 1009   # второй проход: другое число, иначе придут те же дубли
    dry = '--dry' in a
    voice_id = VE.VOICES.get(voice)
    if not voice_id:
        sys.exit(f'у голоса {voice} нет голоса сервиса в voice-eleven.py (VOICES)')
    takes_file = os.path.join(VE.VOICE, 'takes.json')
    takes = json.load(open(takes_file, encoding='utf-8'))
    text_of = texts(takes)
    rows = []
    for key, t in takes.items():
        if t.get('voice_id') != voice_id or key not in text_of or not os.path.exists(t['file']):
            continue
        x, sr = load_wav(t['file'])
        h = hnr(x, sr)
        if h is not None:
            rows.append((h, key, t, text_of[key]))
    rows.sort(key=lambda r: r[0])
    rough = [r for r in rows if r[0] < below]
    if limit:
        rough = rough[:limit]
    chars = sum(len(r[3]) for r in rough) * n_takes
    VE.log(f'голос {voice}: измерено дублей {len(rows)}, медиана {np.median([r[0] for r in rows]):.1f} дБ, грубее {below:g} дБ: {len([r for r in rows if r[0] < below])}'
           f'{f" (беру первые {limit})" if limit else ""}; на перезаказ по {n_takes} дубля уйдёт около {chars} символов')
    for h, key, t, text in rough[:12]:
        VE.log(f'  {h:5.1f} дБ  {t["seconds"]:.1f} с  {text[:60]}')
    if dry:
        VE.log('проба: сервис не вызывался, файлы не тронуты')
        return
    if '--why' not in a:
        sys.exit('перезаказ это повторный дубль: нужна причина --why "..." (ворота студии, правило владельца о бюджете)')
    VE.open_gate('episode1', 'voice-reroll', approved=a[a.index('--approved') + 1] if '--approved' in a else None,
                 reroll=a[a.index('--why') + 1])
    os.makedirs(BACKUP, exist_ok=True)
    settings = VE.settings_of(voice_id)
    try:
        earlier = json.load(open(REPORT, encoding='utf-8'))   # отчёт копится по проходам
    except (OSError, ValueError):
        earlier = []
    report, better = [], 0
    for i, (h_old, key, t, text) in enumerate(rough):
        best = None
        n_words = max(1, len(VE.words(text)))
        for k in range(n_takes):
            try:
                r = VE.tts(voice_id, {'text': text, 'model_id': VE.MODEL, 'voice_settings': settings, 'seed': seed0 + 211 * k + i}, key)
            except VE.Refused as e:
                VE.log(f'ворота не пустили заказ, проход остановлен: {e}')
                json.dump(takes, open(takes_file, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
                json.dump(earlier + report, open(REPORT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
                sys.exit(4)
            except Exception as e:  # noqa: BLE001
                VE.log(f'  ошибка заказа «{text[:30]}»: {str(e)[:120]}')
                continue
            pcm = base64.b64decode(r['audio_base64'])
            al = r.get('alignment') or r.get('normalized_alignment')
            pcm, al, sec = VE.trim(pcm, al)
            h_new = pcm_hnr(pcm)
            ok = h_new is not None and sec < 0.9 + 0.75 * n_words and sec <= t['seconds'] * 1.3
            if ok and (best is None or h_new > best[0]):
                best = (h_new, pcm, al, sec)
        rec = {'key': key, 'text': text, 'old': round(h_old, 1), 'old_seconds': t['seconds']}
        if best and best[0] >= h_old + 3:
            old_file = t['file']
            kept = os.path.join(BACKUP, os.path.basename(old_file))
            if not os.path.exists(kept):   # в запасе лежит самый первый дубль, второй проход его не затирает
                shutil.copy2(old_file, kept)
            VE.write_wav(old_file, best[1])
            takes[key] = {**t, 'seconds': round(best[3], 3), 'alignment': best[2], 'model': VE.MODEL, 'voice_id': voice_id,
                          'rerolled': {'when': time.strftime('%Y-%m-%d %H:%M'), 'from_hnr': round(h_old, 1), 'to_hnr': round(best[0], 1)}}
            rec.update(new=round(best[0], 1), new_seconds=round(best[3], 3), replaced=True)
            better += 1
        else:
            rec.update(new=round(best[0], 1) if best else None, replaced=False)
        report.append(rec)
        if (i + 1) % 10 == 0 or i + 1 == len(rough):
            json.dump(takes, open(takes_file, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            json.dump(earlier + report, open(REPORT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            VE.log(f'{i + 1}/{len(rough)}: заменено {better}')
    VE.log(f'готово: реплик {len(rough)}, заменено чистым дублем {better}, без замены {len(rough) - better}; отчёт {REPORT}')
    VE.log('дальше: python series/tools/film.py (длина реплик изменилась), проверка и новый черновик')


if __name__ == '__main__':
    main()
