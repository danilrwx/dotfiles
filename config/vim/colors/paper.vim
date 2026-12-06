" paper: the one colour scheme of these dotfiles, ink on paper
" (config/themes/light/vim.vim). It draws its own white, so it is the same in a
" light terminal and in a dark one.
highlight clear
if exists('syntax_on')
  syntax reset
endif
set background=light
let g:colors_name = 'paper'
execute 'source' fnameescape(expand('<sfile>:p:h:h:h') . '/themes/light/vim.vim')
