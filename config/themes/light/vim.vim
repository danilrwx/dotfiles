" From config/themes/templates: edit there, then run config/themes/build.
"
" Light: as on paper, like Firefox. One ink on white, and what a colour used to tell
" is told by the weight and the slope of the letters, by a line under them, or by
" turning them over, white on ink. The one grey is the line the cursor is on.
highlight Normal guifg=#000000 guibg=#ffffff gui=NONE
highlight NonText guifg=#000000 guibg=NONE gui=NONE
highlight EndOfBuffer guifg=#ffffff guibg=NONE
highlight LineNr guifg=#000000 guibg=NONE gui=NONE
highlight CursorLineNr guifg=#000000 guibg=NONE gui=bold
highlight CursorLine term=NONE cterm=NONE gui=NONE guibg=#e6e6e6
highlight CursorColumn guibg=#e6e6e6
highlight ColorColumn guibg=#e6e6e6
highlight Visual guifg=#ffffff guibg=#000000
highlight Search guifg=#000000 guibg=NONE gui=underline,bold
highlight CurSearch guifg=#ffffff guibg=#000000 gui=bold
highlight IncSearch guifg=#ffffff guibg=#000000 gui=bold
highlight MatchParen guifg=#000000 guibg=NONE gui=bold,underline
highlight Pmenu guifg=#000000 guibg=#ffffff
highlight PmenuSel guifg=#ffffff guibg=#000000 gui=bold
highlight PmenuSbar guibg=#ffffff
highlight PmenuThumb guibg=#000000
highlight DocPopup guifg=#000000 guibg=#ffffff
highlight DocBorder guifg=#000000 guibg=#ffffff

" Code: the words of the language bold, what is said about the code in italics,
" everything else plain.
highlight Comment guifg=#000000 gui=italic
highlight Constant guifg=#000000 gui=NONE
highlight String guifg=#000000 gui=NONE
highlight Identifier guifg=#000000 gui=NONE
highlight Function guifg=#000000 gui=NONE
highlight Statement guifg=#000000 gui=bold
highlight PreProc guifg=#000000 gui=bold
highlight Type guifg=#000000 gui=bold
highlight Special guifg=#000000 gui=NONE
highlight Underlined guifg=#000000 gui=underline
highlight Todo guifg=#ffffff guibg=#000000 gui=bold
highlight Error guifg=#000000 guibg=NONE gui=undercurl,bold
highlight ErrorMsg guifg=#ffffff guibg=#000000 gui=bold
highlight WarningMsg guifg=#000000 guibg=NONE gui=bold
highlight ModeMsg guifg=#000000 gui=bold
highlight MoreMsg guifg=#000000 gui=bold
highlight Question guifg=#000000 gui=bold
highlight Directory guifg=#000000 gui=bold
highlight Title guifg=#000000 gui=bold
highlight Folded guifg=#000000 guibg=#ffffff gui=italic
highlight FoldColumn guifg=#000000 guibg=#ffffff
highlight SignColumn guibg=#ffffff
highlight StatusLine guifg=#ffffff guibg=#000000 gui=bold
highlight StatusLineNC guifg=#000000 guibg=#ffffff gui=underline
highlight TabLine guifg=#000000 guibg=#ffffff gui=underline
highlight TabLineSel guifg=#ffffff guibg=#000000 gui=bold
highlight TabLineFill guifg=#000000 guibg=#ffffff gui=underline
highlight VertSplit guifg=#000000 guibg=#ffffff gui=NONE
highlight WinSeparator guifg=#000000 guibg=#ffffff gui=NONE
highlight WildMenu guifg=#ffffff guibg=#000000 gui=bold
highlight SpellBad guisp=#000000 gui=undercurl
highlight SpellCap guisp=#000000 gui=underline
highlight SpellRare guisp=#000000 gui=underline
highlight SpellLocal guisp=#000000 gui=underline

" A diff: added in bold, changed underlined, the change itself turned over, what
" went away struck through.
highlight DiffAdd guifg=#000000 guibg=NONE gui=bold
highlight DiffChange guifg=#000000 guibg=NONE gui=underline
highlight DiffDelete guifg=#000000 guibg=NONE gui=strikethrough
highlight DiffText guifg=#ffffff guibg=#000000 gui=bold
highlight diffAdded guifg=#000000 gui=bold
highlight diffRemoved guifg=#000000 gui=strikethrough
highlight diffChanged guifg=#000000 gui=underline
highlight! link NormalFloat DocPopup
highlight! link FloatBorder DocBorder

highlight DiagnosticError guifg=#000000 guibg=NONE gui=bold
highlight DiagnosticWarn guifg=#000000 guibg=NONE gui=bold
highlight DiagnosticInfo guifg=#000000 guibg=NONE gui=italic
highlight DiagnosticHint guifg=#000000 guibg=NONE gui=italic
highlight DiagnosticUnderlineError guisp=#000000 gui=undercurl
highlight DiagnosticUnderlineWarn guisp=#000000 gui=underline
highlight DiagnosticUnnecessary guifg=#000000 gui=italic
highlight! link DiagnosticVirtualTextError DiagnosticError
highlight! link DiagnosticVirtualTextWarn DiagnosticWarn
highlight! link DiagnosticVirtualTextInfo DiagnosticInfo
highlight! link DiagnosticVirtualTextHint DiagnosticHint
