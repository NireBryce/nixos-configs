"""Decides about one shell command for just-guard-pretooluse.sh, whose header says what the
hook enforces. Reads the input of a PreToolUse hook, prints its answer or nothing.

`just` runs the first justfile that it finds from its folder upwards. For each `just` call
of the command (shell_calls.py) this finds that file, and asks when it is not the
`.justfile` of a checkout of this repository, or when that is not certain:

- an option before the recipe picks the justfile, the folder, the shell or a dotenv file,
  or the recipe is given as a path;
- a `cd` before it leads to a folder that is not known;
- a JUST_* variable is set, in the environment of the hook or in front of the command;
- another program starts it with options that hide where the call begins;
- the shell could not read the command.

A lowercase variable that the command sets to a plain path at its start counts as that path
(helen's shell_vars.py). Any other variable in a `cd` leaves the folder not known.
"""
import os
import re
import subprocess

import shell_calls
import shell_vars
from git_guard import answer

# These pick a justfile, a folder, a shell or a dotenv file. No recipe takes them, so they
# count anywhere in the call.
PICKS = re.compile(r"--(?:justfile|working-directory|global-justfile|shell|shell-arg|set"
                   r"|dotenv-[a-z-]+)(?:=.*)?")
WITH_VALUE = {"--color", "--command-color", "--chooser", "--command", "-c", "--show", "-s",
              "--completions", "--dump-format", "--list-heading", "--list-prefix", "--tempdir",
              "--timestamp-format", "--alias-style", "--list-submodules-prefix"}
JUST_IN_TEXT = re.compile(r"(?:^|[\s;&|(`])just(?:\s|$)")
QUOTED = re.compile(r"'[^']*'|\"[^\"]*\"")
JUSTFILE_OF = {}        # folder: the answer of wrong_justfile


def picks(args):
    """Whether the options choose what `just` runs, or the recipe is a path."""
    if any(PICKS.fullmatch(arg) for arg in args):
        return True
    position = 0
    while position < len(args):
        arg = args[position]
        if arg in WITH_VALUE:
            position += 1
        elif arg.startswith("-") and not arg.startswith("--"):
            if re.search("[fdg]", arg[1:]):     # a group such as -qf too
                return True
        elif not arg.startswith("-") and "=" not in arg:
            return "/" in arg                   # the recipe, where the options end
        position += 1
    return False


def nearest_justfile(folder):
    while True:
        names = sorted(os.listdir(folder)) if os.access(folder, os.R_OK) else []
        for name in names:
            if name == ".justfile" or name.lower() == "justfile":
                return os.path.realpath(os.path.join(folder, name))
        if folder == os.path.dirname(folder):
            return ""
        folder = os.path.dirname(folder)


def is_ours(justfile):
    """Whether it is the root .justfile of a checkout of this repository, main or worktree.
    core.fsmonitor is off, so git runs no program that a repository names."""
    environment = {name: value for name, value in os.environ.items()
                   if name not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    result = subprocess.run(
        ["git", "-c", "core.fsmonitor=false", "-C", os.path.dirname(justfile), "rev-parse",
         "--show-toplevel"], capture_output=True, text=True, env=environment, check=False)
    top = result.stdout.rstrip("\n")
    return result.returncode == 0 and justfile == os.path.realpath(
        os.path.join(top, ".justfile")) and os.path.isfile(
        os.path.join(top, ".agents/hooks/just-guard-pretooluse.sh"))


def wrong_justfile(folder):
    """The justfile that `just` would use in a folder when it is not ours, or ""."""
    if folder not in JUSTFILE_OF:
        justfile = nearest_justfile(os.path.realpath(folder))
        JUSTFILE_OF[folder] = "" if justfile and is_ours(justfile) else (
            justfile or "no justfile")
    return JUSTFILE_OF[folder]


def reason_to_ask(call):
    if call.program != "just":
        if call.wrappers and "just" in call.words[1:]:
            return (f"'{call.raw}' runs just behind another program with options that this "
                    "guard does not know, so it can't tell which justfile it would use.")
        return ""
    names = sorted(name for name in {*os.environ, *call.assignments}
                   if name.startswith("JUST_"))
    if names:
        return (f"the environment of the command sets {','.join(names)}, which can change the "
                "justfile just uses or how it runs it, so the guard can't tell it is this "
                "repo's .justfile.")
    if picks(call.words[1:]):
        return (f"'{call.raw}' picks its justfile, directory, shell or dotenv explicitly, or "
                "names a recipe by path, so it may not run this repo's .justfile as-is.")
    if not call.folder or not os.path.isdir(call.folder):
        return (f"'{call.raw}' would run from {call.folder or 'a directory that a cd before it left unreadable'}"
                ", which the guard can't resolve.")
    wrong = wrong_justfile(call.folder)
    return wrong and (
        f"'{call.raw}' would run {wrong} (found walking up from {call.folder}), not this "
        "repo's .justfile -- its recipes are not the ones .agents/settings.json pre-approves.")


def decide(payload):
    given = payload.get("tool_input")
    command = given.get("command") if isinstance(given, dict) else None
    if not isinstance(command, str) or "just" not in command:
        return None
    command = shell_vars.resolve(command)
    folder = payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    try:
        reason = next(filter(None, map(reason_to_ask, shell_calls.calls(command, folder))), "")
    except shell_calls.Unsure as why:
        reason = JUST_IN_TEXT.search(QUOTED.sub("", command)) and (
            f"The guard {why}, so it can't tell which justfile a just in it would use.")
    return answer("ask", f"⚠️  JUST GUARD: {reason}", reason) if reason else None


if __name__ == "__main__":
    shell_calls.run(decide, "just-guard")
