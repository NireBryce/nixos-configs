#!/usr/bin/env python3
"""End-to-end check that `nix flake check --no-build` fails on an orphan.

Why this exists: checks.nix sets dirs-as-categories' `checkOrphans` to "eval".
With "build" (what the v0.4.0 migration note suggested) the same tree passed
`just check`, because a check that fails in its builder never fails under
--no-build. Every other test here feeds modules.py a canned graph or stubs
`nix`, so none could see the difference; this one runs the real flake check on
a copy of the tree with one orphan added.

There is no control run on an unmodified copy. It cost about 22s (every host
evaluated) and showed only that a good tree passes the gate, which `just
check` already shows on the real tree with the same setting. The orphan run
fails in about 4s, and the assertions name the orphan module and the
orphan message, so an unrelated failure does not satisfy them.
`test_the_gate_stays_at_eval` fails when checks.nix stops setting
`checkOrphans = "eval"`, which is what ties `just check` to this test.

Runs in preflight and CI. Skips without `nix`, except the setting check and
the copy check, which only use files. Checks the host's own system only, not --all-systems: the
orphan check is platform independent, and `just check` covers every host.
"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

FLAKE = Path(__file__).resolve().parents[2]
CHECKS_NIX = FLAKE / "modules" / "checks.nix"
HEADER = """# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{ nixos = { }; }
"""
ORPHAN = "general-config/zz-orphan-gate/inner/zz-orphan-module.nix"


def copy_flake(source, target):
    # Preflight runs its steps concurrently, and other steps write bytecode into
    # flake/scripts/__pycache__. Python writes a temporary file there and renames
    # it, and copytree fails when a file it listed is gone (CI, 2026-12-28).
    ignore = shutil.ignore_patterns(".git", "result*", "__pycache__")
    shutil.copytree(source, target, ignore=ignore)


def flake_check(tree):
    return subprocess.run(
        ["nix", "flake", "check", "--no-build", "--no-write-lock-file", f"path:{tree}"],
        capture_output=True, text=True)


class GateSetting(unittest.TestCase):
    def test_the_gate_stays_at_eval(self):
        text = CHECKS_NIX.read_text()
        setting = re.search(r'^\s*dirsAsCategories\.checkOrphans\s*=\s*"([^"]*)"\s*;',
                            text, re.M)
        self.assertIsNotNone(setting, "checks.nix no longer sets dirsAsCategories.checkOrphans")
        self.assertEqual(setting.group(1), "eval",
                         '`--no-build` only fails on an orphan when checkOrphans = "eval"')


class CopyFlake(unittest.TestCase):
    def test_a_bytecode_file_that_disappears_does_not_stop_the_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source"
            cache = source / "scripts" / "__pycache__"
            cache.mkdir(parents=True)
            (source / "scripts" / "tool.py").write_text("")
            # A dangling symlink is listed but cannot be opened, like a file
            # that is renamed between the listing and the copy.
            (cache / "tool.pyc.123").symlink_to(cache / "gone")
            target = Path(tmp) / "target"
            copy_flake(source, target)
            self.assertTrue((target / "scripts" / "tool.py").is_file())


@unittest.skipUnless(shutil.which("nix"), "needs nix on PATH")
class OrphanGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.tree = Path(cls.tmp.name) / "flake"
        copy_flake(FLAKE, cls.tree)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_an_orphan_fails_the_flake_check_under_no_build(self):
        orphan = self.tree / "modules" / ORPHAN
        orphan.parent.mkdir(parents=True)
        orphan.write_text(HEADER)
        try:
            out = flake_check(self.tree)
        finally:
            shutil.rmtree(orphan.parent.parent)
        self.assertNotEqual(out.returncode, 0, "an orphan passed `nix flake check --no-build`")
        self.assertIn("reached by no includes or enables", out.stderr)
        self.assertIn("zz-orphan-module", out.stderr)


if __name__ == "__main__":
    unittest.main()
