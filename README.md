# Gentleman.Dots

Personal macOS operation, ownership and recovery: [v1 guide](docs/macos-v1.md).

> **Staged personal macOS profiles:** `gentleman` is the initial Apple Silicon tools-only profile for `gagzu`; it does not import the configuration or service modules described below. `gentleman-full` retains the complete personal configuration for later comparison and migration. `gentleman-macos-arm` and `gentleman-macos-intel` retain the full configuration for their respective architectures; OmniWM requires Apple Silicon and macOS 26+.
> `gentle-gagzu` starts with the same packages as `gentleman`. It no longer writes per-file Fish `home.file` links; the personal interactive Fish tree (`PATH`, deduplication, `fzfbat`/`fzfnvim` aliases with `gruvbox-dark` previews, and the rest of the pinned bundle) is installed by the standalone guided script `scripts/setup-gentle-gagzu-fish.sh` described below. Its activation guard fails closed before `cleanOldGen` can remove legacy personal Fish links. It does not import the full Fish configuration. It also opts in to the one-time Neovim bootstrap described below, guided separately by `scripts/setup-gentle-gagzu.sh`.
>
> Classic NVM and Gentle Shell remain separately managed; Docker Desktop is outside Nix. The initial profile does not expose Node, npm or Volta. Home Manager still generates profile links and other machinery, which must be inspected for collisions.
> The classic NVM Fish integration selects `nvm use --silent default` on interactive startup, making Node/npm available without a manual selection. Noninteractive shells retain explicit version selection; `nvm use <version>` still switches versions.
> The `zzzz-path-dedup.fish` startup file removes exact duplicate PATH entries when sourced and before each interactive Fish prompt, including duplicates added later by `config.fish`, preserving their first occurrence and executable priority. It does not resolve symlinks, remove tools or change noninteractive shells.
>
> **Standalone Fish bundle and guided setup:** `nix-build --no-out-link fish/gentle-gagzu-bundle.nix` (also exposed as the flake package `gentle-gagzu-fish-bundle`) builds a reproducible Fish configuration tree from the pinned public `Gentleman-Programming/Gentleman.Dots` commit `e400c608c643823d7236132852d424ee928aaf04` (`GentlemanFish/fish`). It keeps the public `pj` function/completion, three themes, key-binding function, Fisher files and tmux wrapper (without autostart), and applies the reviewed adaptations: guarded Herdr startup instead of tmux autostart, no legacy Carapace generator/marker/stubs, no fish-native NVM runtime/completions/Fisher registry entries, the Gentle Shell hook, classic NVM through Bass with its boundary fixes, interactive PATH deduplication and one definition each for the Gruvbox `fzfbat`/`fzfnvim` aliases. The portable `conf.d/gentle-gagzu-theme.fish` palette sets the explicit global Fish/pager colors after the baseline `config.fish` colors without universal state, while the public `fish_user_key_bindings.fish` and vi key bindings remain unchanged. Reviewed personal functions add `gs` (delegates to `gentle-shell` and wraps its completions), `ll` (`ls -laF` through Fish's `ls` resolution including the bundle alias) and `btd` (lists local branches whose configured upstream track status is `[gone]` under `LC_ALL=C`, requires interactive stdin/stdout and explicit confirmation, then runs `git branch -d --` with no `-D`, fetch, or remote mutation). `gs-ai` launches the Gentle AI binary bundled in the standard `$HOME/.gentle-shell` prefix through Node ES modules: it loads Gentle Shell's bundled (internal, undocumented) `current/node_modules/gentle-pi/runtime/gentle-ai-binary.mjs` module, validates the callable `gentleAiBinaryPath()` and `gentleAiIsolationEnv(...)` exports, the `GENTLE_SHELL_PREFIX`, `GENTLE_AI_NO_SELF_UPDATE` and `GENTLE_AI_ENGRAM_BIN` isolation markers and the bundled binary, then passes argv literally and propagates the child exit/signal. It never falls back to a global `gentle-ai`, installs nothing and fails clearly when Node, the module, a compatible isolation layout or the bundled binary is missing. Because that module path and isolation contract are internal Gentle Shell details, a future Gentle Shell layout change can require updating this wrapper. The public `fish_plugins`/`fish_variables` are adapted without the NVM registry or legacy universal theme/key-binding overrides so Fish 4 does not create frozen override files; Bass attribution is preserved under `vendor/`. The bundle remains a standalone artifact and is not a claim of full live Mac parity: `gs-ai` relies on the internal Gentle Shell module contract above. Install it with `scripts/setup-gentle-gagzu-fish.sh`: if `~/.config/fish` is absent it copies the whole bundle as a real writable directory; if it already exists the default is to skip without changes, and `--backup-and-install` is the only opt-in that preserves the existing tree in a private backup under `~/.local/state/gentleman-backups/` and then replaces it. A failed backup leaves the destination unchanged and installs nothing; a failed publish restores the original or leaves a concurrent destination unclobbered. The script requires `python3` for atomic destination-exclusive renames (`renamex_np`/`RENAME_EXCL` on macOS) and fails closed before changes if unavailable. The standalone script performs no Home Manager activation and no NVM, Node LTS, or Gentle Shell provisioning. For migration from earlier `gentle-gagzu` generations, the profile activation guard fails closed before Home Manager `cleanOldGen` can remove the four legacy Fish symlinks linked into `home-manager-files`; run the script with `--backup-and-install` first, then switch again. Check the bundle with `python3 tests/fish/gagzu-bundle.test.py` and the guided setup with `python3 tests/fish/gagzu-guided-setup.test.py`. This standalone Fish script is separate from `scripts/setup-gentle-gagzu.sh`, which guides the opt-in `gentle-gagzu` Home Manager activation and Neovim bootstrap described below; it performs no Home Manager activation, Neovim provisioning, or other tool setup. For separately managed Gentle Shell and classic NVM/Node LTS, use the opt-in `scripts/setup-gentle-gagzu-tools.sh` described next.
>
> **Opt-in tool setup (Gentle Shell and classic NVM/LTS):** The Fish setup above does not install Gentle Shell or NVM. Use `scripts/setup-gentle-gagzu-tools.sh` separately; with no options it makes no changes. Existing installations are preserved, including Gentle Shell at `~/.gentle-shell/bin/gentle-shell` when that directory is not currently on `PATH`, and existing NVM directories, `NVM_DIR`, XDG NVM, aliases and preferences.
>
> `--gentle-shell` verifies an existing standalone Gentle Shell installation (`~/.gentle-shell`, the self-contained tool, not gentle-ai) and reports presence/availability, relying on the bundle's `conf.d/gentle-shell.fish` hook for `~/.gentle-shell/bin`. If absent, it does not download or run anything and never uses npm; it prints the exact official primary link `https://github.com/Gentleman-Programming/gentle-shell/releases/latest/download/gentle-shell-installer-macos.zip`, the checksum list `https://github.com/Gentleman-Programming/gentle-shell/releases/latest/download/gentle-shell-installers-SHA256SUMS.txt` and the wizard guide `https://github.com/Gentleman-Programming/gentle-shell/blob/main/docs/install-wizard.md`. The bundled official macOS installer is an unsigned, user-confirmed browser wizard with no documented headless flag: open the zip, double-click `Install Gentle Shell.command`, approve it once in macOS Privacy & Security, review the plan and confirm in the browser, keep the window open until done, then rerun `--gentle-shell` for the postinstall presence/availability check. No Gentle Shell remote code runs without that explicit user action; `--nvm-lts` is the separate explicit opt-in for the pinned NVM bootstrap below.
>
> `--nvm-lts` is fresh classic NVM setup only on explicit opt-in. If any existing NVM installation, path or configuration is present (including `$HOME/.config/nvm`, `$XDG_CONFIG_HOME/nvm` and a custom `NVM_DIR`) it skips without changes, aliases, preferences or network, and never introduces a second NVM. Otherwise it requires `bash`, `curl`, `env`, `mktemp`, `chmod`, `mkdir`, `mv`, `rm`, `python3` and `shasum` or `sha256sum`; it downloads the official `install.sh` for pinned release `v0.42.0` from `https://raw.githubusercontent.com/nvm-sh/nvm/v0.42.0/install.sh`, verifies its SHA-256 `0c41bdc6d7fb9aa87d07a6e2dbac8584bc0ef76d59a2bfab625a83fe36917b80`, and runs it with `PROFILE=/dev/null` in isolated Bash (`env -i`, `--noprofile --norc`) without shell-profile edits. It resolves the current Node.js LTS at execution with `nvm install --lts`, keeps the first installed Node as `default` (setting it only when no default alias exists) and verifies `nvm use --silent default` plus `node --version` before reporting success. It stages the private NVM tree on the same filesystem as `$HOME/.nvm`, rechecks existing NVM locations at publish time and uses atomic macOS `renamex_np(RENAME_EXCL)` without replacing concurrent paths. Failure states exit nonzero with no success output, remove only the owned staging directory and leave `$HOME` unchanged and retryable. The script performs no Home Manager activation, does not delete user data and never edits existing installations; a fresh NVM install is rolled back only by manually removing `~/.nvm` after reviewing it, and Gentle Shell follows its documented uninstall. Check it with `python3 tests/fish/gagzu-tools-setup.test.py`.
>
> **Do not activate yet:** review generated targets, backups and restoration first. Even the initial generation can remove old Home Manager links or launch agents and uses `rsync --delete` inside `Library/Fonts/HomeManager`; it also manages profile and GC-root links. The full profile additionally requires independent review of destructive copy operations and service migration. Building is not activation.

<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/9fcb1b15-89db-404e-b0f3-107801bd9115" />

---

## Description

This repository provides development environment modules using Nix Flakes and Home Manager. The lists below describe the retained full personal profile; the initial `gentleman` profile supplies tools without those configurations. Other modules remain available in the repository.

### 🛠️ Development Tools & Languages

- **Languages**: Classic NVM-managed Node.js, Bun, Cargo/Rust, Go, GCC
- **Package Managers**: pnpm, Cargo, Bun
- **Build Tools**: Nil (Nix LSP), Nixd (Nix language server)
- **Utilities**: jq, bash, fd, ripgrep, coreutils, unzip, bat, yazi

### 🐚 Shell Configurations

- **Fish Shell**: Complete configuration with 400+ command completions
- **Starship**: Cross-shell prompt with custom configuration

### 🖥️ Terminal Emulators

- **Ghostty**: Modern GPU-accelerated terminal with custom themes
- **Herdr**: Terminal workspace and agent multiplexer

### ⚡ Development Environment

- **Neovim**: Fully configured IDE with LazyVim, AI assistants, and 40+ plugins
- **Zed**: Modern code editor with custom themes and settings
- **Git & GitHub CLI**: Pre-configured version control
- **Lazy Git**: Terminal UI for Git operations

### 🤖 AI Integrations

- **Gentle Shell**: Existing separate installation, exposed to Fish by a dedicated integration; the profile does not import agent modules.

### 🔧 System Utilities

- **Television**: Modern file navigator and system monitor
- **Zoxide**: Smart directory jumping
- **Atuin**: Enhanced shell history
- **Carapace**: Universal shell completions
- **FZF**: Fuzzy finder integration

### 🪟 Window Management (macOS)

- **OmniWM** (full profile only; deferred from the initial profile): Apple Silicon, macOS 26+; [migration and login setup](docs/omniwm-migration.md)
- **Yabai + Skhd + SketchyBar** (legacy): kept for recovery, not imported or started by the default flake
- **Nehir / Aerospace**: Alternative window managers (optional)

### 📝 Development Workflow

- **Oil.nvim**: Custom file navigation scripts
- **Custom Scripts**: Productivity-enhancing shell scripts
- **Nerd Fonts**: Iosevka Term for consistent typography
- **Declarative Configuration**: Everything version-controlled and reproducible

The profiles describe intended environments; neither a build nor their presence implies activation.

---

## Features Overview

### 🎯 What You Get

- **Declarative**: Version-controlled macOS profile
- **Toolchain**: Fish, classic NVM, development tools and editors
- **Existing integration**: Gentle Shell remains separately managed

### 🔧 Technical Stack

| Category            | Tools                                     |
| ------------------- | ----------------------------------------- |
| **Package Manager** | Nix with Flakes + Home Manager            |
| **Shell**           | Fish with Starship prompt                  |
| **Terminal**        | Ghostty and Herdr                          |
| **Editor**          | Neovim (LazyVim) + Zed                    |
| **Languages**       | Classic NVM-managed Node.js, Rust, Go, Bun |
| **AI Tools**        | Existing Gentle Shell installation        |
| **Navigation**      | Television, Yazi, Oil.nvim, Zoxide        |
| **Development**     | Git, GitHub CLI, Lazy Git                 |
| **Window Manager**  | OmniWM (current); Yabai + Skhd + SketchyBar (legacy) |

### 📁 Project Structure

This tree includes available upstream modules, not just imports selected by the personal profile.

```
.
├── flake.nix              # Main Nix flake configuration
├── README.md              # This file
├── AGENTS.md              # AI agent instructions
│
├── # ─── Shell Configurations ───
├── fish.nix               # Fish shell configuration
├── fish/                  # Fish completions (400+ commands)
├── nushell.nix            # Nushell configuration
├── nushell/               # Nushell config and env files
├── zsh.nix                # Zsh configuration
├── starship.nix           # Starship prompt configuration
│
├── # ─── Terminal Emulators ───
├── ghostty.nix            # Ghostty terminal configuration
├── ghostty/               # Ghostty config, themes, and shaders
├── wezterm.nix            # WezTerm configuration
├── tmux.nix               # Tmux configuration
├── zellij.nix             # Zellij terminal workspace (optional)
├── zellij/                # Zellij plugins (zjstatus, forgot)
│
├── # ─── Editors ───
├── nvim.nix               # Neovim configuration
├── nvim/                  # Neovim plugins and settings (LazyVim)
├── nvim-oil-minimal/      # Minimal Neovim config for Oil.nvim
├── zed.nix                # Zed editor configuration
├── zed/                   # Zed themes, keymaps, tasks, prompts
│
├── # ─── AI Tools ───
├── claude.nix             # Claude Code CLI configuration
├── claude/                # Claude settings, 35 skills, themes, statusline, output styles
├── opencode.nix           # OpenCode AI configuration
├── opencode/              # OpenCode config, AGENTS.md, 35 skills, themes
├── engram.nix             # Engram persistent memory configuration
├── herdr.nix              # Herdr agent multiplexer configuration
├── gemini.nix             # Gemini CLI configuration (optional)
│
├── # ─── Window Management (macOS) ───
├── omniwm.nix             # OmniWM install check and legacy startup migration
├── nehir.nix              # Nehir config (optional, not imported)
├── nehir/                 # Nehir hotkeys, settings, workspaces (TOML)
├── yabai.nix              # Yabai window manager configuration (legacy, not imported)
├── yabai/                 # Yabai scripts and config
├── skhd.nix               # Skhd hotkey daemon configuration (legacy, not imported)
├── skhd/                  # Skhd keybindings (skhdrc)
├── sketchybar.nix         # SketchyBar status bar configuration (legacy, not imported)
├── sketchybar/            # SketchyBar plugins and config
├── simple-bar.nix         # simple-bar for Übersicht (disabled)
├── simple-bar/            # simple-bar themes (disabled)
├── aerospace/             # Aerospace window manager config (optional)
│
├── # ─── Utilities ───
├── television.nix         # Television file navigator
├── television/            # Television config and channels
├── oil-scripts.nix        # Custom Oil.nvim scripts
├── scripts/               # Custom utility scripts (ocd, oil)
├── raycast.nix            # Raycast scripts configuration
└── raycast/               # Raycast automation scripts
```

---

## 🐧 Linux Users: Important Configuration

The personal flake targets macOS only. The following is historical upstream guidance, not a tested Linux profile; its module list is not the current selection.

**If you're using Linux, you MUST disable macOS-specific modules before running the installation.**

The following modules are **macOS-only** and will fail on Linux:

| Module | Description | Why macOS-only |
|--------|-------------|----------------|
| `omniwm.nix` | OmniWM and legacy startup migration | Requires Apple Silicon and macOS 26+ |
| `yabai.nix`, `skhd.nix`, `sketchybar.nix` | Legacy window-management modules (not imported) | macOS-only |
| `simple-bar.nix` | Status bar widget | Requires Übersicht (macOS app) |
| `raycast.nix` | Automation scripts | Raycast is macOS-only |

### How to Disable macOS Modules

The full profile imports `omniwm.nix`; Linux support requires removing or replacing macOS-specific modules and reviewing the remaining modules for compatibility. The flake does not add the legacy window-manager packages to `home.packages`.

### Additional Linux Changes

**1. Set your username** (around line 20):

```nix
# ─── User Configuration ───
# Change this to your Linux username
username = "YourUser";  # ← Replace with your username
```

**2. Change home directory path** (around line 67):

```nix
# Change from macOS path:
home.homeDirectory = "/Users/${username}";

# To Linux path:
home.homeDirectory = "/home/${username}";
```

**3. Add Linux system support** (around line 17):

```nix
# Change from:
supportedSystems = [ "x86_64-darwin" "aarch64-darwin" ];

# To (add your Linux architecture):
supportedSystems = [ "x86_64-darwin" "aarch64-darwin" "x86_64-linux" "aarch64-linux" ];
```

**4. Add Linux home configuration** (around line 140):

```nix
homeConfigurations = {
  # macOS system configurations
  "gentleman-macos-intel" = mkHomeConfiguration "x86_64-darwin";
  "gentleman-macos-arm" = mkHomeConfiguration "aarch64-darwin";
  
  # Linux system configurations (add these)
  "gentleman-linux" = mkHomeConfiguration "x86_64-linux";
  "gentleman-linux-arm" = mkHomeConfiguration "aarch64-linux";
  
  # Default to Apple Silicon
  "gentleman" = mkHomeConfiguration "aarch64-darwin";
};
```

**5. Run installation with Linux config:**

```bash
home-manager switch --flake .#gentleman-linux
```

### Linux Alternatives

For window management on Linux, consider:
- **i3/Sway** - Popular tiling window managers
- **Hyprland** - Modern Wayland compositor
- **bspwm** - Scriptable tiling window manager
- **Polybar/Waybar** - Status bars (replace simple-bar)

> **Note:** This configuration is primarily optimized for macOS. Linux support is possible but requires manual adjustment of these modules.

---

## 🪟 OmniWM Window Manager (macOS)

The full Home Manager profile uses OmniWM on Apple Silicon with macOS 26 or later; the initial tools-only profile defers it. It preserves an existing app and GUI-managed settings; otherwise activation installs the Homebrew cask. Enable **Start at Login** yourself in OmniWM, then verify it in macOS Login Items. No additional launch agent is created.

See the [migration guide](docs/omniwm-migration.md) for the legacy service cleanup, failure behavior, and tests. Nehir and the old yabai/skhd/SketchyBar modules remain in the repository but are not imported.

---

## 🖥️ SketchyBar Status Bar

> **Legacy** — not imported or started by the default flake. Kept for users who explicitly return to yabai.

This configuration includes a fully customized SketchyBar setup with:

- **Workspace indicators** with Yabai integration
- **System monitors** (CPU, memory, battery)
- **Media controls** and now playing info
- **Custom plugins** for various system information

### SketchyBar Plugins

| Plugin | Description |
|--------|-------------|
| `spaces.sh` | Workspace/space indicators with window counts |
| `front_app.sh` | Currently focused application |
| `media.sh` | Now playing media info |
| `battery.sh` | Battery status and percentage |
| `wifi.sh` | Network connection status |
| `clock.sh` | Date and time display |

### Starting SketchyBar

The default flake does not start SketchyBar. If you deliberately opt back into the legacy setup, these commands control it:

```bash
# Start
brew services start sketchybar

# Restart
brew services restart sketchybar

# Stop
brew services stop sketchybar
```

---

## ⚡ Raycast Scripts

These upstream scripts and `raycast.nix` are not imported by the personal profile.

Custom Raycast automation scripts for display and system management:

| Script | Description |
|--------|-------------|
| `set-4k.sh` | Set LG TV to 4K resolution with multi-monitor arrangement |
| `set-1080p.sh` | Set LG TV to 1080p resolution with multi-monitor arrangement |
| `reset-display-placement.sh` | Auto-detect resolution and reset display arrangement |
| `restart-sketchybar.sh` | Kill and restart SketchyBar |

### Setup

1. Open Raycast Settings → Extensions → Script Commands
2. Add `~/Raycast Scripts/` as a script directory
3. Scripts will be available in Raycast search

### Requirements

- [displayplacer](https://github.com/jakehilborn/displayplacer): `brew install displayplacer`

> **Note:** Display scripts use hardcoded monitor IDs. Run `displayplacer list` to get your monitor IDs and update the scripts accordingly.

---

## Installation Steps (for macOS)

The following upstream instructions are reference only. Installing Nix is a separate setup step; do not run `home-manager switch` for this migration without a separate activation decision and review of generated targets and backups. The full profile additionally requires destructive-copy and service-migration review.

### 1. Install the Nix Package Manager

```bash
sh <(curl -L https://nixos.org/nix/install)
```

### 2. Configure Nix to Use Extra Experimental Features

To enable the experimental features for flakes and the new `nix-command` (needed for our declarative setup), create/edit the configuration file:

```bash
# For daemon installation (default on macOS)
# The file may not exist, create it if needed
sudo mkdir -p /etc/nix
sudo nano /etc/nix/nix.conf
# Or: sudo vi /etc/nix/nix.conf
```

Add:

```
extra-experimental-features = flakes nix-command
build-users-group = nixbld
```

_(This is necessary because support for flakes and the new Nix command is still experimental, but it allows us to have a fully declarative and reproducible configuration.)_

### 3. Configure Your Username

The flake has Intel and Apple Silicon full targets, but their OmniWM module requires Apple Silicon and macOS 26+. Disable or replace that module before activating an Intel configuration.

The `username` variable at the top of `flake.nix` is already set to `gagzu`. For a different user, change it there:

```nix
# ─── User Configuration ───
# Change this to your macOS username
username = "YourUser";  # ← Replace with your username
```

This single variable is used for both `home.username` and `home.homeDirectory`, so you only need to change it in one place.

### 4. Install Terminal Emulators (Optional)

The full personal profile selects Ghostty configuration; the initial profile does not. WezTerm remains available as an upstream module but is not selected:

- **Ghostty** (Recommended): <https://ghostty.org/download>
  - Reload config with **Shift + Cmd + ,**
  - Modern GPU-accelerated with custom themes
  - Optimized for performance
  - **50+ custom shaders included** (CRT effects, cursor trails, matrix, etc.)

- **WezTerm**: <https://wezterm.org/installation.html>
  - Feature-rich with Lua configuration
  - Cross-platform compatibility
  - Advanced customization options

#### Ghostty Shaders

The configuration includes 50+ GLSL shaders for visual effects:

| Category | Examples |
|----------|----------|
| **CRT Effects** | `crt.glsl`, `bettercrt.glsl`, `retro-terminal.glsl` |
| **Cursor Trails** | `cursor_blaze.glsl`, `cursor_smear.glsl`, `cursor_frozen.glsl` |
| **Backgrounds** | `starfield.glsl`, `matrix-hallway.glsl`, `galaxy.glsl` |
| **Effects** | `bloom.glsl`, `glitchy.glsl`, `underwater.glsl` |

To enable a shader, edit `~/.config/ghostty/config` and add:
```
custom-shader = ~/.config/ghostty/shaders/cursor_smear_gentleman.glsl
```

### 5. Window Management Options

> **Full profile: OmniWM; initial profile: deferred.** See [OmniWM Window Manager](#-omniwm-window-manager-macos) above.
> The Yabai/Skhd options below are legacy and no longer imported by `flake.nix`.

#### Option A: Yabai + Skhd (legacy)

The retained legacy modules can be re-imported explicitly, which also restores their startup hooks. They provide:

- **Yabai**: Tiling window manager with BSP layout
- **Skhd**: Hotkey daemon for keyboard shortcuts
- **SketchyBar**: Status bar with workspace indicators

**Key bindings (configured in `skhd/skhdrc`):**

| Shortcut | Action |
|----------|--------|
| `alt + h/j/k/l` | Focus window (vim-style) |
| `shift + alt + h/j/k/l` | Move window |
| `alt + 1-9` | Switch to space |
| `shift + alt + 1-9` | Move window to space |
| `alt + f` | Toggle fullscreen |
| `alt + t` | Toggle float |

> **Note:** Yabai requires accessibility permissions and SIP configuration. See `yabai/README.md` for details.

#### Option B: Aerospace (Alternative)

For a simpler setup without SIP changes, copy the Aerospace configuration:

```bash
cp ./aerospace/.aerospace.toml ~/
```

Aerospace provides:

- Automatic window tiling
- Workspace management
- Keyboard-driven navigation
- macOS-native integration (no SIP changes needed)

### 6. Install Home Manager

Before running the flake configuration, you need to set up Home Manager:

```bash
# Add home-manager channel
nix-channel --add https://github.com/nix-community/home-manager/archive/master.tar.gz home-manager

# Update channels
nix-channel --update

# Install home-manager
nix-shell '<home-manager>' -A install
```

### 7. Run the Installation

These commands are reference examples, not authorization to activate. After a separate review and decision, run the applicable command from inside the repository. `gentleman` selects the initial tools-only profile; `gentleman-full` selects the full Apple Silicon configuration.

**⚠️ Important:** You must be in the root of this project directory for the command to work, as it uses `.` to find the `flake.nix` file.

**For Apple Silicon with macOS 26 or later:**

```bash
home-manager switch --flake .#gentleman
```

**Opt in to the personal Apple Silicon setup, including the Neovim bootstrap:**

This guided Home Manager setup is separate from the standalone Fish bundle installer `scripts/setup-gentle-gagzu-fish.sh`; it does not install the Fish tree. If earlier `gentle-gagzu` generations left managed Fish links behind, run `scripts/setup-gentle-gagzu-fish.sh --backup-and-install` first, as described above.

For guided setup when `~/.config/nvim` may already exist, run the checkout script (it resolves the checkout and passes an absolute flake reference even when called from another directory):

```bash
./scripts/setup-gentle-gagzu.sh
```

- If `~/.config/nvim` is missing, the script runs `home-manager switch --flake .#gentle-gagzu` without prompting.
- If the path exists—including a symlink, even a dangling one—the script requires an interactive terminal and offers:
  1. **Back up and install:** creates a new private (`0700`) `~/.config/nvim-backup.<suffix>` directory under `~/.config`, prints the destination, moves the existing entry itself into it as `nvim`, and only then runs `home-manager switch --flake .#gentle-gagzu`. It never replaces or nests an existing backup and never deletes the old entry.
  2. **Preserve and continue:** leaves `~/.config/nvim` untouched and runs Home Manager, whose Neovim bootstrap skips the existing path.
  3. **Cancel (default):** makes no changes. A blank line or EOF also cancels; any other input is rejected without changes.
- With an existing path and no interactive terminal, the script stops with guidance instead of proceeding. It also stops before any move if `home-manager` is not on `PATH`. If activation fails, the script prints the backup path and exits with the command's status; it does not restore or overwrite anything automatically.

The direct command remains unchanged and never prompts for a backup:

```bash
home-manager switch --flake .#gentle-gagzu
```

On activation, `gentle-gagzu` copies the tracked `nvim/` tree into `~/.config/nvim` only if that path is missing. The copy is writable, including `lazy-lock.json` and `lazyvim.json`. Any existing path—even an empty directory, regular file, or dangling symlink—is preserved and reported as skipped. Later activations do not update an existing copy or automatically reprovision it with repository changes. A dry run only reports what would happen.

**Manual recovery after a failed guided activation:** keep the exact backup path printed by the script; it is `<backup>/nvim`.

1. Inspect the failure and confirm whether activation created a new `~/.config/nvim` entry.
2. If it did, move that new entry to a separate fresh path first. Do not reuse an existing path or overwrite anything.
3. Restore the backup only when `~/.config/nvim` is absent, including a dangling symlink. Do not automatically overwrite it.

**Alternative: Specific system configurations:**

- **Apple Silicon Macs (M1/M2/M3/M4)**:
  ```bash
  home-manager switch --flake .#gentleman-macos-arm
  ```

- **Intel Macs**: the `gentleman-macos-intel` target requires disabling or replacing `omniwm.nix` before activation; OmniWM rejects Intel before the Home Manager write boundary.

_(Switching writes Home Manager profile links and generated targets. The full profile additionally applies configuration and service actions; review its effects separately.)_

### 8. Verify Installation

**PATH is configured automatically on macOS!**

### 9. Default Shell

The initial profile supplies Fish without configuring it. The following upstream command changes the login shell; do not run it as part of the pending migration.

**Fish (Recommended):**

```bash
shellPath="$HOME/.local/state/nix/profiles/home-manager/home-path/bin/fish" && sudo sh -c "grep -Fxq '$shellPath' /etc/shells || echo '$shellPath' >> /etc/shells" && sudo chsh -s "$shellPath" "$USER"
```

---

## Configuration Details

### 🔧 How It Works

- **Declarative Setup**: All configurations are defined in Nix modules
- **Automatic Deployment**: Files are copied to correct macOS locations
- **Dependency Management**: All tools and dependencies installed automatically
- **Version Pinning**: Reproducible builds with locked versions
- **System Integration**: Proper PATH configuration and shell integration

### 📍 File Locations

On eventual full-profile activation, selected configurations target locations including:

| Tool              | Location                                 |
| ----------------- | ---------------------------------------- |
| **Fish**          | `~/.config/fish/`                        |
| **Ghostty**       | `~/.config/ghostty/`                     |
| **Neovim**        | `~/.config/nvim/`                        |
| **Zed**           | `~/Library/Application Support/Zed/`     |
| **Starship**      | `~/.config/starship.toml`                |
| **Television**    | `~/.config/television/`                  |
| **OmniWM**        | `~/.config/omniwm/` (managed by the app) |

### 🚀 Performance Features

- **Shell Completions**: 400+ Fish completions for better productivity
- **Smart History**: Atuin for enhanced command history across shells
- **Fuzzy Finding**: FZF integration for quick file/command finding
- **Directory Navigation**: Zoxide for intelligent directory jumping
- **File Management**: Yazi and Television for modern file browsing
- **Git Workflow**: Lazy Git for streamlined version control

### 🤖 AI Development Features

Gentle Shell is separately managed. Claude Code, OpenCode and Engram modules below are upstream references, not imports in the personal profile.

### 🎨 Theming & Customization

- **Consistent Themes**: Catppuccin and custom themes across all tools
- **Nerd Font Support**: Iosevka Term for perfect icon rendering
- **GPU Acceleration**: Modern terminals with hardware acceleration
- **Custom Key Bindings**: Vim-like navigation across all tools

## Troubleshooting

### Common Issues

**Command not found after installation:**

```bash
hash -r  # Refresh command cache
source ~/.zshrc  # or ~/.bashrc
```

**`nix: command not found` when running home-manager:**

This happens when the Nix binaries aren't in your PATH. Source the Nix daemon profile first:

```bash
# Source Nix profile
source /nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh

# Then run home-manager
home-manager switch --flake .#gentleman
```

**`Permission denied` when copying configs (sketchybar, nvim, etc):**

Some config files may be set as read-only. Fix permissions before running home-manager:

```bash
# For sketchybar:
chmod -R u+w ~/.config/sketchybar/

# For nvim:
chmod -R u+w ~/.config/nvim/

# Then re-run home-manager
home-manager switch --flake .#gentleman
```

**Nix installation issues:**

- Ensure `/etc/nix/nix.conf` has experimental features enabled
- Restart terminal after Nix installation
- Check that you're in the project directory when running commands

**Terminal not picking up themes:**

- For Ghostty: Use **Shift + Cmd + ,** to reload config
- For WezTerm: Restart the terminal
- Verify config files are in correct locations

### Customization

**Adding your own configurations:**

1. Edit the relevant `.nix` files
2. Run the installation command again
3. Changes are applied automatically

**Managing versions:**

- Update `flake.lock` with: `nix flake update`
- Pin specific package versions in the flake

**Enabling Optional Configurations:**

The following upstream examples are not the personal profile. Do not activate changes until the pending review and validation are complete.

Some upstream configurations can be added explicitly:

1. **Zellij Terminal Workspace:**
   Zellij is not imported by the personal profile. Adding it requires an explicit module-selection change and separate review.
   
   Features:
   - Modern terminal multiplexer alternative to tmux
   - Vim-like keybindings with custom themes
   - Plugin system with status bar and session management
   - Custom layouts and workspace management

2. **Gemini CLI Integration:**
   ```bash
   # Edit flake.nix and add Gemini module
   # Add './gemini.nix' to the modules list in flake.nix
   
   # Re-run the installation
   nix run github:nix-community/home-manager -- switch --flake .#gentleman-macos-arm -b backup
   ```
   
   Features:
   - Google's AI assistant CLI tool
   - Integrated via Bun package manager
   - Direct access with `gemini` command
   - Perfect for AI-powered development workflows

## 🤖 Claude Code CLI Configuration

The repository retains this upstream Claude Code setup, but `claude.nix` is not imported by the personal profile.

### Claude Code Features

| Feature | Description |
|---------|-------------|
| **CLAUDE.md** | Custom system instructions and Gentleman persona |
| **Skills** | 35 skills covering SDD workflow, frameworks, testing, and project patterns |
| **Output Styles** | Custom response formatting (Gentleman style) |
| **Themes** | Custom TweakCC theme for terminal |
| **Statusline** | Custom status bar script |
| **MCP Servers** | context7 (docs), engram (memory), notion (knowledge) |

### Included Skills

Both Claude Code and OpenCode share the **exact same 35 skills**, organized by category:

**SDD Skills (9)** — Spec-Driven Development workflow:

| Skill | Description |
|-------|-------------|
| `sdd-init` | Initialize SDD context in any project |
| `sdd-explore` | Explore and investigate ideas before committing |
| `sdd-propose` | Create a change proposal with intent and scope |
| `sdd-spec` | Write specifications with requirements and scenarios |
| `sdd-design` | Create technical design document |
| `sdd-tasks` | Break down a change into implementation tasks |
| `sdd-apply` | Implement tasks following specs and design |
| `sdd-verify` | Validate implementation matches specs |
| `sdd-archive` | Sync delta specs and archive completed changes |

**Framework Skills (10)**:

| Skill | Trigger |
|-------|---------|
| `react-19` | React components, hooks, JSX (React Compiler) |
| `nextjs-15` | App Router, Server Components, Server Actions |
| `typescript` | Types, interfaces, generics (strict mode) |
| `tailwind-4` | Tailwind CSS 4 styling patterns |
| `zod-4` | Zod 4 schema validation |
| `zustand-5` | Zustand 5 state management |
| `ai-sdk-5` | Vercel AI SDK 5 chat features |
| `django-drf` | Django REST Framework ViewSets, Serializers |
| `dotnet` | .NET 9 / ASP.NET Core Minimal APIs |
| `scope-rule-architect-angular` | Angular 20+ Scope Rule architecture |

**Testing Skills (3)**:

| Skill | Trigger |
|-------|---------|
| `playwright` | E2E tests, Page Objects, selectors |
| `pytest` | Python tests, fixtures, mocking |
| `go-testing` | Go tests, Bubbletea TUI testing |

**Workflow Skills (5)**:

| Skill | Trigger |
|-------|---------|
| `skill-creator` | Creating new AI agent skills |
| `skill-registry` | Update skill registry for project |
| `pr-review` | Review GitHub PRs and issues |
| `technical-review` | Review candidate submissions |
| `homebrew-release` | Release workflow for Gentleman-Programming projects |

**Project Skills (7)** — Gentleman.Dots specific:

| Skill | Trigger |
|-------|---------|
| `gentleman-bubbletea` | Bubbletea TUI patterns in installer |
| `gentleman-installer` | Installation step patterns |
| `gentleman-system` | System detection and command execution |
| `gentleman-trainer` | Vim Trainer RPG system patterns |
| `gentleman-e2e` | Docker-based E2E testing |
| `jira-epic` | Create Jira epics (Prowler standard format) |
| `jira-task` | Create Jira tasks (Prowler standard format) |

**Creative (1)**:

| Skill | Trigger |
|-------|---------|
| `stream-deck` | Slide-deck presentations for streams and courses |

### OpenCode Configuration

OpenCode shares all 35 skills with Claude Code and additionally includes:

- **12 agents** defined in `opencode.json`:
  - `gentleman` — primary coding agent with Gentleman persona (primary)
  - `sdd-orchestrator` — SDD orchestration with delegation-only behavior (primary)
  - `dangerous-gentleman` — all permissions enabled, for complex automation
  - 9 hidden SDD sub-agents, each using a different model:
    - `sdd-apply` → claude-sonnet-4-6
    - `sdd-archive` → gpt-5.4
    - `sdd-design` → claude-opus-4-6
    - `sdd-explore` → claude-sonnet-4-6
    - `sdd-init` → claude-opus-4-6
    - `sdd-propose` → gemini-3.1-pro-preview
    - `sdd-spec` → gemini-3.1-pro-preview
    - `sdd-tasks` → gemini-3.1-pro-preview
    - `sdd-verify` → gpt-5.4
- **AGENTS.md** — project-level agent instructions referenced by all agents via `{file:./AGENTS.md}`
- **MCP Servers**: context7 (documentation), engram (persistent memory), notion (knowledge management)

---

## AI Configuration for Neovim

This upstream reference describes available plugin configurations, not agent modules selected by the personal flake. Gemini is disabled in the personal Neovim configuration. This configuration includes support for the following AI tools:

- **Avante.nvim** - AI-powered coding assistant
- **CopilotChat.nvim** - GitHub Copilot chat interface
- **OpenCode.nvim** - OpenCode AI integration
- **CodeCompanion.nvim** - Multi-AI provider support
- **Claude Code.nvim** - Claude AI integration *(enabled by default)*
- **Gemini.nvim** - Google Gemini integration

### How to Switch AI Plugins

**Claude Code is already enabled by default.** To switch to a different AI assistant:

1. **Navigate to the disabled plugins file:**
   ```bash
   nvim ~/.config/nvim/lua/plugins/disabled.lua
   ```

2. **Disable Claude Code** by changing `enabled = true` to `enabled = false`:
   ```lua
   {
     "greggh/claude-code.nvim",
     enabled = false,  -- Disable Claude Code
   },
   ```

3. **Enable your preferred AI assistant** by changing `enabled = false` to `enabled = true`:

   ```lua
   {
     "yetone/avante.nvim",
     enabled = true,  -- Change to true to enable
   },
   ```

4. **Save the file** and restart Neovim.

### Important Notes

- **Only enable ONE AI plugin at a time** to avoid conflicts and keybinding issues
- **Required CLI tools** are not installed by the personal flake's excluded agent modules; review any upstream installer separately.
- **API keys may be required** for some services - check each plugin's documentation
- **Node.js 18+** is required for most AI plugins; the personal profile uses classic NVM rather than installing Node through Nix.

### Switching Between AI Assistants

To switch from one AI assistant to another:

1. Set your current AI plugin to `enabled = false`
2. Set your desired AI plugin to `enabled = true`
3. Restart Neovim

### Recommended AI Assistants

- **For beginners:** Start with **CodeCompanion.nvim** - supports multiple AI providers
- **For Claude users:** Use **Claude Code.nvim** with the Claude Code CLI
- **For GitHub Copilot users:** Use **CopilotChat.nvim**
- **For Google Gemini users:** Use **Gemini.nvim** with the Gemini CLI

### OpenCode Configuration

> **Why Claude Code is the default:** In January 2026, Anthropic restricted their OAuth tokens to only work with the official Claude Code CLI. Third-party tools like OpenCode, Crush, etc. were blocked from using Claude Max/Pro subscriptions.

**Recommended: Use OpenCode with API Key**

The safest way to use OpenCode is with an Anthropic API key:

```json
{
  "provider": "anthropic",
  "model": "anthropic/claude-sonnet-4-20250514"
}
```

Then set your API key:
```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

**Location:** `~/.config/opencode/opencode.json`

### OpenCode SDD Orchestrator (Agent Teams)

This setup also includes an `sdd-orchestrator` agent with the same Gentleman personality as `gentleman`, plus delegate-only SDD orchestration behavior.

Recommended usage flow:

1. Start OpenCode in your project:

   ```bash
   opencode .
   ```

2. Open the agent picker (`Tab`) and select `sdd-orchestrator`

3. Run SDD commands:

   ```text
   /sdd:init
   /sdd:new <change-name>
   /sdd:continue
   ```

4. Switch back to `gentleman` (Tab) for day-to-day coding.

Artifact store recommendation:
- Use `artifact_store.mode: engram` (recommended) - https://github.com/gentleman-programming/engram
- `auto` fallback order: user-requested files -> engram -> existing openspec -> none

---

<details>
<summary>⚠️ <strong>RISKY ALTERNATIVE: opencode-anthropic-auth plugin</strong> (click to expand)</summary>

There's a community plugin (`opencode-anthropic-auth`) that enables OAuth authentication with Claude Max/Pro subscriptions. **However, this violates Anthropic's Terms of Service and can result in account suspension.**

**What the plugin does:**
- Spoofs the Claude Code CLI's OAuth client ID
- Fakes the user-agent to impersonate Claude Code
- Replaces "OpenCode" strings to evade server detection

**From Anthropic's Usage Policy:**
> "Do Not Abuse our Platform: Intentionally bypass capabilities, restrictions, or guardrails established within our products without prior authorization from Anthropic"

**Risks:**
- 🚫 **Account ban** - Your Claude account can be suspended
- ⚠️ You can request an unban via X/Twitter, but it's not guaranteed
- 🔄 Anthropic could block this workaround at any time

**If you still want to use it (at your own risk):**

```json
{
  "plugin": ["opencode-anthropic-auth"],
  "model": "anthropic/claude-sonnet-4-20250514"
}
```

**We do NOT recommend this approach.** Use Claude Code CLI or OpenCode with an API key instead.

</details>

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Test your changes thoroughly
4. Submit a pull request

For questions or issues, open a GitHub issue.

---

## Contributors

Thanks to everyone who has contributed to Gentleman.Dots!

[![Contributors](https://contrib.rocks/image?repo=Gentleman-Programming/Gentleman.Dots)](https://github.com/Gentleman-Programming/Gentleman.Dots/graphs/contributors)

---

**Happy coding!** 🚀

— Gentleman Programming
