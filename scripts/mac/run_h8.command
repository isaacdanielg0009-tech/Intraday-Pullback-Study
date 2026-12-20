#!/bin/zsh
# Double-click AFTER the full backtest has finished (both use Alpaca's rate limit).
# Downloads SPY trades for the 5 minutes after each H8 event (about 4,000 short windows, under an hour),
# runs the pre-registered 5-cent race, and commits results/h8_five_cent_race.json. Resumable.
cd "$(dirname "$0")/../.."
source ~/.zshrc 2>/dev/null
export PYTHONPATH="$PWD/src" PYTHONUNBUFFERED=1
PY="${PYTHON:-python3}"
git pull --ff-only -q || echo "!! git pull failed; using the local copy"
mkdir -p data
caffeinate -i "$PY" research/h8_race.py 2>&1 | tee -a data/h8_console.log
if [[ ${pipestatus[1]} -eq 0 ]]; then
  git add results/h8_five_cent_race.json && git commit -q -m "H8 result: 5-cent race" && git push -q && \
  echo "Committed results/h8_five_cent_race.json. Tell Claude it's done."
fi
