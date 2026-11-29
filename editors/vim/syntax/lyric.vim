" Lexical highlighting, not a second parser or a semantic validity check.
if exists('b:current_syntax')
  finish
endif
syntax case match
syntax keyword lyricKeyword func class struct enum interface relation destructor import impl as is type typeof where owns refs ref self from pub let var if else for in while match matchtype return break continue yield extends
syntax keyword lyricConstant true false null
syntax keyword lyricType unit bool string u8 u16 u32 u64 i8 i16 i32 i64 f32 f64
syntax match lyricNumber '\<\d\%([0-9_]\)*\%(\.[0-9_]\+\)\?\%([ui]\%(8\|16\|32\|64\)\|f\%(32\|64\)\)\?\>'
syntax match lyricOperator '[-+*/%=!<>|&^~?:]'
syntax match lyricEscape '\\\%([nrt0\\"'']\|x[0-9A-Fa-f]\{2}\|u{[0-9A-Fa-f]\{1,6}}\)' contained
syntax region lyricString start='"' skip='\\.' end='"' contains=lyricEscape
syntax region lyricString start='"""' end='"""' contains=lyricEscape
syntax region lyricCharacter start="'" skip='\\.' end="'" oneline contains=lyricEscape
syntax region lyricSymbol start='`' end='`' oneline
syntax match lyricComment '//.*$' contains=lyricTodo,@Spell
syntax keyword lyricTodo TODO FIXME NOTE XXX contained
highlight default link lyricKeyword Keyword
highlight default link lyricConstant Constant
highlight default link lyricType Type
highlight default link lyricNumber Number
highlight default link lyricOperator Operator
highlight default link lyricEscape SpecialChar
highlight default link lyricString String
highlight default link lyricCharacter Character
highlight default link lyricSymbol String
highlight default link lyricComment Comment
highlight default link lyricTodo Todo
let b:current_syntax = 'lyric'
