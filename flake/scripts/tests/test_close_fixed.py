#!/usr/bin/env python3
"""close-fixed.sh with a fake `gh` that refuses what a cloud session refuses,
which is everything but `gh api` on a REST path. Stdlib only.
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "close-fixed.sh"

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
state = json.load(open(os.environ["FAKE_STATE"]))
args = sys.argv[1:]
if args[:2] == ["pr", "view"] and state["graphql"]:
    print("\n".join(map(str, state["linked"]))); sys.exit()
if args[0] != "api":
    sys.exit("HTTP 403: GraphQL is not available")
method = args[args.index("-X") + 1] if "-X" in args else "GET"
path = next(word for word in args if word.startswith("repos/")).split("/", 3)[3]
if method != "GET":
    with open(os.environ["FAKE_LOG"], "a") as log:
        log.write(f"{method} {path} {' '.join(args)}\n")
    print("{}"); sys.exit()
answer = json.dumps(state["paths"][path])
query = args[args.index("--jq") + 1]
sys.exit(subprocess.run(["jq", "-r", query], input=answer, text=True).returncode)
'''


@unittest.skipUnless(shutil.which("jq"), "the fake gh filters with jq")
class CloseFixed(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        (self.base / "gh").write_text(FAKE_GH)
        (self.base / "gh").chmod(0o755)
        self.log = self.base / "log"
        self.log.write_text("")

    def run_script(self, body="", merged=True, issues=None, linked=(), graphql=True):
        paths = {"pulls/9": {"state": "closed", "merged": merged, "body": body,
                             "merge_commit_sha": "abc123"}}
        for number, state in (issues or {}).items():
            paths[f"issues/{number}"] = {"state": state}
        (self.base / "state").write_text(json.dumps(
            dict(paths=paths, linked=list(linked), graphql=graphql)))
        return subprocess.run(
            ["bash", str(SCRIPT), "9"], capture_output=True, text=True, check=False,
            env={**os.environ, "PATH": f"{self.base}:{os.environ['PATH']}",
                 "FAKE_STATE": str(self.base / "state"), "FAKE_LOG": str(self.log)})

    def test_an_open_issue_is_closed_and_a_closed_one_is_not(self):
        result = self.run_script("Fixes #4 and closes #5", issues={4: "open", 5: "closed"})
        self.assertEqual(result.returncode, 0, result.stderr)
        log = self.log.read_text()
        self.assertIn("PATCH issues/4 ", log)
        self.assertIn("state=closed", log)
        self.assertIn("POST issues/4/comments ", log)
        self.assertIn("abc123", log)
        self.assertNotIn("issues/5", log)
        self.assertIn("1 of 2 issue(s)", result.stdout)

    def test_a_pr_that_has_not_landed_is_refused(self):
        result = self.run_script("Fixes #4", merged=False, issues={4: "open"})
        self.assertEqual(result.returncode, 1)
        self.assertIn("not merged", result.stderr)
        self.assertEqual(self.log.read_text(), "")

    def test_an_issue_linked_on_the_web_page(self):
        result = self.run_script("no keyword", linked=[6], issues={6: "open"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PATCH issues/6 ", self.log.read_text())
        self.assertNotIn("could not be read", result.stderr)

    def test_a_cloud_session_reads_the_keywords_and_says_what_it_cannot(self):
        result = self.run_script("Fixes #4", graphql=False, issues={4: "open"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PATCH issues/4 ", self.log.read_text())
        self.assertIn("linked on the web page could not be read", result.stderr)

    def test_no_body_and_no_issue(self):
        result = self.run_script(None)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("nothing to do", result.stdout)


if __name__ == "__main__":
    unittest.main()
