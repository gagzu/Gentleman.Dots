#!/usr/bin/env bash
# Guided standalone installer for the personal gentle-gagzu Fish tree.

set -u

usage() {
  cat <<'EOF'
Usage: scripts/setup-gentle-gagzu-fish.sh [OPTIONS]

Guided standalone installer for the personal gentle-gagzu Fish tree.
Builds the pinned bundle from fish/gentle-gagzu-bundle.nix and copies it as
one writable directory to "$HOME/.config/fish". It performs no Home Manager
activation, does not start Fish, and does not install NVM, Node LTS, or
Gentle Shell.

If "$HOME/.config/fish" is absent, the full bundle is installed.
If it already exists, the default is to skip without changes.
Use --backup-and-install to copy the existing directory into a private backup
under "$HOME/.local/state/gentleman-backups/" and then install the full tree.
A failed backup leaves the existing destination unchanged and installs nothing.

Migration from earlier gentle-gagzu Home Manager generations:
Older generations linked four Fish files under "$HOME/.config/fish/conf.d".
A normal Home Manager switch can remove those old links through cleanOldGen.
The gentle-gagzu activation guard stops before cleanup if those managed links
still exist. Run this script with --backup-and-install first, then switch again.

Options:
  --backup-and-install  Opt in to backing up an existing destination and replacing it.
  -h, --help            Show this help and exit.

Exit status: 0 success or default skip; 1 refusal or failure; 2 usage error.
EOF
}

backup_install=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --backup-and-install)
      backup_install=1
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

if [ -z "${HOME:-}" ]; then
  printf 'error: HOME is not set\n' >&2
  exit 1
fi

home="$HOME"
config_dir="$home/.config"
dest="$config_dir/fish"
backup_root="$home/.local/state/gentleman-backups"

refuse_symlink_component() {
  if [ -L "$1" ]; then
    printf 'error: refusing unsafe path component: %s\n' "$1" >&2
    exit 1
  fi
}

atomic_move() {
  python3 - "$@" <<'PY' >/dev/null 2>&1
import ctypes, errno, os, sys, tempfile
libc = ctypes.CDLL(None, use_errno=True)
def rename(src, dst):
    ctypes.set_errno(0)
    if sys.platform == 'darwin':
        fn = libc.renamex_np
        fn.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        rc = fn(src, dst, 4)
    else:
        return -1, errno.ENOSYS
    return (0, 0) if rc == 0 else (-1, ctypes.get_errno() or errno.EIO)
if sys.argv[1] == 'probe':
    with tempfile.TemporaryDirectory() as d:
        for i, kind in enumerate(('absent', 'empty', 'nonempty')):
            src, dst = os.path.join(d, 's%d' % i), os.path.join(d, 't%d' % i)
            os.mkdir(src)
            if kind != 'absent':
                os.mkdir(dst)
                if kind == 'nonempty': open(os.path.join(dst, 'x'), 'w').close()
            rc, err = rename(os.fsencode(src), os.fsencode(dst))
            ok = (rc == 0 and not os.path.exists(src) and os.path.isdir(dst)) if kind == 'absent' \
                else (rc != 0 and err == errno.EEXIST and os.path.isdir(src))
            if not ok: sys.exit(1)
    sys.exit(0)
rc, err = rename(os.fsencode(sys.argv[2]), os.fsencode(sys.argv[3]))
sys.exit(0 if rc == 0 else err)
PY
}

refuse_symlink_component "$config_dir"

if [ -L "$dest" ]; then
  printf 'error: refusing symlink destination: %s\n' "$dest" >&2
  exit 1
fi

if [ -e "$dest" ] && [ ! -d "$dest" ]; then
  printf 'error: refusing non-directory destination: %s\n' "$dest" >&2
  exit 1
fi

if [ -d "$dest" ] && [ "$backup_install" -eq 0 ]; then
  printf 'skip: %s already exists; no changes made (use --backup-and-install to back it up and replace it)\n' "$dest"
  exit 0
fi

if [ -d "$dest" ] && [ "$backup_install" -eq 1 ]; then
  refuse_symlink_component "$home/.local"
  refuse_symlink_component "$home/.local/state"
  refuse_symlink_component "$backup_root"
fi

if ! command -v nix-build >/dev/null 2>&1; then
  printf 'error: nix-build is required\n' >&2
  exit 1
fi

script_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
repo_root="$(CDPATH= cd -- "$script_dir/.." && pwd)"
bundle_nix="$repo_root/fish/gentle-gagzu-bundle.nix"

build_output="$(nix-build --no-out-link "$bundle_nix")"
build_status=$?
if [ "$build_status" -ne 0 ]; then
  printf 'error: failed to build gentle-gagzu Fish bundle\n' >&2
  exit 1
fi
bundle_path="$(printf '%s\n' "$build_output" | tail -n 1)"
if [ -z "$bundle_path" ] || [ ! -d "$bundle_path" ]; then
  printf 'error: failed to build gentle-gagzu Fish bundle\n' >&2
  exit 1
fi

refuse_symlink_component "$config_dir"
if [ -L "$dest" ]; then printf 'error: refusing symlink destination: %s\n' "$dest" >&2; exit 1; fi
if [ -e "$dest" ] && [ ! -d "$dest" ]; then printf 'error: refusing non-directory destination: %s\n' "$dest" >&2; exit 1; fi
need_backup=0
if [ -d "$dest" ]; then
  if [ "$backup_install" -eq 0 ]; then
    printf 'skip: %s already exists; no changes made (use --backup-and-install to back it up and replace it)\n' "$dest"
    exit 0
  fi
  need_backup=1
  for path in "$home/.local" "$home/.local/state" "$backup_root"; do refuse_symlink_component "$path"; done
fi
if ! atomic_move probe; then printf 'error: atomic no-replace rename is unavailable\n' >&2; exit 1; fi

if [ ! -d "$config_dir" ]; then
  if ! mkdir -p "$config_dir" >/dev/null 2>&1; then
    printf 'error: install failed; destination unchanged: %s\n' "$dest" >&2
    exit 1
  fi
fi

workdir=""
backup_dir=""

cleanup_workdir() {
  if [ -n "$workdir" ] && [ -d "$workdir" ]; then
    rm -rf "$workdir"
  fi
  workdir=""
}

cleanup_backup_dir() {
  if [ -n "$backup_dir" ] && [ -d "$backup_dir" ]; then
    rm -rf "$backup_dir"
  fi
  backup_dir=""
}

trap cleanup_workdir EXIT

if ! workdir="$(mktemp -d "$config_dir/.gentle-gagzu-fish.XXXXXXXX" 2>/dev/null)"; then
  workdir=""
  printf 'error: install failed; destination unchanged: %s\n' "$dest" >&2
  exit 1
fi

if ! cp -R "$bundle_path" "$workdir/new" >/dev/null 2>&1; then
  printf 'error: install failed; destination unchanged: %s\n' "$dest" >&2
  exit 1
fi
if ! chmod -R u+rwX "$workdir/new" >/dev/null 2>&1; then
  printf 'error: install failed; destination unchanged: %s\n' "$dest" >&2
  exit 1
fi

if [ "$need_backup" -eq 1 ]; then
  if ! (umask 077; mkdir -p "$backup_root") >/dev/null 2>&1; then
    printf 'error: backup failed; destination unchanged: %s\n' "$dest" >&2
    exit 1
  fi
  if ! backup_dir="$(umask 077; mktemp -d "$backup_root/gentle-gagzu-fish.XXXXXXXX" 2>/dev/null)"; then
    backup_dir=""
    printf 'error: backup failed; destination unchanged: %s\n' "$dest" >&2
    exit 1
  fi
  if ! chmod 700 "$backup_dir" >/dev/null 2>&1; then
    cleanup_backup_dir
    printf 'error: backup failed; destination unchanged: %s\n' "$dest" >&2
    exit 1
  fi
  if ! atomic_move move-excl "$dest" "$backup_dir/fish"; then
    cleanup_backup_dir
    printf 'error: backup failed; destination unchanged: %s\n' "$dest" >&2
    exit 1
  fi

  if atomic_move move-excl "$workdir/new" "$dest"; then
    printf 'backup: %s\ninstalled: %s\n' "$backup_dir/fish" "$dest"
    exit 0
  fi

  if [ -e "$dest" ] || [ -L "$dest" ]; then
    printf 'error: install failed; destination not clobbered: %s\nbackup: %s\n' \
      "$dest" "$backup_dir/fish" >&2
    exit 1
  fi

  if cp -a "$backup_dir/fish" "$workdir/restore" >/dev/null 2>&1 \
     && atomic_move move-excl "$workdir/restore" "$dest"; then
    printf 'error: install failed; original restored: %s\nbackup: %s\n' \
      "$dest" "$backup_dir/fish" >&2
    exit 1
  fi

  if [ -e "$dest" ] || [ -L "$dest" ]; then
    printf 'error: install failed; destination not clobbered: %s\nbackup: %s\n' \
      "$dest" "$backup_dir/fish" >&2
    exit 1
  fi

  printf 'error: install failed; original preserved in backup: %s\n' "$backup_dir/fish" >&2
  exit 1
fi

if atomic_move move-excl "$workdir/new" "$dest"; then
  printf 'installed: %s\n' "$dest"
  exit 0
fi

if [ -e "$dest" ] || [ -L "$dest" ]; then
  printf 'error: install failed; destination not clobbered: %s\n' "$dest" >&2
else
  printf 'error: install failed; destination unchanged: %s\n' "$dest" >&2
fi
exit 1
