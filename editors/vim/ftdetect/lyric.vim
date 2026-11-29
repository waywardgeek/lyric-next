" Opt in to Lyric for *.ly, overriding Vim's built-in LilyPond association.
augroup lyric_filetype
  autocmd!
  autocmd BufRead,BufNewFile *.ly set filetype=lyric
augroup END
