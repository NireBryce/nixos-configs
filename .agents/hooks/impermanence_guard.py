"""Decides about one edit or shell command for impermanence-edit-guard-pretooluse.sh, whose
header says what the hook is for. Reads the input of a PreToolUse hook, prints a warning or
nothing.

A shell command (shell_calls.py) counts when a program that writes files has a path of a
guarded tree among its words, or a redirection writes there. A path counts as it is seen
from the folder of the call, so `modules/...` in flake/ is the same tree. A program that
only reads one, or that this list does not name, gets no warning.
"""
import json
import os
import re
import sys

import shell_calls

IMPERMANENCE = (
    re.compile(r"(?:^|.*/)flake/modules/general-config/impermanence/.*"),
    "This edit is in the impermanence tree. nire-durandal and nire-tenacity import it and "
    "wipe /root on boot; WARN-impermanence.nix deletes the /root subvolume in initrd every "
    "boot and needs root-blank to exist. Read AGENTS.md's Safety section and "
    ".agents/skills/impermanence-initrd/SKILL.md before changing anything near it -- and "
    "trust /proc/1/mountinfo over lsblk/findmnt when verifying, the shell's view of mounts "
    "can look wrong while being correct.")
HARDWARE = (
    re.compile(r"(?:^|.*/)flake/modules/host-config/.*/hardware/.*"),
    "This edit is in a host hardware module -- fileSystems and boot live here, and a wrong "
    "entry can make the next boot fail before anyone can intervene. AGENTS.md's Safety "
    "section asks for care here; prefer 'just boot' over 'just switch' for anything touching "
    "these files, so the running generation stays as the fallback.")

WRITERS = {"tee", "cp", "mv", "rm", "install", "truncate", "patch", "dd", "ln"}
GIT_WRITERS = {"checkout", "restore", "rm", "mv"}


def warning_for(path):
    return next((text for tree, text in (IMPERMANENCE, HARDWARE) if tree.fullmatch(path)), "")


def writes(call):
    """Whether a program changes the files among its words."""
    if call.program in ("sed", "perl"):
        return any(re.match(r"-[a-zA-Z]*i|--in-place", word) for word in call.words[1:])
    if call.program == "git":
        return any(word in GIT_WRITERS for word in call.words[1:4])
    return call.program in WRITERS


def written_paths(call):
    """The paths that a call can change."""
    names = [target for sign, target in call.redirects if ">" in sign]
    if writes(call):
        # `of=PATH` of dd, and `--target-directory=PATH`.
        names += [word.rpartition("=")[2] for word in call.words[1:]]
    folder = call.folder or call.last_folder
    return [shell_calls.resolve_folder(folder, name) or name for name in names]


def decide(payload):
    given = payload.get("tool_input")
    given = given if isinstance(given, dict) else {}
    if payload.get("tool_name") == "Bash":
        command = given.get("command")
        if not isinstance(command, str) or not re.search("impermanence|hardware", command):
            return None
        folder = payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
        found, _ = shell_calls.calls_or_lines(command, folder)
        paths = [path for call in found for path in written_paths(call)]
    else:
        paths = [given.get("file_path") or ""]
    reason = next(filter(None, map(warning_for, paths)), "")
    # systemMessage reaches the person, and additionalContext the model.
    return {"systemMessage": f"⚠️  PROTECTED-CONFIG EDIT: {reason}",
            "hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "additionalContext": f"PROTECTED-CONFIG EDIT: {reason}"}
            } if reason else None


def main():
    payload = json.loads(sys.stdin.buffer.read().decode(errors="replace"))
    found = decide(payload) if isinstance(payload, dict) else None
    if found:
        sys.stdout.buffer.write((json.dumps(found, ensure_ascii=False) + "\n").encode(
            errors="replace"))


if __name__ == "__main__":
    main()
