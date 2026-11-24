"""How alike the takes of a hero sound: the speaker vector of every take (the speaker encoder of Qwen3-TTS Base)
against the hero's reference sample, cosine similarity. A voice that wanders from line to line shows as a low or
widely spread similarity.

    E:\ai-voice\.venv\Scripts\python.exe series/tools/voice-sim.py [takes.json] [--test N]

--test N also speaks N lines per hero with the Base clone and measures them the same way (a side by side of the two
ways of speaking), written to E:/ai-voice/work/ep1/simtest/.
"""
import json
import os
import sys

os.environ.setdefault('HF_HOME', r'E:\ai-voice\cache\hf')
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(os.path.dirname(HERE), 'episode1', 'voice')
REF = 'E:/ai-voice/work/ep1/ref'
BASE = 'E:/ai-voice/models/Qwen3-TTS-12Hz-1.7B-Base'


def main():
    a = sys.argv[1:]
    tfile = a[0] if a and not a[0].startswith('--') else os.path.join(VOICE, 'takes.json')
    test = int(a[a.index('--test') + 1]) if '--test' in a else 0
    from qwen_tts import Qwen3TTSModel
    sys.path.insert(0, HERE)
    tts = Qwen3TTSModel.from_pretrained(BASE, device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa', local_files_only=True)
    m = tts.model

    def emb(path):
        wav, sr = sf.read(path, dtype='float32')
        if wav.ndim > 1:
            wav = wav.mean(1)
        if sr != 24000:
            import librosa
            wav = librosa.resample(wav, orig_sr=sr, target_sr=24000)
        with torch.no_grad():
            e = m.extract_speaker_embedding(wav, 24000)
        e = e.float().cpu().numpy().ravel()
        return e / (np.linalg.norm(e) + 1e-9)

    refs = {h: emb(f'{REF}/{h}.wav') for h in ('jj', 'mikey', 'sister')}
    takes = json.load(open(tfile, encoding='utf-8'))
    # who speaks a take: the lines of the scene plans (the take file -> the actor), and the lines of the hand-made scenes
    who = {'JJ': 'jj', 'JJP': 'jj', 'MIK': 'mikey', 'MIKS': 'mikey', 'MIKC': 'mikey', 'SIS': 'sister', 'SIS2': 'sister', 'SIS3': 'sister', 'SISL': 'sister'}
    voice_of = {w['key']: w['voice'] for w in json.load(open(os.path.join(VOICE, 'extra.json'), encoding='utf-8'))}
    scenes = os.path.join(os.path.dirname(VOICE), 'scenes')
    for sc in os.listdir(scenes):
        pf = os.path.join(scenes, sc, 'plan.json')
        if os.path.exists(pf):
            for ln in json.load(open(pf, encoding='utf-8')).get('lines', []):
                if ln.get('voice') and ln.get('who') in who:
                    voice_of[os.path.basename(ln['voice'])[:-4]] = who[ln['who']]
    per = {h: [] for h in refs}
    lows = []
    for k, t in takes.items():
        v = voice_of.get(k) or t.get('voice')
        if v not in refs or not os.path.exists(t['file']):
            continue
        s = float(np.dot(emb(t['file']), refs[v]))
        per[v].append(s)
        lows.append((s, v, k))
    out = {}
    for h, xs in per.items():
        if xs:
            xs = np.array(xs)
            out[h] = {'n': len(xs), 'mean': round(float(xs.mean()), 3), 'p10': round(float(np.percentile(xs, 10)), 3), 'min': round(float(xs.min()), 3)}
    print('takes:', json.dumps(out, ensure_ascii=False))
    if test:
        LINES = {
            'jj': ["Mikey, wake up! Something is wrong with my sister!", "No, no, no! I am not getting married!", "Thanks, buddy. You're the best."],
            'mikey': ["Don't worry JJ, I will protect you!", "Ooh, cake! Wait... is this a trap?", "Hahaha, that was awesome!"],
            'sister': ["Hehehe, you can't run from me, JJ!", "This wedding will be perfect!", "What... where am I? What happened?"],
        }
        d = 'E:/ai-voice/work/ep1/simtest'
        os.makedirs(d, exist_ok=True)
        from importlib import import_module
        ve = import_module('voice-ep1')
        prompts = {h: tts.create_voice_clone_prompt(ref_audio=f'{REF}/{h}.wav', ref_text=ve.HEROES[h]['sample']) for h in refs}
        res = {}
        for h in refs:
            xs = []
            for i, line in enumerate(LINES[h][:test]):
                torch.manual_seed(11)
                wavs, sr = tts.generate_voice_clone(text=line, language='English', voice_clone_prompt=prompts[h])
                f = f'{d}/{h}-{i}.wav'
                sf.write(f, np.asarray(wavs[0], dtype=np.float32), sr)
                xs.append(round(float(np.dot(emb(f), refs[h])), 3))
            res[h] = xs
        print('base clone:', json.dumps(res))
    lows.sort()
    print('lowest:', [(round(s, 3), v, k) for s, v, k in lows[:12]])


if __name__ == '__main__':
    main()
