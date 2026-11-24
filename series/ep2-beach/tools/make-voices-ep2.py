"""The voices of the second video, made locally with Qwen3-TTS VoiceDesign (Apache 2.0, the model already in the cache of
the first video): every line of ep2-beach/voice/lines.json spoken from its hero's written description with a fixed seed,
so a hero keeps one voice. JJ, Mikey and the sister use the first video's descriptions (series/tools/make-voices.py);
the host and the pillager boss are new. No real person's voice is cloned.

The takes go to E:/ai-voice/work/ep2/<id>.wav (a path without Cyrillic), fitted to the time the plan gives the line.

    E:\\ai-voice\\.venv\\Scripts\\python.exe make-voices-ep2.py [--only id,id] [--cpu] [--redo]
"""
import json
import os
import subprocess
import sys
import time

os.environ.setdefault('HF_HOME', r'E:\ai-voice\cache\hf')
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from qwen_tts import Qwen3TTSModel  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LINES = os.path.join(os.path.dirname(HERE), 'voice', 'lines.json')
OUT = 'E:/ai-voice/work/ep2'
LANG = 'English'

VOICES = {
    'jj': ('A cheerful 12-year-old American boy, the hero of a kids cartoon: a bright, clear, slightly raspy young '
           'voice, fast and very expressive, easily excited or scared.', 7),
    'mikey': ('A goofy 11-year-old cartoon boy who is a turtle: a high, slightly nasal, bouncy and silly voice, '
              'playful and loud, a lovable comic sidekick.', 7),
    'sister': ('A cheerful teenage girl in a kids cartoon, the hero\'s big sister: a sweet, bright, sing-song voice, '
               'playful and confident, a little teasing, with a light giggle.', 7),
    'host': ('A jolly middle-aged festival announcer in a kids cartoon: a warm, booming, theatrical voice, like a '
             'game show host, slightly nasal and very enthusiastic.', 7),
    'boss': ('A sneaky cartoon villain in a kids show: a raspy, gravelly, scheming voice, mid-aged, nasal and '
             'comically sinister, with a wheezy laugh.', 7),
}


def fit(src, dst, room):
    info = sf.info(src)
    length = info.frames / info.samplerate
    speed = min(1.35, max(1.0, length / max(room, 0.3)))
    flt = f'atempo={speed:.3f},' if speed > 1.001 else ''
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', src, '-af', f'{flt}aresample=48000',
                    '-ac', '1', dst], check=True)
    return length, length / speed


def main():
    a = sys.argv[1:]
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    redo = '--redo' in a
    os.makedirs(OUT, exist_ok=True)
    lines = json.load(open(LINES, encoding='utf-8'))
    todo = [l for l in lines if (not only or l['id'] in only) and (redo or not os.path.exists(f"{OUT}/{l['id']}.wav"))]
    if not todo:
        print('nothing to do')
        return
    free = torch.cuda.mem_get_info()[0] / 2 ** 30 if torch.cuda.is_available() else 0
    cpu = '--cpu' in a or free < 5.0
    dev, dtype = ('cpu', torch.float32) if cpu else ('cuda:0', torch.bfloat16)
    print(f'{len(todo)} lines on {dev} (free GPU {free:.1f} GB)', flush=True)
    model = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map=dev, dtype=dtype, attn_implementation='sdpa')
    report = []
    for l in todo:
        desc, seed = VOICES[l['voice']]
        t0 = time.time()
        torch.manual_seed(seed)
        wavs, sr = model.generate_voice_design(text=l['text'], language=LANG, instruct=desc)
        raw = f"{OUT}/{l['id']}-raw.wav"
        sf.write(raw, wavs[0], sr)
        before, after = fit(raw, f"{OUT}/{l['id']}.wav", l['room'])
        os.remove(raw)
        report.append({'id': l['id'], 'voice': l['voice'], 'room': l['room'], 'take': round(before, 2), 'fitted': round(after, 2)})
        print(f"{l['id']} {l['voice']} {before:.2f}->{after:.2f}s (room {l['room']}) {time.time() - t0:.0f}s  {l['text']}", flush=True)
    old = json.load(open(f'{OUT}/takes.json', encoding='utf-8')) if os.path.exists(f'{OUT}/takes.json') else []
    ids = {r['id'] for r in report}
    json.dump([r for r in old if r['id'] not in ids] + report, open(f'{OUT}/takes.json', 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    main()
