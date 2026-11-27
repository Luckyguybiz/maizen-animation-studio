"""Реплики монтажа (заметки владельца №319, №320, 27.11.2026): заказ их дублей через заказ голосов фильма и ворота студии.

    python series/tools/voice-add.py series/ep2-beach/edit/voice-add.json --dry      сколько реплик и знаков к заказу
    python series/tools/voice-add.py series/ep2-beach/edit/voice-add.json [--only id,id] [--approved "слова владельца"]

Список (edit/voice-add.json): [{"id": "m_part12_q1", "part": "part12", "who": "MIKF", "voice": "mikey", "text": "Hmm?",
"src": "part12", "t": 10.1, "gain": 0, "why": "..."}]. Это реплики, которых нет в плане аниматора: сонное бормотание,
короткий звук голосом героя на значок «?» или «!» без своей реплики рядом. Заказ идёт тем же скриптом фильма
(series/<фильм>/tools/make-voices-11labs.py: голоса героев, eleven_v4, ворота studio/tools/eleven_gate.py: анимация
одобрена, бюджет, один платный дубль на реплику), только по этому списку. Дубли ложатся рядом с дублями фильма
(E:/ai-voice/work/ep2-11labs/<id>.wav), cut.py берёт реплику с дублем в голоса источника сам (attach_voice_add).
Ключ только из окружения ELEVENLABS_API_KEY, никуда не пишется.
"""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('--'):
        raise SystemExit(__doc__)
    f = os.path.abspath(a[0] if os.path.isabs(a[0]) else os.path.join(ROOT, a[0]))
    m = re.search(r'[\\/]series[\\/]([^\\/]+)[\\/]', f)
    if not m:
        raise SystemExit(f'{f}: не в series/<фильм>/')
    tool = os.path.join(ROOT, 'series', m.group(1), 'tools', 'make-voices-11labs.py')
    lines = json.load(open(f, encoding='utf-8'))
    if '--dry' in a:
        out_dir = {'ep2-beach': 'E:/ai-voice/work/ep2-11labs'}.get(m.group(1), '')
        todo = [x for x in lines if not os.path.exists(os.path.join(out_dir, f'{x["id"]}.wav'))]
        print(f'реплик монтажа {len(lines)}, к заказу {len(todo)}, знаков {sum(len(x["text"]) for x in todo)}')
        for x in todo:
            print(f'  {x["id"]:18s} {x["who"]:5s} {x["voice"]:7s} {x["src"]} {x["t"]:6.2f} с  «{x["text"]}»  ({len(x["text"])})')
        return
    if not os.path.exists(tool):
        # эпизод 1: свой заказ (series/tools/voice-eleven.py: голоса героев, eleven_v4, скорость 1.0, ворота студии и
        # бюджет), дубль в поле "take" реплики (подрезка тишины как у дублей фильма); жители звуками игры не заказываются
        spec = importlib.util.spec_from_file_location('voice_eleven', os.path.join(HERE, 'voice-eleven.py'))
        ve = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ve)
        only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
        todo = [x for x in lines if x.get('voice') in ve.VOICES and ve.VOICES[x['voice']] and x.get('take')
                and not os.path.exists(x['take']) and (not only or x['id'] in only)]
        print(f'к заказу {len(todo)}, знаков {sum(len(x["text"]) for x in todo)}')
        if not todo:
            return
        ve.open_gate(m.group(1), 'voice-add', approved=a[a.index('--approved') + 1] if '--approved' in a else None)
        sets = {}
        for x in todo:
            vid = ve.VOICES[x['voice']]
            sets.setdefault(vid, ve.settings_of(vid))
            pcm, al = ve.speak(x['text'], vid, sets[vid], 11, x['id'])
            pcm, al, sec = ve.trim(pcm, al)
            os.makedirs(os.path.dirname(x['take']), exist_ok=True)
            ve.write_wav(x['take'], pcm)
            print(f'  {x["id"]} {x["voice"]} {sec:.2f} с  «{x["text"]}»')
        return
    spec = importlib.util.spec_from_file_location('make_voices', tool)
    mv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mv)
    mv.LINES = f   # тот же заказ фильма, только по списку реплик монтажа
    sys.argv = [tool] + a[1:]
    mv.main()


if __name__ == '__main__':
    main()
