#!/usr/bin/env bash
# Opt-in guided setup for separately managed Gentle Shell and classic NVM.
# Existing installations and shell profiles are never modified.

set -u

NVM_RELEASE='v0.42.0'
NVM_BOOTSTRAP_URL="https://raw.githubusercontent.com/nvm-sh/nvm/${NVM_RELEASE}/install.sh"
NVM_BOOTSTRAP_SHA256='0c41bdc6d7fb9aa87d07a6e2dbac8584bc0ef76d59a2bfab625a83fe36917b80'
GS_URL='https://github.com/Gentleman-Programming/gentle-shell/releases/latest/download/gentle-shell-installer-macos.zip'
GS_SUMS='https://github.com/Gentleman-Programming/gentle-shell/releases/latest/download/gentle-shell-installers-SHA256SUMS.txt'
GS_DOCS='https://github.com/Gentleman-Programming/gentle-shell/blob/main/docs/install-wizard.md'

usage() {
  cat <<'EOF'
Usage: scripts/setup-gentle-gagzu-tools.sh [OPTIONS]

Opt-in guided setup for separately managed tools outside Nix and the personal
Fish bundle. With no options it makes no changes. Existing Gentle Shell and
classic NVM installations are preserved, including ones not on PATH.

Options:
  --gentle-shell  Verify an existing standalone Gentle Shell installation, or
                  show the official user-confirmed macOS installer handoff.
  --nvm-lts       Install fresh classic NVM v0.42.0 from its checksum-verified
                  pinned bootstrap and install the current Node.js LTS as the
                  default, only when no existing NVM is present.
  -h, --help      Show this help and exit.

Gentle Shell is the standalone self-contained tool under "$HOME/.gentle-shell"
(not gentle-ai). Its official macOS installer is an unsigned browser wizard
that installs nothing until you confirm, and has no documented headless flag:
  https://github.com/Gentleman-Programming/gentle-shell/releases/latest/download/gentle-shell-installer-macos.zip
Checksums:
  https://github.com/Gentleman-Programming/gentle-shell/releases/latest/download/gentle-shell-installers-SHA256SUMS.txt

NVM setup requires bash, curl, env, mktemp, chmod, mkdir, mv, rm, python3, and
shasum or sha256sum. It stages the verified official install.sh with PROFILE=/dev/null
in isolated Bash without profile edits, runs "nvm install --lts" at execution time,
verifies the default Node, and publishes atomically without replacing existing paths.

The script never installs through npm, never starts the Gentle Shell
installer automatically, and performs no Home Manager activation.

Exit status: 0 success or safe skip; 1 refusal or failure; 2 usage error.
EOF
}

fail() {
  printf 'error: %s\n' "$1" >&2
  exit 1
}

gentle_shell_handoff() {
  cat <<EOF
Gentle Shell is not installed. No files were changed and no installer was started.
Complete the official macOS installer in your browser:
  1. Download: ${GS_URL}
  2. Open the zip and double-click "Install Gentle Shell.command" in the Gentle Shell Installer folder.
  3. If macOS blocks the unsigned installer, choose Done, then System Settings -> Privacy & Security -> Open Anyway.
  4. In the browser wizard, review the plan and confirm the installation yourself; it installs nothing until you confirm.
  5. Keep the small window open until the wizard reports completion.
  6. Optional checksum: ${GS_SUMS}
  7. Rerun this script with --gentle-shell to verify presence and availability.
Docs: ${GS_DOCS}
EOF
}

gentle_install=0
nvm_install=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --gentle-shell)
      gentle_install=1
      ;;
    --nvm-lts)
      nvm_install=1
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --*)
      printf 'error: unknown option: %s\n' "$1" >&2
      exit 2
      ;;
    *)
      printf 'error: unexpected argument: %s\n' "$1" >&2
      exit 2
      ;;
  esac
  shift
done

if [ "$gentle_install" -eq 0 ] && [ "$nvm_install" -eq 0 ]; then
  printf 'skip: no options selected; no changes made (pass --gentle-shell or --nvm-lts to opt in)\n'
  exit 0
fi

if [ -z "${HOME:-}" ]; then
  fail 'HOME is not set'
fi
case "$HOME" in
  /*) ;;
  *) fail 'HOME must be an absolute path' ;;
esac

workdir=''
cleanup() {
  if [ -n "$workdir" ] && [ -d "$workdir" ]; then
    rm -rf "$workdir"
  fi
  workdir=''
}
trap cleanup EXIT

find_gentle_shell() {
  local from_path
  from_path="$(command -v gentle-shell 2>/dev/null || true)"
  if [ -n "$from_path" ]; then
    printf 'path:%s\n' "$from_path"
    return 0
  fi
  if [ -e "$HOME/.gentle-shell/bin/gentle-shell" ] || [ -L "$HOME/.gentle-shell/bin/gentle-shell" ]; then
    printf 'default:%s\n' "$HOME/.gentle-shell/bin/gentle-shell"
    return 0
  fi
  return 1
}

gentle_shell_step() {
  local found kind path
  if ! found="$(find_gentle_shell)"; then
    gentle_shell_handoff
    printf 'error: Gentle Shell is not installed; complete the official browser installer and rerun with --gentle-shell\n' >&2
    exit 1
  fi
  kind="${found%%:*}"
  path="${found#*:}"
  if [ ! -f "$path" ] || [ ! -x "$path" ]; then
    fail "Gentle Shell is present but not executable: $path"
  fi
  printf 'ok: Gentle Shell present at %s\n' "$path"
  if [ "$kind" = 'path' ]; then
    printf 'ok: Gentle Shell available on PATH\n'
  else
    printf 'ok: Gentle Shell available in Fish through the bundle hook (%s)\n' \
      "$HOME/.gentle-shell/bin"
  fi
}

nvm_existing_path() {
  local default_dir="$HOME/.nvm" xdg_dir="${XDG_CONFIG_HOME:+${XDG_CONFIG_HOME}/nvm}"
  if [ -n "${NVM_DIR:-}" ] && [ "$NVM_DIR" != "$default_dir" ]; then
    printf '%s\n' "$NVM_DIR"
  elif [ -e "$HOME/.config/nvm" ] || [ -L "$HOME/.config/nvm" ]; then
    printf '%s\n' "$HOME/.config/nvm"
  elif [ -n "$xdg_dir" ] && [ "$xdg_dir" != "$HOME/.config/nvm" ] && { [ -e "$xdg_dir" ] || [ -L "$xdg_dir" ]; }; then
    printf '%s\n' "$xdg_dir"
  elif [ -e "$default_dir" ] || [ -L "$default_dir" ]; then
    printf '%s\n' "$default_dir"
  else return 1; fi
}

nvm_existing_skip() {
  local path
  path="$(nvm_existing_path)" || return 0
  if [ -n "${NVM_DIR:-}" ] && [ "$path" = "$NVM_DIR" ] && [ "$NVM_DIR" != "$HOME/.nvm" ]; then
    printf 'skip: NVM_DIR is set to %s; no changes made\n' "$path"
  else
    printf 'skip: existing NVM installation at %s; no changes made\n' "$path"
  fi
  exit 0
}

require_util() {
  command -v "$1" >/dev/null 2>&1 || fail "missing required utility: $1"
}

require_nvm_prerequisites() {
  local tool
  for tool in bash curl env mktemp chmod mkdir mv rm python3; do
    require_util "$tool"
  done
  if ! command -v shasum >/dev/null 2>&1 && ! command -v sha256sum >/dev/null 2>&1; then
    fail 'missing required utility: shasum or sha256sum'
  fi
}

atomic_nvm() {
  PYTHONDONTWRITEBYTECODE=1 python3 - "$1" "${2:-}" "${3:-}" <<'PY' >/dev/null 2>&1
import ctypes, errno, os, sys, tempfile
if sys.platform != 'darwin': sys.exit(4)
libc = ctypes.CDLL(None, use_errno=True)
fn = libc.renamex_np
fn.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
if sys.argv[1] == 'probe':
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, 'src'), os.path.join(d, 'dst')
        os.mkdir(src); os.mkdir(dst); ctypes.set_errno(0)
        if fn(os.fsencode(src), os.fsencode(dst), 4) == 0 or ctypes.get_errno() != errno.EEXIST: sys.exit(4)
        dst2 = dst + '2'; ctypes.set_errno(0)
        if fn(os.fsencode(src), os.fsencode(dst2), 4) != 0 or os.path.exists(src) or not os.path.isdir(dst2): sys.exit(4)
    sys.exit(0)
ctypes.set_errno(0)
if fn(os.fsencode(sys.argv[2]), os.fsencode(sys.argv[3]), 4) == 0: sys.exit(0)
sys.exit(3 if ctypes.get_errno() == errno.EEXIST else 4)
PY
}

compute_sha256() {
  local output
  if command -v shasum >/dev/null 2>&1; then
    output="$(shasum -a 256 "$1" 2>/dev/null)" || return 1
  else
    output="$(sha256sum "$1" 2>/dev/null)" || return 1
  fi
  printf '%s\n' "${output%% *}"
}

nvm_setup_step() {
  local curl_path bash_path bootstrap log actual installed_version status
  local dest_dir="$HOME/.nvm" existing stage

  nvm_existing_skip
  require_nvm_prerequisites
  if ! atomic_nvm probe; then
    fail 'atomic no-replace rename is unavailable'
  fi

  workdir="$(mktemp -d "$HOME/.gentle-gagzu-tools.XXXXXXXX" 2>/dev/null)" \
    || fail 'failed to create temporary directory'
  stage="$workdir/nvm"
  mkdir "$stage" || fail 'failed to create temporary directory'
  bootstrap="$workdir/install.sh"
  log="$workdir/install.log"

  curl_path="$(command -v curl)"
  if ! env -i HOME="$HOME" PATH="$PATH" TMPDIR="$workdir" LC_ALL=C \
      "$curl_path" -fsSL --proto '=https' --tlsv1.2 --connect-timeout 10 --max-time 60 \
      -o "$bootstrap" "$NVM_BOOTSTRAP_URL" >/dev/null 2>&1; then
    fail 'failed to download NVM bootstrap'
  fi

  actual="$(compute_sha256 "$bootstrap")" || fail 'failed to verify NVM bootstrap checksum'
  if [ "$actual" != "$NVM_BOOTSTRAP_SHA256" ]; then
    fail "NVM bootstrap checksum mismatch (expected sha256 $NVM_BOOTSTRAP_SHA256)"
  fi

  bash_path="$(command -v bash)"
  if ! env -i HOME="$HOME" PATH="$PATH" TMPDIR="$workdir" LC_ALL=C \
      PROFILE=/dev/null METHOD=script NVM_DIR="$stage" \
      NVM_INSTALL_VERSION="$NVM_RELEASE" \
      "$bash_path" --noprofile --norc "$bootstrap" >"$log" 2>&1; then
    fail 'NVM bootstrap failed'
  fi
  if [ ! -f "$stage/nvm.sh" ]; then
    fail 'NVM bootstrap failed'
  fi

  installed_version="$(
    env -i HOME="$HOME" PATH="$PATH" TMPDIR="$workdir" LC_ALL=C NVM_DIR="$stage" \
      "$bash_path" --noprofile --norc -c '
        set -u
        . "$NVM_DIR/nvm.sh" || exit 10
        nvm install --lts >/dev/null 2>&1 || exit 11
        if [ ! -e "$NVM_DIR/alias/default" ] && [ ! -L "$NVM_DIR/alias/default" ]; then
          nvm use --silent --lts >/dev/null 2>&1 || exit 12
          default_version="$(node --version 2>/dev/null)" || exit 13
          case "$default_version" in
            v[0-9]*) ;;
            *) exit 13 ;;
          esac
          nvm alias default "$default_version" >/dev/null 2>&1 || exit 14
        fi
        nvm use --silent default >/dev/null 2>&1 || exit 15
        node --version
      ' 2>"$workdir/postinstall.err"
  )"
  status=$?
  if [ "$status" -ne 0 ]; then
    case "$status" in
      10) fail 'failed to load NVM' ;;
      11) fail 'nvm install --lts failed' ;;
      12) fail 'failed to activate installed Node LTS' ;;
      13) fail 'failed to verify installed Node version' ;;
      14) fail 'failed to set NVM default alias' ;;
      15) fail 'NVM postinstall verification failed' ;;
      *) fail 'NVM postinstall verification failed' ;;
    esac
  fi
  case "$installed_version" in
    v[0-9]*) ;;
    *) fail 'failed to verify installed Node version' ;;
  esac

  if existing="$(nvm_existing_path)"; then fail "NVM installation appeared during setup: $existing"; fi
  atomic_nvm publish "$stage" "$dest_dir"
  status=$?
  if [ "$status" -eq 3 ]; then fail "NVM installation appeared during setup: $dest_dir"; fi
  [ "$status" -eq 0 ] || fail 'failed to publish NVM installation'

  printf 'installed: NVM %s at %s\n' "$NVM_RELEASE" "$dest_dir"
  printf 'installed: Node %s (default)\n' "$installed_version"
}

if [ "$gentle_install" -eq 1 ]; then
  gentle_shell_step
fi
if [ "$nvm_install" -eq 1 ]; then
  nvm_setup_step
fi
exit 0
