# Эпизод 1: «Dark JJ Sister Wants to MARRY JJ?!»

Полный ролик 22+ минуты. Всё делается локально: постановка движком (sancho-engine), голоса Qwen3-TTS, музыка из нотных звуков игры, обложки через vidIQ (GPT Image 2.6).

## Порядок

1. **Сценарий** в коротком формате: `script/a1.txt` (акт 1), `script/a2.txt` (вставные сцены), `script/a3.txt`, `script/a4.txt`. Одна строка на бит: крупность, герой, реплика, действия. Формат описан в начале `series/tools/stagekit.mjs`. Порядок сцен в ролике: `episode.json` (три сцены ручной постановки `series/scenes/scene1..3` стоят в середине).
2. **Постановка**: `node series/tools/stagekit.mjs` строит `scenes/<сцена>/plan.json` движком (`stager.ts`: камера по рецепту, жесты, эффекты, длина плана по дублю голоса). Двери дома JJ и спящий JJ добавляются сами.
3. **Доводка**: `node series/tools/fix.mjs [сцены] --rounds 10 --jobs 4` гоняет проверки движка (`render-blocky --check`) и сам меняет ракурс битов, где камера в стене, герой не виден или за чужой спиной; фоновым героям без дела добавляет движение. Пропуски тел (герой в стене, в предмете) выписывает для правки сценария. Карта препятствий места: `node series/tools/map.ts X0 Z0 X1 Z1` (из папки движка).
4. **Голоса**: `series/tools/voice-ep1.py` (Python из `E:\ai-voice\.venv`) озвучивает все реплики без дубля (`voice/wanted.json`, `voice/extra.json`): JJ, Майки и сестра свои придуманные голоса Qwen3-TTS, жители звуками жителей из игры; время слов выравнивателем Qwen3-ForcedAligner. Результат `voice/takes.json`, сами дубли в `E:\ai-voice\work\ep1\takes`.
5. **Музыка**: `series/tools/noteblock-music.py` пишет 7 треков по настроениям в `series/sounds/music/`.
6. **Сборка**: `series/tools/assemble.py plans` (размер кадра, голоса в старых сценах, музыка по сцене), `render` (каждая сцена через очередь видеокарты студии), `join` (ролик и главы), `master` (громкость -14 LUFS, 4K).
7. **Публикация**: `publish/` три пары «название + обложка» для теста A/B/C (`titles.json`, `thumb-a/b/c.jpg`), `description.md`, `tags.txt`, `chapters.txt`.

Тяжёлые задачи (озвучка, рендер) идут через `node studio/bin/gpu.mjs run ...`, чтобы не мешать другим сессиям.
