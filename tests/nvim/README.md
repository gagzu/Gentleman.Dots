# Neovim configuration checks

Run from the repository root:

```sh
nvim --headless -u NONE -i NONE -l tests/nvim/lazy-extras.test.lua
```

To additionally check every declared LazyVim import against an existing installation:

```sh
LAZYVIM_ROOT="$HOME/.local/share/nvim/lazy/LazyVim" \
  nvim --headless -u NONE -i NONE -l tests/nvim/lazy-extras.test.lua
```

The fixture captures the configuration passed to `lazy.setup`; it does not bootstrap, install, update or execute plugins. It checks the separate TypeScript and Biome extras and preserves the existing Prettier, ESLint and plugin imports. An optional first argument selects a different `lua/config/lazy.lua` file.

These checks do not prove interactive startup, formatter selection, LSP completion, diagnostics or clipboard operation. Those require separate functional verification before the v1 task is complete. Do not apply `nvim.nix` over an existing configuration: its current activation removes that directory before copying.
