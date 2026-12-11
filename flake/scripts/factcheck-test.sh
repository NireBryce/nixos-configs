#!/usr/bin/env bash
# Runs factcheck's own fixture tests with `factcheck-test`, the command the
# factcheck package installs: no arguments run the whole suite with one
# process per test file; arguments go to a serial `unittest discover`.
# The dev shell puts the package on PATH. Outside it, this script re-enters
# the dev shell on a nix machine.
set -eu

if command -v factcheck-test >/dev/null 2>&1; then
    exec factcheck-test "$@"
fi

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
exec nix develop "$repo/flake" -c "$0" "$@"
