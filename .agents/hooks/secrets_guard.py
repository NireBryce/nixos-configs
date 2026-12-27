"""Decides about one shell command for secrets-guard-pretooluse.sh, whose header says what
the hook enforces. Reads the input of a PreToolUse hook, prints its answer or nothing.

Each call of the command (shell_calls.py) is checked by itself:

- `sops` that decrypts: denied, unless it has `--extract`, or prints to /dev/null and
  feeds no pipe. `sops exec-env` and `exec-file`: denied.
- a word or a redirection that is a path in /run/secrets, or a call in that folder: denied,
  unless the program only prints metadata (METADATA).

Text that no program runs or opens does not count: what `grep` searches for, what `echo`
prints, the message of a commit, the body of an issue, and a heredoc with a quoted
delimiter that such a program reads. Every other text of a call is searched for both, as
in `python3 -c "..."`, `ssh host '...'` or a heredoc for an interpreter. So is a command
that the shell could not read: there the guard denies when in doubt.
"""
import os
import re

import shell_calls
from git_guard import GIT_DATA, answer, is_data

SKILL = "See .agents/skills/secrets-hygiene/SKILL.md."
WHOLE_FILE = (
    "Bare 'sops -d' prints the WHOLE decrypted secrets.yaml into the transcript -- the "
    "2026-08-26 tailscale_key/atuin_key leak, and again 2026-09-09 (three values) through a "
    "'2>/dev/null | grep'. Use `sops -d --extract '[\"key\"]' <file>` for one value, `sops -d "
    "<file> >/dev/null 2>&1; echo $?` to just test decrypt access, or `just read-sops-names` "
    f"for key names without decrypting. {SKILL}")
HANDED_OVER = (
    "'sops exec-env'/'exec-file' hand the decrypted values to a command. Use `sops -d "
    "--extract '[\"key\"]' <file>` for one value, or `just read-sops-names` for key names. A "
    f"genuine need is the user's to run by hand. {SKILL}")
TEXT_NAMES_PATH = (
    "This text names /run/secrets in a place where a program could read it. Nothing here "
    "needs a secret's contents: to confirm one was deployed, use `test -s <path>`, `stat "
    f"<path>`, or `ls -la /run/secrets/` as a command of its own. {SKILL}")

# `sops` as the end of a path or of a flake reference, such as nixpkgs#sops.
SOPS_WORD = re.compile(r"(?:.*[/#])?sops")
SOPS_IN_TEXT = re.compile(
    r"(?:^|[^\w-])sops\s(?:[^\n;&|]*\s)?(?:-d|--decrypt|decrypt|exec-env|exec-file)(?=[\s='\"),]|$)")
# Any sign that is no part of a name ends the path: /run/secrets.d counts, and
# /run/secretsfoo does not. A glob or `..` below /run can lead there too.
SECRETS_PATH = re.compile(r"/run/secrets(?:[^\w-]|$)|/run/[^\s;&|]*(?:[*?\[{]|\.\.)")
CD_TO_RUN = re.compile(r"(?:^|[\s;&|(])cd\s+/run/?(?=[\s;&|)]|$)")
METADATA = {"ls", "stat", "test", "[", "find"}
FIND_ACTIONS = {"-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprintf", "-fls", "-delete",
                "-fprint0", "-files0-from"}
SEARCHES = {"grep", "egrep", "fgrep", "rg"}
PRINTS = {"echo", "printf"}


def tidy(text):
    """A text with the spellings of a path made alike."""
    text = re.sub(r"/+", "/", re.sub(r"['\"\\]", "", text))
    return re.sub(r"/(?:\./)+", "/", text)


def in_secrets(folder):
    return bool(folder) and bool(re.match(r"/run/secrets(?:/|$|\.d)", folder))


def is_git_data(call):
    """A git command whose words are messages, patterns and names, with no option in front
    of the subcommand but `-C`."""
    words = call.words[1:]
    if words[:1] == ["-C"]:
        words = words[2:]
    return call.program == "git" and words[:1] != [] and words[0] in GIT_DATA


def only_prints(call):
    """Whether a call runs nothing that it is given: neither its words nor its input. With
    xargs, the input is the words."""
    if not call.words or not call.sure[0] or "xargs" in call.wrappers:
        return False
    return call.words[:3] == ["just", "agent", "commit"] or is_git_data(call) \
        or is_data(call.command)


def pattern_words(call):
    """The places in `words` of what `grep`, `rg` or `git grep` searches for. None when an
    option can give the pattern in another way: then each word can be a file."""
    words = call.words
    start = 1
    if call.program == "git":
        if "grep" not in words:
            return set()
        start = words.index("grep") + 1
    elif call.program not in SEARCHES:
        return set()
    found, position = set(), start
    while position < len(words):
        word = words[position]
        if word == "--":
            position += 1
            break
        if word in ("-e", "--regexp"):
            found.add(position + 1)
            position += 1
        elif word.startswith("--regexp="):
            found.add(position)
        elif word.startswith(("--reg", "--file")) and not word.startswith("--files-with"):
            return set()
        elif re.match(r"-[a-zA-Z]*[ef]", word) and not word.startswith("--"):
            return set()
        elif not word.startswith("-"):
            break
        position += 1
    return found or {position}


def touches(call):
    """Whether a call names a path in /run/secrets, or runs in it."""
    if in_secrets(call.folder) and call.words:
        return True
    if any(SECRETS_PATH.search(tidy(target)) or in_secrets(place(call, target))
           for _, target in call.redirects):
        return True
    if call.program in PRINTS:
        return False
    patterns = pattern_words(call)
    others = call.words[min(patterns) + 1:] if patterns else \
        call.words[1:] if call.program == "find" else []
    if any(place(call, word) in ("/", "/run") for word in others):
        return True         # it can go through the whole folder
    harmless = only_prints(call)
    for position, word in enumerate(call.words):
        # A text with a space in it is a message there, and no path.
        if position in patterns or (harmless and re.search(r"\s", word)):
            continue
        if SECRETS_PATH.search(tidy(word)) or position and (
                in_secrets(place(call, word)) or SECRETS_PATH.search(place(call, word) + "/")
                and place(call, word).startswith("/run/")):
            return True
    return any(value and SECRETS_PATH.search(tidy(value)) for value in call.assignments.values())


def place(call, word):
    """The path that a word is, seen from the folder of the call."""
    return shell_calls.resolve_folder(call.folder, word) or ""


def is_metadata(call):
    return call.program in METADATA and not re.search(r"[$`<]", call.raw) \
        and not FIND_ACTIONS.intersection(call.words)


def decrypts(call):
    """Why a call that runs sops is denied, or ""."""
    if call.program in SEARCHES | PRINTS or only_prints(call):
        return ""
    place_of_sops = next((position for position, word in enumerate(call.words)
                          if SOPS_WORD.fullmatch(word)), None)
    if place_of_sops is None:
        return ""
    args = call.words[place_of_sops + 1:]
    if "exec-env" in args or "exec-file" in args:
        return HANDED_OVER
    if not any(arg in ("-d", "--decrypt", "decrypt") or arg.startswith("--decrypt=")
               for arg in args):
        return ""
    if any(arg == "--extract" or arg.startswith("--extract=") for arg in args):
        return ""
    if call.stdout_target() == "/dev/null" and not call.feeds_pipe:
        return ""
    return WHOLE_FILE


def loose_texts(call):
    """The texts of a call that can be code: the words with a space in them, and what it
    reads from a heredoc."""
    prints = only_prints(call)
    piped_on = call.feeds_pipe and any(
        not only_prints(other) for other in call.pipeline[call.pipeline.index(call) + 1:])
    if piped_on and call.program in PRINTS:
        yield from call.words[1:]
    elif not prints:
        yield from (word for word in call.words
                    if re.search(r"\s", word) and word not in call.inner)
    for text, quoted in zip(call.data, call.data_quoted):
        if text in call.inner:
            continue        # read as commands
        if not (prints and quoted) or piped_on:
            yield text


def reason_to_deny(command, folder):
    try:
        found = shell_calls.calls(command, folder)
    except shell_calls.Unsure:
        # Without the calls, a `cd` cannot be followed: any mention counts then.
        near = in_secrets(folder) or CD_TO_RUN.search(tidy(command)) and "secret" in command
        return text_reason(command) or (TEXT_NAMES_PATH if near else "")
    for call in found:
        reason = decrypts(call)
        if reason:
            return reason
    for call in found:
        if touches(call) and not is_metadata(call):
            return (f"'{call.raw}' touches /run/secrets with something other than a metadata "
                    "command. Nothing here needs a secret's contents: to confirm one was "
                    "deployed, use `test -s <path>`, `stat <path>`, or `ls -la "
                    f"/run/secrets/`. {SKILL}")
    return next(filter(None, (text_reason(text) for call in found
                              for text in loose_texts(call))), "")


def text_reason(text):
    """The same for a text that is not certain to be a shell command."""
    joined = text.replace("\\\n", " ")
    if SOPS_IN_TEXT.search(re.sub(r"['\"\\]", "", joined)):
        return WHOLE_FILE
    if SECRETS_PATH.search(tidy(joined)):
        return TEXT_NAMES_PATH
    return ""


def decide(payload):
    given = payload.get("tool_input")
    command = given.get("command") if isinstance(given, dict) else None
    if not isinstance(command, str) or not command.strip():
        return None
    folder = payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    reason = reason_to_deny(command, folder)
    return answer("deny", f"🔒 SECRETS GUARD (denied): {reason}", reason) if reason else None


if __name__ == "__main__":
    shell_calls.run(decide, "secrets-guard")
