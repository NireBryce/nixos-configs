#!/usr/bin/env bash
# Dispatch build/boot/switch to the right nh subcommand for the target host.
#
#     rebuild.sh <build|boot|switch> <flake-dir> <host>
#
# Exists because `just build` on nire-lysithea used to run `nh os build`
# against a darwin host and fail in a way that named neither problem. The host
# default derives from `hostname` plus a matching *-configuration.nix, and
# lysithea-configuration.nix now exists, so the fallback that used to hide this
# (everything not a NixOS host became nire-durandal) stopped firing on
# 2026-08-12.
#
# Two questions, deliberately separate, because they fail for different
# reasons and the messages should say which:
#
#   what IS the host   whether the flake declares darwinConfigurations.<host>.
#                      Cheap -- that attrset is a plain attrset in
#                      host-config/hosts.nix, so attrNames does not force any
#                      configuration. ~0.1s.
#
#   can we build it    uname. There is no remote builder and no binfmt here, so
#                      a darwin system builds only on darwin and a NixOS system
#                      only on Linux. Worth catching up front: the native error
#                      for this is long and points at a derivation rather than
#                      at the mistake.
set -euo pipefail

action=${1:?usage: rebuild.sh <build|boot|switch> <flake-dir> <host>}
flake=${2:?}
host=${3:?}

case "$action" in
    build|boot|switch) ;;
    *) echo "rebuild.sh: unknown action '$action' (want build, boot or switch)" >&2; exit 2 ;;
esac

# Local hygiene gate before nix does any work: unencrypted private keys in
# the invoking user's ~/.ssh fail the build. ssh-key-check.sh's header has
# the mechanism and the per-run suppression variable.
"$(dirname -- "$0")/ssh-key-check.sh"

# Compare the captured reply, not `| grep -q yes`: grep -q exits on its
# first match, and if nix is still writing when it does, nix dies of SIGPIPE
# and pipefail reads the pipeline as failed -- a darwin host classified
# nixos. The reply is one word, so capturing it whole is free.
reply=$(nix eval --raw --apply "cfgs: if cfgs ? \"$host\" then \"yes\" else \"no\"" \
        "${flake}#darwinConfigurations" 2>/dev/null) || reply=
if [ "$reply" = yes ]; then
    class=darwin
else
    class=nixos
fi

local_os=$(uname -s)

if [ "$class" = darwin ] && [ "$local_os" != Darwin ]; then
    echo "rebuild.sh: $host is a darwin host; build it on the Mac." >&2
    exit 1
fi
if [ "$class" = nixos ] && [ "$local_os" != Linux ]; then
    echo "rebuild.sh: $host is a NixOS host and this is $local_os." >&2
    echo "  No remote builder and no binfmt, so it cannot be built here." >&2
    echo "  Evaluation still works: just check, just modules, just diff." >&2
    exit 1
fi

# Redraw the committed module-layout diagram (wiki/config-structure/
# architecture.md) from the tree being built. No check or CI step draws it:
# drawing runs `nix run`, which is slow and needs the flake-module-graph
# input. Best-effort: a failure prints one line and the build goes on. The
# page changes in the working tree only when the category layout did.
redraw_diagram() {
    local repo_root generator
    repo_root=$(dirname -- "$flake")
    generator="$repo_root/wiki/meta/scripts/wiki_gen.py"
    [ -f "$generator" ] || return 0
    python3 "$generator" --diagram "$repo_root" >&2 \
        || echo "rebuild.sh: module diagram not redrawn (continuing); retry with: just module-diagram" >&2
}
redraw_diagram

# When flake.lock last changed, and which inputs moved since this host last
# switched or booted: lock PRs merge without a person, so a pull can bring new
# inputs unannounced. Shown before the build, while Ctrl-C is still cheap, and
# again after it, since nh's output scrolls it away. Warn-only: lock_note.py's
# header has the details.
lock_note() {
    python3 "$(dirname -- "$0")/lock_note.py" "$1" "$flake" "$host" \
        || echo "rebuild.sh: no note about flake.lock (continuing)" >&2
}
lock_note_after() {
    if [ "$action" = build ]; then lock_note after; else lock_note record; fi
}
lock_note show

if [ "$class" = darwin ]; then
    # nix-darwin has no boot generation -- there is no bootloader to stage a
    # generation into, and `nh darwin` offers only build and switch. Say so
    # rather than silently treating it as a switch, which would activate
    # something the caller asked NOT to activate yet.
    if [ "$action" = boot ]; then
        echo "rebuild.sh: nix-darwin has no 'boot' -- nothing stages a generation" >&2
        echo "  for next boot the way systemd-boot does. Use 'switch', or 'build'" >&2
        echo "  to check it compiles without activating." >&2
        exit 1
    fi
    # -o pins nh's result link to <flake>/result. nh's own default is a
    # scratch directory nobody can find afterwards, and a bare `nix build`
    # run from the repo root paints ./result instead (where the root result
    # of 2026-09-09 came from -- nothing in this repo creates one).
    # `result` is gitignored at any depth, so the link never enters the
    # flake's store copy.
    status=0
    nh darwin "$action" "$flake" --hostname "$host" -o "$flake/result" || status=$?
    if [ "$status" -eq 0 ]; then lock_note_after; fi
    exit "$status"
fi

# One-time note, shown after a build, boot or switch: the hand-made git signing
# script from before elly-git.nix set gpg.ssh.program is still wired in by a
# repo-local override, which wins over the new wrapper. Printed only when the
# evaluated config carries the new wrapper and the override or the old script
# still exists, so it stops appearing once `just retire-old-ssh-sign` has run.
# Warn-only. Pages: wiki/ssh/commit-signing.md.
ssh_sign_note() {
    local wrapper check_status=0
    wrapper=$(nix eval --raw "${flake}#nixosConfigurations.${host}.config.home-manager.users.elly.programs.git.settings.gpg.ssh.program" 2>/dev/null) || return 0
    [[ "$wrapper" == *git-ssh-sign ]] || return 0
    "$(dirname -- "$0")/retire-old-ssh-sign.sh" --check "$flake" || check_status=$?
    [ "$check_status" -eq 4 ] || return 0
    echo >&2
    echo "ONE-TIME NOTE: an old git signing script is still wired in and overrides the" >&2
    case "$action" in
        build) echo "  new one. After you switch or boot, run \`just retire-old-ssh-sign\` (dry run), then" >&2 ;;
        boot)  echo "  new one. After you reboot, run \`just retire-old-ssh-sign\` (dry run), then" >&2 ;;
        *)     echo "  new one. Run \`just retire-old-ssh-sign\` (dry run), then" >&2 ;;
    esac
    echo "  \`just retire-old-ssh-sign --apply --remove-script\`. This note stops once it is" >&2
    echo "  done; it does not repeat. See wiki/ssh/commit-signing.md." >&2
}

# Temporary note, shown after a build, boot or switch while devenv.nix overrides
# devenv's Nix packaging: the override is still needed, or the locked nixpkgs
# has the fix and it can go. The fix removes `nixComponents_git` from nixpkgs'
# devenv package. Warn-only, and silent once devenv.nix has no override. Delete
# it with the override: https://github.com/NireBryce/nixos-configs/issues/874
devenv_override_note() {
    local module nixpkgs package
    module="$flake/modules/packages-config/development/tools/devenv/devenv.nix"
    grep -qF 'devenv.override' "$module" 2>/dev/null || return 0
    nixpkgs=$(nix eval --raw "${flake}#nixosConfigurations.${host}.pkgs.path" 2>/dev/null) || nixpkgs=
    package="$nixpkgs/pkgs/by-name/de/devenv/package.nix"
    echo >&2
    if [ -z "$nixpkgs" ] || [ ! -r "$package" ]; then
        echo "TEMPORARY OVERRIDE: devenv. Could not tell whether it is still needed." >&2
    elif grep -qF 'nixComponents_git' "$package"; then
        echo "TEMPORARY OVERRIDE: devenv. Still needed: the locked nixpkgs lacks the fix." >&2
    else
        echo "REMOVE THE DEVENV OVERRIDE: the locked nixpkgs has the fix." >&2
    fi
    echo "  See https://github.com/NireBryce/nixos-configs/issues/874" >&2
}

if [ "$action" = build ] || [ "$action" = boot ]; then
    status=0
    nh os "$action" "$flake" --hostname "$host" -o "$flake/result" || status=$?
    if [ "$status" -eq 0 ]; then
        lock_note_after
        ssh_sign_note
        devenv_override_note
    fi
    exit "$status"
fi

# A switch that moves glibc's version breaks login and unlock for every
# process started before it -- glibc-guard.sh's header has the mechanism.
# Warn-only. Shown before the build, while Ctrl-C can still pick `boot`
# instead, and summarised after, since nh's output scrolls it away.
warning=$("$(dirname -- "$0")/glibc-guard.sh" "$flake" "$host" 2>&1)
[ -n "$warning" ] && echo "$warning" >&2
status=0
nh os switch "$flake" --hostname "$host" -o "$flake/result" || status=$?
if [ "$status" -eq 0 ] && [[ "$warning" == *WARNING* ]]; then
    echo >&2
    echo "REMINDER: glibc changed under running processes. Reboot, or log out and" >&2
    echo "  back in and \`sudo systemctl restart display-manager\` before anything" >&2
    echo "  locks. Stuck lock screen: \`loginctl unlock-sessions\`." >&2
fi
if [ "$status" -eq 0 ]; then
    lock_note_after
    ssh_sign_note
    devenv_override_note
fi
exit "$status"
