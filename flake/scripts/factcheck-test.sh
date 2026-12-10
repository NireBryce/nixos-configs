#!/usr/bin/env bash
# Runs factcheck's own fixture tests.
#
# `factcheck-test` is the command factcheck installs for this (the dev shell
# puts the package on PATH): no arguments run the whole suite one process per
# test file, arguments go to a serial `unittest discover`. It finds the
# tests itself, so this script needs no path to them.
#
# The ladder below is the fallback for a factcheck pinned before that
# command existed. Delete it, and the `exec nix develop` re-entry's reason,
# once the pin has `factcheck-test`:
#   1. $FACTCHECK_SRC -- exported by the dev shell
#   2. beside the factcheck binary on PATH (the package copies tests)
#   3. `nix develop` re-entry on a nix machine
set -eu

if command -v factcheck-test >/dev/null 2>&1; then
    exec factcheck-test "$@"
fi

if [ -n "${FACTCHECK_SRC:-}" ] && [ -d "$FACTCHECK_SRC/tests" ]; then
    src=$FACTCHECK_SRC
elif command -v factcheck >/dev/null 2>&1; then
    src=$(cd "$(dirname "$(readlink -f "$(command -v factcheck)")")/../share/factcheck" && pwd)
else
    repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
    exec nix develop "$repo/flake" -c "$0" "$@"
fi

exec python3 -m unittest discover -s "$src/tests" -t "$src" "$@"
