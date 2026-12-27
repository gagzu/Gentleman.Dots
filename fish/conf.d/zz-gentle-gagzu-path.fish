# Keep the personal interactive search order ahead of inherited entries.
if status is-interactive
    set -gx PATH \
        $HOME/.cargo/bin \
        $HOME/.local/bin \
        $HOME/.opencode/bin \
        $HOME/.volta/bin \
        $HOME/.bun/bin \
        $HOME/.nix-profile/bin \
        /nix/var/nix/profiles/default/bin \
        /usr/local/bin \
        $PATH
end
