# 55. A test that commits ignores the user's git config

_Last modified: 2026-12-05_

## Contents

- [Index entry](#index-entry)
- [The lesson](#the-lesson)
- [The rule](#the-rule)
- [Related](#related)

## Index entry

§55 in [agent-lessons-learned.md](../agent-lessons-learned.md)

## The lesson

2026-12-05: a new fixture test for the wiki's recent-pages tables ran `git
commit` in a temp repo with the inherited environment. The user's global git
config (`~/.config/git/config`) sets `commit.gpgsign = true` with an SSH key
held by the Bitwarden agent, so the commit asked the agent for approval. The
test run stopped on the prompt until the user approved it, and a run with no
agent would have failed. Every other committing test in this repo already
isolated its git calls; the new one copied a commit helper without that
part. The same check across the `factcheck` repo found two of its suites
committing under the user's config, fixed in NireBryce/factcheck#63.

Turning signing off in the global config or the dev shell would also unsign
the user's real commits, so the fix belongs in the tests.

## The rule

A test that commits in a temp repo gives its git calls an environment with
`GIT_CONFIG_GLOBAL` set to `os.devnull` and `GIT_CONFIG_NOSYSTEM=1`, or passes
`-c commit.gpgsign=false`. The test sets its own `user.name` and
`user.email`, since the global ones are gone.

## Related

§1 (a new checker is tested against a case it should catch), §44 (git in
hooks; the same tests also strip the repo-local `GIT_*` variables a hook
exports). Enforced by `flake/scripts/tests/test_git_config_isolation.py`,
a preflight step that fails a tracked test file passing "commit" to git
without either marker.
