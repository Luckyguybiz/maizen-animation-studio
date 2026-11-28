#!/bin/bash
# Монтаж эпизода 1 собирается сам, как только финал анимации принят (ворота монтажа) (Монтажёр, 27.11.2026, координатор:
# «дорожки --stems, лист по финалу, сборка»; тот же путь, что у пляжа, series/ep2-beach/edit/build-when-open.sh).
#   bash series/episode1/edit/build-when-open.sh        (в фоне; раз в минуту спрашивает ворота)
# Когда ворота открыты: дорожки движка по плану финала (те же ключи, что у чистового: кадры из его кэша), лист монтажа
# по финалу (make-edl.py), звуки по действию, сверка листа, сборка через очередь, темп, главы, событие в ленту.
# Скрипт не править, пока он идёт (bash читает файл по ходу).
cd "$(dirname "$0")/../../.." || exit 1
E=series/episode1/edit/edl.json
S="Монтажёр"
ev() { node studio/bin/event.mjs --session "$S" --stage montage --scene episode1 "$@" >/dev/null 2>&1; }

echo "жду ворота монтажа с $(date +%H:%M:%S)"
until node studio/bin/review.mjs gate --ep episode1 --for montage >/dev/null 2>&1; do sleep 60; done
echo "ворота открыты $(date +%H:%M:%S)"
ev --status start --msg "финал эпизода 1 принят: монтаж пошёл сам (дорожки движка, лист по финалу, сверка, сборка)"

# 1. дорожки движка (голоса, звуки с шагами) по плану финала: кадры из кэша чистового, не перерисовываются
TUNE=$(python -c "import json;print(json.dumps(json.load(open('series/episode1/render/tune.json'))))")
if ! (cd sancho-engine && node ../studio/bin/gpu.mjs run --session "$S" --label "дорожки финала эп.1" --stage montage --scene episode1 -- \
      node packages/backends/own/tools/render-blocky.ts ../series/episode1/render/film-final.json ../series/episode1/edit/cache/stems-run.mp4 \
      --lib ../series/tests/town/lib --final --tune "$TUNE" --stems ../series/episode1/render/stems-final); then
  ev --status error --msg "дорожки движка эп.1: ошибка, монтаж стоит, нужен монтажёр"
  exit 2
fi
echo "дорожки готовы $(date +%H:%M:%S)"

# 2. лист по финалу (план финала замораживается копией edit/source-plan.json)
python series/episode1/edit/make-edl.py --plan render/film-final.json --video render/film-4k.mp4 --stems render/stems-final || exit 3
python series/tools/action-sounds.py series/episode1/edit/source-plan.json --id draft >/dev/null || { ev --status error --msg "звуки по действию эп.1: ошибка"; exit 3; }

# 3. сверка листа
if ! python series/tools/cut.py $E --check --still --plan-out series/episode1/edit/montage-plan.json; then
  ev --status error --msg "сверка листа монтажа эп.1 не прошла: сборка стоит, нужен монтажёр"
  exit 4
fi

# 4. сборка через очередь
node studio/bin/gpu.mjs run --session "$S" --label "монтаж episode1" --stage montage --scene episode1 -- \
  python series/tools/cut.py $E --plan-out series/episode1/edit/montage-plan.json
rc=$?
if [ $rc -ne 0 ]; then
  ev --status error --msg "сборка монтажа эп.1: код $rc, нужен монтажёр"
  exit $rc
fi
node studio/bin/tempo.mjs series/episode1/edit/montage-plan.json --save episode1-montage | head -8
python series/tools/chapters.py episode1 --map series/episode1/edit/episode1-montage.map.json
# проверка монтажа последним шагом (инженер студии по слову координатора, 28.11.2026; studio/tools/montage_check.py):
# размер, звук, длина против карты, -14 LUFS и пик, тишина и чёрное, главы и треки описания, реплики монтажа.
# Код 7: проблемы названы строками «ПРОБЛЕМА», итог в studio/data/montage-check/episode1.json, выпуск держится
python studio/tools/montage_check.py episode1
mc=$?
if [ $mc -ne 0 ]; then
  ev --status error --msg "проверка монтажа episode1: код $mc (studio/data/montage-check/episode1.json), нужен монтажёр"
  exit $mc
fi
ev --status done --video series/episode1/edit/episode1-montage.mp4 --msg "монтаж эпизода 1 собран сам после принятого финала: ролик на сайте проверки, ждёт одобрения монтажа"
echo "готово $(date +%H:%M:%S)"
