" paper: the one colour scheme of these dotfiles (config/themes/light/vim.vim): the
" terminal's own text on its own ground, told apart by weight, slope, underline and
" reverse, so it sits in any terminal theme, light or dark.
highlight clear
if exists('syntax_on')
  syntax reset
endif
let g:colors_name = 'paper'
execute 'source' fnameescape(expand('<sfile>:p:h:h:h') . '/themes/light/vim.vim')
