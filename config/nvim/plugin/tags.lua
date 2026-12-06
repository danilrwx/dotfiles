-- Ctrl-] and :tag: the scip-tags index first, where there is one (exact, the
-- dependencies too, no server to wait for), then the language server, then the
-- plain tags files. scip-tags sets the global 'tagfunc' when its plugin loads,
-- after this file: so the chain is put together once everything has started.
vim.api.nvim_create_autocmd("VimEnter", {
  group = vim.api.nvim_create_augroup("tags_chain", { clear = true }),
  once = true,
  callback = function()
    local scip = vim.go.tagfunc
    if scip == "v:lua.dotfiles_tagfunc" then
      return
    end

    function _G.dotfiles_tagfunc(pattern, flags, info)
      if scip ~= "" then
        local found = vim.fn.call(scip, { pattern, flags, info })
        if found ~= vim.NIL then
          return found
        end
      end
      if #vim.lsp.get_clients({ bufnr = 0, method = "textDocument/definition" }) > 0 then
        return vim.lsp.tagfunc(pattern, flags)
      end
      return vim.NIL
    end

    -- the option is the buffer's, taken from the global one when a buffer is made:
    -- the files given on the command line already have theirs
    vim.go.tagfunc = "v:lua.dotfiles_tagfunc"
    for _, buf in ipairs(vim.api.nvim_list_bufs()) do
      if vim.bo[buf].tagfunc == scip or vim.bo[buf].tagfunc == "" then
        vim.bo[buf].tagfunc = "v:lua.dotfiles_tagfunc"
      end
    end
  end,
})
