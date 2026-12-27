#!/usr/bin/env python3
"""Say when flake.lock last changed, and which inputs moved since this host
last switched or booted from this flake.

    lock_note.py show <flake-dir> <host>     # before a build, boot or switch
    lock_note.py after <flake-dir> <host>    # after a build: only what moved
    lock_note.py record <flake-dir> <host>   # after a boot or switch: `after`,
                                             # then remember this lock

rebuild.sh calls it. The weekly lock PR merges without a person
(wiki/upkeep-and-admin/flake-lock-weekly-bump.md), so a pull can bring new
inputs that nobody mentioned:

    flake.lock last changed 2026-12-26 02:00 (17 hours ago) in fa6c78ad.
      2 inputs moved since the last switch or boot here (2026-12-20):
        home-manager  2026-12-18 -> 2026-12-26
        nixpkgs       2026-12-10 -> 2026-12-24

The first date is the committer date, which is when the change landed on the
branch. A date in the list is the date of the input's own commit. An input of
an input is written `tool/nixpkgs`. An input that comes from another place than
before, such as another GitHub owner, is marked SOURCE CHANGED.

The note is a reminder, not a security check. The dates are what the authors of
the inputs wrote, and anything that runs as the user can change the saved copy.

It reads the lock as data, runs only git, and uses no network. It does nothing
when root runs it on another user's checkout (`sudo just switch`), because it
would write as root to a directory which that user controls. nh refuses to
start as root too, and calls sudo itself for the steps that need it.

`show` saves a copy of the lock and `record` keeps that copy, so a `git pull`
during the build does not record a lock that was not built. The copies are in
$XDG_STATE_HOME/nixos-configs/deployed-lock/ (default ~/.local/state), one for
each host. A switch that does not go through rebuild.sh, such as a rollback,
is not recorded, so the list can then be wrong.

It never fails a build: rebuild.sh ignores its exit status. Without a
flake.lock it prints nothing.

Fixture test: tests/test_lock_note.py.
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ACTIONS = ("show", "after", "record")


def state_file(host):
    """Where the lock that `host` last switched to or booted is kept."""
    state_home = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state"
    return Path(state_home) / "nixos-configs" / "deployed-lock" / f"{host}.json"


def pending_file(host):
    """Where the lock of the build that is running is kept."""
    return state_file(host).with_suffix(".pending")


def root_for_another_user(flake, user_id):
    """True when root acts on a checkout that belongs to somebody else."""
    return user_id == 0 and flake.stat().st_uid != 0


def printable(text):
    """The text with `?` for each character that can move the cursor, hide a
    line or reverse its direction. A lock file can hold any text."""
    return "".join(char if char.isprintable() else "?" for char in text)


def say(lines):
    for line in lines:
        print(printable(line), file=sys.stderr)


def inputs_of(lock_text):
    """{input path: its locked source}, with the inputs of each input. One
    that follows another input has no source of its own and is left out."""
    lock = json.loads(lock_text)
    nodes = lock["nodes"]
    found = {}

    def visit(node_name, prefix, above):
        for name, target in nodes[node_name].get("inputs", {}).items():
            if isinstance(target, str) and target not in above:
                found[prefix + name] = nodes[target].get("locked", {})
                visit(target, f"{prefix}{name}/", above | {target})

    visit(lock["root"], "", frozenset({lock["root"]}))
    return found


def day(locked):
    """The date of a locked source, or None when the lock has none."""
    seconds = locked.get("lastModified")
    if not seconds:
        return None
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%d")


def source(locked):
    """Where an input comes from, without its version. The address of a
    tarball often contains the version, so only its server counts."""
    if "repo" in locked:
        host = locked.get("host") or locked.get("type")
        return f"{host}:{locked.get('owner')}/{locked['repo']}"
    url = str(locked.get("url") or locked.get("path") or "unknown")
    if locked.get("type") in ("tarball", "file"):
        return "/".join(url.split("/")[:3])
    return url


def move(old, new):
    """How one input moved: by date, or by revision or hash when the dates do
    not tell the two apart. A source that changed is always named."""
    if old is None:
        return f"new, from {source(new)}"
    if new is None:
        return "removed"
    old_day, new_day = day(old), day(new)
    if old_day and new_day and old_day != new_day:
        how = f"{old_day} -> {new_day}{'  (older)' if new_day < old_day else ''}"
    else:
        key = "rev" if old.get("rev") != new.get("rev") else "narHash"
        how = " -> ".join(str(locked.get(key, "unknown"))[:19]
                          for locked in (old, new))
    if source(old) != source(new):
        how += f"  SOURCE CHANGED: {source(old)} -> {source(new)}"
    return how


def moved_inputs(old, new):
    """[(name, how it moved)] for each input whose locked source differs."""
    return [(name, move(old.get(name), new.get(name)))
            for name in sorted(old.keys() | new.keys())
            if old.get(name) != new.get(name)]


def ago(moment, now):
    minutes = max(0, int((now - moment).total_seconds() // 60))
    for size, unit in ((24 * 60, "day"), (60, "hour"), (1, "minute")):
        if minutes >= size:
            count = minutes // size
            return f"{count} {unit}{'' if count == 1 else 's'} ago"
    return "just now"


def git(flake, *args):
    """What a git command prints, or None when it fails."""
    try:
        result = subprocess.run(["git", "-C", str(flake), *args],
                                capture_output=True, text=True)
    except FileNotFoundError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def last_change(flake, now):
    """The sentence that says when flake.lock changed."""
    if git(flake, "status", "--porcelain", "--", "flake.lock"):
        return "flake.lock has changes that are not committed."
    logged = git(flake, "log", "-1", "--format=%cI %h", "--", "flake.lock")
    if not logged:
        return "flake.lock: git has no record of when it changed."
    when, commit = logged.split()
    moment = datetime.fromisoformat(when)
    return (f"flake.lock last changed {moment.astimezone():%Y-%m-%d %H:%M} "
            f"({ago(moment, now)}) in {commit}.")


def since_deployed(host, lock_text):
    """(lines about what moved since the recorded lock, whether any did)."""
    recorded = state_file(host)
    if not recorded.is_file():
        return ["  No switch or boot is recorded here yet, so this cannot say "
                "which inputs moved."], False
    when = datetime.fromtimestamp(recorded.stat().st_mtime).strftime("%Y-%m-%d")
    moved = moved_inputs(inputs_of(recorded.read_text()), inputs_of(lock_text))
    if not moved:
        return [f"  No input moved since the last switch or boot here ({when})."], False
    width = max(len(name) for name, _ in moved)
    count = "1 input" if len(moved) == 1 else f"{len(moved)} inputs"
    return [f"  {count} moved since the last switch or boot here ({when}):",
            *(f"    {name:{width}}  {how}" for name, how in moved)], True


def main(argv):
    if len(argv) != 3 or argv[0] not in ACTIONS:
        print(__doc__, file=sys.stderr)
        return 2
    action, flake, host = argv[0], Path(argv[1]), argv[2]
    if root_for_another_user(flake, os.geteuid()):
        return 0
    pending = pending_file(host)
    lock_file = flake / "flake.lock" if action == "show" else pending
    if not lock_file.is_file():
        return 0
    lock_text = lock_file.read_text()
    # The copy is saved before the list is made and recorded even when making
    # it fails. Otherwise one unreadable recorded lock would stop every later
    # note.
    if action == "show":
        pending.parent.mkdir(parents=True, exist_ok=True)
        pending.write_text(lock_text)
        say([last_change(flake, datetime.now(timezone.utc))])
    try:
        lines, any_moved = since_deployed(host, lock_text)
    finally:
        if action == "record":
            pending.replace(state_file(host))
    if action != "show":
        lines = ["flake.lock:", *lines] if any_moved else []
    say(lines)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
