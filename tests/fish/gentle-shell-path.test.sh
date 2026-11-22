#!/bin/bash
set -u

root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
integration="$root/fish/conf.d/gentle-shell.fish"
tmp=$(mktemp -d /tmp/gentle-shell-path.XXXXXXXX) || exit 1
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp/home/.gentle-shell/bin" "$tmp/other" "$tmp/empty"
printf '#!/bin/sh\nprintf "gentle sentinel\\n"\nexit 0\n' > "$tmp/home/.gentle-shell/bin/gentle-shell"
printf '#!/bin/sh\nprintf "other sentinel\\n"\nexit 0\n' > "$tmp/other/other-tool"
chmod +x "$tmp/home/.gentle-shell/bin/gentle-shell" "$tmp/other/other-tool"

failures=0
run_case() {
    local name=$1 home=$2 path=$3 code=$4 expected=$5
    local status
    HOME="$home" PATH="$path" /opt/homebrew/bin/fish --no-config -c "$code" -- "$integration" > "$tmp/stdout" 2> "$tmp/stderr"
    status=$?
    if [ "$status" -eq 0 ] && [ "$(< "$tmp/stdout")" = "$expected" ] && [ ! -s "$tmp/stderr" ]; then
        printf 'PASS %s\n' "$name"
    else
        printf 'FAIL %s (exit %s)\nstdout:\n%s\nstderr:\n%s\n' "$name" "$status" "$(< "$tmp/stdout")" "$(< "$tmp/stderr")"
        failures=$((failures + 1))
    fi
}

run_case lookup "$tmp/home" "$tmp/other:/usr/bin:/bin" '
    source $argv[1]; or exit 1
    command -q gentle-shell; or exit 2
    command -s gentle-shell; or exit 3
    gentle-shell; or exit 4
' "$tmp/home/.gentle-shell/bin/gentle-shell
gentle sentinel"

run_case idempotence-and-preservation "$tmp/home" "$tmp/other:/usr/bin:/bin" '
    set -l before $PATH
    source $argv[1]; or exit 1
    source $argv[1]; or exit 2
    test (count $PATH) -eq (math (count $before) + 1); or exit 3
    for i in (seq (count $before))
        test "$PATH[$i]" = "$before[$i]"; or exit 4
    end
    test "$PATH[-1]" = "$HOME/.gentle-shell/bin"; or exit 5
    command -q other-tool; or exit 6
    command -s other-tool; or exit 7
    other-tool; or exit 8
' "$tmp/other/other-tool
other sentinel"

run_case existing-entry "$tmp/home" "$tmp/other:$tmp/home/.gentle-shell/bin:/usr/bin:/bin" '
    set -l before $PATH
    source $argv[1]; or exit 1
    test (count $PATH) -eq (count $before); or exit 2
    for i in (seq (count $before))
        test "$PATH[$i]" = "$before[$i]"; or exit 3
    end
    command -q gentle-shell; or exit 4
    command -s gentle-shell; or exit 5
' "$tmp/home/.gentle-shell/bin/gentle-shell"

run_case absent-directory "$tmp/empty" "$tmp/other:/usr/bin:/bin" '
    set -l before $PATH
    source $argv[1]; or exit 1
    test (count $PATH) -eq (count $before); or exit 2
    for i in (seq (count $before))
        test "$PATH[$i]" = "$before[$i]"; or exit 3
    end
    command -q gentle-shell; and exit 4
    command -s gentle-shell; and exit 5
    exit 0
' ''

printf '%s failures / 4 cases\n' "$failures"
[ "$failures" -eq 0 ]
