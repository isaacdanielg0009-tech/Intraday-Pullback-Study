"""Enter up to 3 human-arm picks with Mac dialogs, save them, and commit them to GitHub.

Picks made before 09:30 count for today; picks made later (or on a weekend) count for the next
weekday. If the 9:01 thesis has already run today and it's before 09:30, the thesis is rewritten
with the picks and committed again. Called by add_picks.command.
"""
from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timedelta, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
from ips.premarket import ET  # noqa: E402
from ips.thesis import HUMAN_LINE, MAX_HUMAN  # noqa: E402


HOLIDAYS = {"2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15"}   # NYSE closures during the study


def target_day(now: datetime) -> str:
    d = now.date() if now.time() < time(9, 30) else now.date() + timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in HOLIDAYS:
        d += timedelta(days=1)
    return d.isoformat()


def ask(prompt: str) -> tuple[str, bool]:
    """Returns (text, keep_going). 'Finish' saves what's typed and stops; Cancel/close stops."""
    script = (f'set r to display dialog {applescript(prompt)} default answer "" '
              f'buttons {{"Finish", "Save pick"}} default button "Save pick" with title "Human-arm picks"\n'
              f'return (button returned of r) & "\t" & (text returned of r)')
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    if r.returncode != 0:
        return "", False
    button, _, text = r.stdout.rstrip("\n").partition("\t")
    return text.strip(), button == "Save pick"


def say(msg: str):
    subprocess.run(["osascript", "-e", f'display dialog {applescript(msg)} buttons {{"OK"}} with title "Human-arm picks"'])


def applescript(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    now = datetime.now(ET)
    day = target_day(now)
    path = REPO / "logs" / "human" / f"{day}.txt"
    if path.exists():
        say(f"You already have picks for {day}:\n\n{path.read_text().strip()}\n\nPicks can't be changed once saved.")
        return
    picks = []
    while len(picks) < MAX_HUMAN:
        line, more = ask(f"Pick {len(picks) + 1} of {MAX_HUMAN} for {day}\n\nFormat:  NVDA long: why\n"
                         "Click Finish when you're done (blank is fine).")
        if line:
            m = HUMAN_LINE.match(line)
            if not m:
                say(f"Couldn't read \"{line}\".\nUse: TICKER long: reason   or   TICKER short: reason")
                continue
            picks.append(f"{m.group(1).upper()} {m.group(2).lower()}: {m.group(3).strip()}")
        if not more or not line:
            break
    if not picks:
        say("No picks saved.")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# saved {now.strftime('%Y-%m-%d %H:%M:%S')} ET\n" + "\n".join(picks) + "\n")
    git = ["git", "-C", str(REPO)]
    subprocess.run(git + ["pull", "--ff-only", "-q"])
    subprocess.run(git + ["add", str(path)], check=True)
    subprocess.run(git + ["commit", "-q", "-m", f"Human picks {day}"], check=True)
    pushed = subprocess.run(git + ["push", "-q"]).returncode == 0
    rerun = ""
    if day == now.date().isoformat() and now.time() >= time(9, 1) and (REPO / "logs" / "thesis" / f"{day}.md").exists():
        r = subprocess.run([sys.executable, "-m", "ips.run_thesis", "--repo", str(REPO), "--commit"],
                           cwd=REPO, env={**__import__("os").environ, "PYTHONPATH": str(REPO / "src")})
        rerun = "\nThesis rewritten with your picks." if r.returncode == 0 else "\n!! Thesis rerun failed; tell Claude."
    say(f"Saved for {day}:\n\n" + "\n".join(picks) + ("\n\nCommitted to GitHub." if pushed else "\n\n!! Push failed; check your internet.") + rerun)


if __name__ == "__main__":
    main()
