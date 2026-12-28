#!/bin/sh
# Guided preflight for the personal gentle-gagzu Home Manager profile.
set -u

SCRIPT_DIR=$(CDPATH= cd -P "$(dirname "$0")" && pwd -P) || exit 1
ROOT=$(CDPATH= cd -P "$SCRIPT_DIR/.." && pwd -P) || exit 1
CONFIG="$HOME/.config"
TARGET="$CONFIG/nvim"
FLAKE="$ROOT#gentle-gagzu"

require_home_manager() {
  if ! command -v home-manager >/dev/null 2>&1; then
    printf '%s\n' \
      'Error: home-manager is not available on PATH.' \
      'Install Home Manager or add it to PATH before running this setup.' >&2
    exit 1
  fi
}

if [ ! -e "$TARGET" ] && [ ! -L "$TARGET" ]; then
  require_home_manager
  exec home-manager switch --flake "$FLAKE"
fi

if [ ! -t 0 ]; then
  printf '%s\n' \
    'Error: ~/.config/nvim already exists and no interactive terminal is available to choose an action.' \
    "Run this script from an interactive terminal, or move ~/.config/nvim aside before running 'home-manager switch --flake .#gentle-gagzu'." >&2
  exit 2
fi

printf '%s\n' \
  '~/.config/nvim already exists. Choose how to continue:' \
  '  1) Back up ~/.config/nvim and install the repository configuration' \
  '  2) Preserve ~/.config/nvim and continue Home Manager activation' \
  '  3) Cancel (default)'
printf '%s' 'Choice [1/2/3, blank cancels]: '
choice=''
IFS= read -r choice || choice=''
printf '\n'

case "$choice" in
  ''|3)
    printf '%s\n' 'Cancelled. No changes were made to ~/.config/nvim.'
    exit 0
    ;;
  1)
    require_home_manager
    backup_root=$(mktemp -d "$CONFIG/nvim-backup.XXXXXXXX") || {
      printf '%s\n' 'Error: could not create a backup directory under ~/.config.' >&2
      exit 1
    }
    backup="$backup_root/nvim"
    printf 'Backing up ~/.config/nvim to %s\n' "$backup"
    if ! mv -- "$TARGET" "$backup"; then
      rmdir "$backup_root" 2>/dev/null || :
      printf '%s\n' 'Error: could not move ~/.config/nvim into the backup directory; Home Manager was not run.' >&2
      exit 1
    fi
    home-manager switch --flake "$FLAKE"
    status=$?
    if [ "$status" -ne 0 ]; then
      printf 'Activation failed with exit status %s. Backup kept at %s. Move any newly created ~/.config/nvim aside before restoring it.\n' "$status" "$backup" >&2
      exit "$status"
    fi
    printf 'Activation completed. Backup kept at %s.\n' "$backup"
    exit 0
    ;;
  2)
    require_home_manager
    printf '%s\n' 'Preserving ~/.config/nvim and continuing Home Manager activation.'
    exec home-manager switch --flake "$FLAKE"
    ;;
  *)
    printf '%s\n' 'Error: invalid choice. Enter 1, 2, or 3 (blank cancels).' >&2
    exit 2
    ;;
esac
