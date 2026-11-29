" :make checks the saved current buffer; it never runs the program.
if exists('current_compiler')
  finish
endif
let current_compiler = 'lyric'
let s:adapter = expand('<sfile>:p:h:h') . '/lyric-check.py'
let &l:makeprg = 'python3 ' . shellescape(s:adapter)
if exists('g:lyric_root')
  let &l:makeprg .= ' --root ' . shellescape(expand(g:lyric_root))
endif
if exists('g:lyric_dotnet')
  let &l:makeprg .= ' --dotnet ' . shellescape(expand(g:lyric_dotnet))
endif
let &l:makeprg .= ' %:S'
" Accept both normalized adapter output and raw diagnostics from make targets.
" Ignore build chatter so quickfix entries represent diagnostics, not log lines.
let &l:errorformat = '%f' . "\t" . '%l' . "\t" . '%c' . "\t" . '%m'
let &l:errorformat .= ',"%f":%l:%c: error %m'
let &l:errorformat .= ',%-G%.%#'
