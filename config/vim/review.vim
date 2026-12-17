" Loaded by git-review in a dedicated Vim session.
let s:review = json_decode(readfile($GIT_REVIEW_DIR .. '/review.json')[0])
let s:locations = json_decode(readfile($GIT_REVIEW_DIR .. '/locations.json')[0])
let s:patch = $GIT_REVIEW_DIR .. '/changes.diff'

function! s:Anchor() abort
  if expand('%:p') !=# s:patch
    throw 'Review: select a line in the diff.'
  endif
  let anchor = get(s:review.positions, string(line('.')), {})
  if empty(anchor)
    throw 'Review: select a source line in the diff.'
  endif
  return anchor
endfunction

function! s:Diff() abort
  execute 'edit ' .. fnameescape(s:patch)
  setlocal readonly nomodifiable filetype=diff
  nnoremap <buffer> <silent> ]c <Cmd>call search('^@@ ', 'W')<CR>
  nnoremap <buffer> <silent> [c <Cmd>call search('^@@ ', 'bW')<CR>
  nnoremap <buffer> <silent> c <Cmd>ReviewComment<CR>
  nnoremap <buffer> <silent> <CR> <Cmd>call <SID>Source()<CR>
endfunction

function! s:Source() abort
  let anchor = s:Anchor()
  if anchor.new_path is v:null
    throw 'Review: this file was deleted.'
  endif
  execute 'split ' .. fnameescape(anchor.new_path)
  call cursor(anchor.worktree_line, 1)
endfunction

function! s:Comment() abort
  let anchor = s:Anchor()
  let note = $GIT_REVIEW_DRAFTS .. '/' .. line('.') .. '.md'
  if filereadable(fnamemodify(note, ':r') .. '.uploaded')
    throw 'Review: this draft is already on the forge.'
  endif
  call mkdir($GIT_REVIEW_DRAFTS, 'p', 0700)
  call writefile([json_encode(s:review)], $GIT_REVIEW_DRAFTS .. '/review.json')
  let location = anchor.new_line is v:null
        \ ? anchor.old_path .. ':' .. anchor.old_line
        \ : anchor.new_path .. ':' .. anchor.new_line
  execute 'botright split ' .. fnameescape(note)
  setlocal filetype=markdown
  let &l:statusline = 'Draft for ' .. substitute(location, '%', '%%', 'g') .. '  (:write to save)'
  setlocal laststatus=2
endfunction

function! s:Upload() abort
  if !isdirectory($GIT_REVIEW_DRAFTS)
    echo 'No saved drafts to upload.'
    return
  endif
  for buffer in getbufinfo({'bufmodified': 1})
    if stridx(buffer.name, $GIT_REVIEW_DRAFTS .. '/') == 0
      throw 'Review: save your draft buffers before uploading.'
    endif
  endfor
  let output = system('python3 ' .. shellescape($GIT_REVIEW_HELPER) ..
        \ ' upload ' .. shellescape($GIT_REVIEW_DRAFTS) ..
        \ ' ' .. shellescape($GIT_REVIEW_DIR .. '/review.json') .. ' 2>&1')
  if v:shell_error
    echoerr trim(output)
  else
    echo trim(output)
  endif
endfunction

command! ReviewDiff call s:Diff()
command! ReviewComment call s:Comment()
command! ReviewUpload call s:Upload()
command! ReviewDrafts echo $GIT_REVIEW_DRAFTS
command! ReviewLocations call setloclist(0, [], ' ', {'title': $GIT_REVIEW_TITLE, 'items': s:locations}) | lopen

ReviewDiff
