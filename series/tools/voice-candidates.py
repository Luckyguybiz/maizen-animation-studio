"""Candidate voices for one hero, for the owner to choose from: each a written description spoken by the VoiceDesign
model of Qwen3-TTS (our own voices, nobody's voice cloned).

    E:\\ai-voice\\.venv\\Scripts\\python.exe voice-candidates.py jj
"""
import os
import subprocess
import sys

os.environ.setdefault('HF_HOME', r'E:\ai-voice\cache\hf')
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from qwen_tts import Qwen3TTSModel  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(os.path.dirname(HERE), 'voice', 'samples')
WORK = 'E:/ai-voice/work/cand'

CANDIDATES = {
    'jj': {
        'text': "Whoa, Mikey, did you see that?! Come on, we have to go right now, hurry!",
        'voices': {
            'A': 'A young boy about 10 years old with a high, light and sweet voice, friendly and a little whiny, speaking fast with lots of emotion, like the hero of a kids cartoon.',
            'B': 'An 11-year-old boy with a soft, slightly nasal, high-pitched voice, very excitable and expressive, a cute cartoon kid.',
            'C': 'A young teenage boy, about 13, with a clear, bright and energetic voice, slightly high, very expressive, friendly American accent.',
            'D': 'A 10-year-old boy with a gentle, high and warm voice, a bit shy and easily scared, but cheerful when happy, a kids animation character.',
        },
    },
    'jjd': {
        'text': "Whoa, Mikey, did you see that?! Come on, we have to go right now, hurry!",
        'voices': {
            'D1': 'A 10-year-old boy with a gentle, high and warm voice, a bit shy and easily scared, cheerful when happy, slightly nasal, a kids animation hero.',
            'D2': 'A 10-year-old boy with a gentle, high and warm voice, easily scared and a little panicky, words tumbling out fast, a kids animation hero.',
            'D3': 'A 9-year-old boy with a light, high, soft voice, friendly and sincere, a slight lisp, cheerful, the main character of a kids cartoon.',
            'D4': 'An 11-year-old boy with a warm, high and slightly breathy voice, expressive and a little dramatic, easily excited, a kids animation hero.',
        },
    },
    'mikey': {
        'text': "Hey JJ! Don't worry, buddy, I've got this! Haha, nobody messes with my best friend!",
        'voices': {
            'A': 'A goofy cartoon boy, about 10, with a very high, squeaky and slightly nasal voice, silly and bouncy, giggly, the funny sidekick of a kids cartoon.',
            'B': 'A young boy with a high, raspy, cheeky voice, loud and playful, a little dopey and lovable, speaking fast like a cartoon turtle sidekick.',
            'C': 'A small kid with a squeaky, cartoony, high-pitched voice, very energetic and goofy, slightly lisping, always excited.',
        },
    },
    'sister': {
        'text': "Hehehe... hello there. Did you really think you could stop me? Tonight, everything changes!",
        'voices': {
            'A': 'A teenage girl, about 14, with a sweet, high and girly voice that turns sly and teasing, a playful little villain with a giggle.',
            'B': 'A young girl with a soft, cute, sing-song voice, innocent on the surface but creepy and mischievous underneath, whispery giggles.',
            'C': 'A confident teenage girl with a bright, bubbly voice, dramatic and theatrical like a cartoon villain, with an evil cheerful laugh.',
        },
    },
}


def main(hero):
    c = CANDIDATES[hero]
    os.makedirs(WORK, exist_ok=True)
    model = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa')
    for key, design in c['voices'].items():
        torch.manual_seed(7)
        wavs, sr = model.generate_voice_design(text=c['text'], language='English', instruct=design)
        wav = os.path.join(WORK, f'{hero}-{key}.wav')
        sf.write(wav, wavs[0], sr)
        mp3 = os.path.join(SAMPLES, f'voice-{hero}-{key}.mp3')
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', wav, '-c:a', 'libmp3lame', '-b:a', '160k', mp3], check=True)
        print(hero, key, f'{len(wavs[0]) / sr:.1f} s', design)


if __name__ == '__main__':
    main(sys.argv[1])
