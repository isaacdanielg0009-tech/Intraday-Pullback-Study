#!/bin/zsh
# Double-click before bed. Runs, in order, and commits each result as it finishes:
#   1. H6 golden cross (a few minutes)
#   2. H8 5-cent race (under an hour)
#   3. v3 data download: 2015-2025 dividend-adjusted daily bars, dividends, SEC earnings dates (about an hour)
#   4. H9 turn of the month (seconds, from the v3 data)
# Resumable: if it stops, double-click again. It does not touch Monday's 8:58 dry run.
cd "$(dirname "$0")/../.."
source ~/.zshrc 2>/dev/null
export PYTHONPATH="$PWD/src" PYTHONUNBUFFERED=1
PY="${PYTHON:-python3}"
git pull --ff-only -q || echo "!! git pull failed; using the local copy"
mkdir -p data

step() {  # step <name> <script> <result file> <commit message>
  echo "== $(date '+%H:%M') $1"
  if caffeinate -i "$PY" "$2" 2>&1 | tee -a "data/$1.log" && [[ ${pipestatus[1]} -eq 0 ]]; then
    git pull --ff-only -q; git add "$3" && git commit -q -m "$4" && git push -q && echo "   $1 committed."
  else
    echo "!! $1 stopped; double-click again later to resume."
  fi
}

[[ -f results/h6_golden_cross.json ]] || step h6 research/h6_golden_cross.py results/h6_golden_cross.json "H6 result: golden cross"
[[ -f results/h8_five_cent_race.json ]] || step h8 research/h8_race.py results/h8_five_cent_race.json "H8 result: 5-cent race"
[[ -f results/v3_data_report.json ]] || step v3_download research/v3_download.py results/v3_data_report.json "v3 data downloaded: coverage report"
[[ -f results/h9_turn_of_month.json ]] || step h9 research/h9_test.py results/h9_turn_of_month.json "H9 result: turn of the month"
echo "== $(date '+%H:%M') All done. Tell Claude."
