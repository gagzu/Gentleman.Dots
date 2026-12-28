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

## Obsidian picker compatibility

Run `tests/nvim/obsidian-picker.test.lua` with `OBSIDIAN_ROOT`, `SNACKS_ROOT` and `PLENARY_ROOT` pointing to existing installed plugin directories, using `nvim --headless -u NONE -i NONE -l` and a temporary HOME/XDG environment. An optional first argument selects the Obsidian configuration file. This resolves the actual installed picker, verifies preserved options, and checks that the normal-mode `<leader>oq` mapping matches the registered `:Obsidian quick_switch` subcommand via command-line completion. It does not initialize Obsidian, execute Quick Switch, open a vault or install plugins. The configuration defers picker selection until the installed plugin is loaded, using its `Picker.snacks` enum rather than assuming a literal name across versions.

## Native toolchain smoke check

`toolchain-smoke.lua` checks real vtsls attachment, string-method completion, TypeScript diagnostic 2322 and exact Prettier output. It does not initialize LazyVim or modify the system clipboard. Run only against a disposable project with local TypeScript, `@vtsls/language-server` and Prettier packages. The observed fixture used versions 5.9.3, 0.3.0 and 3.10.1 respectively.

Create `lsp-smoke.ts` in that project with these deliberately invalid contents:

```typescript
export const broken: string = 123;
const label = "hello";
label.
```

Run from this repository, with HOME/XDG directories isolated and classic Node on PATH:

```sh
nvim --headless -u NONE -i NONE -l tests/nvim/toolchain-smoke.lua /absolute/path/to/disposable-project
```

The import-capture check does not prove interactive behavior. The native smoke check proves LSP/tool components, but not full LazyVim startup, Conform formatter selection or system clipboard operation; those remain separate acceptance steps before the v1 task is complete. Do not apply `nvim.nix` over an existing configuration: its current activation removes that directory before copying.
