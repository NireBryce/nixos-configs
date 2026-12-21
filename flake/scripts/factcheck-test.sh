#!/usr/bin/env bash
# Runs factcheck's own fixture tests with `factcheck-test`, the command the
# factcheck package installs: no arguments run the whole suite with one
# process per test file; arguments go to a serial `unittest discover`.
# The dev shell puts the package on PATH. Outside it, this script re-enters
# the dev shell on a nix machine.
#
# Inside the dev shell (IN_NIX_SHELL set) without the command, it stops
# instead of re-entering: the pinned factcheck predates `factcheck-test`,
# and `nix develop` would run this script again with the same PATH, without
# end.
set -eu

if command -v factcheck-test >/dev/null 2>&1; then
    exec factcheck-test "$@"
fi

if [ -n "${IN_NIX_SHELL:-}" ]; then
    echo "factcheck-test.sh: no factcheck-test on PATH inside the dev shell;" \
        "the factcheck input's pin may predate it (flake/flake.lock)" >&2
    exit 1
fi

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
exec nix develop "$repo/flake" -c "$0" "$@"
