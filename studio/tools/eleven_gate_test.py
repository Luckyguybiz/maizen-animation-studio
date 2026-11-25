"""Проверка ворот ElevenLabs без сети и без кредитов: python studio/tools/eleven_gate_test.py
Данные пишутся во временную папку (STUDIO_DATA_DIR), запросы подставные."""
import os
import sys
import tempfile

tmp = tempfile.mkdtemp(prefix='eleven-gate-')
os.environ['STUDIO_DATA_DIR'] = tmp
os.environ['STUDIO_MACHINE'] = 'pc'   # машина, которой заказ разрешён (studio/machines.json)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eleven_gate as G   # noqa: E402

sent = []


def send(path, body):
    sent.append((path, body))
    return {'audio_base64': 'AAAA', 'alignment': {'n': len(sent)}}


def refused(fn, word):
    try:
        fn()
    except G.Refused as e:
        assert word in str(e), f'причина отказа «{e}» без «{word}»'
        return str(e)
    raise AssertionError(f'ждал отказ со словом «{word}», заказ прошёл')


TTS = '/v1/text-to-speech/VOICE1/with-timestamps?output_format=pcm_44100'
body = lambda text, model='eleven_v4', seed=1: {'text': text, 'model_id': model, 'voice_settings': {'speed': 1.0, 'stability': 0.5}, 'seed': seed}
yes, no = (lambda film: (True, ['можно'])), (lambda film: (False, ['анимация не одобрена: план изменён после черновика']))

# музыка, звуки, новые голоса: никогда
g = G.Gate('episode1', 'test', check_review=yes)
refused(lambda: g.call(send, '/v1/music', {'prompt': 'x'}), 'музыку')
refused(lambda: g.call(send, '/v1/sound-generation', {'text': 'boom'}), 'музыку')
# старая модель
refused(lambda: g.call(send, TTS, body('Hello there, friend!', model='eleven_multilingual_v2'), key='l1'), 'eleven_v4')
# анимация не одобрена: отказ; со словами владельца заказ идёт
refused(lambda: G.Gate('episode1', 'test', check_review=no).call(send, TTS, body('Hello there, friend!'), key='l1'), 'не одобрена')
assert not sent, 'до сих пор ни один запрос не должен был уйти'
r = G.Gate('episode1', 'test', check_review=no, approved='владелец: заказывай').call(send, TTS, body('Hello there, friend!'), key='l1')
assert len(sent) == 1 and r['alignment']['n'] == 1
# тот же голос, модель, текст и настройки: из кэша, запроса нет (и зерно не важно)
r2 = g.call(send, TTS, body('Hello there, friend!', seed=77), key='l1')
assert len(sent) == 1 and r2 == r, 'второй такой же заказ должен прийти с диска'
# та же реплика с другим текстом: второй оплаченный дубль только с причиной
refused(lambda: g.call(send, TTS, body('Hello there, my friend!'), key='l1'), 'reroll')
G.Gate('episode1', 'test', check_review=yes, reroll='текст реплики изменён сценаристом').call(send, TTS, body('Hello there, my friend!'), key='l1')
assert len(sent) == 2
# причина второго дубля на один вызов: тот же экземпляр ворот, общий счёт букв запуска
g1 = G.Gate('episode1', 'test', check_review=yes)
g1.call(send, TTS, body('A first take of it.'), key='l7')
refused(lambda: g1.call(send, TTS, body('A first take of it.', seed=5) | {'text': 'A second take of it.'}, key='l7'), 'reroll')
g1.call(send, TTS, body('A second take of it.'), key='l7', reroll='первый дубль лепет')
assert g1.spent == len('A first take of it.') + len('A second take of it.'), g1.spent
sent_before = len(sent)
# настройки голоса бесплатны и мимо журнала
g.call(send, '/v1/voices/VOICE1/settings')
assert len(sent) == sent_before + 1
# лимит букв за запуск и за сутки
g2 = G.Gate('episode1', 'test', check_review=yes)
g2.cfg = {**g2.cfg, 'charsPerOrder': 30}
g2.call(send, TTS, body('Twenty letters here!'), key='l2')
refused(lambda: g2.call(send, TTS, body('And twenty more now!'), key='l3'), 'лимита 30')
g3 = G.Gate('episode1', 'test', check_review=yes)
g3.cfg = {**g3.cfg, 'charsPerDay': 50}
refused(lambda: g3.call(send, TTS, body('One more line for today.'), key='l4'), 'суточного лимита 50')
# без фильма заказа нет
refused(lambda: G.Gate('', 'test', check_review=yes).call(send, TTS, body('No film at all.'), key='l5'), 'не назван фильм')
# сбой службы не считается заказом
def broken(path, b):
    raise RuntimeError('ElevenLabs 500')
try:
    G.Gate('episode1', 'test', check_review=yes).call(broken, TTS, body('This one fails.'), key='l6')
    raise AssertionError('сбой должен дойти до инструмента')
except RuntimeError:
    pass
G.Gate('episode1', 'test', check_review=yes).call(send, TTS, body('This one fails.'), key='l6')   # после сбоя дубль ещё не оплачен
# другая машина (Mac): заказа нет, потому что журнал трат и суточный лимит одни; готовый дубль из кэша отдаётся
os.environ['STUDIO_MACHINE'] = 'mac'
sent_before = len(sent)
refused(lambda: G.Gate('episode1', 'test', check_review=yes).call(send, TTS, body('A line from the Mac.'), key='l7'), 'не заказываются')
refused(lambda: G.Gate('episode1', 'test', check_review=yes, approved='владелец: можно').call(send, TTS, body('A line from the Mac.'), key='l7'), 'не заказываются')
G.Gate('episode1', 'test', check_review=yes).call(send, TTS, body('Hello there, friend!'), key='l1')
assert len(sent) == sent_before, 'с машины без права заказа запрос ушёл в службу'
assert G.machine()['id'] == 'mac' and not G.machine()['voices'] and G.machine()['order'] == ['pc'], G.machine()
os.environ['STUDIO_MACHINE'] = 'pc'
s = G.status()
assert s['orders'] == 6 and s['cached'] == 2 and s['saved'] == 2 * len('Hello there, friend!'), s
assert s['byFilm']['episode1']['rerolls'] == 2 and len(s['refused']) >= 7 and s['machine']['voices'], s
print('ворота ElevenLabs: все проверки прошли;', f"оплачено {s['orders']}, из кэша {s['cached']}, отказов {len(G.journal_rows()) - s['orders'] - s['cached'] - 1}")
