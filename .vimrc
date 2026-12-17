" ── 1. Basics ─────────────────────────────────────────────────────────────────

let mapleader = ' '
filetype plugin indent on

set laststatus=0
set hidden
set hlsearch
set incsearch
set undofile
set undodir=~/.vim/undo//
call mkdir(expand('~/.vim/undo'), 'p')

" Store swap files and backups outside the directories being edited.
let s:vim_state = (empty($XDG_STATE_HOME) ? expand('~/.local/state') : $XDG_STATE_HOME) .. '/vim'
call mkdir(s:vim_state .. '/swap', 'p', 0700)
call mkdir(s:vim_state .. '/backup', 'p', 0700)
let &directory = escape(s:vim_state .. '/swap', ',') .. '//'
let &backupdir = escape(s:vim_state .. '/backup', ',') .. '//'

" Do not wait a full second after Esc for the rest of a key code.
set ttimeout
set ttimeoutlen=50

" Bundled optional packages: gc commenting, % over if/endif and tags.
silent! packadd! comment
silent! packadd! matchit

let g:c_syntax_for_h = 1


" ── 2. Editing ────────────────────────────────────────────────────────────────

set autoindent
set expandtab
set tabstop=2
set shiftwidth=2
set softtabstop=2


" ── 3. Completion ─────────────────────────────────────────────────────────────

" Native word/tag completion; C also offers include-based omni completion.
if exists('+autocomplete')
  set autocomplete
endif
set completeopt=menuone,noselect,noinsert
silent! set completeopt+=fuzzy
silent! set completeopt+=popup
set pumheight=12
set wildoptions=pum


" ── 4. Display ────────────────────────────────────────────────────────────────

syntax off
set number norelativenumber nocursorline nocursorcolumn
highlight! link LineNr Normal
highlight! link CursorLineNr Normal


" ── 5. Tags and Go ────────────────────────────────────────────────────────────

set tags=./tags;,tags
let g:scip_tags_cached_go = 1
let g:scip_tags_update_command = shellescape(expand('~/dotfiles/bin/scip-tags-update'))
command! Tags ScipTagsUpdate


" ── 6. Clipboard ──────────────────────────────────────────────────────────────

" A plain yank also goes to the clipboard through bin/clip.
function! CopyText(text) abort
  call system(shellescape(expand('~/dotfiles/bin/clip')), a:text)
endfunction

function! CopyPosition() abort
  call CopyText(expand('%') .. ':' .. line('.'))
endfunction

function! OnYank() abort
  if v:event.operator ==# 'y' && v:event.regname ==# ''
    call CopyText(join(v:event.regcontents, "\n") .. (v:event.regtype == 'V' ? "\n" : ''))
  endif
endfunction

function! RestorePosition() abort
  let pos = getpos("'\"")
  if &buftype == '' && pos[1] > 0 && pos[1] <= line('$')
    call setpos('.', pos)
  endif
endfunction


" ── 7. Playbook ───────────────────────────────────────────────────────────────

" In ~/playbook.sh (prefix p in tmux), Enter sends the line or the selection to the
" tmux pane below and runs it.
function! Playbook(first, last) abort
  if empty($TMUX)
    echo 'playbook: not inside tmux'
    return
  endif
  let target = shellescape(get(g:, 'playbook_target', '{last}'))
  for text in getline(a:first, a:last)
    if text =~ '\S'
      call system('tmux send-keys -t ' .. target .. ' -l -- ' .. shellescape(text))
      call system('tmux send-keys -t ' .. target .. ' Enter')
    endif
  endfor
endfunction

function! PlaybookMappings() abort
  nnoremap <buffer> <silent> <CR> :call Playbook(line('.'), line('.'))<CR>j
  xnoremap <buffer> <silent> <CR> :<C-u>call Playbook(line("'<"), line("'>"))<CR>
endfunction


" ── 8. Autocommands ───────────────────────────────────────────────────────────

function! s:UpdateWhitespaceHighlight() abort
  let pattern = '\s\+\%#\@<!$'
  let matches = filter(getmatches(), {_, match -> match.group ==# 'ErrorMsg' &&
        \ get(match, 'pattern', '') ==# pattern})
  if &l:filetype ==# 'diff'
    for match in matches
      call matchdelete(match.id)
    endfor
  elseif empty(matches)
    call matchadd('ErrorMsg', pattern)
  endif
endfunction

" A file opened from the shell enters history on read or first save.
function! s:RememberShellFile() abort
  if empty($DOTFILES_IDE_REMEMBER) || expand('%:p') !=# $DOTFILES_IDE_RECENT_FILE
        \ || !filereadable($DOTFILES_IDE_RECENT_FILE)
    return
  endif
  let args = [$DOTFILES_IDE_REMEMBER, 'file', $DOTFILES_IDE_RECENT_CONTEXT, $DOTFILES_IDE_RECENT_FILE]
  call system(join(map(args, {_, arg -> shellescape(arg)}), ' '))
  if v:shell_error == 0
    unlet $DOTFILES_IDE_REMEMBER
  endif
endfunction

augroup native_config
  autocmd!

  " Every buffer.
  autocmd BufReadPost * call RestorePosition()
  autocmd BufReadPost,BufWritePost * call s:RememberShellFile()
  autocmd TextYankPost * call OnYank()
  " A blank context line in a patch starts with a space.
  autocmd VimEnter,WinEnter,BufWinEnter,FileType * call s:UpdateWhitespaceHighlight()
  " Languages.
  autocmd FileType c,cpp setlocal omnifunc=ccomplete#Complete path+=/usr/local/include
  autocmd FileType go nnoremap <buffer> <silent> gd <C-]>
  autocmd FileType markdown setlocal wrap linebreak
  autocmd BufRead,BufNewFile playbook.sh call PlaybookMappings()
augroup END
call s:UpdateWhitespaceHighlight()


" ── 9. Keys ───────────────────────────────────────────────────────────────────

" Moving and the screen.
nnoremap <C-d> <C-d>zz
nnoremap <C-u> <C-u>zz
nnoremap <C-l> <Cmd>nohlsearch<Bar>diffupdate<CR><C-l>

" <leader>: buffers, tags and copy position.
nnoremap <leader>b :ls<CR>:buffer<Space>
nnoremap <silent> <leader>t :tselect /<C-r><C-w><CR>
nnoremap <silent> <leader>T <Cmd>Tags<CR>
nnoremap <silent> <leader>dd <Cmd>call CopyPosition()<CR>
