# 60. A session-start line that says a safety net is off is a finding

_Last modified: 2026-12-15_

## Contents

- [Index entry](#index-entry)
- [The lesson](#the-lesson)
- [The rule](#the-rule)
- [Related](#related)

## Index entry

§60 in [agent-lessons-learned.md](../agent-lessons-learned.md)

## The lesson

2026-12-15: the session-start hook reported, at the top of the session, that `core.hooksPath` was a directory outside this repo and "left alone; the trailer fixup and lint ratchet are not active". The directory did not exist, so git ran no hooks at all. The agent read the line as background and went on for the whole session.

What it cost, found later:

- The pre-commit hook that regenerates the recent-pages tables never ran. A PR that added three wiki pages failed CI on a stale `recently-created` table, and needed a fix commit.
- The commit-msg trailer fixup and the lint ratchet never ran either; nothing went wrong there only because the trailer was written by hand.
- The cause was noticed only when the user asked for the checkout to be pulled, and `just install-hooks` fixed it in one command.

The line was accurate and visible. Nothing made it an action.

## The rule

A session-start line that says a hook, guard or sync is off is a finding, not context. In the first reply, say what it says. For the hooks path, when the directory it names does not exist, run `just install-hooks` (repo-local, idempotent, and nothing else is using the path); when it names a directory that does exist, tell the user and leave it. The same goes for a checkout reported as behind `origin/experimental` and any other line that says a protection is not active.

## Related

§5 (writing a trap down does not stop you walking into it): a notice is a trap written down, and the fix that holds acts on it. `.agents/hooks/session-start.sh` already sets an unset hooks path; leaving a set-but-missing directory alone is the gap this lesson fell through. The stale-table failure it caused is noted in skills `new-wiki-page` and `wiki-sync`.
