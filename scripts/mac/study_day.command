#!/bin/zsh
# One forward-test day. Opened in Terminal by the 8:58 weekday schedule (or double-click to run by hand).
#   09:01  write the 9:00 thesis and commit it to GitHub (must land before 09:30)
#   10:14  watch for signals, commit each one, log exits; ends by about 12:25
# Closing this window stops it. Holidays are skipped automatically.
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO"
source ~/.zshrc 2>/dev/null          # Alpaca keys live in ~/.zshrc, never in the repo
export PYTHONPATH="$REPO/src"
export PYTHONUNBUFFERED=1   # show log lines as they happen
PY="${PYTHON:-python3}"
mkdir -p data
LOG="$REPO/data/console_$(date +%F).log"   # data/ is gitignored
exec > >(tee -a "$LOG") 2>&1

wait_until() {  # wait_until HH:MM (Eastern; the Mac's clock must be on Eastern time)
  while [[ "$(date +%H:%M)" < "$1" ]]; do sleep 20; done
}

echo "== $(date) study day starting"
git pull --ff-only || echo "!! git pull failed; continuing with the local copy"

wait_until 09:01
echo "== $(date) thesis"
caffeinate -i "$PY" -m ips.run_thesis --repo "$REPO" --commit || echo "!! thesis failed (see above)"

wait_until 10:14
echo "== $(date) signals"
caffeinate -i "$PY" -m ips.run_signals --repo "$REPO" --commit || echo "!! signals failed (see above)"
echo "== $(date) done. You can close this window."
