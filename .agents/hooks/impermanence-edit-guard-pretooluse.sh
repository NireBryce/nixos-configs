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
# A Bash call is checked too: a program that writes files (`sed -i`, `tee`, `cp`,
# `git checkout`, ...) with a path of one of those trees, or a redirection into one,
# gets the same warning.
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
# impermanence_guard.py, beside this file, decides. Known limits: path-matching only, so
# a write through a variable or by a script is not seen. A rename of the guarded trees
# must update the patterns there; the fixture tests in flake/scripts/tests/test_guards.py
# pin that the guarded paths exist on disk, not just the strings.
. "${BASH_SOURCE[0]%/*}/hook-lib.bash"
run_python_guard impermanence_guard.py impermanence-edit-guard "the path of this edit was NOT checked against the impermanence tree / host hardware modules."
