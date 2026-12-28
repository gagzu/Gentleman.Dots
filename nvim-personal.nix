{ lib, pkgs, ... }:
let
  coreutils = "${pkgs.coreutils}/bin";
in
{
  home.activation.provisionPersonalNvim = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    (
      target="$HOME/.config/nvim"
      if [[ -e "$target" || -L "$target" ]]; then
        echo 'Skipping Neovim bootstrap: ~/.config/nvim already exists.'
      elif [[ -v DRY_RUN ]]; then
        echo 'Would bootstrap Neovim configuration at ~/.config/nvim.'
      else
        ${coreutils}/mkdir -p -- "$HOME/.config"
        stage="$(${coreutils}/mktemp -d -- "$HOME/.config/.nvim-bootstrap.XXXXXXXX")"
        # A failed copy can leave directories with read-only store permissions.
        trap '${coreutils}/chmod -R u+w -- "$stage"; ${coreutils}/rm -rf -- "$stage"' EXIT
        ${coreutils}/cp -R -- ${./nvim} "$stage/nvim"
        ${coreutils}/chmod -R u+w -- "$stage/nvim"

        # A destination that appeared since the check must not be replaced or entered.
        ${coreutils}/mv --update=none --no-target-directory -- "$stage/nvim" "$target"
        if [[ -d "$stage/nvim" ]]; then
          echo 'Skipping Neovim bootstrap: ~/.config/nvim already exists.'
        else
          echo 'Bootstrapped Neovim configuration at ~/.config/nvim.'
        fi
      fi
    )
  '';
}
