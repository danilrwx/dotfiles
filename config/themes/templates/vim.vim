" From config/themes/templates: edit there, then run config/themes/build.
"
" Light: as on paper, like Firefox. One ink on white, and what a colour used to tell
" is told by the weight and the slope of the letters, by a line under them, or by
" turning them over, white on ink. The one grey is the line the cursor is on.
highlight Normal guifg=@ink@ guibg=@paper@ gui=NONE
highlight NonText guifg=@ink@ guibg=NONE gui=NONE
highlight EndOfBuffer guifg=@paper@ guibg=NONE
highlight LineNr guifg=@ink@ guibg=NONE gui=NONE
highlight CursorLineNr guifg=@ink@ guibg=NONE gui=bold
highlight CursorLine term=NONE cterm=NONE gui=NONE guibg=@ink_hover@
highlight CursorColumn guibg=@ink_hover@
highlight ColorColumn guibg=@ink_hover@
highlight Visual guifg=@paper@ guibg=@ink@
highlight Search guifg=@ink@ guibg=NONE gui=underline,bold
highlight CurSearch guifg=@paper@ guibg=@ink@ gui=bold
highlight IncSearch guifg=@paper@ guibg=@ink@ gui=bold
highlight MatchParen guifg=@ink@ guibg=NONE gui=bold,underline
highlight Pmenu guifg=@ink@ guibg=@paper@
highlight PmenuSel guifg=@paper@ guibg=@ink@ gui=bold
highlight PmenuSbar guibg=@paper@
highlight PmenuThumb guibg=@ink@
highlight DocPopup guifg=@ink@ guibg=@paper@
highlight DocBorder guifg=@ink@ guibg=@paper@

" Code: the words of the language bold, what is said about the code in italics,
" everything else plain.
highlight Comment guifg=@ink@ gui=italic
highlight Constant guifg=@ink@ gui=NONE
highlight String guifg=@ink@ gui=NONE
highlight Identifier guifg=@ink@ gui=NONE
highlight Function guifg=@ink@ gui=NONE
highlight Statement guifg=@ink@ gui=bold
highlight PreProc guifg=@ink@ gui=bold
highlight Type guifg=@ink@ gui=bold
highlight Special guifg=@ink@ gui=NONE
highlight Underlined guifg=@ink@ gui=underline
highlight Todo guifg=@paper@ guibg=@ink@ gui=bold
highlight Error guifg=@ink@ guibg=NONE gui=undercurl,bold
highlight ErrorMsg guifg=@paper@ guibg=@ink@ gui=bold
highlight WarningMsg guifg=@ink@ guibg=NONE gui=bold
highlight ModeMsg guifg=@ink@ gui=bold
highlight MoreMsg guifg=@ink@ gui=bold
highlight Question guifg=@ink@ gui=bold
highlight Directory guifg=@ink@ gui=bold
highlight Title guifg=@ink@ gui=bold
highlight Folded guifg=@ink@ guibg=@paper@ gui=italic
highlight FoldColumn guifg=@ink@ guibg=@paper@
highlight SignColumn guibg=@paper@
highlight StatusLine guifg=@paper@ guibg=@ink@ gui=bold
highlight StatusLineNC guifg=@ink@ guibg=@paper@ gui=underline
highlight TabLine guifg=@ink@ guibg=@paper@ gui=underline
highlight TabLineSel guifg=@paper@ guibg=@ink@ gui=bold
highlight TabLineFill guifg=@ink@ guibg=@paper@ gui=underline
highlight VertSplit guifg=@ink@ guibg=@paper@ gui=NONE
highlight WinSeparator guifg=@ink@ guibg=@paper@ gui=NONE
highlight WildMenu guifg=@paper@ guibg=@ink@ gui=bold
highlight SpellBad guisp=@ink@ gui=undercurl
highlight SpellCap guisp=@ink@ gui=underline
highlight SpellRare guisp=@ink@ gui=underline
highlight SpellLocal guisp=@ink@ gui=underline

" A diff: added in bold, changed underlined, the change itself turned over, what
" went away struck through.
highlight DiffAdd guifg=@ink@ guibg=NONE gui=bold
highlight DiffChange guifg=@ink@ guibg=NONE gui=underline
highlight DiffDelete guifg=@ink@ guibg=NONE gui=strikethrough
highlight DiffText guifg=@paper@ guibg=@ink@ gui=bold
highlight diffAdded guifg=@ink@ gui=bold
highlight diffRemoved guifg=@ink@ gui=strikethrough
highlight diffChanged guifg=@ink@ gui=underline
highlight! link NormalFloat DocPopup
highlight! link FloatBorder DocBorder

highlight DiagnosticError guifg=@ink@ guibg=NONE gui=bold
highlight DiagnosticWarn guifg=@ink@ guibg=NONE gui=bold
highlight DiagnosticInfo guifg=@ink@ guibg=NONE gui=italic
highlight DiagnosticHint guifg=@ink@ guibg=NONE gui=italic
highlight DiagnosticUnderlineError guisp=@ink@ gui=undercurl
highlight DiagnosticUnderlineWarn guisp=@ink@ gui=underline
highlight DiagnosticUnnecessary guifg=@ink@ gui=italic
highlight! link DiagnosticVirtualTextError DiagnosticError
highlight! link DiagnosticVirtualTextWarn DiagnosticWarn
highlight! link DiagnosticVirtualTextInfo DiagnosticInfo
highlight! link DiagnosticVirtualTextHint DiagnosticHint
