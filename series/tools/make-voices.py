"""The voices of the first video, made locally with Qwen3-TTS (Apache 2.0): our own cartoon voices, designed from a
written description (no real person's voice is cloned: the owner's repo forbids it, and the actors of the original
channel are real people).

Step 1 (--design): each hero's voice is designed once from its description by the VoiceDesign model, as one sample
line, written to voice/ref/<hero>.wav. Step 2 (default): every line of voice/lines.json is spoken by the Base model in
the voice of its hero's sample (a clone of our own designed sample, so the voice stays the same from line to line),
written to voice/takes/<id>.wav, then fitted to the time the plan gives it (sped up a little if it runs long).

    E:\\ai-voice\\.venv\\Scripts\\python.exe make-voices.py --design
    E:\\ai-voice\\.venv\\Scripts\\python.exe make-voices.py [--only s1_04,s2_08]
"""
import json
import os
import subprocess
import sys

os.environ.setdefault('HF_HOME', r'E:\ai-voice\cache\hf')
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from qwen_tts import Qwen3TTSModel  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(os.path.dirname(HERE), 'voice')
# the audio is written where the path has no Cyrillic (some audio libraries on Windows do not open such paths)
WORK = 'E:/ai-voice/work'
REF, TAKES = os.path.join(WORK, 'ref'), os.path.join(WORK, 'takes')

# our own voices in the style of the genre (a cheerful boy hero, his goofy turtle friend, a sly villain girl)
HEROES = {
    'jj': {
        'design': ('A cheerful 12-year-old American boy, the hero of a kids cartoon: a bright, clear, slightly raspy young '
                   'voice, fast and very expressive, easily excited or scared.'),
        'sample': "Whoa, Mikey, did you see that?! Come on, we have to go right now, hurry!",
    },
    'mikey': {
        'design': ('A goofy 11-year-old cartoon boy who is a turtle: a high, slightly nasal, bouncy and silly voice, '
                   'playful and loud, a lovable comic sidekick.'),
        'sample': "Hey JJ! Don't worry, buddy, I've got this! Haha, nobody messes with my best friend!",
    },
    'sister': {
        'design': ('A teenage girl who is the playful villain of a kids cartoon: a sweet, sing-song voice that turns sly '
                   'and mischievous, a little breathy, with a light evil giggle.'),
        'sample': "Hehehe... hello there. Did you really think you could stop me? Tonight, everything changes!",
    },
}
LANG = 'English'


def load(name):
    return Qwen3TTSModel.from_pretrained(name, device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa')


def design():
    os.makedirs(REF, exist_ok=True)
    model = load('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign')
    for hero, h in HEROES.items():
        torch.manual_seed(7)
        wavs, sr = model.generate_voice_design(text=h['sample'], language=LANG, instruct=h['design'])
        sf.write(os.path.join(REF, f'{hero}.wav'), wavs[0], sr)
        print('voice', hero, f'{len(wavs[0]) / sr:.1f} s')


def fit(src, dst, room):
    """the take as long as the plan lets it be: sped up (pitch kept) up to 1.3 times when it runs past its room"""
    info = sf.info(src)
    length = info.frames / info.samplerate
    speed = min(1.3, max(1.0, length / max(room, 0.3)))
    flt = f'atempo={speed:.3f},' if speed > 1.001 else ''
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', src, '-af', f'{flt}aresample=48000',
                    '-ac', '1', dst], check=True)
    return length, length / speed


def speak(only):
    os.makedirs(TAKES, exist_ok=True)
    lines = json.load(open(os.path.join(VOICE, 'lines.json'), encoding='utf-8'))
    if only:
        lines = [l for l in lines if l['id'] in only]
    model = load('Qwen/Qwen3-TTS-12Hz-1.7B-Base')
    prompts = {}
    report = []
    for l in lines:
        hero = l['voice']
        if hero not in prompts:
            prompts[hero] = model.create_voice_clone_prompt(ref_audio=os.path.join(REF, f'{hero}.wav'), ref_text=HEROES[hero]['sample'])
        torch.manual_seed(11)
        wavs, sr = model.generate_voice_clone(text=l['text'], language=LANG, voice_clone_prompt=prompts[hero])
        raw = os.path.join(TAKES, f"{l['id']}-raw.wav")
        sf.write(raw, wavs[0], sr)
        before, after = fit(raw, os.path.join(TAKES, f"{l['id']}.wav"), l['room'])
        os.remove(raw)
        report.append({'id': l['id'], 'voice': hero, 'room': l['room'], 'take': round(before, 2), 'fitted': round(after, 2)})
        print(l['id'], hero, f'{before:.2f} -> {after:.2f} s (room {l["room"]})', l['text'])
    json.dump(report, open(os.path.join(WORK, 'takes.json'), 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--design' in a:
        design()
    else:
        only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
        speak(only)
