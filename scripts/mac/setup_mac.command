#!/bin/zsh
# One-time Mac setup for the study. Double-click it from Finder after downloading, or run it in Terminal.
# It clones the repo next to paper_options, checks Python, and makes one test push so macOS
# saves your GitHub sign-in in the Keychain. You type the sign-in yourself; nothing is stored in the repo.
set -e
DEST="$HOME/Downloads/Enrac Edocat/Intraday-Pullback-Study"
URL="https://github.com/isaacdanielg0009-tech/Intraday-Pullback-Study.git"

if ! xcode-select -p >/dev/null 2>&1; then
  echo "git needs Apple's Command Line Tools. A window will pop up: click Install, wait, then run this again."
  xcode-select --install || true
  exit 1
fi

if [[ -d "$DEST/.git" ]]; then
  echo "Repo already at $DEST, updating"
  git -C "$DEST" pull --ff-only
else
  git clone "$URL" "$DEST"
fi
cd "$DEST"
git config user.name "Isaac"
git config user.email "isaacdanielg0009-tech@users.noreply.github.com"
git config credential.helper osxkeychain

python3 -c "import requests, zoneinfo" 2>/dev/null || python3 -m pip install --user requests
source ~/.zshrc 2>/dev/null
[[ -n "$APCA_API_KEY_ID$ALPACA_API_KEY" ]] && echo "Alpaca keys found in ~/.zshrc" || echo "!! Alpaca keys not found in ~/.zshrc"

echo
echo "Now a test push, so your Mac remembers your GitHub sign-in."
echo "When asked for Username: your GitHub username. Password: a GitHub token (not your password)."
echo "Make the token at github.com -> Settings -> Developer settings -> Fine-grained tokens:"
echo "  Repository access: only Intraday-Pullback-Study. Permissions: Contents = Read and write."
echo
mkdir -p logs
date -u +"%Y-%m-%dT%H:%M:%SZ" > logs/mac_setup_check.txt
git add logs/mac_setup_check.txt
git commit -m "Mac setup check" >/dev/null
git push
echo
echo "Push worked. Next: double-click scripts/mac/install_schedule.command"
