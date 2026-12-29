"""Reads a shell command into the calls it makes, for the guards of this repository.

  for call in shell_calls.calls(text, folder): ...

helen's git_guard.py, beside this file, splits a text into commands as the shell does:
quotes, comments, line continuations, heredocs, redirections. This module adds what the
other guards need:

- the program without what is in front of it: assignments, and programs that start another
  one, such as `env`, `timeout 5` or `sudo -u root`;
- the commands inside `$(...)`, backticks, `bash -c '...'`, `eval`, `find -exec`,
  `nix develop -c`, and a heredoc for a shell;
- the folder of each call, as `cd` leaves it;
- the targets of the redirections, and what a pipe feeds.

Not a hook itself. It runs nothing. A text that the shell could not read either raises
Unsure, and each guard decides what that means for it. A command in a variable, an alias
or a script is not seen: a guard reads text, and is no boundary.
"""
import json
import os
import re
import sys

from git_guard import ASSIGNMENT, Command, Reader, Unsure, answer

__all__ = ["Call", "Unsure", "calls", "calls_or_lines", "resolve_folder", "run"]

SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
# Programs that start the program in their arguments, with their options that take a
# separate value. `timeout` has one more word, the duration.
WRAPPERS = {
    "builtin": (), "command": (), "doas": ("-u", "-C"), "env": ("-u", "--unset", "-C", "--chdir"),
    "exec": ("-a",), "ionice": ("-c", "-n"), "nice": ("-n", "--adjustment"), "nohup": (),
    "setsid": (), "stdbuf": ("-i", "-o", "-e", "--input", "--output", "--error"),
    "sudo": ("-u", "--user", "-g", "--group", "-h", "--host", "-p", "--prompt", "-C", "-D",
             "--chdir", "-R", "-T", "-U", "-r", "-t"),
    "time": ("-f", "--format", "-o", "--output"),
    "timeout": ("-k", "--kill-after", "-s", "--signal"),
    "xargs": ("-I", "-n", "-P", "-d", "-L", "-s", "-a", "-E", "--max-args", "--max-procs",
              "--delimiter", "--max-lines", "--max-chars", "--arg-file"),
}
STDOUT_REDIRECT = re.compile(r"1?(>\||>>|>&|>)|(&>>?)")
MAX_DEPTH = 8


class Call:
    """One command as it runs. `words` start with the program."""

    def __init__(self, command, stripped, folder, last_folder):
        words, assignments, self.wrappers = stripped
        self.words = [word.text for word in words]
        self.sure = [word.sure for word in words]   # false for a variable or a glob
        self.assignments = assignments              # {name: value} in front of it
        self.folder = folder                        # None after a `cd` nobody can follow
        self.last_folder = last_folder              # the last one that was known
        self.raw = command.raw
        self.command = Command()                    # for the functions of git_guard.py
        self.command.words = words
        self.redirects = command.redirects          # [(sign, target)]
        self.data = command.data                    # the texts of heredocs and `<<<`
        self.data_quoted = command.data_quoted      # whether the shell leaves each as it is
        self.inner = inner_texts(words, command)    # what it gives to a shell, also read here
        self.pipeline = []                          # every call of the same pipe, with this
        self.feeds_pipe = command.operator in ("|", "|&")

    @property
    def program(self):
        return os.path.basename(self.words[0]) if self.words else ""

    def stdout_target(self):
        """Where the last redirection sends what it prints, or ""."""
        for sign, target in reversed(self.redirects):
            if STDOUT_REDIRECT.fullmatch(sign):
                return "&" + target if sign.endswith(">&") else target
        return ""


class CallReader(Reader):
    """helen's reader, which also keeps the operator after each command, the targets of its
    redirections, whether the word that ends a heredoc is quoted, and the `( ... )` that
    the command is in: a tuple of numbers, one for each that is open."""

    def __init__(self, text):
        super().__init__(text)
        self.groups, self.opened = (), 0
        self.prepare(self.command)

    def prepare(self, command):
        command.redirects, command.data_quoted, command.operator = [], [], ""
        command.groups = self.groups

    def finish(self, operator):
        ended = self.command
        super().finish(operator)
        ended.operator = operator
        if operator == "(":
            self.opened += 1
            self.groups += (self.opened,)
        elif operator == ")":
            self.groups = self.groups[:-1]
        self.prepare(self.command)

    def redirect(self, sign):
        start = self.position + len(sign)
        command = self.command
        super().redirect(sign)
        written = self.text[start:self.position].strip()
        if sign.endswith("<<<"):
            command.data_quoted.append(True)
        elif "<<" not in sign:
            command.redirects.append((sign, Reader(written).word().text))

    def read_heredocs(self):
        for command, _end, _tabs, quoted in self.heredocs:
            command.data_quoted.append(quoted)      # in the order of `data`
        super().read_heredocs()


def substitutions(text):
    """The code in the `$(...)` and backticks of a heredoc that the shell expands."""
    reader, found = CallReader(text), []
    while reader.position < len(text):
        if text[reader.position] == "\\":
            reader.position += 2
        elif text.startswith(("$(", "${", "`"), reader.position):
            reader.command = Command()
            reader.expansion()
            found += reader.command.code
        else:
            reader.position += 1
    return found


def strip_wrappers(words):
    """(the words from the program on, the assignments in front, the names of the programs
    that start it). An option that WRAPPERS does not name counts as one without a value, so
    behind a wrapper the program can be a later word."""
    assignments, wrappers = {}, []
    while words:
        text = words[0].text
        if ASSIGNMENT.match(text):
            name, _, value = text.partition("=")
            assignments[name.rstrip("+")] = value
            words = words[1:]
            continue
        name = os.path.basename(text)
        if name not in WRAPPERS or not words[0].sure:
            break
        position = 1
        while position < len(words) and words[position].text.startswith("-"):
            option = words[position].text
            position += 1
            if option == "--":
                break
            if option in WRAPPERS[name]:
                position += 1
        if name == "timeout":
            position += 1
        if position >= len(words):
            break
        words = words[position:]
        wrappers.append(name)
    return words, assignments, wrappers


def resolve_folder(folder, word):
    """The folder that a `cd` word names, or None."""
    if folder is None and not os.path.isabs(word):
        return None
    return os.path.normpath(os.path.join(folder or "/", word))


def after_cd(folder, words):
    """The folder after a `cd` with these words, or None."""
    operands = [word for word in words[1:] if word.text not in ("-P", "-L", "-e", "--")]
    if not operands:
        return os.path.expanduser("~")
    if len(operands) > 1 or not operands[0].sure or operands[0].text.startswith("-"):
        return None
    return resolve_folder(folder, operands[0].text)


def inner_texts(words, command):
    """The texts that a call gives to a shell: `bash -c TEXT`, `eval TEXT`, and a heredoc
    for a shell without a script."""
    program = os.path.basename(words[0].text) if words else ""
    if program == "eval":
        return [" ".join(word.text for word in words[1:])]
    if program not in SHELLS:
        return []
    for position, word in enumerate(words[1:], 1):
        if re.fullmatch(r"-[a-zA-Z]*c", word.text):
            return [following.text for following in words[position + 1:position + 2]]
    if all(word.text.startswith("-") for word in words[1:]):
        return command.data
    return []


def inner_words(words):
    """The words of a program that another one starts with options of its own."""
    program = os.path.basename(words[0].text) if words else ""
    starters = {"find": ("-exec", "-execdir", "-ok", "-okdir"),
                "nix": ("-c", "--command"), "nix-shell": ()}.get(program, ())
    for position, word in enumerate(words):
        if word.text in starters and words[position + 1:]:
            yield words[position + 1:]


def calls(text, folder, last_folder=None, depth=0):
    """Each call in a text, in the order in which it is written. Those inside another one
    come before it, and their `cd` does not change its folder."""
    if depth > MAX_DEPTH:
        raise Unsure("commands inside commands go too deep")
    found, pipeline = [], []
    folders = {(): (folder, folder or last_folder)}     # a `cd` in `( ... )` ends with it
    for command in CallReader(text).read():
        around = command.groups
        while around not in folders:
            around = around[:-1]
        folder, last_folder = folders[around]
        for code in command.code:
            parts = substitutions(code) if code in command.data else [code]
            for part in parts:
                found += calls(part, folder, last_folder, depth + 1)
        stripped = strip_wrappers(command.words)
        words = stripped[0]
        call = Call(command, stripped, folder, last_folder)
        for inner in call.inner:
            found += calls(inner, folder, last_folder, depth + 1)
        # What it starts prints into the same pipe.
        started = [Call(command, strip_wrappers(inner), folder, last_folder)
                   for inner in inner_words(words)]
        found += [*started, call]
        pipeline += [call, *started]
        for member in (call, *started):
            member.pipeline = pipeline
        if not call.feeds_pipe:
            pipeline = []
        if call.program in ("cd", "pushd", "popd"):
            folder = after_cd(folder, words) if call.program == "cd" else None
            folders[command.groups] = folder, folder or last_folder
    return found


def calls_or_lines(text, folder):
    """(the calls, whether the whole text could be read). When it could not, each line that
    can be read alone counts, so one odd line does not hide the others."""
    try:
        return calls(text, folder), True
    except Unsure:
        found, last_folder = [], None
        for line in text.split("\n"):
            try:
                in_line = calls(line, folder, last_folder)
            except Unsure:
                continue
            found += in_line
            if in_line and in_line[-1].program == "cd":
                last = in_line[-1]
                folder = after_cd(last.folder, last.command.words)
            last_folder = folder or last_folder
        return found, False


def run(decide, name):
    """Run a PreToolUse guard: `decide` takes the input of the hook, and returns its answer
    or None. An error asks, because no answer looks the same as a clean check."""
    payload = json.loads(sys.stdin.buffer.read().decode(errors="replace"))
    try:
        found = decide(payload) if isinstance(payload, dict) else None
    except Exception as error:  # noqa: BLE001
        reason = (f"{name} stopped with an error ({type(error).__name__}: {error}), so this "
                  "call was NOT checked. Confirm what it does.")
        found = answer("ask", reason, reason)
    if found:
        sys.stdout.buffer.write((json.dumps(found, ensure_ascii=False) + "\n").encode(
            errors="replace"))
