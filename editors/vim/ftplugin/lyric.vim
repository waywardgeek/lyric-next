" Buffer-local settings only; leave indentation and mappings to the user.
if exists('b:did_ftplugin')
  finish
endif
let b:did_ftplugin = 1
setlocal commentstring=//\ %s
compiler lyric
" Also support users who enable filetype plugins but not global syntax loading.
if !exists('b:current_syntax')
  if !hlexists('Statement')
    runtime syntax/syncolor.vim
  endif
  runtime! syntax/lyric.vim
endif
let b:undo_ftplugin = 'setlocal commentstring< makeprg< errorformat< | unlet! b:did_ftplugin'
