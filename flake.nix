{
  description = "Gentleman: Single config for all systems in one go";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    nixpkgs-unstable.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    home-manager = {
      url = "github:nix-community/home-manager";  # Home Manager repository
      inputs.nixpkgs.follows = "nixpkgs";  # Follow nixpkgs input
    };
    flake-utils.url = "github:numtide/flake-utils";  # Flake utilities
  };

  outputs = { nixpkgs, nixpkgs-unstable, home-manager, flake-utils, ... }:
    let
      # Support macOS systems only
      supportedSystems = [ "x86_64-darwin" "aarch64-darwin" ];
      
      # ─── User Configuration ───
      # Change this to your macOS username
      username = "gagzu";

      # Function to create home configuration for a specific system
      mkHomeConfiguration = system: full: extraModules:
        let
          pkgs = import nixpkgs {
            inherit system;
            config.allowUnfree = true;
          };
          
          unstablePkgs = import nixpkgs-unstable {
            inherit system;
            config.allowUnfree = true;
          };
        in
        home-manager.lib.homeManagerConfiguration {
          inherit pkgs;
          
          # Pass extraSpecialArgs to make unstablePkgs available in modules
          extraSpecialArgs = {
            inherit unstablePkgs;
          };
          
          modules = (if full then [
            ./ghostty.nix  # Ghostty configuration
            ./zed.nix  # Zed configuration
            ./television.nix  # Television configuration
            ./fish.nix  # Fish shell configuration
            ./starship.nix  # Starship prompt configuration
            ./nvim.nix  # Neovim configuration
            ./oil-scripts.nix  # Oil.nvim scripts configuration
            ./herdr.nix  # Herdr agent multiplexer configuration
            ./omniwm.nix  # OmniWM window manager; legacy modules remain available for recovery
          ] else []) ++ [
            {
              # Personal data
              home.username = username;
              home.homeDirectory = "/Users/${username}";  # macOS home directory
              home.stateVersion = "24.11";  # State version

              # Base packages that should be available everywhere
              home.packages = with pkgs; [
                # ─── Terminals and utilities ───
                fish

                # ─── Window management (macOS) ───
                # OmniWM is installed via its Homebrew cask only when missing.

                # ─── Development tools ───
                carapace
                zoxide
                atuin
                jq
                bash
                starship
                fzf
                unstablePkgs.pnpm
                bun
                cargo
                go
                nil
                unstablePkgs.nixd
                unstablePkgs.neovim
                tree-sitter

                # ─── Compilers and system utilities ───
                gcc
                fd
                ripgrep
                coreutils
                unzip
                bat
                lazygit
                yazi
                television

                # ─── Nerd Fonts ───
                nerd-fonts.iosevka-term
              ] ++ (if full then [] else [ pkgs.python3 pkgs.git pkgs.gh ]);

              # Only the full profile manages program configuration.
              programs.neovim.enable = false;
              programs.fish.enable = full;
              programs.starship.enable = false;
              programs.zsh.enable = false;
              programs.git.enable = full;
              programs.gh.enable = full;
              programs.home-manager.enable = full;

              # NOTE: home.sessionVariables removed - it generates a recursive .zshenv bug
              # XDG_CONFIG_HOME is set in shell configs instead

              # Allow unfree packages
              nixpkgs.config.allowUnfree = true;
            }
          ] ++ extraModules;
        };
    in
    {
      # Home Manager configurations for each system
      homeConfigurations = {
        # Architecture-specific outputs retain the full configuration.
        "gentleman-macos-intel" = mkHomeConfiguration "x86_64-darwin" true [];
        "gentleman-macos-arm" = mkHomeConfiguration "aarch64-darwin" true [];
        "gentleman-full" = mkHomeConfiguration "aarch64-darwin" true [];

        # Initial Apple Silicon profile: packages only, no configuration modules.
        "gentleman" = mkHomeConfiguration "aarch64-darwin" false [];

        # Adopt the personal setup one reviewed configuration at a time.
        "gentle-gagzu" = mkHomeConfiguration "aarch64-darwin" false [
          ./nvim-personal.nix
          ({ lib, ... }: {
            # The Fish tree is installed by scripts/setup-gentle-gagzu-fish.sh,
            # not through per-file home.file links. Fail closed before
            # cleanOldGen can remove links owned by older personal generations.
            home.activation.gentleGagzuFishLegacyLinks =
              lib.hm.dag.entryBefore [ "writeBoundary" ] ''
                legacy_links=(
                  ".config/fish/conf.d/zz-gentle-gagzu-fzfbat.fish"
                  ".config/fish/conf.d/zz-gentle-gagzu-fzfnvim.fish"
                  ".config/fish/conf.d/zz-gentle-gagzu-path.fish"
                  ".config/fish/conf.d/zzzz-path-dedup.fish"
                )
                is_legacy_managed_link() {
                  [[ -L "$1" ]] && [[ "$(readlink "$1" || true)" == /nix/store/*-home-manager-files/* ]]
                }
                has_legacy=0
                for relative in "''${legacy_links[@]}"; do
                  if is_legacy_managed_link "$HOME/$relative"; then
                    has_legacy=1
                  fi
                done
                if (( has_legacy )); then
                  printf 'error: refusing Home Manager activation: legacy gentle-gagzu Fish links would be removed by cleanOldGen:\n' >&2
                  for relative in "''${legacy_links[@]}"; do
                    if is_legacy_managed_link "$HOME/$relative"; then
                      printf '  %s\n' "$relative" >&2
                    fi
                  done
                  printf 'Run scripts/setup-gentle-gagzu-fish.sh --backup-and-install before switching.\n' >&2
                  exit 1
                fi
              '';
          })
        ];
      };

      packages = nixpkgs.lib.genAttrs supportedSystems (system:
        let
          pkgs = import nixpkgs {
            inherit system;
            config.allowUnfree = true;
          };
        in
        {
          gentle-gagzu-fish-bundle = import ./fish/gentle-gagzu-bundle.nix { inherit pkgs; };
        });
    };
}
