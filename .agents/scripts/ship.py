#!/usr/bin/env python3
"""The mechanical half of skill `ship`: gate a PR, land it, commit safely.
The judgment half (which ask means what, the one combined question to the
user) stays in the skill; everything here is order and flags agents kept
re-typing -- the post-merge cleanup alone was a 31-session SEQUENCES row
in `just agent recurring` at 2026-09-29.

  ship.py ready <pr> [--feedback KEY]   wait for CI, gate, print the summary
                           to ask with; refuses until PR feedback is read
  ship.py land <pr> --head <oid> [--feedback KEY]   gate again, merge, clean
                           up; after a yes
  ship.py commit [--agent NAME] [--] <path>...   message on stdin
  ship.py pr <body-file> [--title T]     push if needed, open the PR
  ship.py pr <body-file> --edit <n> [--title T]   replace a PR's body

Exit status: 0 done; 1 gate refused or a step failed (the message says
which, and `land` prints what is left to do); 2 usage.

The gate (both `ready` and `land`): state OPEN, not draft,
mergeStateStatus CLEAN, baseRefName experimental, a head `land` may delete
by name (in this repo, not protected, not the base; §52), and a headRefOid
to pin the merge to (a missing or empty one would give an unpinned merge).
`mergeable` is NOT the CI answer, only "no conflicts": #413 (2026-09-28)
read MERGEABLE with red CI and mergeStateStatus BLOCKED, and the ask went
out calling it mergeable.

`ready` prints the head oid it gated and the exact land command. `land`
requires that oid as `--head` and refuses when the PR head is anything
else, so a push between the ask and the merge is never landed unseen:
gate and ask again.

Whose text. The repository owner's account is the user's: its text is
printed as written. Text from any other account is third-party and is fenced
as untrusted, in the feedback list and, when the PR itself was opened by
another account, in the printed title and commit headlines. The owner is
read from `gh repo view` at run time; when that fails, every account is
treated as third-party.

Feedback. A PR can carry comments, reviews and inline review comments from
people. The gate said READY over a review comment on #717 (2026-12-14)
because nothing read them. `ready` now lists every comment, review (with
its state) and inline comment from a non-bot account, each fenced as
untrusted text, and refuses with NOT READY until it is re-run with
`--feedback KEY`, the short key it printed for that set of feedback. The
flag is the acknowledgement: it can only be written by reading the key off
the list. The agent and the user share one GitHub account here, so the
author cannot tell them apart; every non-bot comment counts, including
the agent's own. A review with no text and state COMMENTED (the wrapper
around inline comments), a pending or dismissed review, and a bot's comments
are skipped. `land` takes the same `--feedback KEY` (default `none`, for a
PR with no feedback) and refuses when the feedback has changed since, as it
does for a moved head. If the comments cannot be read, the gate fails
closed. The merge is pinned with `--match-head-commit` to
that oid, which also fails it if the head moves after land's own read.

Merge method from the commit count: one commit -> --rebase; more ->
--merge, because individual commit messages carry real reasoning and
squashing flattens it.

`land` never passes `gh pr merge --delete-branch`: it removes only the
remote branch, and the flow also wants the local branch gone and
experimental current. After the merge it re-reads the PR and deletes
nothing unless state is MERGED. Then, in order, stopping at the first
failure and printing the steps left:

  - experimental: `git pull --ff-only` when this checkout has it; `git
    checkout experimental` first when no worktree has it and this checkout
    is on the head branch. A checkout on any other branch is not switched
    away from its task: the command to update experimental is printed
    instead. When another worktree has experimental (the usual case from a
    linked worktree, skill use-a-worktree: the shared checkout holds
    experimental), this worktree is detached at the fetched
    origin/experimental, which frees the head branch for deletion. The
    other checkout may belong to another session, so it is fast-forwarded
    only when it has no change of any kind (untracked files included) and
    the move is a fast-forward; otherwise a note prints the pull to run.
    The `just agent` scripts run from that checkout, so until it moves, a
    change to them that just landed is missing there (2026-12-21: `worktree
    scratch` was "invalid choice" right after it landed). The main checkout
    is never detached.
  - local branch: `-D` when its tip is exactly the PR head GitHub merged
    (nothing local beyond what landed), else `-d`. Plain `-d` alone fails
    after every rebase merge once origin/<branch> is pruned: rebasing gives
    new SHAs, so git sees the branch as unmerged (the same reason `just
    branches` classifies by patch-id). A branch checked out in yet another
    worktree is left, with the command to finish it.
  - remote branch: `delete_branch_on_merge` is on, so it is normally
    already gone, and a bare `git push origin --delete` then fails with
    `failed to push some refs` (every ship since at least #416,
    2026-09-28). Deleted only if `git ls-remote origin refs/heads/<head>`
    still lists exactly that ref (ls-remote's pattern also matches any ref
    ending in /<head>), and deleted by that full ref name, so a tag of the
    same name is never the target. A failed ls-remote is reported, not
    read as "gone". The check can still race GitHub's delete (ls-remote
    sees the branch, the delete then finds it gone): a failed delete is
    re-checked with ls-remote, and a branch now absent counts as done.
  - `just close-fixed <pr>`: closing keywords in a PR body silently failed
    to close issues (#177, 2026-09-06); its own header has the detail.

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
commit on experimental or main: work lands there only through a PR.

Extraction. A PR that adds a skill, hook, checker or script (the paths in
`WATCHED`; tests excluded) needs an `Extraction:` line in the body, outside
comments: `Extraction: recorded in <path>` naming a file that exists, or
`Extraction: none: <reason of at least three words>`. It makes the decision
that skill `extract-agent-tooling` asks for at the moment the PR is
opened, instead of leaving it to be remembered (2026-12-15: a session added
several such mechanisms and recorded none). `pr --edit` checks it only when
the checkout is on the PR's head branch.

`pr`: `gh pr create --base experimental --head <branch> --body-file F`
for the current branch, after `git push -u origin <branch>` when its
upstream isn't origin/<branch> (a branch cut from origin/experimental
tracks the trunk, and a plain push from there is refused) (plain `git push` when it is ahead of one: gh asks where to
push otherwise, and an agent has no terminal to answer). The title
defaults to the only commit's subject; several commits need --title.
Refuses on experimental, main, or a detached HEAD, and refuses a body
missing the LLM-disclosure line (`🤖 Co-written by an LLM agent`, skill
ship) before the first `## ` heading --
.github/PULL_REQUEST_TEMPLATE.md asks for it there only. The body goes in
a file because backticks in an inline --body are executed by the shell.
`--edit <n>`: `gh pr edit <n> --body-file F` (and --title), same check.
"""
import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import textwrap
import time
from pathlib import Path

# Kaomoji and text faces stay out of PR bodies (AGENTS.md, Conventions).
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "flake/scripts"))
import no_faces  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import untrusted  # noqa: E402

BASE = "experimental"
PROTECTED = {"experimental", "main"}
RETRY_SECONDS = float(os.environ.get("SHIP_RETRY_SECONDS", 3))  # tests: 0
FIELDS = ("url,title,state,isDraft,additions,deletions,changedFiles,"
          "mergeable,mergeStateStatus,baseRefName,headRefName,headRefOid,"
          "isCrossRepository,commits,author")

# What a non-CLEAN mergeStateStatus means for the next step.
STATUS_HINT = {
    "BLOCKED": "a required check is red or pending, or a ruleset blocks it"
               " (gh pr checks <pr>; red: gh run view <run> --log-failed)",
    "BEHIND": "the base moved; update the branch and re-run",
    "DIRTY": "merge conflicts with the base",
    "UNSTABLE": "a non-required check is failing",
    "HAS_HOOKS": "merge hooks pending",
    "DRAFT": "the PR is a draft",
    "UNKNOWN": "GitHub still hadn't computed it after several reads; re-run",
}


def run(cmd, **kw):
    return subprocess.run(cmd, text=True, **kw)


def out(cmd):
    """stdout of cmd, or None if it failed."""
    completed = run(cmd, capture_output=True)
    return completed.stdout.strip() if completed.returncode == 0 else None


def say(msg=""):
    print(msg, flush=True)


# ---- gate ------------------------------------------------------------------

def view(pr, tries=6):
    """The PR's JSON. GitHub computes mergeStateStatus lazily: the first
    read after a while says UNKNOWN and the next, seconds later, the real
    answer (seen 2026-09-29 on #411: UNKNOWN, then CLEAN 3s on), so an
    UNKNOWN is re-read a few times before the gate sees it."""
    for attempt in range(tries):
        completed = run(["gh", "pr", "view", pr, "--json", FIELDS], capture_output=True)
        if completed.returncode != 0:
            sys.exit(f"gh pr view {pr} failed: {completed.stderr.strip()}")
        pr_data = json.loads(completed.stdout)
        if pr_data["state"] != "OPEN" or pr_data["mergeStateStatus"] != "UNKNOWN":
            break
        if attempt < tries - 1:
            time.sleep(RETRY_SECONDS)
    return pr_data


def gate_problems(pr_data):
    probs = []
    if pr_data["state"] != "OPEN":
        return [f"state is {pr_data['state']}, not OPEN"]
    if pr_data.get("isDraft"):
        probs.append("PR is a draft")
    merge_state = pr_data["mergeStateStatus"]
    if merge_state != "CLEAN":
        hint = STATUS_HINT.get(merge_state, "")
        probs.append(f"mergeStateStatus is {merge_state}, not CLEAN"
                     + (f": {hint}" if hint else "")
                     + f" (mergeable={pr_data['mergeable']} only means no conflicts)")
    # land deletes the PR's head branch by name, so the head has to be this
    # repo's own topic branch: a fork PR (or a missing field, which reads as
    # one) or a head named like a protected branch or like the base would
    # point that delete at a branch that is not the PR's.
    if pr_data.get("isCrossRepository", True):
        probs.append("the head is in another repository (or that could not"
                     " be told); landing it would delete a branch by name")
    head = pr_data.get("headRefName")
    if head in PROTECTED or head == "master" or head == pr_data["baseRefName"]:
        probs.append(f"the head branch {head!r} is protected or the same as"
                     " the base; refusing to merge and delete it")
    if pr_data["baseRefName"] != BASE:
        probs.append(f"base is {pr_data['baseRefName']}, not {BASE}"
                     " (promotion to main is side-flows.md, not this)")
    # The merge is pinned to this oid; without one it would be unpinned.
    if not pr_data.get("headRefOid"):
        probs.append("no headRefOid to pin the merge to")
    return probs


def method(pr_data):
    return "--rebase" if len(pr_data["commits"]) == 1 else "--merge"


def repo_owner():
    """The repository owner's login from gh, or None when gh cannot say."""
    return out(["gh", "repo", "view", "--json", "owner", "-q", ".owner.login"]) or None


# ---- feedback --------------------------------------------------------------

FEEDBACK_NONE = "none"
FEEDBACK_SHOWN = 400  # characters of each comment printed
IGNORED_REVIEW_STATES = {"PENDING", "DISMISSED"}


def api_list(path, tries=3):
    """The JSON list at a GitHub API path for this repo, or None when gh
    fails on every one of `tries` reads. gh fills in {owner} and {repo}
    from the current repository. One read failing alone and the next
    succeeding was seen on 2026-12-21 (#798's reviews), so a failure is
    re-read before the gate reports the feedback unreadable."""
    for attempt in range(tries):
        completed = run(["gh", "api", f"repos/{{owner}}/{{repo}}/{path}?per_page=100"],
                        capture_output=True)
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


def feedback_key(items):
    """A short key naming exactly this set of feedback: FEEDBACK_NONE for
    none, else a hash of the kinds and ids."""
    if not items:
        return FEEDBACK_NONE
    names = sorted(f"{item['kind']}:{item['id']}" for item in items)
    return hashlib.sha1("|".join(names).encode()).hexdigest()[:8]


def show_feedback(items):
    say(f"\nfeedback from people on the PR ({len(items)}), to read before asking:")
    for item in items:
        label = item["kind"] + (f" {item['state']}" if item["state"] else "")
        where = f" {item['where']}" if item["where"] else ""
        whose = " (the repository owner's account)" if item["owned"] else ""
        say(f"  - {label} by {item['author']}{whose} on {item['when'][:10]}{where}")
        shown = item["body"][:FEEDBACK_SHOWN] or "(no text)"
        say(textwrap.indent(shown, "    ") if item["owned"]
            else untrusted.fence(shown, "pr-feedback"))


def summary(pr_data, owner=None):
    commit_count = len(pr_data["commits"])
    author = (pr_data.get("author") or {}).get("login")
    third_party = author != owner
    title = pr_data["title"]
    headlines = [f"  {commit['oid'][:8]} {commit['messageHeadline']}"
                 for commit in pr_data["commits"]]
    if third_party:
        say(f"title and commits from {author or 'an unknown account'}, not the"
            " repository owner:")
        say(untrusted.fence("\n".join([title, *headlines]), "pr-summary"))
        say(pr_data["url"])
    else:
        say(f"{title}\n{pr_data['url']}")
    say(f"{pr_data['baseRefName']} <- {pr_data['headRefName']}: +{pr_data['additions']}"
        f" -{pr_data['deletions']}, {pr_data['changedFiles']} files, {commit_count} commit"
        + ("" if commit_count == 1 else "s"))
    if not third_party:
        for headline in headlines:
            say(headline)
    say(f"merge method: {method(pr_data)}"
        + (" (single commit)" if commit_count == 1
           else " (several commits: keep each message)"))
    say(f"head: {pr_data.get('headRefOid') or '(none)'}")


def cmd_ready(args):
    checks = run(["gh", "pr", "checks", args.pr, "--watch", "--interval", "20"])
    pr_data = view(args.pr)
    owner = repo_owner()
    summary(pr_data, owner)
    probs = gate_problems(pr_data)
    if checks.returncode != 0:
        probs.insert(0, f"gh pr checks exited {checks.returncode}")
    items, problem = feedback(args.pr, owner)
    key = feedback_key(items)
    if problem:
        probs.append(problem)
    elif items and args.feedback != key:
        show_feedback(items)
        probs.append(f"{len(items)} piece(s) of feedback not yet read: read"
                     f" them, then run `just agent ship-ready {args.pr}"
                     f" --feedback {key}`")
    if probs:
        say("\nNOT READY -- don't ask to merge:")
        for problem in probs:
            say(f"  - {problem}")
        return 1
    flag = f" --feedback {key}" if items else ""
    say("\nREADY: ask the one combined question (merge, and delete the"
        " branch afterward?). After a yes, land exactly this head:\n"
        f"  just agent ship-land {args.pr} --head {pr_data['headRefOid']}{flag}")
    return 0


# ---- land ------------------------------------------------------------------

def worktrees():
    """{branch: path} for every worktree with a branch checked out."""
    wt, path = {}, None
    for line in (out(["git", "worktree", "list", "--porcelain"]) or "").splitlines():
        if line.startswith("worktree "):
            # realpath: show-toplevel and the porcelain list can disagree
            # on a symlinked prefix, and a mismatch reads as "elsewhere".
            path = os.path.realpath(line[len("worktree "):])
        elif line.startswith("branch refs/heads/"):
            wt[line[len("branch refs/heads/"):]] = path
    return wt


def show_captured(completed):
    """Print the output of a command that ran with capture_output."""
    if completed.stdout:
        print(completed.stdout, end="", flush=True)
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr, flush=True)


class Steps:
    """Run commands in order; on the first failure, print it and the rest.
    `check` false skips a step; `settled` true after a failure means the
    step's goal holds anyway, so the run goes on."""

    def __init__(self):
        self.todo = []

    def add(self, cmd, check=None, note=None, settled=None):
        self.todo.append((cmd, check, note, settled))

    def run(self):
        while self.todo:
            cmd, check, note, settled = self.todo.pop(0)
            if check and not check():
                continue
            say(f"$ {shlex.join(cmd)}")
            # A settled step's output is held back: if the goal holds anyway,
            # git's "error:" and "remote rejected" lines would read as a
            # failure to anyone rereading the transcript.
            completed = run(cmd, capture_output=bool(settled))
            if completed.returncode != 0:
                if settled and settled():
                    say("note: already done by something else (for the remote"
                        " branch, GitHub's delete-on-merge); nothing left to"
                        " do, going on")
                    continue
                if settled:
                    show_captured(completed)
                say(f"\nFAILED: {shlex.join(cmd)}\nstopped; left to do:")
                for rest, *_ in self.todo:
                    say(f"  {shlex.join(rest)}")
                return False
            if settled:
                show_captured(completed)
            if note:
                say(note)
        return True


def fast_forward_other(path):
    """Fast-forward BASE in the other checkout at `path` to origin/BASE,
    only when that checkout has no change of any kind, untracked files
    included. Otherwise, or when the move is not a fast-forward, it is left
    and a note says how to update it. The `just agent` scripts run from that
    checkout, so a landed change to them is missing there until it moves."""
    manual = f"git -C {path} pull --ff-only"
    status = out(["git", "-C", path, "status", "--porcelain"])
    if status is None or status:
        say(f"note: {BASE} is checked out at {path}, which has uncommitted"
            f" changes; not moved. When it is free: {manual}")
        return
    merge = ["git", "-C", path, "merge", "--ff-only", "-q", f"origin/{BASE}"]
    say(f"$ {shlex.join(merge)}")
    if run(merge).returncode != 0:
        say(f"note: {BASE} at {path} is not a fast-forward of origin/{BASE};"
            f" not moved. Look before updating: {manual}")


def main_checkout():
    """The main checkout's path (realpath), from the common git dir."""
    common = out(["git", "rev-parse", "--path-format=absolute",
                  "--git-common-dir"])
    return os.path.realpath(os.path.dirname(common)) if common else None


def remote_branch(head):
    """True/False: origin has exactly refs/heads/<head>; None when
    ls-remote failed. Compared by full ref name, because ls-remote's
    pattern matches any ref ending in /<head> (feat/x for x)."""
    ref = f"refs/heads/{head}"
    listed = run(["git", "ls-remote", "origin", ref], capture_output=True)
    if listed.returncode != 0:
        say(f"note: git ls-remote origin {ref} failed:"
            f" {listed.stderr.strip()}")
        return None
    return any(line.split("\t")[-1] == ref
               for line in listed.stdout.splitlines())


def cmd_land(args):
    pr_data = view(args.pr)
    probs = gate_problems(pr_data)
    head, oid = pr_data.get("headRefName"), pr_data.get("headRefOid")
    if not probs and oid != args.head:
        probs.append(f"the PR head is now {oid}, not {args.head}, the head"
                     " that was gated and shown; run ready again and ask"
                     " again")
    if not probs:
        items, problem = feedback(args.pr, repo_owner())
        if problem:
            probs.append(problem)
        elif feedback_key(items) != args.feedback:
            probs.append(f"the feedback on the PR is now {feedback_key(items)},"
                         f" not {args.feedback}, the set that was read; run"
                         " ready again and ask again")
    if probs:
        say(f"refusing to merge #{args.pr}:")
        for problem in probs:
            say(f"  - {problem}")
        return 1
    merge_method = method(pr_data)
    local_tip = out(["git", "rev-parse", "--verify", "-q", f"refs/heads/{head}"])
    if local_tip and local_tip != oid:
        say(f"note: local {head} is at {local_tip[:8]}, the PR head is"
            f" {oid[:8]}; merging the PR head")

    merge = ["gh", "pr", "merge", args.pr, merge_method, "--match-head-commit", oid]
    say(f"$ {shlex.join(merge)}")
    if run(merge).returncode != 0:
        say(f"\nmerge FAILED; nothing deleted. #{args.pr} is still open"
            " -- raise it, don't retry silently.")
        return 1
    state = out(["gh", "pr", "view", args.pr, "--json", "state", "-q", ".state"])
    if state != "MERGED":
        say(f"\n#{args.pr} reports state {state}, not MERGED; nothing deleted.")
        return 1
    say(f"merged #{args.pr} ({merge_method})")

    here = os.path.realpath(out(["git", "rev-parse", "--show-toplevel"]))
    main_path = main_checkout()
    # The main checkout is shared by other sessions and can't be removed
    # like a linked worktree, so it is never detached (PR #435 review).
    is_main = here == main_path
    current = out(["git", "branch", "--show-current"])
    wt = worktrees()
    exp_at = wt.get(BASE)
    delete_remote = f"git push origin --delete refs/heads/{head}"
    close_fixed = f"just close-fixed {args.pr}"
    steps = Steps()
    steps.add(["git", "fetch", "origin"])
    if exp_at == here:
        steps.add(["git", "pull", "--ff-only"])
    elif exp_at is None and current == head:
        steps.add(["git", "checkout", BASE])
        steps.add(["git", "pull", "--ff-only"])
    elif exp_at is None:
        # Switching a checkout that holds some other branch (or the shared
        # main checkout) would take it away from whatever it is for.
        say(f"note: {BASE} is checked out nowhere, and this checkout holds"
            f" {current or 'a detached HEAD'}; not switched. To update"
            f" {BASE}: git fetch origin && git branch -f {BASE}"
            f" origin/{BASE}")
    if exp_at not in (None, here) and wt.get(head) == here and not is_main:
        steps.add(["git", "checkout", "--detach", f"origin/{BASE}"],
                  note=f"note: this worktree is now detached at origin/{BASE};"
                       f" remove it when done: git worktree remove {here}")
    if not steps.run():
        say(f"  then: git branch -d {head}   (-D if it is at {oid[:12]})")
        say(f"  then, if origin still has it: {delete_remote}")
        say(f"  then: {close_fixed}")
        return 1
    if exp_at not in (None, here):
        fast_forward_other(exp_at)

    # Re-read: the checkout/detach above may have freed the branch.
    held = worktrees().get(head)
    tip = out(["git", "rev-parse", "--verify", "-q", f"refs/heads/{head}"])
    if held and held == main_path:
        say(f"note: {head} is checked out in the main checkout ({held});"
            f" left. To finish: switch that checkout off {head}, then"
            f" git branch -D {head}")
    elif held:
        say(f"note: {head} is checked out at {held}; left. To finish:"
            f" git worktree remove {held} && git branch -D {head}")
    elif tip:
        steps.add(["git", "branch", "-D" if tip == oid else "-d", head])
    if not steps.run():
        say(f"  then, if origin still has it: {delete_remote}")
        say(f"  then: {close_fixed}")
        return 1

    present = remote_branch(head)
    if present is None:
        say(f"origin/{head} not checked; if it is still there: {delete_remote}")
    elif present:
        # settled: GitHub's delete-on-merge can land between the ls-remote
        # and the delete; the branch being gone is the step's goal either
        # way. The full ref name, so a tag of the same name is never the
        # target.
        steps.add(["git", "push", "origin", "--delete", f"refs/heads/{head}"],
                  settled=lambda: remote_branch(head) is False)
    steps.add(["just", "close-fixed", args.pr])
    if not steps.run():
        return 1
    return 1 if present is None else 0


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
        # ship-land left detached at origin/experimental (PR #435 review).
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
    return run(["git", "commit", "-F", "-", "--", *paths], input=msg).returncode


def type_changed(path):
    """True when `path` is a directory in the work tree but a file or symlink
    in HEAD, or a file or symlink in the work tree but a directory in HEAD.
    Relative to the cwd, like the pathspec itself. A trailing slash is
    dropped first: `ls-tree HEAD -- d/` lists d's contents, not d."""
    path = path.rstrip("/") or path
    entry = out(["git", "ls-tree", "HEAD", "--", path]) or ""
    kind = entry.split(" ", 2)[1:2]
    if not kind or not os.path.lexists(path):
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
    head = out(["gh", "pr", "view", pr, "--json", "headRefName", "-q", ".headRefName"])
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
        cmd = ["gh", "pr", "edit", args.edit, "--body-file", args.body_file]
        if args.title:
            cmd += ["--title", args.title]
        say(f"$ {shlex.join(cmd)}")
        return run(cmd).returncode

    branch = out(["git", "branch", "--show-current"])
    if branch is None:
        sys.exit("not in a git repository")
    if branch == "":
        sys.exit("refusing on a detached HEAD: a PR needs a branch")
    if branch in PROTECTED:
        sys.exit(f"refusing on {branch}: branch first (git switch -c"
                 " <feat/...>); a PR is opened from a topic branch")
    run(["git", "fetch", "-q", "origin"])
    subjects = (out(["git", "log", "--format=%s", f"origin/{BASE}..HEAD"])
                or "").splitlines()
    if not subjects:
        sys.exit(f"refusing: {branch} has no commits ahead of origin/{BASE}")
    title = args.title
    if not title:
        if len(subjects) > 1:
            sys.exit(f"{len(subjects)} commits ahead of origin/{BASE}:"
                     " pass --title")
        title = subjects[0]
    # An upstream other than origin/<branch> counts as none: `git switch
    # -c x origin/experimental` (and worktree add -b) tracks the trunk,
    # and a plain push there is refused (or worse, aimed at it).
    if out(["git", "rev-parse", "--abbrev-ref", "--symbolic-full-name",
            "@{u}"]) != f"origin/{branch}":
        push = ["git", "push", "-u", "origin", branch]
    elif out(["git", "rev-list", "--count", "@{u}..HEAD"]) not in ("0", None):
        push = ["git", "push"]
    else:
        push = None
    if push:
        say(f"$ {shlex.join(push)}")
        if run(push).returncode != 0:
            say("push FAILED; no PR opened")
            return 1
    cmd = ["gh", "pr", "create", "--base", BASE, "--head", branch,
           "--title", title, "--body-file", args.body_file]
    say(f"$ {shlex.join(cmd)}")
    return run(cmd).returncode


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ship.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    subparser = sub.add_parser("ready")
    subparser.add_argument("pr")
    subparser.add_argument("--feedback", metavar="KEY", default=None,
                           help="the key `ready` printed for the PR's feedback,"
                                " passed once it has been read")
    subparser.set_defaults(fn=cmd_ready)
    subparser = sub.add_parser("land")
    subparser.add_argument("pr")
    subparser.add_argument("--head", required=True, metavar="OID",
                           help="the head oid `ready` printed; land refuses"
                                " if the PR head has moved")
    subparser.add_argument("--feedback", metavar="KEY", default=FEEDBACK_NONE,
                           help="the feedback key `ready` printed (default"
                                " none); land refuses if the feedback changed")
    subparser.set_defaults(fn=cmd_land)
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
