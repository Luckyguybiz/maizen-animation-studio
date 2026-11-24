# Локальные модели Maizen Animation Studio

На этом компьютере стоят свои модели: они работают без интернета и без оплаты. Агент (сессия Claude) обязан пользоваться ими там, где они дают лучший результат или проверку, которую агент сам сделать не может. Веса лежат в `D:\maizen-models`, реестр с назначением каждой модели: `studio/models.json`, одна команда на всё: `node studio/bin/ai.mjs`.

Железо: RTX 3060 Ti (8 ГБ видеопамяти), 80 ГБ ОЗУ, i5-13600K. Видеокарта одна на все сессии, на ней же рабочий стол, рендер и озвучка. Поэтому:

- **Модель не висит в памяти.** `ask` и `look` сами встают в очередь видеокарты студии (`studio/bin/gpu.mjs`), ждут свободной видеопамяти, грузят модель, отвечают и сразу выгружают её.
- В памяти одновременно живёт одна модель.
- Остальные тяжёлые запуски (движения, музыка, звуки, видео, озвучка) ставь через `node studio/bin/gpu.mjs run --session "ИМЯ СЕССИИ" --label "что это" -- <команда>`.

## Когда какую модель брать

| Задача | Модель | Как |
|---|---|---|
| Проверить кадры и ролик после рендера: позы, клиппинг, ноги над землёй, взгляд мимо, композиция, скачки | `qwen3-vl-8b` | `ai.mjs look` |
| Второе мнение по спорному кадру, точнее и медленнее | `qwen3.6-35b`, `qwen3.5-122b` | `ai.mjs look --model ...` |
| Много вариантов текста: реплики, шутки, названия, описания поз, идеи планов | `qwen3.6-35b` (быстро) или `gpt-oss-120b` (умнее, медленно) | `ai.mjs ask` |
| Независимая вычитка сценария, плана сцены, раскадровки | `gpt-oss-120b`, `mistral-small-4` | `ai.mjs ask --file` |
| Движение персонажа из описания («идёт крадучись», «машет рукой») | Kimodo | раздел «Движения» |
| Скин 64x64 из описания | Gepo MCSkin | раздел «Скины» |
| Голос, эмоции | Qwen3-TTS (уже в `E:\ai-voice`), VoxCPM2, ESpeech (русский), Fish S2 Pro | раздел «Голос» |
| Время каждого слова в дубле, субтитры | Whisper large-v3 turbo (и Qwen3-ASR в `E:\ai-voice`) | раздел «Речь» |
| Музыка, звуки | ACE-Step 1.5, MOSS-SoundEffect v2 | раздел «Звук» |
| Фон, референс движения из картинки | Wan 2.2 5B в ComfyUI | раздел «Видео» |
| Апскейл кадра, превью | Real-ESRGAN | раздел «Апскейл» |

Сложную работу (план сцены, код, решения) агент делает сам: большие локальные модели на этом железе отвечают медленно и слабее. Локальная модель нужна как глаза, как второй читатель и как генератор вариантов и материала.

## Обязательное правило проверки

После каждого рендера сцены или листа кадров, до того как назвать работу готовой:

```
node studio/bin/ai.mjs look series/scenes/scene1/scene1.mp4 --scene scene1 --session "ИМЯ СЕССИИ"
node studio/bin/ai.mjs look path/to/still_004.png path/to/still_005.png --prompt "план 4: сестра крадётся за спиной JJ"
```

Как работает проверка ролика:

- Рядом с роликом лежит `plan.json` той же длительности: критик берёт по кадру из **каждого плана** (на 60% его длины) и получает, что там задумано: кто в кадре, поза, лицо, эффекты, камера, реплика. Он сравнивает задуманное с тем, что видно. Другой файл плана: `--plan FILE`; без плана: `--no-plan`.
- Плана нет или длительность не та (склейка эпизода): 8 кадров через равные промежутки, `--frames N` меняет число.
- Кадры идут пачками по 8, модель грузится один раз. 24 плана: три запроса.
- Отчёт: «ПРОБЛЕМЫ» (ошибка видна уверенно), «СОМНЕНИЯ» (проверь кадр сам), «Без замечаний». У каждой записи номер плана, время, что видно, как исправить.

Замечания критика агент сам сверяет с кадром (модель ошибается, особенно на мелких деталях вроде контакта ступней с полом), реальные исправляет, итог пишет в ленту студии. Критик не заменяет `--check --feet` движка и собственный просмотр кадров агентом, а добавляется к ним. Правила, что считать ошибкой, а что нет (прыжки, значки эмоций, крупные планы): `studio/lib/critic.mjs`, константа `CRITIC_SYSTEM`; если критик стабильно ругает задуманное, допиши исключение туда.

## Команда ai.mjs

```
node studio/bin/ai.mjs list                 # что скачано и готово
node studio/bin/ai.mjs status               # запущена ли модель сейчас
node studio/bin/ai.mjs ask "Дай 10 вариантов реплики JJ, когда он видит зомби. Коротко, по-детски."
node studio/bin/ai.mjs ask --model gpt-oss-120b --file series/scenes/scene2/plan.json "Найди логические дыры и скучные места в плане сцены"
node studio/bin/ai.mjs ask --image still.png "Куда смотрит персонаж слева?"
node studio/bin/ai.mjs ask --json "Верни JSON {\"poses\":[...]} с 5 позами для испуга"
node studio/bin/ai.mjs look scene1.mp4 scene2.mp4 --session "ИМЯ СЕССИИ"   # каждый ролик разбирается отдельно по своему plan.json, модель грузится один раз
node studio/bin/ai.mjs up qwen3.6-35b --minutes 10   # пачка запросов подряд: модель остаётся в памяти, сама выгрузится после простоя
node studio/bin/ai.mjs down                 # выгрузить сразу
```

Ключи: `--model ID`, `--image A,B`, `--file FILE`, `--system TEXT`, `--max N`, `--temp X`, `--json`, `--frames N` (сколько кадров брать), `--plan FILE`, `--no-plan`, `--prompt TEXT` (для look: на что смотреть), `--scene ID`, `--session ИМЯ`, `--keep` (не выгружать после ответа), `--max-wait МИН` (сколько ждать видеокарту, по умолчанию 45), `--no-queue`, `--quiet`.

- Ответ модели идёт в stdout, служебные строки (очередь, загрузка, скорость) в stderr.
- Код выхода 4: видеокарта была занята дольше `--max-wait`. Тогда работай без модели и скажи об этом в итоге, ответ не выдумывай.
- Без `--model`: для картинок берётся самая быстрая скачанная модель с глазами, для текста: самая быстрая скачанная.
- Несколько вопросов подряд: `up`, потом `ask`/`look` (идут мимо очереди, модель уже держит карту), в конце `down`. Не оставляй `up` на время рендера или озвучки.
- Кириллицу в длинных вопросах надёжнее передавать файлом (`--file`).
- Сервер модели: `http://127.0.0.1:4750/v1` (API как у OpenAI, `POST /v1/chat/completions`), слушает только этот компьютер. Журнал: `studio/data/logs/<время>-ai-<id>.log`. Загрузка и выгрузка видны в ленте студии (этап `ai`).
- Настройки каждой модели (контекст, потоки, запас видеопамяти для других, сколько видеопамяти нужно свободной) лежат в `studio/models.json`, поле `serve`. Слои между видеокартой и ОЗУ раскладывает сам llama.cpp (`--fit`).

## Движения (Kimodo)

Текст на английском превращается в движение скелета человека. Результат (BVH: углы суставов по кадрам) агент переносит на кубический риг: бедро, колено, плечо, локоть, поворот корпуса и головы, смещение таза. Мелкие суставы (пальцы, стопы) отбрасываются. Это источник живых походок, бега, жестов, падений вместо ключей, выставленных вручную.

```
# Kimodo (NVIDIA): 5 секунд движения, BVH в стандартной T-позе. Текстовый кодировщик на процессоре, иначе не хватит видеопамяти.
cd /d D:/maizen-models/runtimes/kimodo
set TEXT_ENCODER_DEVICE=cpu
set HF_HOME=D:/maizen-models/.hf-home
node "E:/Манйкрафт Анимации Майзен/studio/bin/gpu.mjs" run --session "ИМЯ СЕССИИ" --label "движение: sneak" --stage ai -- .venv/Scripts/kimodo_gen.exe "A person sneaks forward on tiptoes, looking around." --duration 5.0 --bvh --bvh_standard_tpose --output D:/maizen-models/out/motion/sneak
# несколько действий подряд: "A person walks forward. A person waves." --duration "4.0 2.0"
# точки пути, ключевые позы, положение рук: --constraints file.json (формат: docs/source/user_guide/constraints.md)
```

**Пока не работает:** текстовый кодировщик Kimodo построен на `meta-llama/Meta-Llama-3-8B-Instruct`, а это закрытый репозиторий Hugging Face. Владелец должен принять лицензию Llama 3 на странице модели и войти командой `hf auth login`. После этого базовая модель (16 ГБ) качается в `D:/maizen-models/motion/text-encoders`, и Kimodo запускается с `TEXT_ENCODERS_DIR`. До тех пор движения делаются как раньше, ключами.

Лицензии: код Kimodo Apache-2.0, веса NVIDIA Open Model License (коммерческое использование разрешено).

HY-Motion (Tencent) скачан и окружение стоит (`D:/maizen-models/runtimes/HY-Motion-1.0`), но **на этой видеокарте он не работает**: даже версии Lite нужно 24 ГБ видеопамяти, потому что её текстовый кодировщик Qwen3-8B грузится на видеокарту. Кодировщик (16 ГБ) нарочно не скачан. Это запас на случай карты побольше.

## Скины (Gepo MCSkin)

Скин 64x64 из английского описания: `D:\maizen-models\skins\gepo-mcskin` (запуск описан в `README.md` модели, окружение: `D:\maizen-models\runtimes\tools-env\.venv`). Результат всегда смотреть глазами и править: модель даёт основу, не готовый скин героя.

## Голос

- Основной путь уже работает: `series/tools/make-voices.py` на Qwen3-TTS в `E:\ai-voice\.venv`.
- Запасные веса Qwen3-TTS 1.7B (Base, CustomVoice, токенизатор): `D:\maizen-models\voice\qwen3-tts-*`.
- VoxCPM2 (выразительнее) и ESpeech-TTS (только русский, на F5-TTS): веса `D:\maizen-models\voice\voxcpm2`, `...\espeech-tts-ru`, окружение `D:\maizen-models\runtimes\voice-env\.venv`.
- Fish Audio S2 Pro (эмоции тегами): `D:\maizen-models\voice\fish-s2-pro`. Лицензия исследовательская: **в ролики для монетизации не ставить** без лицензии Fish Audio.
- Голоса реальных людей не клонировать.

## Речь (Whisper)

`D:\maizen-models\audio\whisper-large-v3-turbo`, окружение `tools-env`. Время слов для рта и субтитров:

```
D:\maizen-models\runtimes\tools-env\.venv\Scripts\python.exe -c "from transformers import pipeline; p=pipeline('automatic-speech-recognition', r'D:\maizen-models\audio\whisper-large-v3-turbo', device=0, return_timestamps='word'); print(p(r'E:\ai-voice\work\takes\s1_04.wav'))"
```

## Звук и музыка

- ACE-Step 1.5 (музыка, лицензия MIT): `cd /d D:\maizen-models\runtimes\ACE-Step-1.5` и `uv run acestep` (страница http://127.0.0.1:7860) или `uv run acestep-api` (API на 8001). Веса: `D:\maizen-models\music\ace-step-1.5`.
- MOSS-SoundEffect v2 (шаги, удары, ломание блоков, ветер; Apache-2.0): веса `D:\maizen-models\sfx\moss-soundeffect-v2`.

## Видео (Wan 2.2 в ComfyUI)

```
cd /d D:\maizen-models\runtimes\ComfyUI
.venv\Scripts\python.exe main.py --listen 127.0.0.1 --port 8188 --lowvram
```

Модель: `D:\maizen-models\video\wan2.2-ti2v-5b` (подключена через `extra_model_paths.yaml`). Около 10 минут на 5 секунд ролика. Годится для фона и референса движения, не для героев: стиль студии плоский и кубический.

## Апскейл

`D:\maizen-models\upscale\real-esrgan`, через ComfyUI (узел Upscale Image using Model) или `spandrel` в `tools-env`.

## Обслуживание

- Проверить, что скачано и что из окружений работает: `node studio/bin/ai.mjs list` и `node studio/bin/ai.mjs doctor`.
- Докачать веса: `pwsh -File studio\tools\download-models.ps1` (скачанное пропускает). Журнал: `D:\maizen-models\logs\download.log`.
- Переустановить окружения: `bash studio/tools/install-runtimes.sh [kimodo hymotion acestep tools voice]`. Журнал: `D:\maizen-models\logs\install.log`.
- Кэши Hugging Face и uv лежат на D: (`D:\maizen-models\.hf-home`, `.uv-cache`). Перед запуском любой модели вручную: `set HF_HOME=D:\maizen-models\.hf-home`, иначе скачивание пойдёт на почти полный C:.
