" From config/themes/templates: edit there, then run config/themes/build.
"
" Light: as on paper, like Firefox. One ink on white, and what a colour used to tell
" is told by the weight and the slope of the letters, by a line under them, or by
" turning them over, white on ink. The one grey is the line the cursor is on.
"
" Each colour is given twice: as itself, and as its number in the 256 colours of the
" terminal (16 black, 231 white, 254 the grey). Inside tmux, whose terminfo has no
" true colour, Vim draws with the numbers even with 'termguicolors' set; so the
" weight and slope are given for both as well.
highlight Normal guifg=#000000 guibg=#ffffff gui=NONE ctermfg=16 ctermbg=231 cterm=NONE
highlight NonText guifg=#000000 guibg=NONE gui=NONE ctermfg=16 ctermbg=NONE cterm=NONE
highlight EndOfBuffer guifg=#ffffff guibg=NONE ctermfg=231 ctermbg=NONE
highlight LineNr guifg=#000000 guibg=NONE gui=NONE ctermfg=16 ctermbg=NONE cterm=NONE
highlight CursorLineNr guifg=#000000 guibg=NONE gui=bold ctermfg=16 ctermbg=NONE cterm=bold
highlight CursorLine term=NONE cterm=NONE gui=NONE guibg=#e6e6e6 ctermbg=254
highlight CursorColumn guibg=#e6e6e6 ctermbg=254
highlight ColorColumn guibg=#e6e6e6 ctermbg=254
highlight Visual guifg=#ffffff guibg=#000000 ctermfg=231 ctermbg=16
highlight Search guifg=#000000 guibg=NONE gui=underline,bold ctermfg=16 ctermbg=NONE cterm=underline,bold
highlight CurSearch guifg=#ffffff guibg=#000000 gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight IncSearch guifg=#ffffff guibg=#000000 gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight MatchParen guifg=#000000 guibg=NONE gui=bold,underline ctermfg=16 ctermbg=NONE cterm=bold,underline
highlight Pmenu guifg=#000000 guibg=#ffffff ctermfg=16 ctermbg=231
highlight PmenuSel guifg=#ffffff guibg=#000000 gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight PmenuSbar guibg=#ffffff ctermbg=231
highlight PmenuThumb guibg=#000000 ctermbg=16
highlight DocPopup guifg=#000000 guibg=#ffffff ctermfg=16 ctermbg=231
highlight DocBorder guifg=#000000 guibg=#ffffff ctermfg=16 ctermbg=231

" Code: the words of the language bold, what is said about the code in italics,
" everything else plain.
highlight Comment guifg=#000000 gui=italic ctermfg=16 cterm=italic
highlight Constant guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
highlight String guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
highlight Identifier guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
highlight Function guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
highlight Statement guifg=#000000 gui=bold ctermfg=16 cterm=bold
highlight PreProc guifg=#000000 gui=bold ctermfg=16 cterm=bold
highlight Type guifg=#000000 gui=bold ctermfg=16 cterm=bold
highlight Special guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
highlight Underlined guifg=#000000 gui=underline ctermfg=16 cterm=underline
highlight Todo guifg=#ffffff guibg=#000000 gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight Error guifg=#000000 guibg=NONE gui=undercurl,bold ctermfg=16 ctermbg=NONE cterm=undercurl,bold
highlight ErrorMsg guifg=#ffffff guibg=#000000 gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight WarningMsg guifg=#000000 guibg=NONE gui=bold ctermfg=16 ctermbg=NONE cterm=bold
highlight ModeMsg guifg=#000000 gui=bold ctermfg=16 cterm=bold
highlight MoreMsg guifg=#000000 gui=bold ctermfg=16 cterm=bold
highlight Question guifg=#000000 gui=bold ctermfg=16 cterm=bold
highlight Directory guifg=#000000 gui=bold ctermfg=16 cterm=bold
highlight Title guifg=#000000 gui=bold ctermfg=16 cterm=bold
highlight Folded guifg=#000000 guibg=#ffffff gui=italic ctermfg=16 ctermbg=231 cterm=italic
highlight FoldColumn guifg=#000000 guibg=#ffffff ctermfg=16 ctermbg=231
highlight SignColumn guibg=#ffffff ctermbg=231
highlight StatusLine guifg=#ffffff guibg=#000000 gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight StatusLineNC guifg=#000000 guibg=#ffffff gui=underline ctermfg=16 ctermbg=231 cterm=underline
highlight TabLine guifg=#000000 guibg=#ffffff gui=underline ctermfg=16 ctermbg=231 cterm=underline
highlight TabLineSel guifg=#ffffff guibg=#000000 gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight TabLineFill guifg=#000000 guibg=#ffffff gui=underline ctermfg=16 ctermbg=231 cterm=underline
highlight VertSplit guifg=#000000 guibg=#ffffff gui=NONE ctermfg=16 ctermbg=231 cterm=NONE
highlight WinSeparator guifg=#000000 guibg=#ffffff gui=NONE ctermfg=16 ctermbg=231 cterm=NONE
highlight WildMenu guifg=#ffffff guibg=#000000 gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight SpellBad guisp=#000000 gui=undercurl cterm=undercurl
highlight SpellCap guisp=#000000 gui=underline cterm=underline
highlight SpellRare guisp=#000000 gui=underline cterm=underline
highlight SpellLocal guisp=#000000 gui=underline cterm=underline

" Two files side by side (vimdiff, nvim -d), with no + and - to tell: added in bold,
" changed underlined, the change itself turned over, the filler opposite an addition
" in italics. A diff as text (git diff, git log -p) is plain, as on paper: the + and
" - in the first column say it; the headers and @@ are bold by the syntax's links.
highlight DiffAdd guifg=#000000 guibg=NONE gui=bold ctermfg=16 ctermbg=NONE cterm=bold
highlight DiffChange guifg=#000000 guibg=NONE gui=underline ctermfg=16 ctermbg=NONE cterm=underline
highlight DiffDelete guifg=#000000 guibg=NONE gui=italic ctermfg=16 ctermbg=NONE cterm=italic
highlight DiffText guifg=#ffffff guibg=#000000 gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight diffAdded guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
highlight diffRemoved guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
highlight diffChanged guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
highlight! link NormalFloat DocPopup
highlight! link FloatBorder DocBorder

highlight DiagnosticError guifg=#000000 guibg=NONE gui=bold ctermfg=16 ctermbg=NONE cterm=bold
highlight DiagnosticWarn guifg=#000000 guibg=NONE gui=bold ctermfg=16 ctermbg=NONE cterm=bold
highlight DiagnosticInfo guifg=#000000 guibg=NONE gui=italic ctermfg=16 ctermbg=NONE cterm=italic
highlight DiagnosticHint guifg=#000000 guibg=NONE gui=italic ctermfg=16 ctermbg=NONE cterm=italic
highlight DiagnosticUnderlineError guisp=#000000 gui=undercurl cterm=undercurl
highlight DiagnosticUnderlineWarn guisp=#000000 gui=underline cterm=underline
highlight DiagnosticUnnecessary guifg=#000000 gui=italic ctermfg=16 cterm=italic
highlight! link DiagnosticVirtualTextError DiagnosticError
highlight! link DiagnosticVirtualTextWarn DiagnosticWarn
highlight! link DiagnosticVirtualTextInfo DiagnosticInfo
highlight! link DiagnosticVirtualTextHint DiagnosticHint

" Neovim's own groups, coloured by its defaults: the same one ink. Vim has no such
" groups, and some of the names and blend it would refuse.
if has('nvim')
  highlight Added guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
  highlight Changed guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
  highlight Removed guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
  highlight! link @diff.plus Added
  highlight! link @diff.minus Removed
  highlight! link @diff.delta Changed
  highlight QuickFixLine guifg=#000000 guibg=#e6e6e6 gui=bold ctermfg=16 ctermbg=254 cterm=bold
  highlight OkMsg guifg=#000000 gui=bold ctermfg=16 cterm=bold
  highlight DiagnosticOk guifg=#000000 gui=NONE ctermfg=16 cterm=NONE
  highlight PreInsert guifg=#000000 gui=italic ctermfg=16 cterm=italic
  highlight FloatShadow guibg=#000000 ctermbg=16 blend=80
  highlight FloatShadowThrough guibg=#000000 ctermbg=16 blend=100
  highlight PmenuShadow guibg=#000000 ctermbg=16 blend=90
  highlight PmenuShadowThrough guibg=#000000 ctermbg=16 blend=100
  " The git signs (config/nvim/plugin/gitsigns.lua) colour the line number as well:
  " bold there, as the + ~ - beside it already say which; a slanted or underlined
  " number would read worse.
  highlight GitSignAdd guifg=#000000 gui=bold ctermfg=16 cterm=bold
  highlight GitSignChange guifg=#000000 gui=bold ctermfg=16 cterm=bold
  highlight GitSignDelete guifg=#000000 gui=bold ctermfg=16 cterm=bold
endif
