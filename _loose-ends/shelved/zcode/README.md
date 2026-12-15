# ZCode hook support (shelved 2026-12-15)

_Last modified: 2026-12-15_

Hook wiring and guard behaviour for the ZCode agent harness. Removed on
2026-12-15 because it cost more code than it protected: every deny emitter
carried a ZCode branch (detection from the payload, a second exit path, a
deny in place of an ask), `just-guard` skipped itself under ZCode, a canary
hook watched the detection, `test_guards.py` held about 270 lines of ZCode
fixtures, and `.zcode/config.json` had to be regenerated from
`.agents/settings.json` and checked by a flake derivation. The files here are
not wired: nothing outside `flake/modules/` is built or imported.

The ZCode package (`flake/modules/packages-config/development/tools/ai-tools/zcode.nix`)
and the `polymorph` flake input stay. Only the hook layer went.

Last rung reached: ZCode 3.14.3 and 3.17.2 were live-checked in October and
November 2026 (details in `agent-config-notes.md`). Nothing was run against a
later ZCode.

## Contents

- `zcode-canary-pretooluse.sh`: the Bash PreToolUse hook that warned when the
  payload and `ZCODE_PROJECT_DIR` disagreed.
- `config.json`: the generated `.zcode/config.json`, as it was.
- `polymorph-config.toml`, `polymorph-decisions-zcode.toml`: the
  `.polymorph/basecamp/` files that told `polymorph manage generate` to write
  it.
- `agent-config-notes.md`: the paragraphs removed from
  `.agents/rules/agent-config.md`: what ZCode did with `ask`, `systemMessage`
  and JSON denies, with versions and dates.

The guard code and fixtures that were removed are in git history before the
commit that added this folder (`git log -- .agents/hooks/zcode-canary-pretooluse.sh`).

## Restoring it

1. `git mv` the canary back to `.agents/hooks/`, `config.json` to
   `.zcode/config.json`, and the two polymorph files to
   `.polymorph/basecamp/config.toml` and
   `.polymorph/basecamp/decisions/zcode.toml`.
2. Restore the ZCode branches in `git-guard-pretooluse.sh`,
   `secrets-guard-pretooluse.sh`, `secrets-read-guard-pretooluse.sh` and
   `just-guard-pretooluse.sh` from the parent of the shelving commit
   (`git show <commit>^:.agents/hooks/<file>`), then the fixtures in
   `flake/scripts/tests/test_guards.py` the same way.
3. Re-add the `polymorph` check to `flake/modules/checks.nix`, the
   `polymorph-check` recipe to `.justfile` and its step to
   `flake/scripts/preflight-steps.toml`.
4. Re-check the observations in `agent-config-notes.md` against the ZCode
   version in use: they describe 3.14.3 and 3.17.2.
