#!/usr/bin/env bash
# PreToolUse hook (Edit|Write|MultiEdit and Bash matchers). Warns when a file edit
# lands in one of the two places AGENTS.md's Safety section fences off:
# the impermanence tree (flake/modules/general-config/impermanence/ --
# nire-durandal and nire-tenacity import it and wipe /root on boot, and
# WARN-impermanence.nix inside it deletes the /root btrfs subvolume in
# initrd on every boot) and the host hardware modules
# (flake/modules/host-config/<host>/hardware/hardware-<host>.nix, where
# fileSystems/boot live). Before this guard, an Edit tool call could rewrite
# the /root-rollback machinery with nothing but AGENTS.md's prose in the way.
# A Bash call is checked too: a command that names one of those trees and
# carries a writing verb (`sed -i`, `tee`, `cp`, `mv`, `rm`, a `>` redirect,
# `patch`, `perl -i`, `install`, `truncate`, `dd`) gets the same warning.
#
# Warn-only systemMessage, deliberately neither a deny nor an "ask": unlike
# the Bash guards, most edits in these trees are legitimate maintenance --
# the point is that the Safety-section context (read WARN-impermanence.nix
# first, skill `impermanence-initrd` for how to read real disk state)
# reaches the transcript at write time instead of depending on the model
# having internalized AGENTS.md. systemMessage rather than
# permissionDecision "ask" for the same reason git-guard emits it: an ask
# is a silent no-op under an auto permission mode, while systemMessage
# always reaches the transcript.
#
# It also delivers the `impermanence` topic of .agents/lessons-map.toml,
# whose `delivered_by` names this file: the lesson-reminder hook skips that
# topic, and test_guards.py checks this guard warns on a real file under
# each of the topic's globs, so the map stays the source for the paths.
#
# Known limits: path-matching only. For Bash, the tree's path has to appear in
# the command text, so a write through a variable or a `cd` into the tree
# followed by a bare filename is not seen. Renames of the guarded trees need the patterns below updated; the
# fixture tests in flake/scripts/tests/test_guards.py pin them.
set -euo pipefail

. "${BASH_SOURCE[0]%/*}/hook-lib.bash"
require_jq impermanence-edit-guard "the path of this edit was NOT checked against the impermanence tree / host hardware modules."

input=$(cat)
file_path=$(jq -r '.tool_input.file_path // empty' <<<"$input")
if [ "$(jq -r '.tool_name // empty' <<<"$input")" = Bash ]; then
    # A command is not a path: look for a guarded tree's path in its text,
    # and only warn when the command also writes. Reads (`cat`, `grep`,
    # `git log`) pass.
    command=$(jq -r '.tool_input.command // empty' <<<"$input")
    write_re='(^|[^[:alnum:]_-])(sed|perl)[^|;&]*[[:space:]]-[a-zA-Z]*i|(^|[^[:alnum:]_-])(tee|cp|mv|rm|install|truncate|patch|dd|ln)([[:space:]]|$)|>>?[[:space:]]*[^&[:space:]]'
    tree_re='flake/modules/general-config/impermanence/|flake/modules/host-config/[^[:space:]/]+/hardware/'
    file_path=""
    if grep -qE "$write_re" <<<"$command"; then
        file_path=$(grep -oE "[^[:space:]\"']*($tree_re)[^[:space:]\"']*" <<<"$command" | head -n 1 || true)
    fi
fi
[ -n "$file_path" ] || exit 0

reason=""
# The leading-`*/` forms match absolute paths -- the harness's Edit/Write/
# MultiEdit contract hands over an absolute file_path, and a `*` in a bash
# `case` glob crosses `/`. The bare forms cover a relative path being passed
# anyway (a future harness or hand-run test): they over-warn on an
# identically-shaped tree copied elsewhere, e.g. under /tmp, which is the
# right direction for a warn. A rename of the guarded trees must update
# these patterns and the fixtures in flake/scripts/tests/test_guards.py -- the
# fixtures pin that the guarded paths exist on disk, not just the strings.
case "$file_path" in
    */flake/modules/general-config/impermanence/*|\
    flake/modules/general-config/impermanence/*)
        reason="This edit is in the impermanence tree. nire-durandal and nire-tenacity import it and wipe /root on boot; WARN-impermanence.nix deletes the /root subvolume in initrd every boot and needs root-blank to exist. Read AGENTS.md's Safety section and .agents/skills/impermanence-initrd/SKILL.md before changing anything near it -- and trust /proc/1/mountinfo over lsblk/findmnt when verifying, the shell's view of mounts can look wrong while being correct."
        ;;
    */flake/modules/host-config/*/hardware/*|\
    flake/modules/host-config/*/hardware/*)
        reason="This edit is in a host hardware module -- fileSystems and boot live here, and a wrong entry can make the next boot fail before anyone can intervene. AGENTS.md's Safety section asks for care here; prefer 'just boot' over 'just switch' for anything touching these files, so the running generation stays as the fallback."
        ;;
esac

[ -n "$reason" ] || exit 0
# systemMessage reaches only the human (Claude Code's UI);
# hookSpecificOutput.additionalContext is what reaches the model. Hence both.
jq -n --arg reason "$reason" '{
    systemMessage: ("⚠️  PROTECTED-CONFIG EDIT: " + $reason),
    hookSpecificOutput: {
        hookEventName: "PreToolUse",
        additionalContext: ("PROTECTED-CONFIG EDIT: " + $reason)
    }
}'
exit 0
