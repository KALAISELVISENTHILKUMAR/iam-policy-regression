import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent


class LiveTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.inbox=Path(temp.name)/"inbox"
        self.inbox.mkdir()

    def start(self):
        return subprocess.Popen([sys.executable, str(ROOT/"stream.py"), "--inbox", str(self.inbox)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def request(self, process, data):
        process.stdin.write(json.dumps(data)+"\n")
        process.stdin.flush()
        return json.loads(process.stdout.readline())

    def finish(self, process):
        process.stdin.close()
        self.assertEqual(process.wait(timeout=5),0)

    def test_accepts_sequential_updates_before_eof(self):
        fixed=json.loads((ROOT/"pass.json").read_text())
        (self.inbox/"reviewed.json").write_text(json.dumps(fixed))
        dest=self.inbox/"candidate.json"
        dest.write_text(json.dumps(fixed["candidate"]))
        with self.start() as process:
            first=self.request(process,{"candidate":"candidate.json"})
            self.assertTrue(first["passed"])
            dest.write_text("{invalid}")
            self.assertFalse(self.request(process,{"candidate":"candidate.json"})["accepted"])
            dest.write_text(json.dumps([]))
            next_result=self.request(process,{"candidate":"candidate.json"})
            self.assertTrue(next_result["accepted"])
            self.assertFalse(next_result["passed"])
            self.assertEqual(first["reviewed_suite_sha256"],next_result["reviewed_suite_sha256"])
            self.finish(process)
