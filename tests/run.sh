#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)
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

cd "$root/tests"
for target in runtime readiness channel join select; do
    "$venus" run "$target" "$@"
done

profile=debug
case ${1:-} in
    --release) profile=release ;;
esac
cd "$root/examples/echo"
"$venus" build "$@"
python3 "$root/tests/echo.py" "$root/build/examples/echo/$profile/echo"

cd "$root/planets/time/tests"
"$venus" run time "$@"
cd "$root/planets/sync/tests"
"$venus" run sync "$@"
"$venus" run bounded "$@"
cd "$root/planets/sync/permit-tests"
"$venus" run permits "$@"
cd "$root/planets/io/tests"
"$venus" build transfer "$@"
python3 loopback.py "$root/build/tests/io/$profile/transfer"
cd "$root/planets/task/tests"
"$venus" run join_set "$@"
