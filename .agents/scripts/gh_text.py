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

Whose text: the repository owner's account (read from `gh api` at run
time) is the user's, printed as written and marked as the owner's. Text from
any other account, a PR's or issue's title and body included, is fenced
through untrusted.py. When the owner cannot be read, every account is
fenced. Bots, empty COMMENTED reviews and pending or dismissed reviews are
skipped, as `just agent ship-ready` skips them. A failure to read anything
exits 1 and says what failed; nothing is printed unfenced on the way.
"""
import argparse
import json
import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import untrusted  # noqa: E402

DEFAULT_MAX = 2000
PAGE_SIZE = 100  # the most that GitHub gives at once
RETRY_SECONDS = float(os.environ.get("GH_TEXT_RETRY_SECONDS", 3))  # tests: 0
IGNORED_REVIEW_STATES = {"PENDING", "DISMISSED"}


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


def repo_owner():
    """The repository owner's login from gh, or None when gh cannot say."""
    completed = subprocess.run(
        ["gh", "api", "repos/{owner}/{repo}", "--jq", ".owner.login"],
        capture_output=True, text=True)
    return completed.stdout.strip() or None if completed.returncode == 0 else None


def api_list(path):
    """Every item of the JSON list at a GitHub API path for this repo, or
    None when a page of it cannot be read."""
    items, page = [], 1
    while True:
        part = api_page(path, page)
        if part is None:
            return None
        items += part
        if len(part) < PAGE_SIZE:
            return items
        page += 1


def api_page(path, page, tries=3):
    """One page of the JSON list at a GitHub API path for this repo, or None
    when gh fails on every one of `tries` reads. gh fills in {owner} and {repo}
    from the current repository. One read failing alone and the next
    succeeding was seen on 2026-12-21 (#798's reviews), so a failure is
    re-read before the feedback is reported unreadable."""
    for attempt in range(tries):
        completed = subprocess.run(
            ["gh", "api", f"repos/{{owner}}/{{repo}}/{path}"
             f"?per_page={PAGE_SIZE}&page={page}"],
            capture_output=True, text=True)
        if completed.returncode == 0:
            return json.loads(completed.stdout)
        if attempt < tries - 1:
            time.sleep(RETRY_SECONDS)
    return None


def feedback(pr, owner=None, kinds=("comment", "review", "inline")):
    """(items, problem): the feedback people left on a PR, or (None, why)
    when it could not be read. Bots, empty COMMENTED reviews (the wrapper
    around inline comments), and pending or dismissed reviews are left out.
    Each item says whether the repository owner's account wrote it. `kinds`
    limits which lists are read (an issue has only comments)."""
    sources = (("comment", f"issues/{pr}/comments"),
               ("review", f"pulls/{pr}/reviews"),
               ("inline", f"pulls/{pr}/comments"))
    items = []
    for kind, path in sources:
        if kind not in kinds:
            continue
        entries = api_list(path)
        if entries is None:
            return None, f"could not read the PR's {kind} feedback (gh api {path})"
        for entry in entries:
            user = entry.get("user") or {}
            body = (entry.get("body") or "").strip()
            state = entry.get("state")
            if user.get("type") == "Bot" or state in IGNORED_REVIEW_STATES:
                continue
            if kind == "review" and not body and state == "COMMENTED":
                continue
            where = ""
            if kind == "inline":
                where = f"{entry.get('path')}:{entry.get('line') or entry.get('original_line')}"
            login = user.get("login", "?")
            items.append(dict(kind=kind, id=entry["id"], author=login,
                              owned=login == owner,
                              state=state, body=body, where=where,
                              when=entry.get("created_at") or entry.get("submitted_at") or ""))
    return items, None


def head(kind, number, data, owner):
    login = (data.get("user") or {}).get("login", "?")
    owned = login == owner
    whose = " (the repository owner's account)" if owned else ""
    state = "merged" if data.get("merged") else data.get("state")
    print(f"{kind} #{number}: {state} by {login}{whose}")
    return owned


def show_thread(kind, number, limit):
    owner = repo_owner()
    path = f"pulls/{number}" if kind == "pr" else f"issues/{number}"
    data = read_object(path)
    if data is None:
        print(f"could not read {kind} #{number} (gh api {path})", file=sys.stderr)
        return 1
    owned = head(kind, number, data, owner)
    emit(data.get("title"), owned, f"{kind}-title", limit)
    emit(data.get("body"), owned, f"{kind}-body", limit)
    kinds = ("comment", "review", "inline") if kind == "pr" else ("comment",)
    items, problem = feedback(str(number), owner, kinds)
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
