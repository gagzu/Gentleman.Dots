# Personal macOS v1: operation and recovery

The working environment deliberately combines Homebrew, a Nix tools-only profile and classic NVM. Do not activate `gentleman-full` as a shortcut to synchronizing configuration: some full-profile modules delete existing directories or change services.

## Tool ownership

| Tool | Current owner / preferred executable |
|---|---|
| Fish, Git, Neovim | Homebrew, `/opt/homebrew/bin` |
| Node and npm | Classic NVM, `~/.nvm/versions/node/<version>/bin` |
| Nix | Official installation, `/nix/var/nix/profiles/default/bin` |
| pnpm | Nix tools-only profile, `~/.nix-profile/bin`; its executable uses a pinned internal Node, while scripts resolve Node from PATH |
| Ghostty, Herdr, Gentle Shell | Preserve existing installations and settings; do not reinstall from the full profile |
| Docker Desktop, OmniWM | macOS applications, installed separately from the active Nix profile |

Nix also supplies Fish, Git and Neovim, but they are not currently preferred over Homebrew. Keep the existing priority until an intentional migration is tested; duplicate binaries are not a reason to uninstall a manager.

## Configuration boundaries

- `gentleman` supplies packages, not the full configuration modules.
- `fish/conf.d/gentle-shell.fish`, `zz-classic-nvm.fish` and `zzzz-path-dedup.fish` contain the dedicated startup integrations. The last file removes exact duplicate PATH entries when sourced and before each interactive Fish prompt, preserving the first occurrence even when `config.fish` prepends paths later; noninteractive shells are unchanged. Their `fish.nix` mappings apply only to a future full-profile activation.
- Classic NVM selects `default` on interactive startup. Change versions normally with `nvm use <version>`; no Node versions or global packages were migrated.
- Obsidian resolves Snacks through the installed plugin's `Picker.snacks` enum when its options are evaluated. This avoids assuming that `snacks.picker` is a valid identifier in every installed Obsidian version; no vault content is migrated.
- Neovim's TypeScript and Biome extras are separate imports. Preserve the existing lockfile, theme and keymap differences unless a specific migration requires changing them. Do not run `nvim.nix` over the live directory: its activation deletes it first.
- OmniWM settings remain GUI-managed and host-specific. `Ctrl+Option+Enter` was assigned to non-native fullscreen. Start at Login is intentionally deferred. Do not import another machine's window/display IDs.
- No complete Fish, Ghostty, Herdr or Neovim configuration replacement is part of this v1.

## Checks in a new Fish terminal

```fish
type -a fish nix node npm git nvim
node -v
npm -v
```

Expected first matches: Homebrew Fish/Git/Neovim, classic NVM Node/npm, official Nix. Repeated identical directories should disappear after a genuinely new Fish startup; existing terminal processes are not changed retroactively.

The disposable project `/Users/gagzu/work/gentleman-v1-check-jhsjgogl` contains an npm TypeScript workflow and a separate `pnpm-workflow` fixture. Both installation/build/test workflows passed. It is not a production project or an application dependency; retain it for interactive editor checks, then remove it only when no longer needed.

Neovim import checks are documented in [tests/nvim](../tests/nvim/README.md). A native Neovim probe passed real TypeScript LSP attach, completion, type diagnostics and Prettier output. That probe used `-u NONE`, not full LazyVim: interactive startup, actual formatter selection and system clipboard checks remain separate acceptance steps.

## Private backup and recovery

Refreshed snapshot: `~/.local/state/gentleman-backups/macos-v1-20261201-203847/`.

- `configs.tar`: regular files from the five approved configuration targets.
- `manifest.json`: payload hashes and aggregate exclusions; keep private.
- `configs.tar.sha256`: archive integrity check.
- Directory mode is `0700`; artifacts are `0600`. Histories, caches, logs, sockets, known environment/credential filename patterns and symlinks are excluded. This is not a full home-directory or application-data backup.

To check archive integrity locally:

```sh
cd ~/.local/state/gentleman-backups/macos-v1-20261201-203847
shasum -a 256 -c configs.tar.sha256
```

Restoration has not been tested or performed. Before restoring, preserve newer work, extract only into private staging, compare the affected files and restore only the explicitly selected paths. Do not unpack over HOME or replace whole directories blindly. Earlier timestamped per-file backups also preserve the NVM and Neovim changes. The aggregate snapshot predates the later Obsidian-picker and Fish prompt-order corrections; their `.before-picker-fix-*` and `.before-prompt-fix-*` files preserve the immediate pre-correction state.

A Home Manager generation rollback does not undo manual edits, application installations or all service changes. Do not uninstall Nix, revert services or remove Homebrew as a recovery shortcut.

## Remaining acceptance limits

- Confirm full Neovim startup, the chosen formatter and clipboard behavior interactively.
- Confirm command precedence and PATH deduplication in a fresh user terminal.
- Independent source verification did not execute: its isolation preparer rejected repository links. Parent tests and native review approvals do not replace that missing evidence; it remains recorded, not silently passed.
- The first `pnpm --version` probe timed out at four seconds. A separate initial workflow also failed because the test PATH omitted pnpm itself. The corrected pnpm-owned workflow passed, with nonfatal unmanaged-file-descriptor warnings. No timeout retry or global package change was performed.
