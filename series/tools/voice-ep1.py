"""The voices of episode 1, all local: Qwen3-TTS (Apache 2.0) for the heroes, the game's own villager sounds for the
villagers, Qwen3-ASR to check that a take says its line (a bad take is spoken again), Qwen3-ForcedAligner for the time
of every word (the mouth moves by the words, a shot lasts as long as its take). Our own designed voices, nobody's voice
cloned: each hero's voice is designed once from a description (VoiceDesign), then every line is spoken by the Base
model in the voice of that sample, so the voice stays the same from line to line.

    E:\\ai-voice\\.venv\\Scripts\\python.exe series/tools/voice-ep1.py [--design] [--limit N] [--wanted FILE]

Reads series/episode1/voice/wanted.json (stagekit.mjs) and series/episode1/voice/extra.json (lines of the hand-made
scenes), writes E:/ai-voice/work/ep1/takes/<key>.wav and series/episode1/voice/takes.json {key: {file, seconds,
alignment}} that stagekit.mjs reads.
"""
import difflib
import json
import os
import random
import re
import subprocess
import sys
import time

os.environ.setdefault('HF_HOME', r'E:\ai-voice\cache\hf')
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.dirname(HERE)
VOICE = os.path.join(SERIES, 'episode1', 'voice')
WORK = 'E:/ai-voice/work/ep1'
TAKES = f'{WORK}/takes'
REF = f'{WORK}/ref'
SND = os.path.join(SERIES, 'sounds').replace('\\', '/')
LANG = 'English'

# our own voices in the style of the genre; JJ from the owner's choice of 24.11 (variant D was "almost like him"),
# the sister variant A (the owner: «вот это более гуд вроде»)
HEROES = {
    'jj': {
        'design': 'A 10-year-old boy with a gentle, high and warm voice, a bit shy and easily scared, but cheerful when happy, a kids animation character.',
        'sample': "Whoa, Mikey, did you see that?! Come on, we have to go right now, hurry!",
    },
    'mikey': {
        'design': 'A goofy cartoon boy, about 10, with a very high, squeaky and slightly nasal voice, silly and bouncy, giggly, the funny sidekick of a kids cartoon.',
        'sample': "Hey JJ! Don't worry, buddy, I've got this! Haha, nobody messes with my best friend!",
    },
    'sister': {
        'design': 'A teenage girl, about 14, with a sweet, high and girly voice that turns sly and teasing, a playful little villain with a giggle.',
        'sample': "Hehehe... hello there. Did you really think you could stop me? Tonight, everything changes!",
    },
}


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def load_json(p, d):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d


def design():
    from qwen_tts import Qwen3TTSModel
    os.makedirs(REF, exist_ok=True)
    m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa')
    for hero, h in HEROES.items():
        torch.manual_seed(7)
        wavs, sr = m.generate_voice_design(text=h['sample'], language=LANG, instruct=h['design'])
        sf.write(f'{REF}/{hero}.wav', wavs[0], sr)
        log('voice', hero, f'{len(wavs[0]) / sr:.1f} s')
    del m
    torch.cuda.empty_cache()


def norm(s):
    return re.sub(r'[^a-z ]', '', s.lower().replace('-', ' ')).split()


def similar(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def villager(text, key):
    """a villager speaks the game's own sounds: one «hmm» a word (1-4 of them)"""
    n = max(1, min(4, len(re.findall(r'hmm', text.lower()))))
    rnd = random.Random(key)
    parts = [f'{SND}/mob/villager/idle{rnd.randint(1, 3)}.ogg' for _ in range(n)]
    out = f'{TAKES}/{key}.wav'
    flt = ''.join(f'[{i}]' for i in range(n)) + f'concat=n={n}:v=0:a=1,aresample=48000[a]'
    args = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y']
    for p in parts:
        args += ['-i', p]
    subprocess.run(args + ['-filter_complex', flt, '-map', '[a]', '-ac', '1', out], check=True)
    info = sf.info(out)
    return out, info.frames / info.samplerate


def alignment_of(text, items, seconds):
    """characters with times (the format stagekit/the engine take): every letter of a word between its word's start
    and end, the spaces and signs between words at the end of the word before"""
    chars, starts, ends = list(text), [0.0] * len(text), [0.0] * len(text)
    pos, last = 0, 0.0
    low = text.lower()
    for it in items:
        w = re.sub(r'[^a-z0-9\']', '', it.text.lower())
        if not w:
            continue
        i = low.find(w[0], pos)
        j = i
        k = 0
        while j < len(low) and k < len(w):
            if low[j] == w[k]:
                k += 1
            j += 1
        if i < 0:
            continue
        for c in range(pos, i):
            starts[c] = ends[c] = last
        n = max(1, j - i)
        for c in range(i, j):
            f0, f1 = (c - i) / n, (c - i + 1) / n
            starts[c] = it.start_time + (it.end_time - it.start_time) * f0
            ends[c] = it.start_time + (it.end_time - it.start_time) * f1
        pos, last = j, it.end_time
    for c in range(pos, len(text)):
        starts[c] = ends[c] = min(last, seconds)
    return {'characters': chars, 'starts': [round(x, 3) for x in starts], 'ends': [round(x, 3) for x in ends]}


def main():
    a = sys.argv[1:]
    os.makedirs(TAKES, exist_ok=True)
    if '--design' in a or not all(os.path.exists(f'{REF}/{h}.wav') for h in HEROES):
        design()
    limit = int(a[a.index('--limit') + 1]) if '--limit' in a else None
    # --wanted FILE: only these lines (the voices of one scene, order-v4-isolated.py --scene), not the whole list
    if '--wanted' in a:
        wanted = load_json(a[a.index('--wanted') + 1], [])
    else:
        wanted = load_json(os.path.join(VOICE, 'wanted.json'), []) + load_json(os.path.join(VOICE, 'extra.json'), [])
    takes_file = os.path.join(VOICE, 'takes.json')
    takes = load_json(takes_file, {})
    todo, seen = [], set()
    for w in wanted:
        if w['key'] in takes or w['key'] in seen:
            continue
        seen.add(w['key'])
        todo.append(w)
    if limit:
        todo = todo[:limit]
    log(f'реплик к озвучке: {len(todo)} (уже есть {len(takes)})')
    if not todo:
        return
    from qwen_tts import Qwen3TTSModel
    from qwen_asr import Qwen3ASRModel, Qwen3ForcedAligner
    # the Base model clones our designed sample (the same voice in every line); while it is not downloaded yet, the
    # VoiceDesign model speaks each line from the same description with the hero's own seed (--design-only)
    # the Base clone whenever it is fully on disk (the queued run may wait long enough for its download to finish)
    base = True
    if base:
        try:
            local = 'E:/ai-voice/models/Qwen3-TTS-12Hz-1.7B-Base'
            ok = os.path.exists(f'{local}/model.safetensors') and os.path.getsize(f'{local}/model.safetensors') == 3857413744
            tts = Qwen3TTSModel.from_pretrained(local if ok else 'Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa', local_files_only=True)
        except Exception as e:  # noqa: BLE001
            log('Base не скачана, говорит VoiceDesign:', str(e)[:120])
            if '--allow-design' not in a:
                raise SystemExit('Base нужна для ровного голоса (--allow-design разрешает VoiceDesign)')
            base = False
    if not base:
        tts = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa')
    prompts = {h: tts.create_voice_clone_prompt(ref_audio=f'{REF}/{h}.wav', ref_text=HEROES[h]['sample']) for h in HEROES} if base else {}
    seeds = {'jj': 7, 'mikey': 7, 'sister': 7}

    def speak(text, voice, first_seed):
        # the best of up to three takes: not a babble (far too long for its words), and of a line from 15 letters the
        # faster of two when the first is slow (the pace norm of the engine: under 11 letters a second a take is
        # ordered once more and the faster stays; the voice itself is never sped up)
        best = None
        letters = len(re.sub(r'[^A-Za-z]', '', text))
        for attempt in range(3):
            if base:
                torch.manual_seed(first_seed + attempt * 101)
                wavs, sr = tts.generate_voice_clone(text=text, language=LANG, voice_clone_prompt=prompts[voice])
            else:
                torch.manual_seed(seeds[voice] + attempt * 101)
                wavs, sr = tts.generate_voice_design(text=text, language=LANG, instruct=HEROES[voice]['design'])
            wav = np.asarray(wavs[0], dtype=np.float32)
            # trim the silence round the voice, a short breath kept
            amp = np.abs(wav)
            on = np.where(amp > 0.02 * max(amp.max(), 1e-6))[0]
            if len(on):
                wav = wav[max(0, on[0] - int(0.04 * sr)):min(len(wav), on[-1] + int(0.12 * sr))]
            sec = len(wav) / sr
            words = max(1, len(norm(text)))
            ok = sec < 0.9 + 0.75 * words
            slow = letters >= 15 and letters / max(sec, 0.1) < 11
            if best is None or (ok and not best[2]) or (ok == best[2] and sec < best[3]):
                best = (wav, sr, ok, sec)
            if ok and (not slow or attempt >= 1):
                break
        return best[0], best[1]

    raw = []
    for n, w in enumerate(todo, 1):
        key, text, voice = w['key'], w['text'], w['voice']
        if voice == 'villager':
            f, sec = villager(text, key)
            takes[key] = {'file': f, 'seconds': round(sec, 3), 'alignment': None}
            continue
        wav, sr = speak(text, voice, 11)
        f = f'{TAKES}/{key}.wav'
        sf.write(f, wav, sr)
        raw.append((key, text, f, len(wav) / sr, voice))
        # saved as it goes (a crash later keeps what is spoken; the alignment comes after)
        takes[key] = {'file': f, 'seconds': round(len(wav) / sr, 3), 'alignment': None}
        if n % 20 == 0:
            json.dump(takes, open(takes_file, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        if n % 10 == 0:
            log(f'{n}/{len(todo)} {voice}: {text[:50]}')
    json.dump(takes, open(takes_file, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    # the check by ear: the text the recogniser hears in every take; a take it does not hear as its line (under 0.6 of
    # the words alike) is spoken once more with other seeds, and the better heard of the two stays
    heard = {}

    def hear(items):
        out = {}
        asr = Qwen3ASRModel.from_pretrained('Qwen/Qwen3-ASR-1.7B', dtype=torch.bfloat16, device_map='cuda:0', local_files_only=True)
        for i in range(0, len(items), 8):
            batch = items[i:i + 8]
            res = asr.transcribe(audio=[b[2] for b in batch], language=[LANG] * len(batch))
            for b, r in zip(batch, res):
                out[b[0]] = getattr(r, 'text', str(r))
        del asr
        torch.cuda.empty_cache()
        return out

    try:
        tts.model.to('cpu')
        torch.cuda.empty_cache()
        heard = hear(raw)
        bad = [r for r in raw if similar(r[1], heard.get(r[0], '')) < 0.6]
        if bad and '--no-retake' not in a:
            log(f'переговорить {len(bad)} не узнанных дублей')
            tts.model.to('cuda:0')
            again = []
            for key, text, f, sec, voice in bad:
                wav, sr = speak(text, voice, 23)
                f2 = f'{TAKES}/{key}-b.wav'
                sf.write(f2, wav, sr)
                again.append((key, text, f2, len(wav) / sr, voice))
            tts.model.to('cpu')
            torch.cuda.empty_cache()
            heard2 = hear(again)
            idx = {r[0]: i for i, r in enumerate(raw)}
            won = 0
            for key, text, f2, sec2, voice in again:
                if similar(text, heard2.get(key, '')) > similar(text, heard.get(key, '')):
                    f = f'{TAKES}/{key}.wav'
                    os.replace(f2, f)
                    raw[idx[key]] = (key, text, f, sec2, voice)
                    heard[key] = heard2[key]
                    takes[key] = {'file': f, 'seconds': round(sec2, 3), 'alignment': None}
                    won += 1
                else:
                    os.remove(f2)
            log(f'переговорено лучше: {won} из {len(again)}')
    except Exception as e:  # noqa: BLE001
        log('проверки распознаванием нет (модель не скачана):', str(e)[:160])
    del tts
    torch.cuda.empty_cache()
    aligner = Qwen3ForcedAligner.from_pretrained('Qwen/Qwen3-ForcedAligner-0.6B', dtype=torch.bfloat16, device_map='cuda:0')
    bad = []
    for i in range(0, len(raw), 8):
        batch = raw[i:i + 8]
        try:
            res = aligner.align(audio=[b[2] for b in batch], text=[b[1] for b in batch], language=[LANG] * len(batch))
        except Exception as e:  # noqa: BLE001
            log('выравнивание пачки не вышло:', str(e)[:150])
            continue
        for (key, text, f, sec, voice), r in zip(batch, res):
            sim = similar(text, heard[key]) if key in heard else 1.0
            takes[key] = {'file': f, 'seconds': round(sec, 3), 'alignment': alignment_of(text, r.items, sec), 'heard': heard.get(key, ''), 'match': round(sim, 2)}
            if sim < 0.6:
                bad.append((key, text, heard.get(key, ''), round(sim, 2)))
    json.dump(takes, open(takes_file, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log(f'готово: дублей {len(takes)}, сомнительных {len(bad)}')
    for b in bad:
        log('  сомнительный', b)
    json.dump(bad, open(os.path.join(VOICE, 'doubtful.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
