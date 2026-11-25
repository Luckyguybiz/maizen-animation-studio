# Как поднять студию на Mac

Для чего: на Mac работает своя сессия Claude Code и делает **другой фильм**, пока Windows-ПК делает свои. Общее у них одно: репозитории на GitHub. Сайт проверки для менеджера остаётся на ПК.

Mac: Apple Silicon (M1 и новее), macOS, без видеокарты NVIDIA. Движок рисует через Metal, ему NVIDIA не нужна.

На этом же Mac идёт работа Roblox (`~/sancho-engine`, `~/Roblox Истории Claude`). Поэтому всё, что нужно студии Maizen, ставится **рядом и не меняет общее окружение**: переменные и `python` живут в своём файле `~/maizen-env.sh`, а не в `~/.zprofile`.

Папки на Mac (латиницей, без пробелов):

| Папка или файл | Что там |
|---|---|
| `~/maizen` | проект (репозиторий студии) |
| `~/maizen/sancho-engine` | движок (второй репозиторий) |
| `~/maizen-venv` | Python и его пакеты для инструментов серии |
| `~/maizen-bin/python` | команда `python` для инструментов (ведёт в `~/maizen-venv`) |
| `~/maizen-env.sh` | окружение студии: подключается только в сессиях Maizen |
| `~/maizen-data` | данные студии Mac (заметки, одобрения, журналы, очередь); вне git |
| `~/maizen-game` | файлы игры Minecraft 26.3 (jar, звуки), если переносили |
| `~/ai-voice/work` | дубли голосов (как `E:/ai-voice/work` на ПК) |

Проверено только по коду, на настоящем Mac ещё не запускалось. Что не вышло, записывай и говори координатору.

---

## 0. Что делает владелец руками

Здесь нужны пароль Mac, вход в аккаунты или флешка. Агент этого не делает.

1. **Homebrew** (установщик программ), если его ещё нет (`brew --version`; для Roblox он, скорее всего, уже стоит). В «Терминале»:
   ```
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```
   Он спросит пароль Mac и сам поставит Xcode Command Line Tools (это долго). В конце он напишет «Next steps»: выполни две строки оттуда (они добавляют `brew` в `~/.zprofile`). Закрой и открой «Терминал».
2. **Claude Code.** Скорее всего, уже есть. Если нет: `curl -fsSL https://claude.ai/install.sh | bash`.
3. **Вход в GitHub** (оба репозитория закрытые). Когда агент поставит `gh` (раздел 1), проверь `gh auth status`. Не вошёл или нет доступа к `Luckyguybiz/maizen-animation-studio`:
   ```
   gh auth login        (GitHub.com, HTTPS, Login with a web browser)
   gh auth setup-git
   ```
4. **Имя для коммитов**, если на Mac его ещё нет (проверка: `git config --global user.name`): то же, что на ПК.
   ```
   git config --global user.name "..."
   git config --global user.email "..."
   ```
5. **Перенести файлы с ПК** (раздел 4): флешкой, внешним диском или через Google Drive.
6. **Ключ ElevenLabs** пока не нужен (раздел 5).
7. Mac во время работы включён, ты вошёл в свою учётную запись, крышка ноутбука открыта (или подключён монитор). Рисование через Metal не работает без вошедшего пользователя. Если при первом рендере macOS спросит доступ Chrome к «Связке ключей», решаешь ты.
8. **Запуск сессий Maizen.** Когда агент сделает `~/maizen-env.sh` (раздел 1), допиши в `~/.zshrc` строку:
   ```
   alias maizen='source ~/maizen-env.sh && cd ~/maizen && claude'
   ```
   Дальше Claude Code для этого проекта запускай только командой `maizen` в новом окне «Терминала». Сессии Roblox запускай как раньше: окружение Maizen их не касается.

---

## 1. Что поставить

Сначала посмотреть, что уже есть (работа Roblox пользуется теми же программами):

```
brew --version; git --version; gh --version; node --version; python3.12 --version
ffmpeg -version | head -1; ls -d "/Applications/Google Chrome.app"
```

Ставить **только то, чего нет**, и не обновлять то, что стоит (обновление могло бы сломать работу Roblox):

```
export HOMEBREW_NO_INSTALL_UPGRADE=1
brew install git gh python@3.12          # только недостающие из этих
brew install node                        # только если node нет или он старше 24
brew install ffmpeg-full                 # см. ниже про ffmpeg
brew install --cask google-chrome        # только если Chrome нет в /Applications
```

| Программа | Нужна версия | Зачем |
|---|---|---|
| Node | 24 или новее (на ПК 24.19) | движок и студия (`sancho-engine/package.json:11-12`) |
| Python | 3.11 или новее (ставим 3.12) | инструменты серии `series/tools/*.py`, карточки листа `studio/tools/asset-cards.py` |
| ffmpeg и ffprobe | с `libx264`, `h264_videotoolbox`, `libvorbis`, фильтрами `drawtext`, `loudnorm`, `silencedetect` | сборка роликов и звука; `drawtext` нужен шрифту слов новой библиотеки (`font-page.ts`) и листам кадров, `libvorbis` нотной музыке (`series/tools/noteblock-music.py:140`) |
| Google Chrome | в папке `/Applications` | движок рисует кадры в Chrome без окна (`sancho-engine/packages/platform/src/programs.ts:36`) |
| git, gh | любые свежие | репозитории и вход в GitHub |

**ffmpeg.** Обычная формула Homebrew `ffmpeg` с 2025 года может быть собрана без `drawtext` и `libvorbis`; в `ffmpeg-full` они есть. Если формулы `ffmpeg-full` нет, поставь `ffmpeg` и проверь его командами раздела 9. Если brew просит `brew unlink ffmpeg` (конфликт): остановись и спроси владельца, этим ffmpeg может пользоваться работа Roblox. `~/maizen-env.sh` ставит `ffmpeg-full` первым только для сессий Maizen.

**bash от Homebrew не нужен.** `sancho-engine/install.sh` работает и в `/bin/bash` 3.2. Единственный скрипт с `mapfile`, `series/ep2-beach/tools/build-film.sh:18`, относится к пляжу, лежит в git с окончаниями строк Windows (CRLF) и на Mac не запускается.

**Minecraft Java Edition 26.3** на Mac ставить не обязательно: текстуры есть в git, а звуки можно перенести (раздел 4). Если всё же ставить: `brew install --cask prismlauncher`, войти своим аккаунтом, один раз запустить версию 26.3.

**Python для инструментов:** отдельное окружение вне проекта.
```
python3.12 -m venv ~/maizen-venv
~/maizen-venv/bin/pip install numpy Pillow soundfile
```
Torch, Qwen и прочие пакеты локальной озвучки на Mac не нужны: те инструменты работают только с NVIDIA.

**Окружение студии.** Не в `~/.zprofile` (его читает и работа Roblox), а в своём файле:

```
mkdir -p ~/maizen-bin ~/maizen-data ~/ai-voice/work ~/maizen-game
cat > ~/maizen-bin/python <<'EOF'
#!/bin/sh
exec "$HOME/maizen-venv/bin/python" "$@"
EOF
chmod +x ~/maizen-bin/python
cat > ~/maizen-env.sh <<'EOF'
# Окружение Maizen Animation Studio: только для сессий этого проекта (alias maizen в ~/.zshrc)
export PATH="$HOME/maizen-bin:$PATH"
if [ -x /opt/homebrew/opt/ffmpeg-full/bin/ffmpeg ]; then export PATH="/opt/homebrew/opt/ffmpeg-full/bin:$PATH"; fi
export STUDIO_VOICE_DIR="$HOME/ai-voice/work"
export STUDIO_DATA_DIR="$HOME/maizen-data"
export MAIZEN_SESSION="Mac: ep3-wolves"
# export STUDIO_PORT=4748 STUDIO_GATE_PORT=4761   # если 4747 или 4760 заняты
unset SANCHO_LIBRARY SANCHO_ACCEPTANCE
EOF
```

Зачем каждая строка:
- `python`: инструменты зовут `python`, а на Mac есть только `python3` (`studio/tools/assets.mjs:77,80`, `studio/lib/aiwatch.mjs:112`, `series/ep2-beach/tools/build-film.sh:30`). Обёртка даёт `python` из `~/maizen-venv` и не подменяет `python3`, которым пользуется Roblox.
- `STUDIO_VOICE_DIR`: где дубли голосов (`studio/lib/common.mjs:11`, иначе `E:\ai-voice\work`).
- `STUDIO_DATA_DIR`: данные студии вне git (`studio/lib/common.mjs:13`). Иначе студия Mac пишет в отслеживаемые `studio/data/notes.json` и `soft.json`: `git pull --autostash` на них ссорится с ПК, номера заметок совпадают (`studio/lib/notes.mjs:32`), а агент Mac видит открытые заметки фильмов ПК. Тот же путь читает журнал трат ElevenLabs (`studio/tools/eleven_gate.py:37`).
- `MAIZEN_SESSION`: имя сессии по умолчанию для `gpu.mjs`, `run.mjs`, `event.mjs`. Фильм другой: поменяй имя.
- `unset SANCHO_*`: эти переменные для работы Roblox; с ними самотест и тесты движка ведут себя иначе (раздел 9).

**Пока Claude Code запущен не командой `maizen`**, начинай каждую команду с `source ~/maizen-env.sh && `. Проверка: `source ~/maizen-env.sh && which python && echo "$STUDIO_DATA_DIR"` печатает `~/maizen-bin/python` и `~/maizen-data` полными путями.

---

## 2. Склонировать репозитории

```
git clone -b main https://github.com/Luckyguybiz/maizen-animation-studio.git ~/maizen
git clone -b work/win https://github.com/Luckyguybiz/sancho-engine.git ~/maizen/sancho-engine
```

- Движок только в `~/maizen/sancho-engine` и только ветка `work/win`. Инструменты ищут его там (`series/tools/render-film.py:37`, `studio/lib/common.mjs:10`).
- **Старый `~/sancho-engine` (ветка `main`, проект Roblox) не брать и не трогать.** Папку `~/Roblox Истории Claude` тоже не трогать: это другой проект.
- **Файл `sancho-engine/CLAUDE.md` не про этот проект** (там правила команды Roblox: `land.mjs`, `run-heavy`, `sync_all.py`, пути `/Users/lucky/...`). Его не выполнять. Правила этого проекта: `~/maizen/CLAUDE.md`. Если общие правила Claude на этом Mac (`~/.claude/CLAUDE.md`, `~/CLAUDE.md`) написаны для Roblox, к этому проекту они не относятся; где они спорят с `~/maizen/CLAUDE.md`, спроси владельца.

---

## 3. Установить зависимости

```
cd ~/maizen/sancho-engine
npm ci --no-audit --no-fund
```

- `node_modules` с ПК **не копировать**: там программы для Windows. Замок `package-lock.json` знает и сборку TypeScript для Mac (`@typescript/typescript-darwin-arm64`).
- `install.sh` из раздела 9 сделает `npm ci` ещё раз: это нормально.
- У студии (`studio/`) своих пакетов нет, ставить ничего не нужно.
- Библиотека музыки (Kevin MacLeod, около 97 МБ, нужна монтажу; качает через `curl`): `source ~/maizen-env.sh && cd ~/maizen && python series/tools/fetch-music.py`. Список треков `series/sounds/music-km/catalog.json` хранит пути этой машины, у каждой машины он свой.

---

## 4. Что перенести с ПК

В git этого нет. Координатор на ПК может сам сложить всё в папку `E:\to-mac` (только копирование, в проекте ничего не меняется):

```
New-Item -ItemType Directory -Force E:\to-mac
Copy-Item -Recurse "E:\Манйкрафт Анимации Майзен\series\tests\town\lib" E:\to-mac\town-lib
Copy-Item -Recurse "E:\Манйкрафт Анимации Майзен\sancho-engine\.cache\blocky\textures-26.3" E:\to-mac\textures-26.3
# по желанию: сама игра (41 МБ) и её звуки (1,3 ГБ: волк, голем, панда и др.; в git их нет)
Copy-Item "C:\Users\LUCKY\AppData\Roaming\PrismLauncher\libraries\com\mojang\minecraft\26.3\minecraft-26.3-client.jar" E:\to-mac\
Copy-Item -Recurse "C:\Users\LUCKY\AppData\Roaming\PrismLauncher\assets" E:\to-mac\assets
```

| Что | Размер | Нужно ли |
|---|---|---|
| библиотека города `series/tests/town/lib` | 315 МБ | **да**: из git её не собрать; в ней позы (103) и шрифт слов, которые новая библиотека берёт оттуда (`series/tools/town-lib-extras.py:1-14`), и на ней проба рендера |
| текстуры `textures-26.3` | 12 МБ | желательно: точно как на ПК, с нашим предметом «кольцо». Без переноса их можно сделать из git (ниже) |
| звуки игры `PrismLauncher\assets` | 1,3 ГБ | если фильму нужны звуки, которых нет в `series/sounds` (в git из мобов только allay, bat, evocation_illager, villager; волка нет) |
| игра `minecraft-26.3-client.jar` | 41 МБ | нет: только чтобы распаковать текстуры заново |
| дубли голосов `E:\ai-voice\work\<фильм>` | 0,2-0,5 ГБ | только если Mac возьмёт эпизод 1 или пляж; для нового фильма не нужно |

На Mac (флешка видна как `/Volumes/ИМЯ_ФЛЕШКИ`):
```
SRC="/Volumes/ИМЯ_ФЛЕШКИ/to-mac"
mkdir -p ~/maizen/sancho-engine/.cache/blocky ~/maizen/series/tests/town
cp -R "$SRC/town-lib" ~/maizen/series/tests/town/lib
cp -R "$SRC/textures-26.3" ~/maizen/sancho-engine/.cache/blocky/textures-26.3
cp "$SRC/minecraft-26.3-client.jar" ~/maizen-game/      # если переносили
cp -R "$SRC/assets" ~/maizen-game/assets               # если переносили звуки
```

**Текстуры без переноса.** В git лежит копия тех же текстур игры 26.3 для пляжа (`series/ep2-beach/textures`, 12 МБ). От копии ПК она отличается одним файлом (`block/packed_ice.png`), лишней папкой `entity/chicken` и тем, что в ней нет кольца:
```
cd ~/maizen
cp -R series/ep2-beach/textures sancho-engine/.cache/blocky/textures-26.3
node studio/tools/custom-item.mjs sancho-engine/.cache/blocky/textures-26.3
```

**Не переносить:**
- `sancho-engine/.cache/segments` (16 ГБ): кэш кусков привязан к Chrome, ffmpeg и кодеку ПК, на Mac он бесполезен;
- `node_modules`;
- `D:\maizen-models`, `E:\ai-voice\models`, `cache`, `music`, `tools`: это модели для NVIDIA;
- `studio\data`: журналы, одобрения, коды доступа у Mac свои (`~/maizen-data`);
- готовые ролики `*.mp4`.

---

## 5. Ключи

- **Ключи не пишутся ни в какие файлы**, ни в git, ни в чат, ни в вывод команд. Агент их не печатает.
- **GitHub:** через `gh auth login` (раздел 0). Токен в файлы не класть.
- **ElevenLabs (`ELEVENLABS_API_KEY`, его читает `series/tools/voice-eleven.py:80`):** нужен только монтажёру на шаге «Голоса». Аниматору на Mac он не нужен, поэтому сейчас его не ставим.
  - Где заказывать голоса фильма Mac, решает координатор. Журнал трат у каждой машины свой (`studio/lib/budget.mjs:8`, `studio/tools/eleven_gate.py:37-38`), лимит 20 000 знаков в день (`studio/budget.json`) каждая машина считает отдельно. Две машины могут потратить вдвое больше.
  - Когда координатор скажет, владелец сам кладёт ключ в «Связку ключей» macOS (команда спросит ключ, вставь его):
    ```
    security add-generic-password -a "$USER" -s elevenlabs -w
    ```
    и дописывает в **`~/maizen-env.sh`** (не в `~/.zprofile`: там ключ видели бы все программы, и Roblox тоже) строку, которая берёт ключ оттуда (сам ключ в файле не лежит):
    ```
    export ELEVENLABS_API_KEY="$(security find-generic-password -a "$USER" -s elevenlabs -w 2>/dev/null)"
    ```

---

## 6. Запуск студии (без окна Edge)

```
source ~/maizen-env.sh && cd ~/maizen
node studio/bin/ai-watch.mjs pause --why "Mac: без локальных моделей" --session "$MAIZEN_SESSION"
node studio/bin/open.mjs --no-window
open http://127.0.0.1:4747/
```

- **Студию запускать только из окружения Maizen** (`maizen` или `source ~/maizen-env.sh`). Сервер, запущенный без него, пишет данные в `studio/data` внутри git.
- **Пауза сторожа обязательна.** С `--no-window` сторож не стартует (`studio/bin/open.mjs:31, 50-55`), но `ai.mjs report` сам запускает его, если пауза не стоит (`studio/bin/ai.mjs:378`). Пауза без `--hours` бессрочная.
- **Всегда `--no-window`.** Без него `open.mjs` ищет Edge по путям Windows и падает (`studio/bin/open.mjs:35-48, 64-75`). Студия открывается в обычном браузере.
- `studio/start.cmd`, `start.vbs`, ярлык `install-shortcut.ps1`: только для Windows, на Mac не нужны.
- Перезапуск после правки студии: `node studio/bin/open.mjs --restart --no-window`.
- Остановить (только студию Maizen, по её номеру процесса):
  ```
  node -e "fetch('http://127.0.0.1:4747/api/ping').then(r=>r.json()).then(j=>process.kill(j.pid))"
  ```
  Не `kill $(lsof -ti tcp:4747)`: так можно убить чужую программу на этом порту.
- Порт 4747 занят (сервер выходит с кодом 3, `studio/server.mjs:1332`): открой строку `STUDIO_PORT` в `~/maizen-env.sh` и открывай `http://127.0.0.1:4748/` (`studio/lib/common.mjs:23`). Второй порт студии, 4760 (сайт проверки, `studio/lib/gate.mjs:20`), слушает только 127.0.0.1; занят, студия работает без него.
- Смотреть студию Mac с ПК (по желанию): владелец включает на Mac «Удалённый вход» (Настройки, Основные, Общий доступ), на ПК `ssh -L 4848:127.0.0.1:4747 ИМЯ@АДРЕС_MAC`, в браузере ПК `http://127.0.0.1:4848/`.

---

## 7. Что на Mac не работает и чем заменить

| Что | На Mac | Что делать |
|---|---|---|
| Локальные модели (критик кадров, вычитка реплик, `ai.mjs ask`, `look`) | нет: собраны под CUDA, веса на `D:` (`studio/bin/ai.mjs:37`, `studio/models.json:3`) | сторож на паузе (раздел 6). Кадры смотри сам по снимкам `--stills`, в итоге пиши «без локальной модели». Разделы `CLAUDE.md` «Машина» (C:, D:, карта 8 ГБ) и «Локальные модели» на Mac не действуют |
| `ai.mjs report --wait 20` | на паузе сторожа отвечает сразу (`studio/bin/ai.mjs:372-378, 404`) | не жди |
| `nvidia-smi`, вкладка «Машина» | графиков видеокарты нет, диски C: D: E: «нет» | это нормально |
| Очередь `gpu.mjs` | работает, одно место; ядра не ограничивает, только приоритет (`studio/lib/machine.mjs:36-44`) | всё тяжёлое только через неё; `--need-vram` на Mac ничего не ждёт (`studio/bin/gpu.mjs:263`) |
| Туннель сайта проверки | **не поднимать** | сайт живёт на ПК. Два туннеля на одном порту VPS сбивают друг друга (`studio/bin/tunnel.mjs:97-100`) |
| `ai.mjs down`, `ai-watch.mjs stop` | останавливают через `taskkill`, на Mac процесс остаётся (`studio/bin/ai.mjs:114`, `studio/bin/ai-watch.mjs:60`) | `node studio/bin/ai-watch.mjs status` покажет pid, потом `kill <pid>` |
| `run.mjs --shell` | идёт через `cmd.exe` (`studio/bin/run.mjs:164`) | не использовать |
| Локальная озвучка (Qwen TTS, `make-voices.py`, `voice-ep1.py` и др.) | только NVIDIA (`device_map='cuda:0'`) | не нужна: голоса только ElevenLabs v4 |
| Пути `E:/ai-voice/...` в инструментах (`series/tools/film.py:28`, `assemble.py:24`, `stagekit.mjs:303`, `voice-eleven.py:36`, `ep2-beach/tools/ep2lib.py:12`, `ep2-beach/tools/build-film.sh:32`) | на Mac голосов «нет»; `film.py:185` молча собирает фильм без голосов | общие инструменты сам не правь: это работа «Инженера студии» |
| Планы эпизода 1 и пляжа | в них пути `E:/...` (112 файлов в `series/episode1`, `series/ep2-beach`, `series/scenes`) | на Mac их не рисовать, не пересобирать и не коммитить |
| Листы кадров `series/tools/sheets.py:32,78,137` | ffmpeg падает: шрифта `C:/Windows/Fonts/arialbd.ttf` нет | сказать инженеру |
| Карточки листа `studio/tools/asset-cards.py:21` | шрифтов Windows и Linux нет, берётся встроенный шрифт Pillow, русские имена могут выйти квадратиками | сказать инженеру; карточки всё равно открыть и проверить глазами |
| Шрифт слов в библиотеке мира | на ПК Arial Black (`series/tests/town/lib/fonts/words.log`) | чтобы было как на ПК: `font-page.ts ... --font "/System/Library/Fonts/Supplemental/Arial Black.ttf"` |
| `build-film.sh` пляжа | CRLF и `mapfile` | на Mac не запускать |
| Сон Mac | рендер встаёт на паузу | долгую команду начинай с `caffeinate -dims`, например `node studio/bin/gpu.mjs run ... -- caffeinate -dims node ...` |

---

## 8. Как Mac работает вместе с ПК

**Разные фильмы.** Mac ведёт один фильм (какой, говорит координатор, например `ep3-wolves`). ПК его не трогает. Mac не трогает `episode1` и `ep2-beach`. Один фильм рисуется на одной машине: куски с разных машин не склеиваются (`sancho-engine/packages/render/src/node/encode.ts:105-110`).

**Имя и роль.** Имя сессии: `Mac: <фильм>`, например `Mac: ep3-wolves` (то же, что `MAIZEN_SESSION` в `~/maizen-env.sh`). В начале каждой сессии, до работы:
```
node studio/bin/session.mjs hello --session "Mac: ep3-wolves" --model <твоя модель> --role animator --what "Mac, фильм ep3-wolves"
```
Без `--role` проверка `roles.mjs check` не знает роли сессии. Роль записывается в данные студии Mac (`~/maizen-data/agents.json`), в git её нет: инженер студии дописывает эту сессию в `studio/roles.json` (зона `series/ep3-wolves/**`). Сейчас у `series/ep3-wolves/plan.json` владельца нет (`roles.mjs who`), у `series/*/scenes/**` и `series/<фильм>/assets.json` владелец роль «Аниматор».

**Перед работой:**
```
source ~/maizen-env.sh && cd ~/maizen
git status --short
git pull --rebase --autostash
git -C sancho-engine pull --ff-only
node studio/bin/notes.mjs list --open --scene ep3-wolves
```
`git status --short` не пустой без твоих правок (например, изменён `studio/data/notes.json`): студию запускали без окружения Maizen; остановись и скажи координатору. Git пишет о конфликте: остановись, ничего не удаляй, скажи координатору. Заметки смотри только своего фильма (`--scene <фильм>`).

**Сдать работу (только свои файлы, только по путям):**
```
node studio/bin/roles.mjs check --session "Mac: ep3-wolves" <файлы>
git add -- <файлы> && git commit -m "..." -- <файлы>
git pull --rebase --autostash
git push
```
- Никогда `git add -A`, `git commit` без путей, `git push --force`.
- В движок (`sancho-engine`) Mac не коммитит и не пушит: это зона инженера.
- **`studio/data/notes.json` с Mac не коммитить.** С окружением Maizen студия Mac его и не трогает. Заметки к фильму Mac живут на Mac (`~/maizen-data/notes.json`).
- Журнал Mac: свой файл `studio/night/mac-<фильм>.md` (строка на шаг: время, что сделано, что нет). Так он не спорит с журналом ПК.

**Одобрения у каждой машины свои** (данные студии не в git). Сайт менеджера на ПК ролики Mac не видит. Анимацию и лист героев фильма Mac одобряет владелец в студии Mac (вкладка «Эпизод» или `http://127.0.0.1:4747/review`) или словами в чате: тогда агент пишет `node studio/bin/review.mjs owner-said --ep <фильм> [--what assets|montage] --quote "слова владельца"`. Сам себе одобрение агент не ставит.

**Тяжёлое: одна задача на машину, через очередь:**
```
node studio/bin/gpu.mjs run --session "Mac: ep3-wolves" --label "что делаю" -- <команда>
```
Работа Roblox на этом Mac свою очередь (`run-heavy`) ведёт отдельно, `gpu.mjs` её не видит. Общий у них только замок рендера движка (`sancho-engine/packages/platform/src/slot.ts:16-21`, один на пользователя). Перед тяжёлым посмотри, свободен ли он:
```
cat "$(node -p 'require("os").tmpdir()')/sancho-engine-locks-$(id -u)/heavy.lock" 2>/dev/null || echo "замок свободен"
```
Замок занят или идёт Roblox Studio: тяжёлое не запускай, подожди или спроси владельца.

**Сроки, события, заметки** работают и без сервера: `deadline.mjs`, `event.mjs`, `notes.mjs`, `review.mjs` (событие пишется в файл, если сервер молчит).

**Правило владельца 26.11.2026: сначала герои и реквизит.** До постановки первой сцены готовится лист: каждый герой в каждом костюме (переодевание отдельной строкой), каждый предмет, моб, место. Всё это моделью или иконкой (карточкой), лист показывается владельцу и одобряется. Подробно: `studio/README.md`, раздел «Лист героев и реквизита».
- Инструмент: `node studio/tools/assets.mjs collect|cards|check|status --film <фильм>` (лист `series/<фильм>/assets.json`, карточки `series/<фильм>/assets/`). Он в git.
- Ворота перед анимацией: `node studio/bin/review.mjs gate --ep <фильм> --for animation` (код 0: лист одобрен и в планах только то, что в нём; код 6: нельзя).
- `collect` собирает лист по планам. У нового фильма планов ещё нет, а чернового списка сценариста (`series/<фильм>/script/assets-draft.txt`) у `ep3-wolves` пока нет: лист пишется по сценарию (`series/<фильм>/script/*.txt`), или попроси черновик у сценариста через координатора.
- Правило движка `asset` (ADR 0017: план рисует только то, что в одобренном листе) пока лежит в ветке `work/reach` (коммит `13a5d4b`), а не в `work/win`. Пока инженер его не перенесёт, движок на Mac лист не проверяет; проверяют `assets.mjs check` и ворота выше.

---

## 9. Первая проверка

Из `~/maizen`, по порядку, в окружении Maizen. На каждый шаг запиши: да или нет и что напечатало.

```
source ~/maizen-env.sh && cd ~/maizen
node --version
which python && python -c "import sys; print(sys.version.split()[0], sys.prefix)"
python -c "import numpy, PIL, soundfile; print('ok')"
echo "$STUDIO_DATA_DIR $STUDIO_VOICE_DIR $MAIZEN_SESSION"; env | grep '^SANCHO_' || echo "SANCHO_ нет"
which ffmpeg ffprobe
ffmpeg -hide_banner -encoders | grep -E "libx264|h264_videotoolbox|libvorbis"
ffmpeg -hide_banner -filters | grep -E "drawtext|loudnorm|silencedetect"
ls -d "/Applications/Google Chrome.app"
```

Должно быть: `v24...` или новее; `/Users/<ты>/maizen-bin/python` и `3.12... /Users/<ты>/maizen-venv`; `ok`; три пути и имя сессии, `SANCHO_ нет`; оба ffmpeg из одной папки (у `ffmpeg-full` это `/opt/homebrew/opt/ffmpeg-full/bin`); в списке кодеков все три имени; три строки фильтров; папка Chrome есть.

```
node studio/bin/gpu.mjs run --label "самотест движка" --cwd sancho-engine -- bash install.sh
```

Должно быть: строки `да · Версия кода`, `да · Node 24 и новее`, `да · Страница рендера`, `да · ffmpeg · аппаратный кодек: h264_videotoolbox`, `да · WebGPU в Chrome без окна · apple ...`, `да · Тестовая сцена рисуется`, `да · Детерминизм`, `да · Кодирование`. Строки `нет · Библиотека ассетов · не найдена` и `нет · Ресурсы машины` это норма (необязательные). Последняя строка: `Готово: Sancho Engine установлен, рендер проверен.`

```
(cd sancho-engine && npm run typecheck)
node studio/bin/gpu.mjs run --label "тесты движка" --cwd sancho-engine -- node --test --test-concurrency=2 packages/platform/test/platform.test.ts tests/regressions/no-system-programs.test.ts tests/regressions/render-blocky.test.ts tests/regressions/render-cache-key.test.ts tests/regressions/render-frames.test.ts
```

Должно быть: проверка типов без ошибок; у тестов в конце `# fail 0` и `# skip 0` (пропуск значит «нет Chrome» или «нет ffmpeg»).

Запусти студию (раздел 6), потом:

```
curl -s http://127.0.0.1:4747/api/ping
node studio/bin/roles.mjs pipeline
mkdir -p ~/maizen-try
node studio/bin/gpu.mjs run --label "проба рендера" --cwd sancho-engine -- caffeinate -dims node --no-warnings packages/backends/own/tools/render-blocky.ts ../series/tests/town/tour.json "$HOME/maizen-try/tour.mp4" --lib ../series/tests/town/lib --stills "$HOME/maizen-try/tour-stills"
ls ~/maizen-try/tour-stills
git status --short
```

Должно быть: `{"ok":true,"name":"maizen-studio",...}`; девять шагов конвейера (Сценарий, Подготовка: герои и реквизит, Анимация, Одобрение анимации, Голоса, Подгонка и финал анимации, Монтаж и звук, Одобрение монтажа, Выпуск); в `~/maizen-try/tour-stills` кадры города: JJ, Майки и сестра на улице (открой один и посмотри глазами); `git status --short` пустой. Для пробы рендера нужна перенесённая библиотека города (раздел 4).

Не ставить `SANCHO_LIBRARY` и `SANCHO_ACCEPTANCE=1`: с ними самотест и тесты ждут библиотеку ассетов проекта Roblox и падают.

---

## 10. Известные проблемы

- На настоящем Mac ничего из этого ещё не запускалось: всё выведено из кода.
- Инструменты постановки сделаны под эпизод 1 (`series/tools/stagekit.mjs:28`, `film.py:25`, `render-film.py:36-40`) и под пляж (`series/ep2-beach/tools/ep2lib.py`). У нового фильма (`ep3-wolves`, `ep4-pandas`, `ep5-golem`) пока есть только сценарий. Ему нужны свои инструменты в `series/<фильм>/tools` (как у пляжа) или общие с выбором фильма. Как именно, решают координатор и инженер.
- Планы хранят полные пути. План, собранный на Mac, получит пути `/Users/...`: на ПК его не нарисовать и во «Вживую» ПК он может не открыться.
- Одобрение черновика в студии Mac само запускает финальный рендер (`studio/lib/finalrun.mjs`), а он сделан под эпизод 1. Для фильма Mac это не проверено: спроси координатора до первого одобрения.
- Homebrew `ffmpeg` может быть без `libvorbis` или `drawtext`; есть ли формула `ffmpeg-full` и как она ставится рядом с `ffmpeg`, не проверено. Проверка раздела 9 это покажет.
- Версии на Mac (Node, Chrome, ffmpeg) будут другими, чем на ПК: кэш кусков у Mac свой, кадры с ПК побайтно не совпадут. Для одного фильма на одной машине это не мешает.
- В журнале сервера (`~/maizen-data/server.log`) каждые 10-15 с строки об ошибке PowerShell и `nvidia-smi` (`studio/lib/resources.mjs:162-177, 229-241`): замерщик Windows не стартует. Работе не мешает.
- `os.freemem()` на Mac считает мало свободной памяти (`studio/bin/ai.mjs:129`): `ai.mjs` выходил бы с кодом 5. Моделями на Mac мы не пользуемся.
- Порт 4747 и замок рендера движка в системной временной папке (`sancho-engine/packages/platform/src/slot.ts:16-21`) общие с работой Roblox на этом Mac. Очереди тяжёлого у проектов разные.
- `brew install` мог бы обновить программы, которыми пользуется Roblox; `HOMEBREW_NO_INSTALL_UPGRADE=1` это запрещает для уже стоящих, но зависимости новых формул brew может обновить сам.

---

## 11. Промт для Claude Code на Mac

Владелец открывает «Терминал» на Mac, запускает `claude` в домашней папке и вставляет текст ниже. Когда установка дойдёт до `alias maizen` (раздел 0, шаг 8), следующие сессии запускает уже командой `maizen`.

```
Ты агент студии Maizen Animation Studio (мультфильмы в стиле Minecraft про JJ и Майки). Работаешь на этом Mac (Apple Silicon, без NVIDIA) параллельно с Windows-ПК, где идут другие сессии. Фильм этого Mac: ep3-wolves (координатор может назначить другой). Имя твоей сессии: «Mac: ep3-wolves».

Задача сейчас: поднять студию на Mac и проверить её. Ставить сцены, заказывать голоса и рисовать фильм пока нельзя.

На этом Mac идёт работа Roblox (~/sancho-engine, ~/Roblox Истории Claude). Её папки не трогай, её программы не обновляй, ~/.zprofile не меняй. Если общие правила Claude на этом Mac (~/.claude/CLAUDE.md) про Roblox, к этому проекту они не относятся; где они спорят с ~/maizen/CLAUDE.md, спроси меня.

1. Проверь: brew --version, git --version. Нет Homebrew: остановись и попроси меня сделать раздел 0 инструкции, шаг 1 (нужен мой пароль).
2. Посмотри, что уже стоит: gh --version, node --version, python3.12 --version, ffmpeg -version | head -1, ls -d "/Applications/Google Chrome.app". Поставь только недостающее, с export HOMEBREW_NO_INSTALL_UPGRADE=1: brew install git gh python@3.12 (что нет), node (только если нет или старше 24), ffmpeg-full (формулы нет: ffmpeg), brew install --cask google-chrome (только если Chrome нет). Brew просит unlink или что-то удалить: остановись и спроси меня.
3. gh auth status. Не вошёл или нет доступа к репозиторию Luckyguybiz/maizen-animation-studio: попроси меня сделать gh auth login и gh auth setup-git и жди.
4. Склонируй репозитории. Если ~/maizen уже есть, ничего не перезаписывай и спроси меня.
   git clone -b main https://github.com/Luckyguybiz/maizen-animation-studio.git ~/maizen
   git clone -b work/win https://github.com/Luckyguybiz/sancho-engine.git ~/maizen/sancho-engine
5. Прочитай целиком ~/maizen/studio/night/mac-setup.md. Нет файла: git -C ~/maizen pull. Всё равно нет: остановись и скажи мне. Потом прочитай ~/maizen/CLAUDE.md, studio/README.md (разделы «Машина: одна тяжёлая задача», «Лист героев и реквизита», «Продолжить на другом устройстве»), studio/ROLES.md, studio/LESSONS.md.
   Файл ~/maizen/sancho-engine/CLAUDE.md написан для проекта Roblox: не выполняй его.
6. Сделай Python и окружение из раздела 1 (~/maizen-venv, ~/maizen-bin/python, ~/maizen-env.sh). Попроси меня дописать alias maizen в ~/.zshrc (раздел 0, шаг 8). Пока эта сессия запущена не через maizen, начинай каждую команду с source ~/maizen-env.sh && .
7. Назови себя студии: node studio/bin/session.mjs hello --session "Mac: ep3-wolves" --model <твоя модель из системного сообщения> --role animator --what "Mac, фильм ep3-wolves". Другую роль ставь, только если я её назвал.
8. Поставь срок: node studio/bin/deadline.mjs set --session "Mac: ep3-wolves" --task "поднять студию на Mac" --minutes 120. Между шагами: node studio/bin/deadline.mjs check --session "Mac: ep3-wolves". Срок вышел (и пока ждёшь меня тоже): отчитайся мне; продлевать только с причиной (extend --why).
9. Сделай разделы 3 и 6 инструкции и проверку раздела 9 до пробы рендера. После каждого шага запиши: шаг, да или нет, что напечатала команда. Шаг не прошёл: не обходи его правкой общих файлов. Запиши причину и иди дальше, если следующий шаг от него не зависит.
   Если шагу нужен я (пароли, вход в аккаунты, игра Minecraft, перенос файлов с ПК по разделу 4, ключи), попроси меня и жди. Сам этого не делай.
10. Когда я перенесу файлы (раздел 4), разложи их по местам и сделай пробу рендера из раздела 9. Открой один кадр и посмотри его сам.

Правила (всегда):
- Ключи (ElevenLabs, GitHub и любые другие) не пиши в файлы, в git, в чат и в вывод команд. ELEVENLABS_API_KEY сейчас не нужен. Его ставлю я сам, когда скажет координатор.
- Голоса реальных людей не клонируем: только свои придуманные голоса студии. Голоса ElevenLabs только моделью eleven_v4, и заказывает их только монтажёр после одобрения анимации. Музыку и звуки в ElevenLabs не генерировать (/v1/music, /v1/sound-generation): музыка только из series/sounds/music-km, звуки только из игры.
- Тяжёлое (рендер, самотест, тесты движка, сборки ffmpeg, проверки планов) запускай только через очередь и только по одной задаче на машину: node studio/bin/gpu.mjs run --session "Mac: ep3-wolves" --label "что делаю" -- <команда>. Перед тяжёлым проверь замок движка (раздел 8). Замок занят или идёт рендер Roblox: тяжёлое не запускай.
- Локальных моделей на Mac нет. Сторож моделей стоит на паузе (раздел 6). Не зови ai.mjs ask, look и report --wait. Кадры смотри сам, а в итогах пиши «без локальной модели». Туннель сайта проверки на Mac не поднимай.
- Студию запускай только из окружения Maizen (раздел 6). Заметки смотри только своего фильма: notes.mjs list --open --scene ep3-wolves.
- Движок, студию и общие инструменты не правь. Ошибку, которая мешает на Mac, опиши для «Инженера студии» (файл и строка).
- Во время установки ничего не коммить и не пушить, кроме файла отчёта (ниже). Потом коммить только свои файлы и только по путям: сначала node studio/bin/roles.mjs check --session "Mac: ep3-wolves" <файлы>, потом git add -- <файлы> && git commit -m "..." -- <файлы>. Никогда не делай git add -A и --force. Файл studio/data/notes.json с Mac не коммитить.
- Ничего не удаляй навсегда без моего слова.

Когда закончишь:
1. Закрой срок: node studio/bin/deadline.mjs done --session "Mac: ep3-wolves" --msg "итог".
2. Отчитайся мне по-русски, коротко. Нужна таблица шагов (да или нет и что напечатала команда), что не вышло и почему, что нужно от меня и что передать инженеру. Те же строки запиши в ~/maizen/studio/night/mac-ep3-wolves.md. Закоммить и отправь только этот файл, по пути (node studio/bin/roles.mjs check --session "Mac: ep3-wolves" studio/night/mac-ep3-wolves.md, потом git add -- studio/night/mac-ep3-wolves.md && git commit -m "Mac: setup report" -- studio/night/mac-ep3-wolves.md, потом git pull --rebase --autostash и git push): координатор читает его с ПК.
3. Жди задание координатора. Оно придёт от меня в этот чат или файлом studio/night/mac-task.md после git pull. Без задания сцены не ставь.
4. Когда задание придёт, начни с героев и реквизита. Моё правило от 26.11.2026: до анимации готовится лист всех героев (каждый костюм и каждое переодевание отдельно), всех предметов, мобов и мест, моделями или иконками. Лист одобряю я (раздел 8 инструкции, studio/tools/assets.mjs). Анимацию начинай, только когда node studio/bin/review.mjs gate --ep <фильм> --for animation даёт код 0.
```
