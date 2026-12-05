#!/bin/bash
# Clean-rebuild the listed games (default: all finished ones) after an engine change.
L="$(cd "$(dirname "$0")/.." && pwd)"
GAMES="${@:-enginetest braaimaster springbokkick taxirush}"
for g in $GAMES; do
  echo "== $g"
  bash "$L/tools/lk_build.sh" "$g" clean 2>&1 | grep -i -E 'warning|error|built |\.nds$' | tail -4
done
