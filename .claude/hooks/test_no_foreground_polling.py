import json
from pathlib import Path
import subprocess
import sys
import unittest

HOOK = Path(__file__).with_name("no-foreground-polling.py")


def code(command, **extra):
    text = json.dumps({"tool_input": {"command": command, **extra}})
    return subprocess.run([sys.executable, "-I", str(HOOK)], input=text, capture_output=True, text=True).returncode


class Hook(unittest.TestCase):
    def test_blocks(self):
        for command in ("sleep 240; ls", "sleep 4m", "for i in $(seq 56); do [ -f x ] && break; sleep 10; done",
                        "timeout 590 bash -c 'until grep -q EXIT log; do sleep 15; done'",
                        "while ($true) { Start-Sleep -Seconds 5 }"):
            self.assertEqual(code(command), 2, command)

    def test_allows(self):
        for command in ("sleep 3; curl localhost", "sleep 8; for k in 1 2; do echo $k; done", "ls",
                        "cat > w.sh <<'E'\nuntil test -f x; do sleep 10; done\nE\nls"):
            self.assertEqual(code(command), 0, command)
        self.assertEqual(code("sleep 240", run_in_background=True), 0)

    def test_bad_input_allows(self):
        result = subprocess.run([sys.executable, "-I", str(HOOK)], input="junk", capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
