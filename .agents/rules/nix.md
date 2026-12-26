---
paths:
  - "**/*.nix"
---

# Writing Nix here

The rules that hold in any repo are in `helen/nix.md` beside this file.

- **A wrong key in a freeform option was found late here.** `settings.authFile`
  (camelCase of nixpkgs' `authfile`) in `security.pam.u2f.settings` was ignored by
  pam_u2f for five months, masked by the value coinciding with the consumer's
  default (§49 in `wiki/agent-lessons-learned.md`). Eval passing is a claim about
  the type, not the consumer: read the rendered artifact (`/etc/pam.d/<service>`
  on the host, or eval `config.security.pam.services.<name>.text`) when a
  change touches one.
- **A renamed option is found by reading the module first**, its
  `mkRenamedOptionModule` block (§33).
- **`${terminfo[khome]}` and the like in a comment inside a `''` string** is an
  evaluation error.
