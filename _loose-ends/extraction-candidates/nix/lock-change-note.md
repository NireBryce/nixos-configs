# lock-change-note

_Last modified: 2026-12-26_

- **Source:** `flake/scripts/lock_note.py`, its test
  `flake/scripts/tests/test_lock_note.py`, and the three calls in
  `flake/scripts/rebuild.sh`
- **General kernel:** a rebuild wrapper says when `flake.lock` last changed and
  which inputs moved since this machine last switched, by keeping a copy of the
  lock after each successful switch.
- **Strip/replace:** the name of the state directory (`nixos-configs`), and the
  wiki path in the docstring. The script takes the flake's directory and a host
  name, and has no other repo-specific part.
- **Evidence:** lock PRs merge without a person since 2026-12-26 (#843), so a
  pull brings new inputs unannounced.
- **Depends on:** none. helen's `lock_changes.py` (skill `new-flake-input`)
  compares two locks for another purpose: it fails when more than the named
  input changed.
- **Recorded:** 2026-12-26
