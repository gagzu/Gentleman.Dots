-- Run: LAZYVIM_ROOT=/path/to/LazyVim nvim --headless -u NONE -i NONE -l tests/nvim/lazy-extras.test.lua
-- Capture configuration without bootstrapping plugins or running their code.
local real_vim = vim
local setup
local config = arg[1] or "nvim/lua/config/lazy.lua"
_G.vim = {
  g = {}, env = {},
  opt = { rtp = { prepend = function() end } },
  loop = { fs_stat = function() return true end },
  fn = {
    exepath = function() return "/fixture/node" end,
    stdpath = function() return "/fixture/data" end,
    has = function() return 0 end,
    system = function() error("unexpected subprocess/bootstrap") end,
  },
}
package.preload.lazy = function()
  return { setup = function(options) setup = options end }
end
local loaded, err = pcall(dofile, config)
_G.vim = real_vim
assert(loaded, err)
assert(setup, "lazy.setup was not called")
local imports = {}
for _, spec in ipairs(setup.spec) do
  if spec.import then imports[spec.import] = true end
end
assert(not imports["lazyvim.plugins.extras.lang.typescript.biome"], "invalid nested TypeScript/Biome import")
assert(imports["lazyvim.plugins.extras.lang.typescript"], "TypeScript support must be explicit")
assert(imports["lazyvim.plugins.extras.formatting.biome"], "Biome formatting support is missing")
assert(imports["lazyvim.plugins.extras.formatting.prettier"], "existing Prettier import changed")
assert(imports["lazyvim.plugins.extras.linting.eslint"], "existing ESLint import changed")
assert(imports.plugins and imports["lazyvim.plugins"], "existing plugin imports changed")
local root = os.getenv("LAZYVIM_ROOT")
if root then
  for name in pairs(imports) do
    if name:match("^lazyvim%.") then
      local relative = "/lua/" .. name:gsub("%.", "/")
      assert(real_vim.uv.fs_stat(root .. relative .. ".lua") or real_vim.uv.fs_stat(root .. relative .. "/init.lua"), "installed LazyVim import absent: " .. name)
    end
  end
end
print("PASS valid TypeScript/Biome imports; existing Prettier/ESLint/plugin imports preserved")
