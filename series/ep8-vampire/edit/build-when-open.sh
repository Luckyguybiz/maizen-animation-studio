#!/bin/bash
# Монтаж вампирыа собирается сам, как только ворота монтажа открыты (Монтажёр, 27.11.2026, просьба координатора:
# «как только review.mjs gate --ep ep8-vampire --for montage даст код 0, сборка монтажа идёт сама»).
#   bash series/ep8-vampire/edit/build-when-open.sh        (в фоне; раз в минуту спрашивает ворота)
# Когда ворота открыты: планы сданных роликов замораживаются заново (аниматоры могли поправить места героев),
# слои звуков по действию пересобираются по ним, сверка листа, сборка через очередь, темп, главы, событие в ленту.
# Скрипт не править, пока он идёт (bash читает файл по ходу).
cd "$(dirname "$0")/../../.." || exit 1
E=series/ep8-vampire/edit/edl.json
S="Монтажёр"
ev() { node studio/bin/event.mjs --session "$S" --stage montage --scene ep8-vampire "$@" >/dev/null 2>&1; }

echo "жду ворота монтажа с $(date +%H:%M:%S)"
until node studio/bin/review.mjs gate --ep ep8-vampire --for montage >/dev/null 2>&1; do sleep 60; done
echo "ворота открыты $(date +%H:%M:%S)"
ev --status start --msg "ворота монтажа открыты: сборка вампирыа пошла сама (заморозка, звуки по действию, сверка, сборка)"

# заморозка: если какой-то ролик ещё перерисовывается (план и ролик разошлись), ждём до 30 минут
for i in $(seq 1 30); do
  python series/tools/cut.py $E --freeze && break
  echo "  заморозка: не все ролики сданы, жду минуту ($i/30)"; sleep 60
done

for id in $(python -c "import json;print(' '.join(json.load(open('$E',encoding='utf-8'))['sources']))"); do
  python series/tools/action-sounds.py series/ep8-vampire/edit/plans/$id.json --id $id >/dev/null || { echo "звуки по действию $id: ошибка"; ev --status error --msg "звуки по действию $id: ошибка, сборка стоит"; exit 2; }
done
echo "звуки по действию пересобраны $(date +%H:%M:%S)"

if ! python series/tools/cut.py $E --check --plan-out series/ep8-vampire/edit/montage-plan.json; then
  ev --status error --msg "сверка листа монтажа не прошла: сборка стоит, нужен монтажёр"
  exit 3
fi

node studio/bin/gpu.mjs run --session "$S" --label "монтаж ep8-vampire" --stage montage --scene ep8-vampire -- \
  python series/tools/cut.py $E --plan-out series/ep8-vampire/edit/montage-plan.json
rc=$?
if [ $rc -ne 0 ]; then
  ev --status error --msg "сборка монтажа вампирыа: код $rc, нужен монтажёр"
  exit $rc
fi
node studio/bin/tempo.mjs series/ep8-vampire/edit/montage-plan.json --save ep8-vampire-montage-v4 | head -8
python series/tools/chapters.py ep8-vampire --map series/ep8-vampire/edit/ep8-vampire-montage.map.json
# проверка монтажа последним шагом (инженер студии по слову координатора, 28.11.2026; studio/tools/montage_check.py):
# размер, звук, длина против карты, -14 LUFS и пик, тишина и чёрное, главы и треки описания, реплики монтажа.
# Код 7: проблемы названы строками «ПРОБЛЕМА», итог в studio/data/montage-check/ep8-vampire.json, выпуск держится
python studio/tools/montage_check.py ep8-vampire
mc=$?
if [ $mc -ne 0 ]; then
  ev --status error --msg "проверка монтажа ep8-vampire: код $mc (studio/data/montage-check/ep8-vampire.json), нужен монтажёр"
  exit $mc
fi
ev --status done --video series/ep8-vampire/edit/ep8-vampire-montage.mp4 --msg "монтаж вампирыа собран сам после открытия ворот: ролик на сайте проверки, ждёт одобрения монтажа"
echo "готово $(date +%H:%M:%S)"
