-- Every plain yank is mirrored to the clipboard, so there is no <leader>y: bin/clip
-- puts it there, on a desktop by its tool, over ssh (box, the VM) by tmux and the
-- terminal (OSC 52). "+ and "* are nvim's own provider, OSC 52 over ssh as well.
local clip = vim.fn.expand("~/dotfiles/bin/clip")
if vim.fn.executable(clip) == 0 then
  return
end

local function copy(lines, regtype)
  local text = table.concat(lines, "\n") .. (regtype == "V" and "\n" or "")
  vim.system({ clip }, { stdin = text, detach = true })
end

-- only real yanks (not deletes) to the unnamed register
vim.api.nvim_create_autocmd("TextYankPost", {
  group = vim.api.nvim_create_augroup("clipboard_copy", { clear = true }),
  callback = function()
    local e = vim.v.event
    if e.operator == "y" and e.regname == "" then
      copy(e.regcontents, e.regtype)
    end
  end,
})

-- the file and line, file:line, for a message or a terminal
vim.keymap.set("n", "<leader>dd", function()
  copy({ vim.fn.expand("%") .. ":" .. vim.fn.line(".") }, "v")
end, { silent = true })
