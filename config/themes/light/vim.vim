" From config/themes/templates: edit there, then run config/themes/build.
"
" No colours of its own: the text and the ground are the terminal's, whatever theme it
" has, light or dark, and what a colour used to tell is told by the weight and the
" slope of the letters, by a line under them, or by turning them over (reverse). The
" choices are mira.vim's (github.com/xqinx/mira.vim, made for an e-ink screen), but
" for names, which stay plain: bold everywhere would tell nothing.
"
" Every group is given for both 'termguicolors' and the terminal's colours, the
" weight and slope included: inside tmux Vim draws with the latter.
highlight Normal guifg=NONE guibg=NONE gui=NONE ctermfg=NONE ctermbg=NONE cterm=NONE
highlight NonText guifg=NONE guibg=NONE gui=NONE ctermfg=NONE ctermbg=NONE cterm=NONE
highlight EndOfBuffer guifg=NONE guibg=NONE ctermfg=NONE ctermbg=NONE
highlight LineNr guifg=NONE guibg=NONE gui=NONE ctermfg=NONE ctermbg=NONE cterm=NONE
highlight CursorLineNr guifg=NONE guibg=NONE gui=NONE ctermfg=NONE ctermbg=NONE cterm=NONE
highlight CursorLine term=NONE cterm=NONE gui=NONE guibg=NONE ctermbg=NONE
highlight CursorColumn guibg=NONE ctermbg=NONE
highlight ColorColumn guibg=NONE ctermbg=NONE
highlight Visual guifg=NONE guibg=NONE ctermfg=NONE ctermbg=NONE gui=reverse cterm=reverse
" Every match turned over; the cursor, turned over too, shows inside it.
highlight Search guifg=NONE guibg=NONE gui=reverse ctermfg=NONE ctermbg=NONE cterm=reverse
highlight CurSearch guifg=NONE guibg=NONE gui=reverse,bold ctermfg=NONE ctermbg=NONE cterm=reverse,bold
highlight IncSearch guifg=NONE guibg=NONE gui=reverse ctermfg=NONE ctermbg=NONE cterm=reverse
highlight Substitute guifg=NONE guibg=NONE gui=reverse ctermfg=NONE ctermbg=NONE cterm=reverse
highlight MatchParen guifg=NONE guibg=NONE gui=reverse ctermfg=NONE ctermbg=NONE cterm=reverse
highlight Pmenu guifg=NONE guibg=NONE ctermfg=NONE ctermbg=NONE
highlight PmenuSel guifg=NONE guibg=NONE gui=bold,reverse ctermfg=NONE ctermbg=NONE cterm=bold,reverse
highlight PmenuSbar guibg=NONE ctermbg=NONE
highlight PmenuThumb guibg=NONE ctermbg=NONE gui=reverse cterm=reverse
highlight DocPopup guifg=NONE guibg=NONE ctermfg=NONE ctermbg=NONE
highlight DocBorder guifg=NONE guibg=NONE ctermfg=NONE ctermbg=NONE

" Code: the words of the language and the types bold, what is said about the code and
" the preprocessor in italics, everything else plain.
highlight Comment guifg=NONE gui=italic ctermfg=NONE cterm=italic
highlight Constant guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
highlight String guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
highlight Identifier guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
highlight Function guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
highlight Statement guifg=NONE gui=bold ctermfg=NONE cterm=bold
highlight PreProc guifg=NONE gui=italic ctermfg=NONE cterm=italic
highlight Type guifg=NONE gui=bold ctermfg=NONE cterm=bold
highlight Special guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
highlight Underlined guifg=NONE gui=underline ctermfg=NONE cterm=underline
highlight Todo guifg=NONE guibg=NONE gui=bold,reverse ctermfg=NONE ctermbg=NONE cterm=bold,reverse
highlight Error guifg=NONE guibg=NONE gui=underline ctermfg=NONE ctermbg=NONE cterm=underline
highlight ErrorMsg guifg=NONE guibg=NONE gui=bold,underline,reverse ctermfg=NONE ctermbg=NONE cterm=bold,underline,reverse
highlight WarningMsg guifg=NONE guibg=NONE gui=bold ctermfg=NONE ctermbg=NONE cterm=bold
highlight ModeMsg guifg=NONE gui=bold ctermfg=NONE cterm=bold
highlight MoreMsg guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
highlight Question guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
highlight Directory guifg=NONE gui=bold ctermfg=NONE cterm=bold
highlight Title guifg=NONE gui=bold ctermfg=NONE cterm=bold
highlight Folded guifg=NONE guibg=NONE gui=underline ctermfg=NONE ctermbg=NONE cterm=underline
highlight Conceal guifg=NONE guibg=NONE gui=underline ctermfg=NONE ctermbg=NONE cterm=underline
highlight FoldColumn guifg=NONE guibg=NONE ctermfg=NONE ctermbg=NONE
highlight SignColumn guibg=NONE ctermbg=NONE
highlight StatusLine guifg=NONE guibg=NONE gui=bold,reverse ctermfg=NONE ctermbg=NONE cterm=bold,reverse
highlight StatusLineNC guifg=NONE guibg=NONE gui=reverse ctermfg=NONE ctermbg=NONE cterm=reverse
highlight TabLine guifg=NONE guibg=NONE gui=underline ctermfg=NONE ctermbg=NONE cterm=underline
highlight TabLineSel guifg=NONE guibg=NONE gui=bold,reverse ctermfg=NONE ctermbg=NONE cterm=bold,reverse
highlight TabLineFill guifg=NONE guibg=NONE gui=NONE ctermfg=NONE ctermbg=NONE cterm=NONE
highlight VertSplit guifg=NONE guibg=NONE gui=NONE ctermfg=NONE ctermbg=NONE cterm=NONE
highlight WinSeparator guifg=NONE guibg=NONE gui=NONE ctermfg=NONE ctermbg=NONE cterm=NONE
highlight WildMenu guifg=NONE guibg=NONE gui=bold,reverse ctermfg=NONE ctermbg=NONE cterm=bold,reverse
highlight SpellBad guisp=NONE gui=underline cterm=underline
highlight SpellCap guisp=NONE gui=underline cterm=underline
highlight SpellRare guisp=NONE gui=underline cterm=underline
highlight SpellLocal guisp=NONE gui=underline cterm=underline

" Two files side by side (vimdiff, nvim -d), with no + and - to tell: added in bold,
" changed underlined, the change itself bold, slanted and underlined, the filler
" opposite an addition struck through. A diff as text (git diff, git log -p) is plain, as on paper: the + and
" - in the first column say it; the headers and @@ are bold by the syntax's links.
highlight DiffAdd guifg=NONE guibg=NONE gui=bold ctermfg=NONE ctermbg=NONE cterm=bold
highlight DiffChange guifg=NONE guibg=NONE gui=underline ctermfg=NONE ctermbg=NONE cterm=underline
highlight DiffDelete guifg=NONE guibg=NONE gui=strikethrough ctermfg=NONE ctermbg=NONE cterm=strikethrough
highlight DiffText guifg=NONE guibg=NONE gui=bold,italic,underline ctermfg=NONE ctermbg=NONE cterm=bold,italic,underline
highlight diffAdded guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
highlight diffRemoved guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
highlight diffChanged guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
highlight! link NormalFloat DocPopup
highlight! link FloatBorder DocBorder

" Markdown headings by level: the first two turned over, then bold, then underlined.
highlight markdownH1 guifg=NONE guibg=NONE gui=bold,reverse ctermfg=NONE ctermbg=NONE cterm=bold,reverse
highlight markdownH2 guifg=NONE guibg=NONE gui=reverse ctermfg=NONE ctermbg=NONE cterm=reverse
highlight markdownH3 guifg=NONE gui=bold ctermfg=NONE cterm=bold
highlight markdownH4 guifg=NONE gui=bold ctermfg=NONE cterm=bold
highlight markdownH5 guifg=NONE gui=underline ctermfg=NONE cterm=underline
highlight markdownH6 guifg=NONE gui=underline ctermfg=NONE cterm=underline
highlight markdownLinkText guifg=NONE gui=underline ctermfg=NONE cterm=underline

highlight DiagnosticError guifg=NONE guibg=NONE gui=bold ctermfg=NONE ctermbg=NONE cterm=bold
highlight DiagnosticWarn guifg=NONE guibg=NONE gui=bold ctermfg=NONE ctermbg=NONE cterm=bold
highlight DiagnosticInfo guifg=NONE guibg=NONE gui=italic ctermfg=NONE ctermbg=NONE cterm=italic
highlight DiagnosticHint guifg=NONE guibg=NONE gui=italic ctermfg=NONE ctermbg=NONE cterm=italic
highlight DiagnosticUnderlineError guisp=NONE gui=undercurl cterm=undercurl
highlight DiagnosticUnderlineWarn guisp=NONE gui=underline cterm=underline
highlight DiagnosticUnnecessary guifg=NONE gui=italic ctermfg=NONE cterm=italic
highlight! link DiagnosticVirtualTextError DiagnosticError
highlight! link DiagnosticVirtualTextWarn DiagnosticWarn
highlight! link DiagnosticVirtualTextInfo DiagnosticInfo
highlight! link DiagnosticVirtualTextHint DiagnosticHint

" Neovim's own groups, coloured by its defaults: the same one ink. Vim has no such
" groups, and some of the names and blend it would refuse.
if has('nvim')
  highlight Added guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
  highlight Changed guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
  highlight Removed guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
  highlight! link @diff.plus Added
  highlight! link @diff.minus Removed
  highlight! link @diff.delta Changed
  highlight QuickFixLine guifg=NONE guibg=NONE gui=italic ctermfg=NONE ctermbg=NONE cterm=italic
  " The picker (config/nvim/lua/picker): its > marks the row, nothing under it; the
  " line of the hit in its preview bold.
  highlight PickerCurrent guifg=NONE guibg=NONE gui=NONE ctermfg=NONE ctermbg=NONE cterm=NONE
  highlight PickerPreviewLine guifg=NONE gui=bold ctermfg=NONE cterm=bold
  highlight OkMsg guifg=NONE gui=bold ctermfg=NONE cterm=bold
  highlight DiagnosticOk guifg=NONE gui=NONE ctermfg=NONE cterm=NONE
  highlight PreInsert guifg=NONE gui=italic ctermfg=NONE cterm=italic
  highlight FloatShadow guibg=NONE ctermbg=NONE blend=80
  highlight FloatShadowThrough guibg=NONE ctermbg=NONE blend=100
  highlight PmenuShadow guibg=NONE ctermbg=NONE blend=90
  highlight PmenuShadowThrough guibg=NONE ctermbg=NONE blend=100
  " The git signs (config/nvim/plugin/gitsigns.lua) colour the line number as well:
  " bold there, as the + ~ - beside it already say which; a slanted or underlined
  " number would read worse.
  highlight GitSignAdd guifg=NONE gui=bold ctermfg=NONE cterm=bold
  highlight GitSignChange guifg=NONE gui=bold ctermfg=NONE cterm=bold
  highlight GitSignDelete guifg=NONE gui=bold ctermfg=NONE cterm=bold
endif
