"""PreToolUse hook: send long sleeps and wait loops to the background.

Exit 2 blocks the call and shows the message to the agent. Anything unexpected allows the call.
"""
import json
import re
import sys

LIMIT = 30  # seconds of foreground sleeping that is still fine
SLEEP = re.compile(r"(?:^|[\s;&|(])(?:sleep|Start-Sleep(?:\s+-(?:Seconds|s))?)\s+(\d+(?:\.\d+)?)([mh]?)\b", re.I)
LOOP = re.compile(r"\b(?:until|while|for\s+\w+\s+in)\b.*?" + SLEEP.pattern, re.I | re.S)  # sleep after the loop starts
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1.*?^\s*\2\s*$", re.S | re.M)


def reason(command):
    code = HEREDOC.sub("", command)  # scripts being written to a file are not being run here
    sleeps = [float(n) * {"": 1, "m": 60, "h": 3600}[unit.lower()] for n, unit in SLEEP.findall(code)]
    if not sleeps:
        return None
    if max(sleeps) >= 2 and LOOP.search(code):
        return "a wait loop"
    if sum(sleeps) >= LIMIT:
        return f"{sum(sleeps):.0f}s of sleep"
    return None


def main():
    try:
        tool = json.load(sys.stdin)["tool_input"]
        why = None if tool.get("run_in_background") else reason(tool.get("command", ""))
    except Exception:
        return 0
    if not why:
        return 0
    print(f"Blocked: this would hold the session for {why}. Run the same command with run_in_background: true; "
          "you are notified when it exits. Better still, start the slow job itself in the background and skip the wait.",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
