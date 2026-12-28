-- OBSIDIAN_ROOT and SNACKS_ROOT point to existing plugins. No vault/setup/startup is opened.
local root = assert(os.getenv("OBSIDIAN_ROOT"), "OBSIDIAN_ROOT required")
vim.opt.rtp:prepend(root)
vim.opt.rtp:prepend(assert(os.getenv("SNACKS_ROOT"), "SNACKS_ROOT required"))
local plenary = os.getenv("PLENARY_ROOT")
if plenary then vim.opt.rtp:prepend(plenary) end
require("snacks") -- The picker uses the global initialized by the real module.
local spec = dofile(arg[1] or "nvim/lua/plugins/obsidian.lua")
local opts = type(spec.opts) == "function" and spec.opts() or spec.opts
local picker = require("obsidian.pickers").get(opts.picker.name)
assert(picker, "Obsidian picker did not resolve")
assert(opts.picker.name == require("obsidian.config").Picker.snacks, "configured picker differs from installed Snacks enum")
assert(spec[1] == "obsidian-nvim/obsidian.nvim", "plugin identity changed")
assert(opts.workspaces[1].name == "GentlemanNotes", "workspace changed")
assert(opts.legacy_commands == false and opts.completion.cmp == true, "existing options changed")
print("PASS real Obsidian Snacks picker selection; workspace/options preserved; no vault opened")

-- Only install the command for completion; do not initialize Obsidian or dispatch it.
require("obsidian.commands").install(nil)
package.loaded["nvim-tmux-navigation"] = setmetatable({}, {
  __index = function() return function() end end,
})
vim.g.mapleader = " "
dofile("nvim/lua/config/keymaps.lua")
local mapping = vim.fn.maparg("<leader>oq", "n", false, true)
assert(mapping.desc == "Quick Switch", "normal <leader>oq must retain its Quick Switch description")
local command = assert(mapping.rhs:match("^<cmd>(Obsidian %S+)<CR>$"), "normal <leader>oq must call :Obsidian")
local completions = vim.fn.getcompletion(command, "cmdline")
assert(command == "Obsidian " .. (completions[1] or "") and completions[1] == "quick_switch",
  "normal <leader>oq must call registered :Obsidian quick_switch; got :" .. command)
print("PASS normal <leader>oq calls registered :Obsidian quick_switch")
