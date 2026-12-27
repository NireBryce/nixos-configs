#!/usr/bin/env python3
"""Tests for the flake.lock note: lock_note.py, and rebuild.sh calling it.

The note says when flake.lock last changed, and which inputs moved since this
host last switched or booted. A build or a failed switch must not count as a
switch, and a note that fails must not fail the build.

`nix`, `nh` and `uname` are stubs on PATH, HOME and XDG_STATE_HOME are
throwaway directories, and the flake is a throwaway git repo, so nothing real
is read or changed. Pure stdlib.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import lock_note  # noqa: E402 -- the path is set above

DAY = 24 * 60 * 60
START = int(datetime(2026, 11, 29, 12, tzinfo=timezone.utc).timestamp())


def lock(**inputs):
    """A lock file's text: {input: (revision, days after START)}."""
    nodes = {name: {"locked": {"rev": rev, "lastModified": START + days * DAY}}
             for name, (rev, days) in inputs.items()}
    nodes["root"] = {"inputs": {**{name: name for name in inputs},
                                "followed": ["nixpkgs"]}}
    return json.dumps({"nodes": nodes, "root": "root"})


class Sentences(unittest.TestCase):
    def test_ago(self):
        now = datetime(2026, 12, 26, 12, tzinfo=timezone.utc)
        for elapsed, said in ((timedelta(seconds=5), "just now"),
                              (timedelta(minutes=1), "1 minute ago"),
                              (timedelta(hours=17), "17 hours ago"),
                              (timedelta(days=3, hours=4), "3 days ago"),
                              (timedelta(hours=-2), "just now")):
            self.assertEqual(lock_note.ago(now - elapsed, now), said)

    def test_a_source_that_changed_is_named(self):
        def github(owner, rev, days, **more):
            return {"type": "github", "owner": owner, "repo": "nixpkgs",
                    "rev": rev, "lastModified": START + days * DAY, **more}
        self.assertEqual(
            lock_note.move(github("NixOS", "a", 0), github("other", "b", 3)),
            "2026-11-29 -> 2026-12-02  SOURCE CHANGED: "
            "github:NixOS/nixpkgs -> github:other/nixpkgs")
        self.assertIn("SOURCE CHANGED", lock_note.move(
            github("NixOS", "a", 0), github("NixOS", "a", 0, host="example.com")))
        self.assertNotIn("SOURCE", lock_note.move(
            github("NixOS", "a", 0), github("NixOS", "b", 3)))
        tarballs = [{"type": "tarball", "url": f"https://{where}/v1.tar.gz",
                     "narHash": f"sha256-{where}"}
                    for where in ("a.example/1", "a.example/2", "b.example/2")]
        self.assertNotIn("SOURCE", lock_note.move(*tarballs[:2]))
        self.assertIn("SOURCE CHANGED: https://a.example -> https://b.example",
                      lock_note.move(*tarballs[1:]))

    def test_the_same_revision_with_another_hash(self):
        old = {"rev": "a" * 40, "narHash": "sha256-one"}
        self.assertEqual(lock_note.move(old, {**old, "narHash": "sha256-two"}),
                         "sha256-one -> sha256-two")

    def test_inputs_of_inputs_and_cycles(self):
        def nested(rev):
            return json.dumps({"root": "root", "nodes": {
                "root": {"inputs": {"tool": "tool"}},
                "tool": {"inputs": {"dep": "dep"}, "locked": {"rev": "t"}},
                "dep": {"inputs": {"tool": "tool"}, "locked": {"rev": rev}}}})
        self.assertEqual(
            lock_note.moved_inputs(lock_note.inputs_of(nested("old")),
                                   lock_note.inputs_of(nested("new"))),
            [("tool/dep", "old -> new")])

    def test_control_characters_are_not_printed(self):
        self.assertEqual(lock_note.printable("a\x1b[2Kb\rc\u202ed é"),
                         "a?[2Kb?c?d é")

    def test_moves(self):
        old = lock_note.inputs_of(lock(nixpkgs=("a" * 40, 0), same=("s", 0),
                                       gone=("g", 0), sameday=("b" * 40, 0),
                                       back=("k", 5)))
        new = lock_note.inputs_of(lock(nixpkgs=("c" * 40, 3), same=("s", 0),
                                       added=("n", 0), sameday=("d" * 40, 0),
                                       back=("j", 2)))
        self.assertEqual(lock_note.moved_inputs(old, new), [
            ("added", "new, from unknown"),
            ("back", "2026-12-04 -> 2026-12-01  (older)"),
            ("gone", "removed"),
            ("nixpkgs", "2026-11-29 -> 2026-12-02"),
            ("sameday", f"{'b' * 19} -> {'d' * 19}")])


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.state = root / "state"
        self.flake = root / "flake"
        self.flake.mkdir()
        bindir = root / "bin"
        bindir.mkdir()
        (root / "home").mkdir()
        # STUB_PULL is a lock file that arrives while nh runs, as a `git pull`
        # in another terminal would bring it.
        (bindir / "nix").write_text(
            '#!/usr/bin/env bash\n'
            'case "$*" in *darwinConfigurations*) echo "${STUB_DARWIN:-no}" ;; *) exit 1 ;; esac\n')
        (bindir / "nh").write_text(
            '#!/usr/bin/env bash\n'
            'if [ -n "${STUB_PULL:-}" ]; then cp "$STUB_PULL" "$STUB_LOCK"; fi\n'
            'exit "${STUB_NH_STATUS:-0}"\n')
        (bindir / "uname").write_text(
            '#!/usr/bin/env bash\necho "${STUB_UNAME:-Linux}"\n')
        for stub in ("nix", "nh", "uname"):
            (bindir / stub).chmod(0o755)
        self.env = dict(os.environ, HOME=str(root / "home"),
                        XDG_STATE_HOME=str(self.state),
                        STUB_LOCK=str(self.flake / "flake.lock"),
                        PATH=f"{bindir}:{os.environ['PATH']}",
                        GIT_CONFIG_GLOBAL="/dev/null",
                        GIT_CONFIG_SYSTEM="/dev/null", TZ="UTC")
        self.git("init", "-q")

    def git(self, *args, **extra_env):
        subprocess.run(["git", "-C", str(self.flake), "-c", "user.name=t",
                        "-c", "user.email=t@example.com",
                        "-c", "commit.gpgsign=false", *args],
                       check=True, capture_output=True,
                       env=dict(self.env, **extra_env))

    def commit_lock(self, text, when="2026-12-01T10:30:00+00:00"):
        (self.flake / "flake.lock").write_text(text)
        self.git("add", "flake.lock")
        # An older author date: the note has to use the committer date.
        self.git("commit", "-qm", "lock", GIT_COMMITTER_DATE=when,
                 GIT_AUTHOR_DATE="2026-11-01T00:00:00+00:00")

    def note(self, action, **extra_env):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "lock_note.py"), action,
             str(self.flake), "laptop"],
            capture_output=True, text=True, env=dict(self.env, **extra_env))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        return result.stderr


class Note(Fixture):
    def test_says_when_the_lock_landed(self):
        self.commit_lock(lock(nixpkgs=("a", 0)))
        said = self.note("show")
        self.assertIn("flake.lock last changed 2026-12-01 10:30 (", said)
        self.assertIn("No switch or boot is recorded here yet", said)

    def test_a_lock_that_is_not_committed(self):
        self.commit_lock(lock(nixpkgs=("a", 0)))
        (self.flake / "flake.lock").write_text(lock(nixpkgs=("b", 1)))
        self.assertIn("changes that are not committed", self.note("show"))

    def test_without_a_git_repository(self):
        (self.flake / "flake.lock").write_text(lock(nixpkgs=("a", 0)))
        self.assertIn("no record of when", self.note(
            "show", GIT_DIR=str(self.flake / "nowhere")))

    def test_control_characters_in_a_lock(self):
        self.commit_lock(lock(nixpkgs=("a", 0)))
        self.note("show")
        self.note("record")
        self.commit_lock(lock(nixpkgs=("\x1b[1Ab", 0)))
        said = self.note("show")
        self.assertIn("a -> ?[1Ab", said)
        self.assertNotIn("\x1b", said)

    def test_root_does_nothing_for_another_users_checkout(self):
        self.commit_lock(lock(nixpkgs=("a", 0)))
        owner = self.flake.stat().st_uid
        self.assertFalse(lock_note.root_for_another_user(self.flake, owner))
        if os.geteuid() == 0:
            os.chown(self.flake, 65534, 65534)
            for action in lock_note.ACTIONS:
                self.assertEqual(self.note(action), "")
            self.assertFalse(self.state.exists())
        self.assertTrue(lock_note.root_for_another_user(self.flake, 0))

    def test_no_lock_prints_and_writes_nothing(self):
        for action in lock_note.ACTIONS:
            self.assertEqual(self.note(action), "")
        self.assertFalse(self.state.exists())


class Rebuild(Fixture):
    def rebuild(self, action, host="laptop", **extra_env):
        return subprocess.run(
            [str(SCRIPTS / "rebuild.sh"), action, str(self.flake), host],
            capture_output=True, text=True, env=dict(self.env, **extra_env))

    def said(self, action, **extra_env):
        result = self.rebuild(action, **extra_env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stderr

    def test_lists_what_moved_since_the_switch_before_and_after(self):
        self.commit_lock(lock(nixpkgs=("a", 0), other=("o", 0)))
        self.said("switch")
        self.assertIn("No input moved since", self.said("switch"))
        self.commit_lock(lock(nixpkgs=("b", 3), other=("o", 0)))
        said = self.said("switch")
        self.assertIn("1 input moved since", said)
        self.assertEqual(said.count("nixpkgs  2026-11-29 -> 2026-12-02"), 2)
        self.assertNotIn("other", said)
        self.assertIn("No input moved since", self.said("switch"))

    def test_boot_is_recorded_and_build_is_not(self):
        self.commit_lock(lock(nixpkgs=("a", 0)))
        self.said("boot")
        self.commit_lock(lock(nixpkgs=("b", 3)))
        self.said("build")
        self.assertIn("1 input moved since", self.said("build"))

    def test_a_failure_is_not_recorded_and_keeps_its_status(self):
        self.commit_lock(lock(nixpkgs=("a", 0)))
        self.said("switch")
        self.commit_lock(lock(nixpkgs=("b", 3)))
        for action in ("boot", "switch"):
            with self.subTest(action=action):
                failed = self.rebuild(action, STUB_NH_STATUS="3")
                self.assertEqual(failed.returncode, 3)
                self.assertEqual(failed.stderr.count("nixpkgs"), 1)
                self.assertIn("1 input moved since", self.said("build"))

    def test_darwin(self):
        darwin = {"STUB_DARWIN": "yes", "STUB_UNAME": "Darwin"}
        self.commit_lock(lock(nixpkgs=("a", 0)))
        self.said("switch", **darwin)
        self.commit_lock(lock(nixpkgs=("b", 3)))
        failed = self.rebuild("switch", STUB_NH_STATUS="3", **darwin)
        self.assertEqual(failed.returncode, 3)
        self.assertEqual(self.said("build", **darwin).count("nixpkgs"), 2)
        self.assertEqual(self.said("switch", **darwin).count("nixpkgs"), 2)
        self.assertIn("No input moved since", self.said("build", **darwin))

    def test_a_pull_during_the_build_is_not_recorded(self):
        self.commit_lock(lock(nixpkgs=("a", 0)))
        pulled = self.flake.parent / "pulled.lock"
        pulled.write_text(lock(nixpkgs=("b", 3)))
        self.said("switch")
        self.assertNotIn("nixpkgs", self.said("switch", STUB_PULL=str(pulled)))
        self.assertIn("1 input moved since", self.said("build"))

    def test_hosts_are_recorded_apart(self):
        self.commit_lock(lock(nixpkgs=("a", 0)))
        self.said("switch")
        self.assertIn("No switch or boot is recorded",
                      self.rebuild("build", host="desktop").stderr)

    def test_a_note_that_fails_does_not_fail_the_build(self):
        self.commit_lock("not a lock file")
        self.said("switch")    # nothing is recorded yet, so nothing is parsed
        said = self.said("switch")
        self.assertIn("no note about flake.lock (continuing)", said)

    def test_the_note_recovers_from_an_unreadable_record(self):
        self.commit_lock("not a lock file")
        self.said("switch")
        self.commit_lock(lock(nixpkgs=("a", 0)))
        self.assertIn("no note about", self.said("switch"))
        said = self.said("switch")
        self.assertNotIn("no note about", said)
        self.assertIn("No input moved since", said)


if __name__ == "__main__":
    unittest.main()
