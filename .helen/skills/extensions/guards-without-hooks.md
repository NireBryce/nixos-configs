# guards-without-hooks in nixos-configs

- **Run it as** `just agent guard-check -- '<command>'`. It uses this repository and the
  folder that you are in. Without `just`, use the command in the skill.
- **Step 2:** ask about each command that touches git state, `just`, a nix evaluation or
  build, `sops`, or the deployed secrets in `/run/secrets`.
- Which programs run the hooks, with dates and evidence, is in the book: [where the hooks are
  enforced](../../../book/src/agent-checks-and-guards.md#where-the-hooks-are-enforced). A
  program that is not in that table does not run them.
- These have no form that you can run by hand: the scan of output for secrets, the guards for
  the Edit and Read tools, and the lesson reminders for edits. Keep secret values out of the
  output yourself (skill `secrets-hygiene`), and run `just agent lessons <path>` before you
  edit a file.
