#!/bin/sh
# Runs the tests of every pack kept in this repo, with a clean environment and an empty home.
# It keeps going after a failure and fails at the end.
set -u
cd "$(dirname "$0")/.." || exit 1
home=$(mktemp -d) || exit 1
trap 'rm -rf "$home"' EXIT
failed=0
ran=0
for tests in packs/*/tests; do
  [ -d "$tests" ] || continue
  echo "== $tests"
  ran=$((ran + 1))
  env -i PATH="$PATH" HOME="$home" LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 \
    python3 -m unittest discover -s "$tests" || failed=1
done
[ "$ran" -gt 0 ] || { echo "error: no tests found"; exit 1; }
exit "$failed"
