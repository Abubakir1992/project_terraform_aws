import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = "mysql.example.internal"

class ReleaseGate(unittest.TestCase):
    def check(self, output, runtime="python3.12", handler="handler.handle_bash", host=HOST, state="Active", last_update="Successful"):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            configuration = {"Runtime": runtime, "Handler": handler, "State": state,
                "LastUpdateStatus": last_update, "Environment": {"Variables": {"DB_HOST": host}}}
            (tmp / "terraform").write_text("#!/bin/bash\n[[ -n \"$TEST_HOST\" ]] && printf '%s' \"$TEST_HOST\"\n")
            (tmp / "aws").write_text("#!/bin/bash\nprintf '%s' \"$TEST_FUNCTION\"\n")
            for name in ("terraform", "aws"):
                (tmp / name).chmod(0o755)
            return subprocess.run(["bash", str(ROOT / "scripts/check-mysql-release.sh")], capture_output=True,
                env=dict(os.environ, PATH=f"{tmp}:{os.environ['PATH']}", TEST_HOST=output,
                         TEST_FUNCTION=json.dumps(configuration))).returncode

    def test_approved_match(self):
        self.assertEqual(self.check(HOST), 0)

    def test_unapproved_or_legacy_function_blocked(self):
        self.assertNotEqual(self.check(""), 0)
        self.assertNotEqual(self.check(HOST, runtime="provided.al2023", handler="handler.ps1"), 0)

    def test_mismatch_or_update_in_progress_blocked(self):
        self.assertNotEqual(self.check(HOST, host="old.example.internal"), 0)
        self.assertNotEqual(self.check(HOST, last_update="InProgress"), 0)
