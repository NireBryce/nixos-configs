#!/usr/bin/env python3
"""A PR's or issue's text, with other accounts' words fenced as untrusted.

  gh_text.py pr <n>      title, author, state, body, then every comment,
                         review and inline review comment from a non-bot
  gh_text.py issue <n>   title, author, state, body, then the comments
         [--max N]       characters shown per text (default 2000)

Replaces `gh pr view <n> --comments`, `gh issue view <n>` and
`gh api .../comments`, which print every account's text raw. This repo is
public, so anyone can comment, and a comment is third-party text that an
agent must read as data (wiki/llm-aided-dev/untrusted-text.md).

Whose text: the repository owner's account (read from `gh repo view` at run
time) is the user's, printed as written and marked as the owner's. Text from
any other account, a PR's or issue's title and body included, is fenced
through untrusted.py. When the owner cannot be read, every account is
fenced. Bots, empty COMMENTED reviews and pending or dismissed reviews are
skipped, as in `ship-ready` (ship.py `feedback`). A failure to read anything
exits 1 and says what failed; nothing is printed unfenced on the way.
"""
import argparse
import json
import subprocess
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ship  # noqa: E402
import untrusted  # noqa: E402

DEFAULT_MAX = 2000


def emit(text, owned, source, limit):
    """The text as written (indented) when the owner wrote it, else fenced.
    A text over `limit` characters is cut, and the cut is said."""
    text = (text or "").strip() or "(no text)"
    cut = len(text) - limit
    if cut > 0:
        text = text[:limit] + f"\n[{cut} more characters not shown]"
    print(textwrap.indent(text, "    ") if owned else untrusted.fence(text, source))


def read_object(path):
    """The JSON object at a GitHub API path for this repo, or None."""
    completed = subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/{path}"],
                               capture_output=True, text=True)
    if completed.returncode != 0:
        return None
    return json.loads(completed.stdout)


def head(kind, number, data, owner):
    login = (data.get("user") or {}).get("login", "?")
    owned = login == owner
    whose = " (the repository owner's account)" if owned else ""
    state = "merged" if data.get("merged") else data.get("state")
    print(f"{kind} #{number}: {state} by {login}{whose}")
    return owned


def show_thread(kind, number, limit):
    owner = ship.repo_owner()
    path = f"pulls/{number}" if kind == "pr" else f"issues/{number}"
    data = read_object(path)
    if data is None:
        print(f"could not read {kind} #{number} (gh api {path})", file=sys.stderr)
        return 1
    owned = head(kind, number, data, owner)
    emit(data.get("title"), owned, f"{kind}-title", limit)
    emit(data.get("body"), owned, f"{kind}-body", limit)
    kinds = ("comment", "review", "inline") if kind == "pr" else ("comment",)
    items, problem = ship.feedback(str(number), owner, kinds)
    if problem:
        print(problem, file=sys.stderr)
        return 1
    print(f"\n{len(items)} comment(s), review(s) and inline comment(s):")
    for item in items:
        label = item["kind"] + (f" {item['state']}" if item["state"] else "")
        where = f" {item['where']}" if item["where"] else ""
        whose = " (the repository owner's account)" if item["owned"] else ""
        print(f"  - {label} by {item['author']}{whose} on {item['when'][:10]}{where}")
        emit(item["body"], item["owned"], f"{kind}-feedback", limit)
    return 0


def thread_number(value):
    """A PR or issue number: digits only, because it becomes part of an API
    path and a pre-approved call must not be able to reach another one."""
    if not value.isdigit():
        raise argparse.ArgumentTypeError(f"{value!r} is not a PR or issue number")
    return value


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("kind", choices=["pr", "issue"])
    parser.add_argument("number", type=thread_number)
    parser.add_argument("--max", type=int, default=DEFAULT_MAX, dest="limit")
    args = parser.parse_args(argv)
    return show_thread(args.kind, args.number, args.limit)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
