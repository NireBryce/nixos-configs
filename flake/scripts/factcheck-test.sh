#!/usr/bin/env bash
# Runs factcheck's own fixture tests, from the flake input's source tree.
# Where the source is depends on the session, same ladder as
# flake/scripts/factcheck.sh:
#   1. $FACTCHECK_SRC -- exported by the dev shell
#   2. beside the factcheck binary on PATH (the package copies tests)
#   3. `nix develop` re-entry on a nix machine
set -eu

if [ -n "${FACTCHECK_SRC:-}" ] && [ -d "$FACTCHECK_SRC/tests" ]; then
    src=$FACTCHECK_SRC
elif command -v factcheck >/dev/null 2>&1; then
    src=$(cd "$(dirname "$(readlink -f "$(command -v factcheck)")")/../share/factcheck" && pwd)
else
    repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
    exec nix develop "$repo/flake" -c "$0" "$@"
fi

# With no arguments, use factcheck's parallel runner (one process per test
# file; ~13s against ~40s serial on a 16-core host). Arguments name tests or
# flags (-k, -v), and a factcheck pinned before the runner existed lacks it:
# both take the serial discover run.
if [ "$#" -eq 0 ] && [ -f "$src/tests/run_parallel.py" ]; then
    exec python3 "$src/tests/run_parallel.py"
fi
exec python3 -m unittest discover -s "$src/tests" -t "$src" "$@"
