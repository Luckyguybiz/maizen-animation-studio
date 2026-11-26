# Чистота голоса сестры, 26.11.2026 (список инженера, п. 21; правка #111 «хрипят»)

Замер тот же, что у дублей v4: отношение гармоник к шуму (HNR, `series/tools/voice-reroll.py`), медиана громких кадров реплики; порог 7 дБ, как `CLEAN` в `series/episode1/voice/order-v4-isolated.py`. Только чтение файлов, ничего не заказано.

```
{"takes": 116, "measured": 115, "median_db": 9.7, "below_7db": 19, "by_film": {"episode1": 6, "ep2-beach": 13}}
    2.7 дБ  episode1         Cake?
    3.7 дБ  ep2-beach/part5  Shoo!
    3.7 дБ  ep2-beach/part2v Special... SERVE!
    4.5 дБ  ep2-beach/part3  Shhh! Hihihi...
    4.9 дБ  ep2-beach/part5  Hey! I saw that!
    5.4 дБ  episode1         Take this!
    5.5 дБ  ep2-beach/part12 JJ! Catch this!
    5.8 дБ  episode1         Mikeeey! HELP!
    5.8 дБ  ep2-beach/x04    Nothing... yet.
    6.1 дБ  ep2-beach/part5  JJ, look out!
    6.2 дБ  ep2-beach/x01    A slice?! He gets a whole cake!
    6.2 дБ  ep2-beach/part8s He'll be fine... probably.
```

Перезаказ ниже порога — в инструментах монтажёра (дубли сестры эпизода 1 локальные, Qwen; пляж — по его инструменту голосов), с согласия координатора; заказ ElevenLabs — только через ворота `studio/tools/eleven_gate.py`.
