---
name: propose-issue
description: Proposes a GitHub issue for a bug in this repo's config, code or docs that you found while doing other work.
when_to_use: Noticing a defect unrelated to the current task, such as a doc command that fails, a removed option, or a claim the machine contradicts.
---

# Proposing repo bugs for the issue tracker

**Form:** procedure

## Applies to

Use this skill when you are doing something else (building, reading a module,
checking a host) and notice a defect: a command in a doc that does not work, a
config option that no longer exists, a claim in `CLAUDE.md` or the wiki that
the machine now contradicts, or dead code. Do not use it for something you
were asked to investigate (fix that directly and say so), or for a style
opinion (no failure scenario, no issue).

## Existing records are not a tracker

These places record a bug but do not get it worked: `AGENTS.md`'s "a bug
recorded in a comment stays in the file", a `history` heading
(`boot-durandal.nix`, `WARN-impermanence.nix`, `vscode.nix`),
`wiki/agent-lessons-learned.md`, and `wiki/meta/open-threads.md`. File the
issue in addition to whichever of those the bug warrants, not instead of it.
The repo has labels (`bug`, `documentation`, `enhancement`, ...) but no backlog
yet, so an unfiled bug is easily lost.

## State the cause only if you read it

A cause that came from a report, a worker or memory is a hypothesis until you
have read the code or run the reproduction that shows it
(agent-lessons-learned §51). Quote what you read; otherwise write "likely" and
say what would confirm it.

## Never a third-party repo

Every `gh issue create` here uses `--repo NireBryce/nixos-configs`, even when
the real fix belongs upstream (nixpkgs, ble.sh, carapace, ...). Filing
elsewhere is a separate action under its own `CLAUDE.md` rule: do it only when
the user asks for that specific filing in their own message.
`workflow-guard-pretooluse.py` asks before any mutating `gh` command aimed at
another repo. Step 3's
confirmation does not count, and neither does folding it into another
approval. For an upstream bug, still track it here (`bug` label, or
`wiki/meta/open-threads.md` / `_loose-ends/bugs-pending-submission/` if a
draft write-up is what you have). The upstream filing is a separate ask by
name. Feature requests (not bugs) on repos with this repo's owner have
their own standing rule: skill `suggest-features`.

## Why propose instead of just filing

Once `gh issue create` returns, the filing is outward-facing, like `ship`'s
merge gate. One confirmation is enough because closing a wrongly filed issue
costs nothing.

## Before you start

- Read-only until step 4: no worktree needed.
- Read "Never a third-party repo" above; it decides the `--repo` flag.

## Steps

1. **Verify, don't recall.** Re-open the file or re-run the command. Bugs here
   serialize, and that applies to reporting too.
2. **Check that it is not already tracked.** `just threads "<keywords>"`
   searches GitHub issues plus `wiki/`, `agent-lessons-learned.md` and
   `bugs pending submission/` in one pass. Also grep `AGENTS.md` itself, which
   that script does not search. Stop if the bug is already covered.
3. **Ask with real content**: a title, a short drafted body, and a label
   (`bug`, `documentation`, `enhancement`). Do not ask "should I file
   something?".
4. **On yes:**

   ```sh
   gh issue create --repo NireBryce/nixos-configs \
     --title "..." --label bug \
     --body "..."
   ```

   Write the body by "Issue bodies" in
   `wiki/llm-aided-dev/writing-style-guide.md`: the defect in the first
   sentences, evidence as a command with its output, one line of
   provenance, no narration of your session. The body gives what is wrong,
   where (`file:line`), how you noticed, and a fix sketch if one is
   obvious. Then a `## Risk and impact` section: a risk and an impact out of
   10 for the fix the issue asks for, one line of reason each, on the scale
   in `wiki/llm-aided-dev/risk-and-impact.md`:

   ```
   ## Risk and impact
   - **Risk: N/10** -- <what the likely fix could break>
   - **Impact: N/10** -- <who gains what once it is fixed>
   ```

   End the body with `🤖 Co-written by an LLM agent`,
   not the PR flow's Claude Code badge (an agent cannot verify its model; same
   reason as the agent-name-only commit trailer). Report the issue as a markdown link with its full `https://github.com/<owner>/<repo>/issues/<n>` URL, not `#<n>` (§56).
5. **On no:** do not file, say so, and still leave whatever comment or
   `agent-lessons-learned.md` entry the bug warrants.

## If something fails

- `just threads` finds the bug already tracked: stop at step 2 and say where.
- `gh issue create` is about to name another repo: stop. Go back to "Never a
  third-party repo".
- The cause in the draft came from memory or a report: read the code or rerun
  the reproduction, or write "likely" (step 1).

## Calibrate

This is a homelab, not production, and the repo has gone six months between
commits. Propose only what would break the next session or boot; mention minor
warts in your reply.

_Last modified: 2026-12-20_
