#!/bin/bash
set -u
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
tmp=$(mktemp -d /tmp/classic-nvm.XXXXXXXX) || exit 1
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp/home/.nvm/versions/node/v1/bin" "$tmp/home/.nvm/versions/node/v2/bin" "$tmp/empty" "$tmp/first" "$tmp/scratch"
for version in v1 v2; do
    for tool in node npm global-tool; do
        printf '#!/bin/sh\nprintf "%%s\\n" "%s-%s"\n' "$version" "$tool" > "$tmp/home/.nvm/versions/node/$version/bin/$tool"
        chmod +x "$tmp/home/.nvm/versions/node/$version/bin/$tool"
    done
done
printf '#!/bin/sh\nprintf "unrelated\\n"\n' > "$tmp/first/unrelated-tool"
chmod +x "$tmp/first/unrelated-tool"
cat > "$tmp/home/.nvm/nvm.sh" <<'NVM'
nvm() {
    case "$1" in
        ls) printf 'v1\nv2\n' ;;
        use)
            case "$2" in
                v1|v2)
                    PATH=$(printf '%s' "$PATH" | /usr/bin/awk -v RS=: -v ORS=: -v base="$HOME/.nvm/versions/node/" 'index($0, base) != 1 {print}' )
                    PATH="$HOME/.nvm/versions/node/$2/bin:${PATH%:}"
                    export PATH NVM_BIN="$HOME/.nvm/versions/node/$2/bin"
                    printf 'using %s\n' "$2" ;;
                *) printf 'not installed\n' >&2; return 7 ;;
            esac ;;
        echoarg) printf '<%s>\n' "$2" ;;
        *) return 8 ;;
    esac
}
NVM
failures=0
run_case() {
    local name=$1 home=$2 code=$3 expected=$4 expected_status=$5 expected_error=$6 status
    env -i HOME="$home" TMPDIR="$tmp/scratch" PATH="$tmp/first:/opt/homebrew/bin:/usr/bin:/bin" /opt/homebrew/bin/fish --no-config -c "$code" -- "$root" > "$tmp/stdout" 2> "$tmp/stderr"
    status=$?
    if [ -n "$expected" ]; then printf '%s\n' "$expected" > "$tmp/expected-out"; else printf '' > "$tmp/expected-out"; fi
    if [ -n "$expected_error" ]; then printf '%s\n' "$expected_error" > "$tmp/expected-err"; else printf '' > "$tmp/expected-err"; fi
    if [ "$status" -eq "$expected_status" ] && cmp -s "$tmp/stdout" "$tmp/expected-out" && cmp -s "$tmp/stderr" "$tmp/expected-err"; then
        printf 'PASS %s\n' "$name"
    else
        printf 'FAIL %s (exit %s; stdout=%s; stderr=%s)\n' "$name" "$status" "$(< "$tmp/stdout")" "$(< "$tmp/stderr")"
        failures=$((failures + 1))
    fi
}
setup='set -p fish_function_path "$argv[1]/fish/functions"; source "$argv[1]/fish/conf.d/zz-classic-nvm.fish"; or exit 90'
run_case list "$tmp/home" "$setup; nvm ls" 'v1
v2' 0 ''
run_case switch-and-preserve "$tmp/home" "$setup; nvm use v1; or exit 91; node; npm; global-tool; unrelated-tool; nvm use v2; or exit 92; node; npm; global-tool; unrelated-tool" 'using v1
v1-node
v1-npm
v1-global-tool
unrelated
using v2
v2-node
v2-npm
v2-global-tool
unrelated' 0 ''
run_case failure "$tmp/home" "$setup; set -l before \$PATH; nvm use missing; set -l result \$status; test \$result -eq 7; or exit 93; test (string join : -- \$PATH) = (string join : -- \$before); or exit 94; exit \$result" '' 7 'not installed'
run_case forwarding "$tmp/home" "$setup; nvm echoarg 'a b; literal'" '<a b; literal>' 0 ''
run_case resourcing "$tmp/home" "$setup; set -l before \$PATH; source \"\$argv[1]/fish/conf.d/zz-classic-nvm.fish\"; test (string join : -- \$PATH) = (string join : -- \$before); or exit 95; unrelated-tool; nvm ls" 'unrelated
v1
v2' 0 ''
run_case absent "$tmp/empty" 'set -l before $PATH; source "$argv[1]/fish/conf.d/zz-classic-nvm.fish"; or exit 96; test (string join : -- $PATH) = (string join : -- $before); or exit 97; functions -q nvm; and exit 98; unrelated-tool' 'unrelated' 0 ''
run_case temp-cleanup "$tmp/home" "$setup; nvm use missing; test \$status -eq 7; or exit 99; test (count \$TMPDIR/*) -eq 0; or exit 100" '' 0 'not installed'
run_case no-debug "$tmp/home" 'set -p fish_function_path "$argv[1]/fish/functions"; set -gx SECRET_SENTINEL do-not-print; bass -d true' '' 2 'bass: debug mode is disabled'
printf '%s failures / 8 cases\n' "$failures"
[ "$failures" -eq 0 ]
