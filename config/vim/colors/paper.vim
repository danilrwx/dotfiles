" paper: the colours of these dotfiles, as a colour scheme of Vim's own. Being one,
" it is loaded again by Vim whenever 'background' changes, Vim's change on the
" terminal's answer included: light is ink on paper (config/themes/light/vim.vim),
" dark is the terminal's own colours with a few groups made quieter.
highlight clear
if exists('syntax_on')
  syntax reset
endif
let g:colors_name = 'paper'

if &background ==# 'light'
  execute 'source' fnameescape(expand('<sfile>:p:h:h:h') . '/themes/light/vim.vim')
else
  highlight LineNr ctermfg=8 ctermbg=NONE
  highlight CursorLineNr ctermfg=8 ctermbg=NONE
  highlight DocPopup ctermfg=15 ctermbg=16
  highlight DocBorder ctermfg=8 ctermbg=16
  highlight Pmenu ctermfg=7 ctermbg=235
  highlight PmenuSel ctermfg=15 ctermbg=238 cterm=bold
  highlight PmenuSbar ctermbg=235
  highlight PmenuThumb ctermbg=240
endif
