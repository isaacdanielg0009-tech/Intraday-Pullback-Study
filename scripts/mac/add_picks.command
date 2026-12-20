#!/bin/zsh
# Double-click to enter up to 3 human-arm picks. Before 9:30 they count for today; after, for the next weekday.
cd "$(dirname "$0")/../.."
source ~/.zshrc 2>/dev/null
"${PYTHON:-python3}" scripts/mac/add_picks.py
