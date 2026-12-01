-- Run with a disposable project containing vtsls, TypeScript and Prettier.
-- This tests native Neovim LSP/tool integration, not the complete LazyVim startup.
local project = assert(arg[1], "temporary project required")
local source = project .. "/lsp-smoke.ts"
vim.cmd.edit(vim.fn.fnameescape(source))
vim.bo.filetype = "typescript"
local id = assert(vim.lsp.start({
  name = "v1-vtsls",
  cmd = { project .. "/node_modules/.bin/vtsls", "--stdio" },
  root_dir = project,
  settings = { vtsls = { autoUseWorkspaceTsdk = true } },
}), "LSP start failed")
assert(vim.wait(15000, function()
  local client = vim.lsp.get_client_by_id(id)
  return client and client.initialized and vim.lsp.buf_is_attached(0, id)
end, 50), "LSP did not initialize/attach")
local client = assert(vim.lsp.get_client_by_id(id))
local result, err = client:request_sync("textDocument/completion", {
  textDocument = { uri = vim.uri_from_fname(source) },
  position = { line = 2, character = 6 },
}, 10000, 0)
assert(result and not result.err, vim.inspect(err or result))
local items = result.result.items or result.result
local found = false
for _, item in ipairs(items) do
  if item.label == "toUpperCase" then found = true end
end
assert(found, "string method completion missing")
assert(vim.wait(10000, function()
  for _, diagnostic in ipairs(vim.diagnostic.get(0)) do
    if diagnostic.code == 2322 then return true end
  end
  return false
end, 50), "expected TypeScript type diagnostic 2322 missing")
print("PASS real vtsls attach, completion and type diagnostics")
local formatted = vim.fn.system({ project .. "/node_modules/.bin/prettier", "--stdin-filepath", project .. "/format.ts" }, "const value={answer:42};\n")
assert(vim.v.shell_error == 0, "Prettier failed")
assert(formatted == "const value = { answer: 42 };\n", "unexpected Prettier output: " .. formatted)
print("PASS installed Prettier formatting output")
client:stop(true)
vim.cmd("qa!")
