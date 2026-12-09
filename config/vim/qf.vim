" Load the shell list into native quickfix. The user explicitly runs :QfApply.
let s:request = json_decode(join(readfile($DOTFILES_QF_REQUEST, 'b'), "\n"))
let s:targets = {}
for s:item in s:request.items
  let s:targets[s:item.filename] = 1
endfor

set hidden noautowrite noautowriteall nomodeline
augroup dotfiles_qf_apply
  autocmd!
augroup END

function! s:LoadList() abort
  call setqflist([], ' ', {'items': s:request.items, 'idx': s:request.position, 'title': s:request.title})
endfunction

function! s:Check(...) abort
  let argv = [$DOTFILES_QF_PYTHON, $DOTFILES_QF_HELPER, 'check', $DOTFILES_QF_REQUEST] + a:000
  let output = system(join(map(argv, {_, arg -> shellescape(arg)}), ' ') .. ' 2>&1')
  if v:shell_error
    throw trim(output)
  endif
endfunction

function! s:CheckRead(path) abort
  let path = fnamemodify(a:path, ':p')
  if has_key(s:targets, path)
    call s:Check(path)
  endif
endfunction

function! s:Apply() abort
  try
    call s:Check()
    for info in getbufinfo({'bufmodified': 1})
      if has_key(s:targets, info.name)
        throw 'qf: buffer has unsaved changes: ' .. info.name
      endif
    endfor
    call s:LoadList()
    cclose
    autocmd dotfiles_qf_apply BufReadPre,BufNewFile * call s:CheckRead(expand('<afile>'))
    execute s:request.command
  catch
    echohl ErrorMsg
    echomsg v:exception
    echohl None
  finally
    autocmd! dotfiles_qf_apply
  endtry
endfunction

command! QfApply call s:Apply()
call s:LoadList()
botright copen
echomsg s:request.count .. '. Run :QfApply to execute :' .. s:request.command
