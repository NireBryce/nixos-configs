# Notes removed from the agent-config rule when ZCode hook support was shelved

_Last modified: 2026-12-15_

These paragraphs described how the guard hooks behaved under ZCode, from
`.agents/rules/agent-config.md` as of 2026-12-15. They are a record of what
was observed (ZCode 3.14.3 and 3.17.2); the code they describe is gone from
`.agents/hooks/`. Line wrapping is as it was.

- ZCode reads hooks from `.zcode/config.json` (`hooks.events`, with
  `hooks.enabled: true`), not `.agents/settings.json`. That file is
  generated: edit `.agents/settings.json`, then `nix run .#polymorph --
  manage generate`; the `polymorph` flake check (`.polymorph/basecamp/`) fails on
  drift. ZCode rewrites the file on trust approval, adding `enabled` and
  `timeout`; the two `timeout: 60` entries live in `.agents/settings.json`
  so the generated file keeps matching. Live-checked on ZCode 3.14.3
  (2026-10-04, #448): every hook fires; an unattended `ask` resolves to
  allow (so a guard that must hold in ZCode denies); `systemMessage` is
  dropped for PreToolUse. On ZCode 3.17.2 (2026-11-04, polymorph's
  `docs/observed-zcode-session.md`) a JSON `permissionDecision` deny was
  ignored and only exit 2 blocked, with stderr shown to the model. So
  every deny under ZCode (git-guard, secrets-guard-pretooluse,
  secrets-read-guard) also writes its reason to stderr and exits 2; in
  Claude Code the JSON answer alone stays. The `polymorph` check's
  `direct-json-answers-ignored` warning names this. Re-check after a
  ZCode upgrade changes its hook docs (bundled skills
  `zcode-configuration-guide`, `diagnosing-hooks`).

- ZCode has no permission rules, so what carries over from
  `.agents/settings.json` is hook-shaped (#458):
  - An `ask` never pauses an unattended ZCode session (it resolves to
    allow; since #456 the reason still reaches the model as context).
    git-guard therefore
    returns `deny` under ZCode -- a deny is the only decision it enforces
    -- detected from the hook payload (ZCode's carries camelCase
    `hookEventName`/`transcriptPath`; an inherited `ZCODE_PROJECT_DIR`
    doesn't count), except its two asks with a routine documented
    flow (ship's post-merge `push --delete`, use-a-worktree's
    `worktree remove --force`), which stay advisory there only as a
    single command and never for `experimental`/`main`. just-guard
    does nothing under ZCode: it only protects Claude Code's `Bash(just
    ...)` allow rules, and ZCode reads none. In Claude
    Code every ask stays an ask.
  - That payload detection fails open: a ZCode upgrade that renames
    the camelCase fields would leave unattended ZCode sessions at
    ask-as-allow with nothing saying so. `zcode-canary-pretooluse.sh` (Bash matcher)
    cross-checks the payload against the inherited `ZCODE_PROJECT_DIR`
    -- independent signals, since ZCode injects the variable and Claude
    Code does not -- and while they disagree says so on every guarded
    call, in `additionalContext` and `systemMessage`. Under ZCode only
    the model sees it (`systemMessage` is dropped for PreToolUse, see
    above); the human sees it only in Claude Code. The disagreement is
    one of two things and the hook cannot tell which: Claude Code
    inheriting the variable from a ZCode-spawned shell (harmless), or
    the shape having changed (then run the live hook check and update
    the detection in git-guard, just-guard, and both secrets PreToolUse
    guards; `test_guards.py` keeps every copy of the detection
    expression identical). Advisory only; it never decides.
  - `permissions.deny`'s Read rules (`//run/secrets/**`,
    `//run/secrets.d/**`) have no ZCode equivalent;
    `secrets-read-guard-pretooluse.sh` (matcher `Read|Grep|Glob`) is the
    hook-side translation, wired into both configs. It normalizes each
    path first, denies a Grep rooted at `/` or `/run`, and checks Glob
    and Grep patterns as paths. In Claude Code the
    rules and the hook both apply; the fixture pins the rule list.
  - session-start.sh prints `behind origin/experimental: N` when the
    checkout is behind the last-fetched ref, so a separate clone
    (ZCode's workspace was one) announces its staleness (#458 item 3)
    instead of acting on it unnoticed.
  - Live-checked 2026-10-05 (ZCode 3.14.3 client, nire-tenacity): a deny
    is enforced -- the tool call is blocked -- and the model sees the
    reason. `permissionDecisionReason` arrives on its own (verified on
    secrets-guard's deny, which carries no `additionalContext`), and
    `additionalContext` rides along wherever the emitter has it. The
    denial text renders with newlines collapsed, so `additionalContext`
    is what keeps a multi-line reason readable: keep carrying both. A
    live ask was observed too: the routine `worktree remove --force`
    ask stayed advisory and the command ran.
  - One-off, not reproduced: on 2026-10-04, pre-restart, a
    `just agent commit ... <<'EOF'` call produced no output and no
    commit. After the client restart the same shape worked end to end
    (heredoc stdin reaches cat, just recipes, and ship.py), so it was
    a client glitch, not a just or hook behaviour. If a heredoc call
    goes silent again, note the client build and retry with the message
    on `< file`.
  - Verified 2026-10-05 (interactive session, screenshot): with a human
    at the client, an `ask` surfaces as ZCode's "Permission required"
    panel -- the guard's `permissionDecisionReason` is the panel body,
    with Allow / Always-allow-this-command / Full access / Deny / and a
    tell-the-model option; Deny leaves the call unrun. So an ask is
    advisory to the model and a prompt to a human who is there. Still
    unverified: what an ask resolves to when nobody answers (#448's
    measured case) -- that is the case the deny split protects against,
    so the split stays. The panel's "Always allow this command" is an
    interactive, per-machine allow rule the UI itself offers: ZCode has
    allow rules even though its docs describe none, and still no deny
    rules (#458 item 2's read-guard therefore stays).
- `.zcode/skills/` was a per-machine symlink farm into `.claude/skills`,
  removed 2026-10-04 (#458 item 4): ZCode scans `.agents/skills/` itself,
  so the farm only duplicated every skill in its list. The path is
  gitignored; per-machine ZCode state belongs under ignored paths, and
  only `.zcode/config.json` is tracked.

