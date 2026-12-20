#!/bin/zsh
# Double-click to run (or resume) the full in-sample backtest, 2023-01-03 to 2025-06-30.
# It downloads Alpaca history into data/ (gitignored), which takes a few hours the first time.
# You can close the window and double-click again later; finished days are kept.
# When it finishes it merges the v1 and v2 results into results/ and commits them.
cd "$(dirname "$0")/../.."
source ~/.zshrc 2>/dev/null
export PYTHONPATH="$PWD/src"
export PYTHONUNBUFFERED=1   # show progress lines as they happen
PY="${PYTHON:-python3}"
mkdir -p data
git pull --ff-only -q || echo "!! git pull failed; using the local copy"
caffeinate -i "$PY" -u research/full_backtest.py 2>&1 | tee -a data/backtest_console.log
if [[ ${pipestatus[1]} -eq 0 ]]; then
  "$PY" research/full_backtest.py --merge --version v1 > /dev/null && \
  "$PY" research/full_backtest.py --merge --version v2 > /dev/null && \
  git pull --ff-only -q && git add results/backtest_insample_v1.json results/backtest_insample_v2.json && \
  git commit -q -m "Full backtest results (RULES v1 and v2)" && git push -q && \
  echo "Committed the v1 and v2 backtest results. Tell Claude it's done."
fi
