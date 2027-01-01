#!/usr/bin/env python3
"""Commit and open a PR by this repo's rules, for skill `ship`.
Checking that a PR can land, and landing it, is helen's script:
`just agent ship-ready` and `ship-land` run
.helen/skills/remote/ship/scripts/ship.py.

  ship.py commit [--agent NAME] [--] <path>...   message on stdin
  ship.py pr <body-file> [--title T]     push if needed, open the PR
  ship.py pr <body-file> --edit <n> [--title T]   replace a PR's body

Exit status: 0 done; 1 refused or a step failed (the message says which);
2 usage.

`commit`: `git commit -F - -- <paths>`. An explicit pathspec is required
because `git commit`/`--amend` without one takes whatever is staged right
now -- hit twice 2026-08-30, sweeping up unrelated staged files. The
message comes on stdin because backticks and `$(...)` in an inline -m are
executed by the shell (2026-08-30: a backtick span became empty); feed it
through a quoted heredoc (`<<'EOF'`). Appends `Co-Authored-By: <agent>`
(default Claude; other harnesses commit here too) unless the final
trailer paragraph already has a Co-Authored-By line (a body line that
happens to start with one does not count) -- and warns when that one
carries an email or model, which AGENTS.md's trailer rule forbids. Refuses to
commit on experimental or main: work lands there only through a PR. Refuses
a path that was untracked with `git rm --cached` and is still on disk, because
`git commit -- <path>` would track it again.

Extraction. A PR that adds a skill, hook, checker or script (the paths in
`WATCHED`; tests excluded) needs an `Extraction:` line in the body, outside
comments: `Extraction: recorded in <path>` naming a file that exists, or
`Extraction: none: <reason of at least three words>`. It makes the decision
that skill `extract-agent-tooling` asks for at the moment the PR is
opened, instead of leaving it to be remembered (2026-12-15: a session added
several such mechanisms and recorded none). `pr --edit` checks it only when
the checkout is on the PR's head branch.

`pr`: checks the body, then runs helen's `ship.py open`
(.helen/skills/remote/ship/scripts/ship.py), which pushes the branch and
opens the PR to `base` in .helen/config.toml through `gh api`; `gh pr` is
refused in cloud sessions. The title defaults to the only commit's subject;
several commits need --title. It refuses, and pushes nothing, on
experimental, main or a detached HEAD, and when the branch has an open PR.
`pr` refuses a body missing the LLM-disclosure line (`🤖 Co-written by an
LLM agent`, skill ship) before the first `## ` heading --
.github/PULL_REQUEST_TEMPLATE.md asks for it there only. The body goes in
a file because backticks in an inline body are executed by the shell.
`--edit <n>`: replaces the body (and --title) through `gh api`, same check.
"""
import argparse
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

# Kaomoji and text faces stay out of PR bodies (AGENTS.md, Conventions).
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".agents/checks"))
import no_faces  # noqa: E402

BASE = "experimental"
PROTECTED = {"experimental", "main"}
HELEN_SHIP = (Path(__file__).resolve().parents[2]
              / ".helen/skills/remote/ship/scripts/ship.py")


def run(cmd, **kw):
    return subprocess.run(cmd, text=True, **kw)


def out(cmd):
    """stdout of cmd, or None if it failed."""
    completed = run(cmd, capture_output=True)
    return completed.stdout.strip() if completed.returncode == 0 else None


def say(msg=""):
    print(msg, flush=True)


# ---- commit ----------------------------------------------------------------

TRAILER = re.compile(r"(?i)^co-authored-by:(.*)$")
TRAILER_LINE = re.compile(r"^[A-Za-z][A-Za-z0-9-]*: ")


def split_trailers(msg):
    """(everything before the trailer paragraph, its lines). The trailer
    paragraph is the last paragraph, not the subject, when every line in
    it is `Key: value`; otherwise there is none and the lines are []. A
    body line that merely starts with `Co-authored-by:` is not a trailer."""
    paragraphs = msg.strip("\n").split("\n\n")
    last = paragraphs[-1].splitlines()
    if len(paragraphs) > 1 and last and all(TRAILER_LINE.match(line)
                                            for line in last):
        return "\n\n".join(paragraphs[:-1]), last
    return "\n\n".join(paragraphs), []


def with_trailer(msg, agent):
    """msg plus `Co-Authored-By: agent`, unless its trailer paragraph
    already has one."""
    body, trailers = split_trailers(msg.rstrip())
    if not any(TRAILER.match(line) for line in trailers):
        trailers.append(f"Co-Authored-By: {agent}")
    return body + "\n\n" + "\n".join(trailers) + "\n"


def cmd_commit(args):
    paths = [path for path in args.paths if path != "--"]
    if not paths:
        sys.exit("usage: commit [--agent NAME] [--] <path>...  (message on"
                 " stdin; at least one path -- a bare commit takes whatever"
                 " is staged)")
    branch = out(["git", "branch", "--show-current"])
    if branch is None:
        sys.exit("not in a git repository")
    if branch == "":
        # A detached HEAD's commit belongs to no branch -- e.g. a worktree
        # `ship-land` left detached at origin/experimental (PR #435 review).
        sys.exit("refusing to commit on a detached HEAD: branch first"
                 " (git switch -c <feat/...>)")
    if branch in PROTECTED:
        sys.exit(f"refusing to commit on {branch}: branch first"
                 " (git switch -c <feat/...>); it lands through a PR")
    if sys.stdin.isatty():
        sys.exit("message goes on stdin: ... commit -- <paths> <<'EOF'")
    msg = sys.stdin.read()
    if not msg.strip():
        sys.exit("empty commit message on stdin")
    msg = with_trailer(msg, args.agent)
    for line in split_trailers(msg)[1]:
        trailer_match = TRAILER.match(line)
        if not trailer_match:
            continue
        if "<" in trailer_match.group(1) or "@" in trailer_match.group(1) or len(trailer_match.group(1).split()) > 1:
            print(f"warning: trailer `{trailer_match.group(0).strip()}` -- AGENTS.md wants"
                  " the agent name only, no model or email", file=sys.stderr)
    changed = [path for path in paths if type_changed(path)]
    if changed:
        sys.exit(
            f"refusing: {', '.join(changed)} changed type (file/symlink <-> "
            "directory) since HEAD, which `git commit -- <path>` either rejects "
            "or commits only partly. Stage it yourself (`git add -A -- <path>`), "
            "check `git diff --cached --name-only` lists only what you mean, "
            "then `git commit -F <msgfile>` with the trailer in the message.")
    untracked = undone_untracks(paths)
    if untracked is None:
        sys.exit("cannot read the staged deletions from git; nothing was committed")
    if untracked:
        listed = ", ".join(untracked[:4]) + (
            f" and {len(untracked) - 4} more" if len(untracked) > 4 else "")
        sys.exit(
            f"refusing: {listed} removed from the index and still on disk, and "
            "`git commit -- <path>` would track it again. To stop tracking it, "
            "stage the other paths yourself (`git add -- <other path>`), check "
            "`git diff --cached --name-only` lists only what you mean, then "
            "`git commit -F <msgfile>` with the trailer in the message. To "
            "keep tracking it, `git add` it and run this again.")
    unadded = untracked_under(paths)
    if unadded is None:
        sys.exit("cannot list the untracked files from git; nothing was committed")
    if unadded:
        listed = ", ".join(unadded[:4]) + (
            f" and {len(unadded) - 4} more" if len(unadded) > 4 else "")
        sys.exit(
            f"refusing: {listed} not tracked, so `git commit -- <path>` would "
            "leave it out. To commit it, `git add` it and run this again. To "
            "leave it out, name the files to commit instead of their directory.")
    return run(["git", "commit", "-F", "-", "--", *paths], input=msg).returncode


def untracked_under(paths):
    """The files under `paths` that git neither tracks nor ignores, or None
    when git fails. `git commit -- <directory>` skips them and exits 0."""
    names = out(["git", "ls-files", "--others", "--exclude-standard", "-z",
                 "--", *paths])
    if names is None:
        return None
    return [name for name in names.split("\0") if name]


def undone_untracks(paths):
    """The files under `paths` whose deletion is staged and that are still in
    the work tree, from the top of the repository, or None when git fails.
    `git commit -- <path>` takes a path from the work tree, so it would add
    them again without a word (#616)."""
    top = out(["git", "rev-parse", "--show-toplevel"])
    # A rename would hide the deletion of its old name.
    names = out(["git", "diff", "--cached", "--name-only", "-z", "--no-renames",
                 "--no-relative", "--diff-filter=D", "--", *paths])
    if top is None or names is None:
        return None
    return [name for name in names.split("\0")
            if name and os.path.lexists(os.path.join(top, name))]


def type_changed(path):
    """True when `path` is a directory in the work tree but a file or symlink
    in HEAD, or a file or symlink in the work tree but a directory in HEAD.
    Relative to the cwd, like the pathspec itself. git is asked by the name
    from the top of the repository, because `ls-tree HEAD -- .` and
    `ls-tree HEAD -- d/` list what a directory holds, not the directory."""
    path = path.rstrip("/") or path
    top = out(["git", "rev-parse", "--show-toplevel"])
    if top is None or not os.path.lexists(path):
        return False
    full = os.path.abspath(path)
    if os.path.isabs(path):
        # git's top has its symlinks resolved, so resolve them here too.
        full = os.path.join(os.path.realpath(os.path.dirname(full)),
                            os.path.basename(full))
    name = os.path.relpath(full, top)
    entry = out(["git", "ls-tree", "--full-tree", "HEAD", "--", name]) or ""
    kind = entry.split(" ", 2)[1:2]
    if name == "." or not kind:
        return False
    is_dir = os.path.isdir(path) and not os.path.islink(path)
    return (kind == ["blob"] and is_dir) or (kind == ["tree"] and not is_dir)


# ---- pr --------------------------------------------------------------------

DISCLOSURE = re.compile(r"^\s*🤖 Co-written by an LLM agent")


def disclosure_problems(body):
    """What the body lacks of the template's top disclosure."""
    text = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    lines = [line for line in text.splitlines() if line.strip()]
    head = []
    for line in lines:
        if line.startswith("## "):
            break
        head.append(line)
    probs = []
    if not any(DISCLOSURE.match(line) for line in head):
        probs.append("no `🤖 Co-written by an LLM agent` line before the"
                     " first `## ` heading")
    return probs


# New files that make an agent-facing mechanism; a test file is not one.
WATCHED = tuple(re.compile(pattern) for pattern in (
    r"^\.agents/skills/[^/]+/SKILL\.md$",
    r"^\.agents/hooks/[^/]+$",
    r"^\.githooks/[^/]+$",
    r"^\.agents/scripts/(?!test_)[^/]+\.py$",
    r"^tools/docchecks/[^/]+\.py$",
    r"^flake/scripts/(?!test_)[^/]+\.py$",
))
EXTRACTION = re.compile(r"^Extraction:[ \t]+(recorded in[ \t]+(\S+)|none:[ \t]+(\S.*))$",
                        re.M)
MIN_REASON_WORDS = 3
CANDIDATES = "_loose-ends/extraction-candidates/"


def added_mechanisms():
    """Files this branch adds that WATCHED names, or None when git cannot
    say."""
    names = out(["git", "diff", "--name-only", "--diff-filter=A",
                 f"origin/{BASE}...HEAD"])
    if names is None:
        return None
    return [name for name in names.splitlines()
            if any(pattern.match(name) for pattern in WATCHED)]


def extraction_problems(body, added):
    """What the body lacks when the branch adds `added` mechanisms: an
    Extraction line naming a candidate file that exists, or a reason."""
    if not added:
        return []
    text = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    lines = EXTRACTION.findall(text)
    top = Path(out(["git", "rev-parse", "--show-toplevel"]) or ".")
    for _, recorded, reason in lines:
        if (recorded and recorded.startswith(CANDIDATES)
                and (top / recorded).exists()):
            return []
        if reason and len(reason.split()) >= MIN_REASON_WORDS:
            return []
    listed = ", ".join(added[:4]) + (f" and {len(added) - 4} more" if len(added) > 4 else "")
    probs = [f"the branch adds {listed}, so the body needs an `Extraction:` line"
             " (skill `extract-agent-tooling`): `Extraction: recorded in <path>`"
             f" naming a file under {CANDIDATES}, or `Extraction: none: <reason"
             f" of at least {MIN_REASON_WORDS} words>`"]
    if lines:
        probs.append(f"the `Extraction:` line present does not name an existing"
                     f" file under {CANDIDATES} or give a reason of enough words")
    return probs


def edit_is_on_head_branch(pr):
    """True when this checkout is on the branch the PR was opened from."""
    head = out(["gh", "api", f"repos/{{owner}}/{{repo}}/pulls/{pr}",
                "--jq", ".head.ref"])
    return head is not None and head == out(["git", "branch", "--show-current"])


def cmd_pr(args):
    try:
        body = open(args.body_file, encoding="utf-8").read()
    except OSError as error:
        sys.exit(f"can't read body file: {error}")
    probs = disclosure_problems(body)
    if probs:
        say(f"refusing: {args.body_file} lacks the LLM disclosure"
            " .github/PULL_REQUEST_TEMPLATE.md asks for at the top:")
        for problem in probs:
            say(f"  - {problem}")
        return 1
    faces = no_faces.faces_in_text(body)
    if faces:
        say(f"refusing: {args.body_file} has kaomoji or text faces, which"
            " belong in the chat transcript only (AGENTS.md, Conventions):")
        for number, face in faces:
            say(f"  - line {number}: {face}")
        return 1
    if not args.edit or edit_is_on_head_branch(args.edit):
        run(["git", "fetch", "-q", "origin"])
        added = added_mechanisms()
        if added is None:
            say("note: could not tell whether this branch adds a skill, hook,"
                " checker or script; the Extraction line was not checked")
        probs = extraction_problems(body, added or [])
        if probs:
            say(f"refusing: {args.body_file}:")
            for problem in probs:
                say(f"  - {problem}")
            return 1
    if args.edit:
        cmd = ["gh", "api", "-X", "PATCH",
               f"repos/{{owner}}/{{repo}}/pulls/{args.edit}",
               "-F", f"body=@{args.body_file}", "--jq", ".html_url"]
        if args.title:
            cmd += ["-f", f"title={args.title}"]
    else:
        cmd = [sys.executable, str(HELEN_SHIP), "open", args.body_file]
        if args.title:
            cmd += ["--title", args.title]
    say(f"$ {shlex.join(cmd)}")
    return run(cmd).returncode


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ship.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    subparser = sub.add_parser("commit")
    subparser.add_argument("--agent", default="Claude")
    subparser.add_argument("paths", nargs=argparse.REMAINDER)
    subparser.set_defaults(fn=cmd_commit)
    subparser = sub.add_parser("pr")
    subparser.add_argument("body_file")
    subparser.add_argument("--title")
    subparser.add_argument("--edit", metavar="N")
    subparser.set_defaults(fn=cmd_pr)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
