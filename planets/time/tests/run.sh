#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname "$0")/../../.." && pwd)
venus=${VENUS:-venus}
if [ -z "${VENUS:-}" ] && [ -x "$root/../venus/venus" ]; then
    venus=$root/../venus/venus
fi
if [ -z "${VITAC:-}" ] && ! command -v vitac >/dev/null 2>&1; then
    for profile in release debug; do
        compiler="$root/../vita/target/$profile/vitac"
        if [ -x "$compiler" ]; then
            export VITAC="$compiler"
            break
        fi
    done
fi

cd "$root/planets/time/tests"
"$venus" check time
"${VITAC:-vitac}" run time.vita
"$venus" run time
"$venus" run time --release
