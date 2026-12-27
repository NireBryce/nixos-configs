#!/usr/bin/env bash
# PreToolUse hook (Bash matcher). Deterministic guard for the exact mistake
# documented in .agents/skills/secrets-hygiene/SKILL.md: on 2026-08-26 a bare
# `sops -d secrets.yaml` dumped the whole plaintext file -- tailscale_key and
# atuin_key included -- into the transcript, when only an exit-code check was
# needed. This is a pattern match, not a judgment call, so it runs every time
# rather than depending on the model remembering to be careful.
#
# What trips it:
#   1. a `sops` decrypt (`-d`, `--decrypt`, `sops decrypt`) that has no
#      `--extract` and doesn't send stdout to
#      /dev/null with nothing piped after it -- it prints the entire
#      decrypted file. `2>/dev/null` is stderr and doesn't count (how
#      2026-09-09 happened: three values out through `| grep ... 2>/dev/null`).
#   2. `sops exec-env` / `exec-file`.
#   3. anything touching the secrets directory other than a metadata
#      command (METADATA in secrets_guard.py).
# Each is DENIED, not asked (since 2026-09-29): there is always a narrower
# form that answers the same question (the reason text names them), and a
# deny reaches the model in every permission mode -- the model reads the
# reason and retries with the safe form. The earlier "ask" was a silent
# no-op under --permission-mode auto (issue #182's mechanism, found on
# git-guard), so in auto mode this guard used to do nothing at all. A rare
# genuine need for the whole file is the user's to run by hand.
# systemMessage travels with the deny so the human sees it in the transcript.
# Which keys exist -- the question that tempts the `sops -d | grep` shape --
# never needs decryption at all: `just read-sops-names` reads the committed
# ciphertext, where names are plaintext and values are ENC[...].
#
# secrets_guard.py, beside this file, decides. It reads the command as the shell
# does, so a command over several lines is one command, and a text that is only
# searched for, printed or committed is no command. Its first lines say how.
#
# /run/secrets (and /run/secrets.d, where sops-nix keeps the real files) has a
# whitelist, not a reader list: no task here needs a secret's contents, only
# whether it was deployed (exists, non-empty, owner, mode). The Read tool can't
# be seen from here at all; settings.json's permissions.deny and
# secrets-read-guard-pretooluse.sh cover it.
. "${BASH_SOURCE[0]%/*}/hook-lib.bash"
run_python_guard secrets_guard.py secrets-guard-pretooluse "this Bash command was NOT checked for sops -d / /run/secrets leaks."
