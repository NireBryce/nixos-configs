# investigate-bug in nixos-configs

- **Search with `just threads "<keywords>"`** in place of the skill's script, with a
  few guesses from the report's wording (symptom, error text, command). It searches
  the open and closed GitHub issues, `wiki/` (the lessons included) and
  `_loose-ends/bugs-pending-submission/`, and fences issue titles.
- If it finds nothing, search the code, the commit messages and the pull requests too,
  through the same fence:

  ```sh
  python3 .helen/skills/remote/investigate-bug/scripts/find_records.py "<phrase>" | just agent untrusted --source records
  ```

- A design question ("why is it shaped like this?") may be answered in an earlier
  session's transcript; `just agent` has scripts that read them (§17).
- For "did it ever work?" on a host, start with `journalctl --list-boots` and a grep.
- Reproduce for real, and not from source ("Bugs here serialize" in `AGENTS.md`). If a
  bug shows only in an interactive session, reproduce it in one (§39).
- For most configuration bugs there is no test to write: repeat the reproduction
  after the fix. A script or a guard hook has a test suite, so add the failing case.
- Without a real `just switch` and a live re-check, a fix is *in the tree*, and not
  *fixed*. Say which in both the issue and the wiki page. "Before calling it done" in
  `AGENTS.md` names the rungs; an undated "verified" means *evaluates*.
- Record the result with skill `docs-sync` for a wiki page, and `propose-issue` for a
  bug that stays open.
- On 2026-08-24 a ble.sh completion bug was worked out again in hours of work, two days
  after it was written up in `wiki/config-structure/categories/shell-config/blesh.md`
  ([issue 72](https://github.com/NireBryce/nixos-configs/issues/72)).
