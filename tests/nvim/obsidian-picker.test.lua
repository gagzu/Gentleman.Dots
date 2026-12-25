-- OBSIDIAN_ROOT and SNACKS_ROOT point to existing plugins. No vault/setup/startup is opened.
local root = assert(os.getenv("OBSIDIAN_ROOT"), "OBSIDIAN_ROOT required")
vim.opt.rtp:prepend(root)
vim.opt.rtp:prepend(assert(os.getenv("SNACKS_ROOT"), "SNACKS_ROOT required"))
local plenary = os.getenv("PLENARY_ROOT")
if plenary then vim.opt.rtp:prepend(plenary) end
local spec = dofile(arg[1] or "nvim/lua/plugins/obsidian.lua")
local opts = type(spec.opts) == "function" and spec.opts() or spec.opts
local picker = require("obsidian.pickers").get(opts.picker.name)
assert(picker, "Obsidian picker did not resolve")
assert(opts.picker.name == require("obsidian.config").Picker.snacks, "configured picker differs from installed Snacks enum")
assert(spec[1] == "obsidian-nvim/obsidian.nvim", "plugin identity changed")
assert(opts.workspaces[1].name == "GentlemanNotes", "workspace changed")
assert(opts.legacy_commands == false and opts.completion.cmp == true, "existing options changed")
print("PASS real Obsidian Snacks picker selection; workspace/options preserved; no vault opened")
