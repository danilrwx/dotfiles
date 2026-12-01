" From config/themes/templates: edit there, then run config/themes/build.
highlight Normal guifg=@foreground@ guibg=@background@
highlight NonText guifg=#a8a396 guibg=NONE
highlight EndOfBuffer guifg=@background@ guibg=NONE
highlight LineNr guifg=#a8a396 guibg=NONE
highlight CursorLineNr guifg=@foreground@ guibg=NONE
highlight CursorLine term=NONE cterm=NONE gui=NONE guibg=@card@
highlight Visual guifg=NONE guibg=@selection@
highlight Search guifg=@foreground@ guibg=@selection@
highlight IncSearch guifg=@background@ guibg=@foreground@
highlight MatchParen guifg=@foreground@ guibg=@selection@ gui=bold
highlight Pmenu guifg=@foreground@ guibg=@card@
highlight PmenuSel guifg=@background@ guibg=#5b584f gui=bold
highlight PmenuSbar guibg=@card@
highlight PmenuThumb guibg=#a8a396
highlight DocPopup guifg=@foreground@ guibg=@background@
highlight DocBorder guifg=#a8a396 guibg=@background@
highlight Comment guifg=#827c70 gui=NONE
highlight Constant guifg=#5b584f gui=NONE
highlight Identifier guifg=@foreground@ gui=NONE
highlight Statement guifg=@foreground@ gui=bold
highlight PreProc guifg=#5b584f gui=bold
highlight Type guifg=@foreground@ gui=bold
highlight Special guifg=#5b584f gui=NONE
highlight Underlined guifg=@foreground@ gui=underline
highlight Todo guifg=@foreground@ guibg=#e2e2e2 gui=bold
highlight Error guifg=@foreground@ guibg=#e2e2e2 gui=undercurl
highlight ErrorMsg guifg=@foreground@ guibg=NONE gui=bold
highlight WarningMsg guifg=#5b584f guibg=NONE
highlight Directory guifg=@foreground@ gui=bold
highlight Title guifg=@foreground@ gui=bold
highlight Folded guifg=#827c70 guibg=@card@
highlight SignColumn guibg=@background@
highlight StatusLine guifg=@foreground@ guibg=#e2e2e2 gui=NONE
highlight StatusLineNC guifg=#827c70 guibg=@card@ gui=NONE
highlight VertSplit guifg=#a8a396 guibg=@background@ gui=NONE
highlight DiffAdd guifg=@foreground@ guibg=#ededed
highlight DiffChange guifg=@foreground@ guibg=#f2f2f2
highlight DiffDelete guifg=#a8a396 guibg=#e2e2e2
highlight DiffText guifg=@foreground@ guibg=#cdcdcd gui=bold
highlight! link NormalFloat DocPopup
highlight! link FloatBorder DocBorder

highlight DiagnosticError guifg=#975847 guibg=NONE
highlight DiagnosticWarn guifg=#79602f guibg=NONE
highlight DiagnosticInfo guifg=#435d67 guibg=NONE
highlight DiagnosticHint guifg=#62583e guibg=NONE
highlight DiagnosticUnnecessary guifg=#827c70 gui=NONE
highlight! link DiagnosticVirtualTextError DiagnosticError
highlight! link DiagnosticVirtualTextWarn DiagnosticWarn
highlight! link DiagnosticVirtualTextInfo DiagnosticInfo
highlight! link DiagnosticVirtualTextHint DiagnosticHint
