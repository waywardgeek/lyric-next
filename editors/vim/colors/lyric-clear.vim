" High-contrast dark palette without red/magenta; no true-color requirement.
" Basic terminal colors depend on the terminal palette; 256-color/GUI values are explicit.
set background=dark
highlight clear
if exists('syntax_on')
  syntax reset
endif
let g:colors_name = 'lyric-clear'

" All colors have both RGB and terminal equivalents. Errors also use emphasis.
let s:rich = &t_Co >= 256
execute 'highlight Normal guifg=#F2F4F8 guibg=#101820 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 255 : 15) . ' ctermbg=' . (s:rich ? 233 : 0)
execute 'highlight Comment guifg=#B8C4CC guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 250 : 7) . ' ctermbg=' . 'NONE'
execute 'highlight Constant guifg=#79DCE8 guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . 'NONE'
execute 'highlight String guifg=#79DCE8 guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . 'NONE'
execute 'highlight Character guifg=#79DCE8 guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . 'NONE'
execute 'highlight Number guifg=#79DCE8 guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . 'NONE'
execute 'highlight Boolean guifg=#79DCE8 guibg=NONE gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . 'NONE'
execute 'highlight Float guifg=#79DCE8 guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . 'NONE'
execute 'highlight Identifier guifg=#F2F4F8 guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 255 : 15) . ' ctermbg=' . 'NONE'
execute 'highlight Function guifg=#A9CCFF guibg=NONE gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 153 : 12) . ' ctermbg=' . 'NONE'
execute 'highlight Statement guifg=#5FAFFF guibg=NONE gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 75 : 12) . ' ctermbg=' . 'NONE'
" Explicit link also works when global syntax loading is disabled.
highlight! link Keyword Statement
execute 'highlight PreProc guifg=#A9CCFF guibg=NONE gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 153 : 12) . ' ctermbg=' . 'NONE'
execute 'highlight Type guifg=#A9CCFF guibg=NONE gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 153 : 12) . ' ctermbg=' . 'NONE'
execute 'highlight Special guifg=#FFE480 guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 222 : 11) . ' ctermbg=' . 'NONE'
execute 'highlight Underlined guifg=#79DCE8 guibg=NONE guisp=#79DCE8 gui=underline term=underline cterm=underline ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . 'NONE'
execute 'highlight Ignore guifg=#B8C4CC guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 250 : 7) . ' ctermbg=' . 'NONE'
execute 'highlight Error guifg=#FFE480 guibg=#243440 guisp=#FFE480 gui=bold,underline term=bold,underline cterm=bold,underline ctermfg=' . (s:rich ? 222 : 11) . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight ErrorMsg guifg=#FFE480 guibg=#101820 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 222 : 11) . ' ctermbg=' . (s:rich ? 233 : 0)
execute 'highlight WarningMsg guifg=#FFE480 guibg=#101820 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 222 : 11) . ' ctermbg=' . (s:rich ? 233 : 0)
execute 'highlight Todo guifg=#101820 guibg=#FFE480 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 222 : 11)
execute 'highlight NonText guifg=#B8C4CC guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 250 : 7) . ' ctermbg=' . 'NONE'
execute 'highlight SpecialKey guifg=#B8C4CC guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 250 : 7) . ' ctermbg=' . 'NONE'
execute 'highlight EndOfBuffer guifg=#B8C4CC guibg=NONE gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 250 : 7) . ' ctermbg=' . 'NONE'
execute 'highlight Directory guifg=#79DCE8 guibg=NONE gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . 'NONE'
execute 'highlight LineNr guifg=#B8C4CC guibg=#101820 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 250 : 7) . ' ctermbg=' . (s:rich ? 233 : 0)
execute 'highlight CursorLineNr guifg=#FFE480 guibg=#243440 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 222 : 11) . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight CursorLine guifg=NONE guibg=#243440 gui=NONE term=NONE cterm=NONE ctermfg=' . 'NONE' . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight CursorColumn guifg=NONE guibg=#243440 gui=NONE term=NONE cterm=NONE ctermfg=' . 'NONE' . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight ColorColumn guifg=NONE guibg=#243440 gui=NONE term=NONE cterm=NONE ctermfg=' . 'NONE' . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight SignColumn guifg=#B8C4CC guibg=#101820 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 250 : 7) . ' ctermbg=' . (s:rich ? 233 : 0)
execute 'highlight FoldColumn guifg=#79DCE8 guibg=#101820 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . (s:rich ? 233 : 0)
execute 'highlight Folded guifg=#79DCE8 guibg=#243440 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight Visual guifg=#101820 guibg=#A9CCFF gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 153 : 12)
execute 'highlight Search guifg=#101820 guibg=#FFE480 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 222 : 11)
execute 'highlight IncSearch guifg=#101820 guibg=#79DCE8 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 116 : 14)
execute 'highlight CurSearch guifg=#101820 guibg=#79DCE8 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 116 : 14)
execute 'highlight MatchParen guifg=#101820 guibg=#79DCE8 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 116 : 14)
execute 'highlight QuickFixLine guifg=#101820 guibg=#A9CCFF gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 153 : 12)
execute 'highlight StatusLine guifg=#101820 guibg=#79DCE8 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 116 : 14)
execute 'highlight StatusLineNC guifg=#F2F4F8 guibg=#243440 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 255 : 15) . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight VertSplit guifg=#B8C4CC guibg=#243440 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 250 : 7) . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight WinSeparator guifg=#B8C4CC guibg=#243440 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 250 : 7) . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight TabLine guifg=#F2F4F8 guibg=#243440 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 255 : 15) . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight TabLineSel guifg=#101820 guibg=#79DCE8 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 116 : 14)
execute 'highlight TabLineFill guifg=#B8C4CC guibg=#243440 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 250 : 7) . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight Pmenu guifg=#F2F4F8 guibg=#243440 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 255 : 15) . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight PmenuSel guifg=#101820 guibg=#79DCE8 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 116 : 14)
execute 'highlight PmenuSbar guifg=NONE guibg=#243440 gui=NONE term=NONE cterm=NONE ctermfg=' . 'NONE' . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight PmenuThumb guifg=NONE guibg=#B8C4CC gui=NONE term=NONE cterm=NONE ctermfg=' . 'NONE' . ' ctermbg=' . (s:rich ? 250 : 7)
execute 'highlight Title guifg=#FFE480 guibg=NONE gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 222 : 11) . ' ctermbg=' . 'NONE'
execute 'highlight MoreMsg guifg=#79DCE8 guibg=NONE gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . 'NONE'
execute 'highlight Question guifg=#79DCE8 guibg=NONE gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . 'NONE'
execute 'highlight ModeMsg guifg=#F2F4F8 guibg=NONE gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 255 : 15) . ' ctermbg=' . 'NONE'
execute 'highlight WildMenu guifg=#101820 guibg=#FFE480 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 222 : 11)
execute 'highlight DiffAdd guifg=#101820 guibg=#79DCE8 gui=NONE term=NONE cterm=NONE ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 116 : 14)
execute 'highlight DiffChange guifg=#F2F4F8 guibg=#243440 gui=underline term=underline cterm=underline ctermfg=' . (s:rich ? 255 : 15) . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight DiffDelete guifg=#FFE480 guibg=#243440 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 222 : 11) . ' ctermbg=' . (s:rich ? 236 : 0)
execute 'highlight DiffText guifg=#101820 guibg=#FFE480 gui=bold term=bold cterm=bold ctermfg=' . (s:rich ? 233 : 0) . ' ctermbg=' . (s:rich ? 222 : 11)
execute 'highlight SpellBad guifg=#FFE480 guibg=NONE guisp=#FFE480 gui=underline term=underline cterm=underline ctermfg=' . (s:rich ? 222 : 11) . ' ctermbg=' . 'NONE'
execute 'highlight SpellCap guifg=#79DCE8 guibg=NONE guisp=#79DCE8 gui=underline term=underline cterm=underline ctermfg=' . (s:rich ? 116 : 14) . ' ctermbg=' . 'NONE'
execute 'highlight SpellRare guifg=#A9CCFF guibg=NONE guisp=#A9CCFF gui=underline term=underline cterm=underline ctermfg=' . (s:rich ? 153 : 12) . ' ctermbg=' . 'NONE'
execute 'highlight SpellLocal guifg=#F2F4F8 guibg=NONE guisp=#F2F4F8 gui=underline term=underline cterm=underline ctermfg=' . (s:rich ? 255 : 15) . ' ctermbg=' . 'NONE'
unlet s:rich
