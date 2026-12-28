#!/usr/bin/env python3
"""Tests for the temporary devenv override note in rebuild.sh.

After a successful NixOS `build`, `boot` or `switch`, rebuild.sh says whether
the devenv override is still needed, by looking for `nixComponents_git` in the
locked nixpkgs' devenv package. It is silent when devenv.nix has no override,
and a failed rebuild keeps its exit status and prints no note. Delete this file
with the note (https://github.com/NireBryce/nixos-configs/issues/874).

`nix` and `nh` are stubs on PATH, and HOME, the flake and nixpkgs are throwaway
directories, so nothing real is read or changed.

Skips off Linux, where rebuild.sh refuses a NixOS host. Pure stdlib.
"""
import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "rebuild.sh"
MODULE = "modules/packages-config/development/tools/devenv/devenv.nix"
PACKAGE = "pkgs/by-name/de/devenv/package.nix"
NEEDED = "Still needed"
REMOVE = "REMOVE THE DEVENV OVERRIDE"
UNKNOWN = "Could not tell"


@unittest.skipUnless(platform.system() == "Linux", "rebuild.sh needs Linux")
class RebuildDevenvNote(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.flake = root / "flake"
        self.module = self.flake / MODULE
        self.package = root / "nixpkgs" / PACKAGE
        bindir = root / "bin"
        for directory in (root / "home", bindir, self.module.parent,
                          self.package.parent):
            directory.mkdir(parents=True)
        self.module.write_text("(devenv.override { })\n")
        self.package.write_text("nixVersions.nixComponents_git\n")
        (bindir / "nix").write_text(
            "#!/usr/bin/env bash\n"
            'case "$*" in\n'
            '    *darwinConfigurations*) echo no ;;\n'
            '    *nire-test.pkgs.path*) printf %s "$STUB_NIXPKGS" ;;\n'
            "    *) exit 1 ;;\n"
            "esac\n")
        (bindir / "nh").write_text(
            '#!/usr/bin/env bash\nexit "${STUB_NH_STATUS:-0}"\n')
        for stub in ("nix", "nh"):
            (bindir / stub).chmod(0o755)
        self.env = dict(os.environ, HOME=str(root / "home"),
                        PATH=f"{bindir}:{os.environ['PATH']}",
                        STUB_NIXPKGS=str(root / "nixpkgs"))

    def rebuild(self, action, **extra_env):
        return subprocess.run(
            [str(SCRIPT), action, str(self.flake), "nire-test"],
            capture_output=True, text=True, env=dict(self.env, **extra_env))

    def assert_only(self, expected, **extra_env):
        """Each action succeeds and prints `expected` and no other wording."""
        for action in ("build", "boot", "switch"):
            with self.subTest(action=action):
                result = self.rebuild(action, **extra_env)
                self.assertEqual(result.returncode, 0, result.stderr)
                for wording in (NEEDED, REMOVE, UNKNOWN):
                    self.assertEqual(wording in result.stderr,
                                     wording == expected, result.stderr)

    def test_says_still_needed_while_nixpkgs_lacks_the_fix(self):
        self.assert_only(NEEDED)

    def test_says_remove_once_nixpkgs_has_the_fix(self):
        self.package.write_text("nixVersions.nixComponents_2_35\n")
        self.assert_only(REMOVE)

    def test_says_it_cannot_tell_when_nixpkgs_is_not_found(self):
        self.assert_only(UNKNOWN, STUB_NIXPKGS="")

    def test_silent_without_an_override(self):
        self.module.write_text("devenv\n")
        self.assert_only(None)

    def test_failed_rebuild_keeps_its_status_and_prints_no_note(self):
        for action in ("build", "boot", "switch"):
            with self.subTest(action=action):
                result = self.rebuild(action, STUB_NH_STATUS="3")
                self.assertEqual(result.returncode, 3)
                self.assertNotIn(NEEDED, result.stderr)


if __name__ == "__main__":
    unittest.main()
