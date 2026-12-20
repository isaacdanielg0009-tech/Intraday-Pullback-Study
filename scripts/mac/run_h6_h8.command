#!/bin/zsh
# Double-click to run the last two pre-registered side ideas (the full backtest is finished):
#   H6 golden cross: a small daily download with opening prices (a few minutes)
#   H8 5-cent race: SPY trades after ~4,000 moments (under an hour)
# Results are committed to GitHub when each finishes. Resumable: double-click again if stopped.
cd "$(dirname "$0")/../.."
source ~/.zshrc 2>/dev/null
export PYTHONPATH="$PWD/src" PYTHONUNBUFFERED=1
PY="${PYTHON:-python3}"
git pull --ff-only -q || echo "!! git pull failed; using the local copy"
mkdir -p data
echo "== H6 golden cross"
if caffeinate -i "$PY" research/h6_golden_cross.py 2>&1 | tee -a data/h6_console.log && [[ ${pipestatus[1]} -eq 0 ]]; then
  git add results/h6_golden_cross.json && git commit -q -m "H6 result: golden cross" && git push -q && echo "H6 committed."
fi
echo "== H8 5-cent race"
if caffeinate -i "$PY" research/h8_race.py 2>&1 | tee -a data/h8_console.log && [[ ${pipestatus[1]} -eq 0 ]]; then
  git pull --ff-only -q; git add results/h8_five_cent_race.json && git commit -q -m "H8 result: 5-cent race" && git push -q && echo "H8 committed."
fi
echo "Done. Tell Claude."
