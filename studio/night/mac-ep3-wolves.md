# Mac: ep3-wolves · журнал

Сессия «Mac: ep3-wolves» (Claude Code, claude-fable-5-2, роль аниматор). Mac: Apple M1 Pro (arm64), macOS 26.3.1, 16 ГБ памяти, 10 ядер. Без локальной модели: кадры смотрит сама сессия.

## 26.11.2026 · установка студии на Mac

**Итог:** студия поднята и проверена до пробы рендера. Самотест движка, проверка типов и тесты движка прошли, студия отвечает на 4747, ffmpeg со всеми нужными кодеками и фильтрами стоит в `~/maizen-bin` (с 02:10). Открыто две вещи: проба рендера (ждёт библиотеку города с ПК) и `alias maizen` в `~/.zshrc` (дописывает владелец). Работа Roblox не тронута: brew ничего не ставил и не обновлял, `~/.zprofile` не менялся, её ffmpeg прежний.

### Шаги

| Время | Шаг | Итог | Что напечатала команда |
|---|---|---|---|
| до 01:52 | `brew --version`, `git --version` | да | Homebrew 7.0.13, git 2.50.1 (Apple Git-155) |
| до 01:52 | что уже стоит | да, кроме Python | gh 2.89.0 (`~/.local/bin`), node v24.13.1 (`/usr/local/bin`), ffmpeg 8.1.1 (brew), Chrome 158 в `/Applications`; `python3.12: command not found` |
| до 01:52 | `brew install python@3.12` (пробный прогон `--dry-run`) | не ставил | brew хочет обновить 4 общие библиотеки: openssl@3 3.6.3 -> 3.5.9, readline, sqlite, xz. Ими пользуются python@3.14, ffmpeg, postgresql@17 и другие программы этого Mac. Взят готовый Python 3.12.13, который уже стоял через uv (`~/.local/share/uv/python/cpython-3.12-macos-aarch64-none`) |
| до 01:52 | `gh auth status`, доступ к репозиториям | да | вход есть (keyring, https), оба репозитория видны как PRIVATE, `gh auth git-credential` подключён |
| 01:52 | клон `maizen-animation-studio` (main) в `~/maizen` | да | 8969e26, ветка main |
| 01:52 | клон `sancho-engine` (work/win) в `~/maizen/sancho-engine` | да | c59db8b, ветка work/win |
| 01:53 | прочитаны `mac-setup.md`, `CLAUDE.md`, `studio/README.md` (три раздела), `ROLES.md`, `LESSONS.md` | да | |
| 01:54 | `python3.12 -m venv ~/maizen-venv`, `pip install numpy Pillow soundfile` | да | Python 3.12.13; numpy 2.5.5, Pillow 13.0.0, soundfile 0.14.0 |
| 01:54 | `~/maizen-bin/python`, `~/maizen-env.sh`, папки `~/maizen-data`, `~/ai-voice/work`, `~/maizen-game` | да | `which python` -> `/Users/lucky/maizen-bin/python`, `STUDIO_DATA_DIR` -> `/Users/lucky/maizen-data` |
| 01:54 | `session.mjs hello ... --role animator` | да | «Роль: Аниматор», зона и сдача напечатаны |
| 01:54 | `deadline.mjs set ... --minutes 120` | да | «срок поставлен ... до 03:54» |
| 01:54 | раздел 3: `npm ci --no-audit --no-fund` | да | added 28 packages, `@typescript/typescript-darwin-arm64` на месте, `node_modules` 70 МБ |
| 01:56 | раздел 3: `python series/tools/fetch-music.py` | да | «треков 19 из 19», 97 МБ |
| 01:57 | раздел 9: node, python, пакеты, окружение | да | v24.13.1; `/Users/lucky/maizen-bin/python`, `3.12.13 /Users/lucky/maizen-venv`; `ok`; три пути и имя сессии; «SANCHO_ нет» |
| 01:57 | раздел 9: `which ffmpeg ffprobe` | да | оба в `/opt/homebrew/bin` |
| 01:57 | раздел 9: кодеки `libx264`, `h264_videotoolbox`, `libvorbis` | **нет** | есть `libx264` и `h264_videotoolbox`, **`libvorbis` нет** |
| 01:57 | раздел 9: фильтры `drawtext`, `loudnorm`, `silencedetect` | **нет** | есть `loudnorm` и `silencedetect`, **`drawtext` нет** |
| 01:57 | `brew install ffmpeg-full` (пробный прогон `--dry-run`) | не ставил | формула есть (9.1, keg-only), но brew хочет поставить около 60 новых формул и обновить 16 общих библиотек (lame 3.100 -> 4.0, x265 4.2 -> 4.3, libvpx, svt-av1, dav1d, libpng, zstd, xz и другие). На них собран нынешний ffmpeg 8.1.1, которым пользуется Roblox. Решает владелец |
| 01:57 | раздел 9: Chrome | да | `/Applications/Google Chrome.app`, 158.0.8127.38 |
| 01:58 | раздел 6: `ai-watch.mjs pause` | да | «на паузе: критик кадров, вычитка реплик, разметка заметок» |
| 01:58 | раздел 6: `open.mjs --no-window` | да | «сервер запущен, pid 86427», слушает только 127.0.0.1:4747 и 127.0.0.1:4760 |
| 01:58 | `curl http://127.0.0.1:4747/api/ping` | да | `{"ok":true,"name":"maizen-studio","version":"2.0.0",...,"port":4747}` |
| 01:58 | замок движка, Roblox Studio | да | «замок свободен», Roblox Studio не запущена |
| 01:58 | самотест: `gpu.mjs run ... -- bash install.sh` | да | все обязательные строки «да»: Версия кода c59db8b, Node 24.13.1, Страница рендера (Chrome), ffmpeg · h264_videotoolbox, WebGPU · apple metal-3, Тестовая сцена (кадр 7 мс), Детерминизм 5c9ed77ad02c, Кодирование 10 кадров. «нет · Библиотека ассетов» (норма). «Готово: Sancho Engine установлен, рендер проверен.» 7,2 с |
| 01:59 | `npm run typecheck` | да | `tsc -p . --noEmit` без ошибок |
| 01:59 | тесты движка (5 файлов, `--test-concurrency=2`, через очередь) | да | tests 30, pass 30, fail 0, skipped 0; 7,3 с |
| 02:00 | `roles.mjs pipeline` | да | девять шагов конвейера, от «Сценарий» до «Выпуск» |
| 02:00 | `notes.mjs list --open --scene ep3-wolves` | да | «заметок 0 из 41» |
| 02:00 | `assets.mjs status`, `review.mjs gate --ep ep3-wolves --for animation` | да | «ep3-wolves: листа нет»; ворота: код 6, «листа героев и реквизита ещё нет» (так и должно быть до листа) |
| 02:00 | студия в браузере, `http://127.0.0.1:4747/` | да | открылась, в шапке сессия «Mac: ep3-wolves» и срок, лента событий идёт |
| 02:00 | `git status --short` (оба репозитория) | да | пусто |
| 02:02 | отчёт отправлен, срок установки закрыт | да | коммит «Mac: setup report»; первый `git push` отклонён (ПК отправил свои коммиты), после `git pull --rebase --autostash` ушёл |
| 02:03 | пришли правки ПК «две машины»: `node studio/tools/machines_test.mjs`, `open.mjs --restart --no-window`, `session.mjs hello` | да | «машины студии: все проверки прошли»; сервер перезапущен, ping отвечает; «Роль: Аниматор (Mac, фильм ep3-wolves)» уже по имени из `studio/roles.json` |
| 02:09 | владелец о ffmpeg: «лучший вариант бери» | | выбрана статическая сборка без brew; срок 30 минут |
| 02:09 | загрузка `ffmpeg.zip` и `ffprobe.zip` по адресам из `sancho-engine/packages/desktop/vendor.json` (цель `mac-arm64`) | да | SHA256 и размер обоих архивов сошлись с замком (28395699 и 28317701 байт); подпись обоих файлов цела; файлы побайтно те же, что в комплекте движка на этом Mac |
| 02:10 | `ffmpeg` и `ffprobe` положены в `~/maizen-bin` | да | в окружении Maizen `which ffmpeg ffprobe` -> оба в `/Users/lucky/maizen-bin`, версия 9.0.2; вне окружения по-прежнему `/opt/homebrew/bin/ffmpeg` 8.1.1 |
| 02:11 | раздел 9: кодеки и фильтры | да | `libx264`, `h264_videotoolbox`, `libvorbis`; `drawtext`, `loudnorm`, `silencedetect` |
| 02:11 | короткие пробы | да | `drawtext` с кириллицей и шрифтом `studio/fonts/DejaVuSans-Bold.ttf`: кадр открыт, надпись читается; `libvorbis`: ogg 1 с; `h264_videotoolbox` и `libx264`: по 30 кадров |
| 02:12 | самотест и тесты движка на новом ffmpeg (через очередь) | да | самотест: все строки «да», «Окружение ... ffmpeg version 9.0.2», детерминизм тот же 5c9ed77ad02c; тесты: pass 30, fail 0, skipped 0 |
| | проба рендера `tour.json` | не делалась | нужна библиотека города `series/tests/town/lib` с ПК (раздел 4) |

### Что не вышло и почему

1. **ffmpeg от Homebrew без `libvorbis` и `drawtext`** (закрыто в 02:10). Формула `ffmpeg` (8.1.1) собрана без них, а `ffmpeg-full` через brew обновляет 16 библиотек под ffmpeg Roblox, поэтому brew не запускался. По слову владельца поставлена статическая сборка 9.0.2 из замка движка, только для сессий Maizen (`~/maizen-bin` стоит первым в `PATH` в `~/maizen-env.sh`).
2. **Проба рендера** ждёт перенос файлов с ПК.

### Что сделано иначе, чем в инструкции

- **Python 3.12 не из brew, а из uv** (уже стоял на Mac). Результат тот же, что просит раздел 9: `python` из `~/maizen-venv`, версия 3.12.13. Brew не запускался совсем.
- **Тяжёлое идёт через две очереди сразу.** На этом Mac есть общее правило: тяжёлые задачи запускать через `workspace.py run-heavy` (один замок на всю машину, ждёт память, требует 10 ГБ свободного диска). Чтобы не спорить ни с ним, ни с правилом студии, самотест и тесты шли так: `python3 .../workspace.py run-heavy -- node studio/bin/gpu.mjs run --session "Mac: ep3-wolves" --label ... -- <команда>`. Обе очереди отработали, задача одна.
- Студию открыл в панели браузера Claude, а не командой `open` (чтобы не выводить окно поверх чужой работы).

### Что нужно от владельца

1. **Дописать в `~/.zshrc`:** `alias maizen='source ~/maizen-env.sh && cd ~/maizen && claude'`. Дальше сессии Maizen запускать командой `maizen`.
2. **Перенести с ПК** (раздел 4): библиотеку города `town-lib` (315 МБ, обязательно для пробы рендера), текстуры `textures-26.3` (12 МБ, желательно). Звуки игры (1,3 ГБ, там волк) только если освободится место.
3. **Диск.** Свободно около 11 ГБ из 460 (98% занято). Общая очередь тяжёлых задач этого Mac не запускает задачу, если свободно меньше 10 ГБ. Сейчас запас около 1 ГБ: библиотека города влезет, звуки игры и кэш рендера фильма уже нет. До рендера фильма нужно освободить хотя бы 10-15 ГБ.

### Что передать «Инженеру студии»

- `studio/night/mac-setup.md`, раздел 1: на Mac с Homebrew 7 `brew install python@3.12` и `brew install ffmpeg-full` обновляют общие библиотеки даже с `HOMEBREW_NO_INSTALL_UPGRADE=1` (4 и 16 штук). Рабочая замена без brew, проверена на этом Mac: Python из uv (`uv python install 3.12`, потом `python3.12 -m venv`), ffmpeg и ffprobe из замка движка (`packages/desktop/vendor.json`, цель `mac-arm64`: два архива, сверка SHA256, файлы в `~/maizen-bin`). Строка про `/opt/homebrew/opt/ffmpeg-full/bin` в `~/maizen-env.sh` тогда не нужна.
- `mac-setup.md`, раздел 9: формула `ffmpeg` (8.1.1) подтверждённо без `libvorbis` и `drawtext`. Самотест при этом пишет «да · ffmpeg». С ffmpeg в `~/maizen-bin` раздел 9 проходит целиком, движок берёт его как системный (в дереве нет `.cache/vendor`).
- `mac-setup.md`, раздел 9: тесты движка на Mac печатают итог строками `ℹ fail 0`, `ℹ skipped 0`, а не `# fail 0`.
- `mac-setup.md`, раздел 9: самотест печатает «да · Ресурсы машины» (в инструкции ждали «нет»). «Ядра не ограничены (не Windows)», приоритет BelowNormal: как и описано.
- `studio/lib/resources.mjs:162-177, 229-241`: в `~/maizen-data/server.log` при старте «nvidia-smi не запустился: spawn nvidia-smi ENOENT» и «PowerShell не запустился: spawn powershell.exe ENOENT». Работе не мешает.
- Заметки: при первом запуске в `~/maizen-data/notes.json` попали все 41 заметка из git (38 открытых, фильмы ПК). Сессия Mac смотрит только `--scene ep3-wolves`, но в студии Mac вкладка «Заметки» показывает чужие.
- Правило движка `asset` (ADR 0017) в `work/win` ещё нет: лист на Mac проверяют только `assets.mjs check` и ворота.

### Дальше

Задание координатора `studio/night/mac-task.md` прочитано: лист героев и реквизита `series/ep3-wolves/assets.json` по сценарию `script/a1-a5.txt` и README, список недостающего в движке для инженера. Сцены не ставятся, голоса не заказываются, фильм не рисуется, пока лист не одобрен владельцем и ворота `review.mjs gate --ep ep3-wolves --for animation` не дадут код 0.
