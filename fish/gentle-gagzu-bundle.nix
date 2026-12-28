{
  pkgs ? import <nixpkgs> { },
}:

let
  upstream = pkgs.fetchFromGitHub {
    owner = "Gentleman-Programming";
    repo = "Gentleman.Dots";
    rev = "e400c608c643823d7236132852d424ee928aaf04";
    hash = "sha256-lyC813jucTBN5pkwCun8czb7qh90GFy7DMq1EM+kfNo=";
  };
  upstreamFish = "${upstream}/GentlemanFish/fish";
in
pkgs.runCommand "gentle-gagzu-fish-bundle" { } ''
  mkdir -p $out/completions $out/conf.d $out/functions $out/themes $out/vendor

  install -m 0644 ${./gentle-gagzu-bundle/config.fish} $out/config.fish
  printf '\n' >> $out/config.fish
  cat ${./gentle-gagzu-bundle/conf.d/gentle-gagzu-theme.fish} >> $out/config.fish
  install -m 0644 ${./gentle-gagzu-bundle/fish_plugins} $out/fish_plugins
  install -m 0644 ${./gentle-gagzu-bundle/fish_variables} $out/fish_variables

  install -m 0644 ${upstreamFish}/completions/bun.fish $out/completions/bun.fish
  install -m 0644 ${upstreamFish}/completions/fisher.fish $out/completions/fisher.fish
  install -m 0644 ${upstreamFish}/completions/pj.fish $out/completions/pj.fish

  install -m 0644 ${./gentle-gagzu-bundle/conf.d/gentle-gagzu-theme.fish} $out/conf.d/gentle-gagzu-theme.fish
  install -m 0644 ${./conf.d/gentle-shell.fish} $out/conf.d/gentle-shell.fish
  install -m 0644 ${./conf.d/zz-classic-nvm.fish} $out/conf.d/zz-classic-nvm.fish
  install -m 0644 ${./conf.d/zz-gentle-gagzu-fzfbat.fish} $out/conf.d/zz-gentle-gagzu-fzfbat.fish
  install -m 0644 ${./conf.d/zz-gentle-gagzu-fzfnvim.fish} $out/conf.d/zz-gentle-gagzu-fzfnvim.fish
  install -m 0644 ${./conf.d/zz-gentle-gagzu-path.fish} $out/conf.d/zz-gentle-gagzu-path.fish
  install -m 0644 ${./conf.d/zzzz-path-dedup.fish} $out/conf.d/zzzz-path-dedup.fish

  install -m 0644 ${./functions/__bass.py} $out/functions/__bass.py
  install -m 0644 ${./functions/bass.fish} $out/functions/bass.fish
  install -m 0644 ${./gentle-gagzu-bundle/functions/btd.fish} $out/functions/btd.fish
  install -m 0644 ${./gentle-gagzu-bundle/functions/gs.fish} $out/functions/gs.fish
  install -m 0644 ${./gentle-gagzu-bundle/functions/gs-ai.fish} $out/functions/gs-ai.fish
  install -m 0644 ${./gentle-gagzu-bundle/functions/ll.fish} $out/functions/ll.fish
  install -m 0644 ${upstreamFish}/functions/fish_user_key_bindings.fish $out/functions/fish_user_key_bindings.fish
  install -m 0644 ${upstreamFish}/functions/fisher.fish $out/functions/fisher.fish
  install -m 0644 ${upstreamFish}/functions/pj.fish $out/functions/pj.fish
  install -m 0644 ${upstreamFish}/functions/tmux.fish $out/functions/tmux.fish

  install -m 0644 ${upstreamFish}/themes/Everforest.theme $out/themes/Everforest.theme
  install -m 0644 ${upstreamFish}/themes/Kagawa.theme $out/themes/Kagawa.theme
  install -m 0644 ${upstreamFish}/themes/Kanagawa.theme $out/themes/Kanagawa.theme

  install -m 0644 ${./vendor/bass-LICENSE} $out/vendor/bass-LICENSE
  install -m 0644 ${./vendor/bass-provenance.md} $out/vendor/bass-provenance.md
  install -m 0644 ${./gentle-gagzu-bundle/upstream-provenance.md} $out/vendor/upstream-provenance.md
''
