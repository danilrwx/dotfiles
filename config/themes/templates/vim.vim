" From config/themes/templates: edit there, then run config/themes/build.
"
" Light: as on paper, like Firefox. One ink on white, and what a colour used to tell
" is told by the weight and the slope of the letters, by a line under them, or by
" turning them over, white on ink. No grey: on e-ink it is a blur. The choices are
" mira.vim's (github.com/xqinx/mira.vim, made for the Boox Mira), but for names,
" which stay plain: bold everywhere would tell nothing.
"
" Each colour is given twice: as itself, and as its number in the 256 colours of the
" terminal (16 black, 231 white). Inside tmux, whose terminfo has no
" true colour, Vim draws with the numbers even with 'termguicolors' set; so the
" weight and slope are given for both as well.
highlight Normal guifg=@ink@ guibg=@paper@ gui=NONE ctermfg=16 ctermbg=231 cterm=NONE
highlight NonText guifg=@ink@ guibg=NONE gui=NONE ctermfg=16 ctermbg=NONE cterm=NONE
highlight EndOfBuffer guifg=@paper@ guibg=NONE ctermfg=231 ctermbg=NONE
highlight LineNr guifg=@ink@ guibg=NONE gui=NONE ctermfg=16 ctermbg=NONE cterm=NONE
highlight CursorLineNr guifg=@ink@ guibg=NONE gui=NONE ctermfg=16 ctermbg=NONE cterm=NONE
highlight CursorLine term=NONE cterm=NONE gui=NONE guibg=NONE ctermbg=NONE
highlight CursorColumn guibg=NONE ctermbg=NONE
highlight ColorColumn guibg=NONE ctermbg=NONE
highlight Visual guifg=@paper@ guibg=@ink@ ctermfg=231 ctermbg=16
" Every match turned over; the cursor, turned over too, shows inside it.
highlight Search guifg=NONE guibg=NONE gui=reverse ctermfg=NONE ctermbg=NONE cterm=reverse
highlight CurSearch guifg=NONE guibg=NONE gui=reverse,bold ctermfg=NONE ctermbg=NONE cterm=reverse,bold
highlight IncSearch guifg=NONE guibg=NONE gui=reverse ctermfg=NONE ctermbg=NONE cterm=reverse
highlight Substitute guifg=NONE guibg=NONE gui=reverse ctermfg=NONE ctermbg=NONE cterm=reverse
highlight MatchParen guifg=@paper@ guibg=@ink@ gui=NONE ctermfg=231 ctermbg=16 cterm=NONE
highlight Pmenu guifg=@ink@ guibg=@paper@ ctermfg=16 ctermbg=231
highlight PmenuSel guifg=@paper@ guibg=@ink@ gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight PmenuSbar guibg=@paper@ ctermbg=231
highlight PmenuThumb guibg=@ink@ ctermbg=16
highlight DocPopup guifg=@ink@ guibg=@paper@ ctermfg=16 ctermbg=231
highlight DocBorder guifg=@ink@ guibg=@paper@ ctermfg=16 ctermbg=231

" Code: the words of the language and the types bold, what is said about the code and
" the preprocessor in italics, everything else plain.
highlight Comment guifg=@ink@ gui=italic ctermfg=16 cterm=italic
highlight Constant guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
highlight String guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
highlight Identifier guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
highlight Function guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
highlight Statement guifg=@ink@ gui=bold ctermfg=16 cterm=bold
highlight PreProc guifg=@ink@ gui=italic ctermfg=16 cterm=italic
highlight Type guifg=@ink@ gui=bold ctermfg=16 cterm=bold
highlight Special guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
highlight Underlined guifg=@ink@ gui=underline ctermfg=16 cterm=underline
highlight Todo guifg=@paper@ guibg=@ink@ gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight Error guifg=@ink@ guibg=NONE gui=underline ctermfg=16 ctermbg=NONE cterm=underline
highlight ErrorMsg guifg=@paper@ guibg=@ink@ gui=bold,underline ctermfg=231 ctermbg=16 cterm=bold,underline
highlight WarningMsg guifg=@ink@ guibg=NONE gui=bold ctermfg=16 ctermbg=NONE cterm=bold
highlight ModeMsg guifg=@ink@ gui=bold ctermfg=16 cterm=bold
highlight MoreMsg guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
highlight Question guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
highlight Directory guifg=@ink@ gui=bold ctermfg=16 cterm=bold
highlight Title guifg=@ink@ gui=bold ctermfg=16 cterm=bold
highlight Folded guifg=@ink@ guibg=@paper@ gui=underline ctermfg=16 ctermbg=231 cterm=underline
highlight Conceal guifg=@ink@ guibg=NONE gui=underline ctermfg=16 ctermbg=NONE cterm=underline
highlight FoldColumn guifg=@ink@ guibg=@paper@ ctermfg=16 ctermbg=231
highlight SignColumn guibg=@paper@ ctermbg=231
highlight StatusLine guifg=@paper@ guibg=@ink@ gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight StatusLineNC guifg=@paper@ guibg=@ink@ gui=NONE ctermfg=231 ctermbg=16 cterm=NONE
highlight TabLine guifg=@ink@ guibg=@paper@ gui=underline ctermfg=16 ctermbg=231 cterm=underline
highlight TabLineSel guifg=@paper@ guibg=@ink@ gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight TabLineFill guifg=@ink@ guibg=@paper@ gui=NONE ctermfg=16 ctermbg=231 cterm=NONE
highlight VertSplit guifg=@ink@ guibg=@paper@ gui=NONE ctermfg=16 ctermbg=231 cterm=NONE
highlight WinSeparator guifg=@ink@ guibg=@paper@ gui=NONE ctermfg=16 ctermbg=231 cterm=NONE
highlight WildMenu guifg=@paper@ guibg=@ink@ gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight SpellBad guisp=@ink@ gui=underline cterm=underline
highlight SpellCap guisp=@ink@ gui=underline cterm=underline
highlight SpellRare guisp=@ink@ gui=underline cterm=underline
highlight SpellLocal guisp=@ink@ gui=underline cterm=underline

" Two files side by side (vimdiff, nvim -d), with no + and - to tell: added in bold,
" changed underlined, the change itself bold, slanted and underlined, the filler
" opposite an addition struck through. A diff as text (git diff, git log -p) is plain, as on paper: the + and
" - in the first column say it; the headers and @@ are bold by the syntax's links.
highlight DiffAdd guifg=@ink@ guibg=NONE gui=bold ctermfg=16 ctermbg=NONE cterm=bold
highlight DiffChange guifg=@ink@ guibg=NONE gui=underline ctermfg=16 ctermbg=NONE cterm=underline
highlight DiffDelete guifg=@ink@ guibg=NONE gui=strikethrough ctermfg=16 ctermbg=NONE cterm=strikethrough
highlight DiffText guifg=@ink@ guibg=NONE gui=bold,italic,underline ctermfg=16 ctermbg=NONE cterm=bold,italic,underline
highlight diffAdded guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
highlight diffRemoved guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
highlight diffChanged guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
highlight! link NormalFloat DocPopup
highlight! link FloatBorder DocBorder

" Markdown headings by level: the first two turned over, then bold, then underlined.
highlight markdownH1 guifg=@paper@ guibg=@ink@ gui=bold ctermfg=231 ctermbg=16 cterm=bold
highlight markdownH2 guifg=@paper@ guibg=@ink@ gui=NONE ctermfg=231 ctermbg=16 cterm=NONE
highlight markdownH3 guifg=@ink@ gui=bold ctermfg=16 cterm=bold
highlight markdownH4 guifg=@ink@ gui=bold ctermfg=16 cterm=bold
highlight markdownH5 guifg=@ink@ gui=underline ctermfg=16 cterm=underline
highlight markdownH6 guifg=@ink@ gui=underline ctermfg=16 cterm=underline
highlight markdownLinkText guifg=@ink@ gui=underline ctermfg=16 cterm=underline

highlight DiagnosticError guifg=@ink@ guibg=NONE gui=bold ctermfg=16 ctermbg=NONE cterm=bold
highlight DiagnosticWarn guifg=@ink@ guibg=NONE gui=bold ctermfg=16 ctermbg=NONE cterm=bold
highlight DiagnosticInfo guifg=@ink@ guibg=NONE gui=italic ctermfg=16 ctermbg=NONE cterm=italic
highlight DiagnosticHint guifg=@ink@ guibg=NONE gui=italic ctermfg=16 ctermbg=NONE cterm=italic
highlight DiagnosticUnderlineError guisp=@ink@ gui=undercurl cterm=undercurl
highlight DiagnosticUnderlineWarn guisp=@ink@ gui=underline cterm=underline
highlight DiagnosticUnnecessary guifg=@ink@ gui=italic ctermfg=16 cterm=italic
highlight! link DiagnosticVirtualTextError DiagnosticError
highlight! link DiagnosticVirtualTextWarn DiagnosticWarn
highlight! link DiagnosticVirtualTextInfo DiagnosticInfo
highlight! link DiagnosticVirtualTextHint DiagnosticHint

" Neovim's own groups, coloured by its defaults: the same one ink. Vim has no such
" groups, and some of the names and blend it would refuse.
if has('nvim')
  highlight Added guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
  highlight Changed guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
  highlight Removed guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
  highlight! link @diff.plus Added
  highlight! link @diff.minus Removed
  highlight! link @diff.delta Changed
  highlight QuickFixLine guifg=@ink@ guibg=NONE gui=italic ctermfg=16 ctermbg=NONE cterm=italic
  " The picker (config/nvim/lua/picker): its > marks the row, nothing under it; the
  " line of the hit in its preview bold.
  highlight PickerCurrent guifg=NONE guibg=NONE gui=NONE ctermfg=NONE ctermbg=NONE cterm=NONE
  highlight PickerPreviewLine guifg=@ink@ gui=bold ctermfg=16 cterm=bold
  highlight OkMsg guifg=@ink@ gui=bold ctermfg=16 cterm=bold
  highlight DiagnosticOk guifg=@ink@ gui=NONE ctermfg=16 cterm=NONE
  highlight PreInsert guifg=@ink@ gui=italic ctermfg=16 cterm=italic
  highlight FloatShadow guibg=@ink@ ctermbg=16 blend=80
  highlight FloatShadowThrough guibg=@ink@ ctermbg=16 blend=100
  highlight PmenuShadow guibg=@ink@ ctermbg=16 blend=90
  highlight PmenuShadowThrough guibg=@ink@ ctermbg=16 blend=100
  " The git signs (config/nvim/plugin/gitsigns.lua) colour the line number as well:
  " bold there, as the + ~ - beside it already say which; a slanted or underlined
  " number would read worse.
  highlight GitSignAdd guifg=@ink@ gui=bold ctermfg=16 cterm=bold
  highlight GitSignChange guifg=@ink@ gui=bold ctermfg=16 cterm=bold
  highlight GitSignDelete guifg=@ink@ gui=bold ctermfg=16 cterm=bold
endif
