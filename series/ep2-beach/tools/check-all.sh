#!/usr/bin/env bash
# the engine's check (gaps and the standard) of every part of the second video, into each part's check.log
cd "$(dirname "$0")"; EP="$(cd .. && pwd)"; ENGINE="$(cd ../../../sancho-engine && pwd)"
PARTS=("$@"); [ ${#PARTS[@]} -eq 0 ] && PARTS=(part12 part2v part3 part4 part4m part5 part6 part7 part8 part8s part8b part9)
for p in "${PARTS[@]}"; do
  ( cd "$ENGINE" && node packages/backends/own/tools/render-blocky.ts "$EP/scenes/$p/plan.json" /dev/null --lib "$EP/lib" --check > "$EP/scenes/$p/check.log" 2>&1 )
  grep -h "^план\|^стандарт" "$EP/scenes/$p/check.log"
done
