#!/bin/zsh
# Double-click to (re)install the study's 8:58 weekday start. Safe to run again.
# Remove it with:  ./install_schedule.command --remove
set -e
LABEL=com.intradaypullback.study
PLIST=~/Library/LaunchAgents/$LABEL.plist
DIR="$(cd "$(dirname "$0")" && pwd)"

if [[ "$1" == "--remove" ]]; then
  launchctl unload "$PLIST" 2>/dev/null || true
  rm -f "$PLIST"
  echo "Study schedule removed."
  exit 0
fi

chmod +x "$DIR/study_day.command"
mkdir -p ~/Library/LaunchAgents
# launchd opens Terminal (which can read Downloads) rather than running the script in the background.
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/usr/bin/open</string><string>-a</string><string>Terminal</string><string>$DIR/study_day.command</string></array>
  <key>StartCalendarInterval</key><array>
$(for d in 1 2 3 4 5; do echo "    <dict><key>Weekday</key><integer>$d</integer><key>Hour</key><integer>8</integer><key>Minute</key><integer>58</integer></dict>"; done)
  </array>
</dict></plist>
PL
launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
echo "Scheduled: weekdays 8:58 ET -> Terminal opens $DIR/study_day.command"
echo
echo "Your Mac must be awake at 8:58. The paper bot's wake time was 9:20, so move it earlier once:"
echo "  sudo pmset repeat wakeorpoweron MTWRF 08:55:00"
echo "(one wake time covers both; the study keeps the Mac awake until noon, past the bot's 9:25 start)"
