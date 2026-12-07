-- native LSP, no plugin. Skip servers whose binary is absent (mirrors the vim
-- config's ignoreMissingServer) so opening a file never spams start errors.
-- vim.g.lsp_off (init.lua) keeps them off: no server starts by itself; `:lsp enable
-- gopls` starts one by hand. The rest below waits for a server that does start.
if not vim.g.lsp_off then
  for _, name in ipairs({
    "gopls",
    "golangci_lint_ls",
    "helm_ls",
    "clangd",
  }) do
    local cfg = vim.lsp.config[name]
    -- a cmd given as a function (gopls's, lsp/gopls.lua) starts the binary of the name
    local exe = cfg and cfg.cmd and (type(cfg.cmd) == "table" and cfg.cmd[1] or name)
    if not exe or vim.fn.executable(exe) == 1 then
      vim.lsp.enable(name)
    end
  end
end

vim.api.nvim_create_autocmd("LspAttach", {
  group = vim.api.nvim_create_augroup("lsp_attach", { clear = true }),
  callback = function(ev)
    local client = vim.lsp.get_client_by_id(ev.data.client_id)
    if not client then
      return
    end
    -- the highlighting is the syntax files' under paper's one ink: LSP semantic
    -- tokens (clangd sends them, gopls does not) would paint over it with the
    -- @lsp.* groups. Dropping the capability here, before nvim starts the token
    -- requests, keeps it the same as Vim's.
    client.server_capabilities.semanticTokensProvider = nil
    -- the menu's items cut or padded to one width, so the menu keeps it and
    -- the documentation popup (completeopt popup) has the room on its right
    -- rather than a sliver left of a menu as wide as the longest signature
    local w = 40
    vim.lsp.completion.enable(true, ev.data.client_id, ev.buf, {
      autotrigger = true,
      convert = function(item)
        local s = item.label:gsub("^[%s•]+", "")
        if vim.fn.strdisplaywidth(s) > w then
          s = vim.fn.strcharpart(s, 0, w - 1) .. "…"
        end
        return { abbr = s .. string.rep(" ", w - vim.fn.strdisplaywidth(s)) }
      end,
    })
    -- autotrigger fires on the server's trigger characters alone ("." "->"),
    -- so the menu also opens on any word character typed while it is closed;
    -- once open, nvim narrows it itself. One per-buffer augroup, as below.
    if client:supports_method("textDocument/completion") then
      vim.api.nvim_create_autocmd("InsertCharPre", {
        group = vim.api.nvim_create_augroup("lsp_compl_" .. ev.buf, { clear = true }),
        buffer = ev.buf,
        callback = function()
          if vim.fn.pumvisible() == 0 and vim.v.char:match("[%w_]") then
            vim.schedule(vim.lsp.completion.get)
          end
        end,
      })
    end

    -- code lenses (gopls shows a "run go generate" lens above //go:generate
    -- directives): enable() renders them and owns its own debounced refresh on
    -- view/edit; grc runs the one under the cursor. enable() is 0.12+, on 0.11
    -- (Ubuntu) refresh by hand on a per-buffer augroup of its own.
    if client:supports_method("textDocument/codeLens") then
      if vim.lsp.codelens.enable then
        vim.lsp.codelens.enable(true, { bufnr = ev.buf })
      else
        local grp = vim.api.nvim_create_augroup("lsp_codelens_" .. ev.buf, { clear = true })
        vim.api.nvim_create_autocmd({ "BufEnter", "InsertLeave", "BufWritePost" }, {
          group = grp,
          buffer = ev.buf,
          callback = function()
            vim.lsp.codelens.refresh({ bufnr = ev.buf })
          end,
        })
        vim.lsp.codelens.refresh({ bufnr = ev.buf })
      end
      vim.keymap.set("n", "grc", vim.lsp.codelens.run, { buffer = ev.buf })
    end

    if not client:supports_method("textDocument/formatting") then
      return
    end
    vim.keymap.set({ "n", "x" }, "grf", function()
      vim.lsp.buf.format({ async = true })
    end, { buffer = ev.buf })
    if vim.bo[ev.buf].filetype == "go" then
      -- one per-buffer augroup (clear=true) so re-attach (:LspRestart, a second
      -- client) doesn't stack duplicate autocmds that format N times per save.
      local grp = vim.api.nvim_create_augroup("lsp_format_" .. ev.buf, { clear = true })
      vim.api.nvim_create_autocmd("BufWritePre", {
        group = grp,
        buffer = ev.buf,
        callback = function()
          vim.lsp.buf.format({ id = client.id })
        end,
      })
      -- gone with the client: a stopped gopls would leave every :w with "no matching language servers"
      vim.api.nvim_create_autocmd("LspDetach", {
        group = grp,
        buffer = ev.buf,
        callback = function(d)
          if d.data.client_id == client.id then
            vim.api.nvim_clear_autocmds({ group = grp, buffer = ev.buf })
          end
        end,
      })
    end
  end,
})
