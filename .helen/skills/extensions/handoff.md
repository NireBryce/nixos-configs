# handoff in nixos-configs

**Needs:** bash-guards

- Step 1: run `just agent where`. Never commit on `experimental`.
- Step 2: commit with `just agent commit -- <paths...>`. It refuses on `experimental`
  and `main`; go back to step 1 then.
- Step 3: use the shape of `.github/PULL_REQUEST_TEMPLATE.md`, with `🤖 Co-written by
  an LLM agent` as the first line and no closing line. Add **Risk and impact**, scored
  as skill `ship` step 4 describes. **Verified** names the rung reached (evaluates,
  builds, runs; "Before calling it done" in `AGENTS.md`).
- Step 4: run `just agent check-handoff --title "<title>" <note-file>`.
- Step 5: open the pull request with `just agent pr <note-file>`, in place of the
  commands that the check prints (add `--title T` for several commits). To update the
  note later, run `just agent pr <note-file> --edit <n>`. It refuses a note that lacks
  the first line, or that has a kaomoji or a text face.
- Step 6: the line for the next session is `Continue PR #<n>: read it with just agent
  where <n> and just agent gh-text pr <n>, then do its Next step.`
- To pick a handoff up, run `just agent where <n>`, then `just agent gh-text pr <n>`,
  which fences text from any account but the repository owner's.
- The repo is public. The note holds no decrypted sops output (skill
  `secrets-hygiene`), and no security or threat-model detail, which goes to
  `elly/infra-notes`.
