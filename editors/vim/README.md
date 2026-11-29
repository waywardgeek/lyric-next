# Vim support for Lyric

This is a small Vim runtime, not a plugin-manager dependency. It provides lexical
highlighting and `:make` quickfix integration. Highlight groups follow your
colorscheme; no keys, indentation policy, or colorscheme are changed.

## Install

Prerequisites: Vim 8 or later, Python 3, and the repository's .NET 10 toolchain.
Complete the compiler's normal restore/build setup first. The check adapter uses
`dotnet build --no-restore`; it will not download missing packages automatically.

From the repository root, inspect and back up any existing destination files,
then copy:

```sh
mkdir -p ~/.vim/ftdetect ~/.vim/ftplugin ~/.vim/syntax ~/.vim/compiler
cp editors/vim/ftdetect/lyric.vim ~/.vim/ftdetect/
cp editors/vim/ftplugin/lyric.vim ~/.vim/ftplugin/
cp editors/vim/syntax/lyric.vim ~/.vim/syntax/
cp editors/vim/compiler/lyric.vim ~/.vim/compiler/
cp editors/vim/lyric-check.py ~/.vim/
```

Enable filetype plugins in your vimrc if not already enabled:

```vim
filetype plugin on
```

`syntax enable` is recommended for general Vim use but not required here: the
Lyric filetype plugin also loads its syntax and, if absent, Vim's default syntax
colors. Existing highlight definitions are not replaced.

**Extension collision:** Vim normally associates `.ly` with LilyPond. This
opt-in detector assigns all `.ly` buffers to Lyric instead. If you also edit
LilyPond, omit the detector and use `:setfiletype lyric` in an untyped buffer or
`:set filetype=lyric` to override detection explicitly.

By default, the checker finds a Lyric checkout above the source file and uses
`DOTNET` from the environment, or `dotnet` on PATH. For a non-PATH SDK, or sources
outside the checkout, put settings like these in your vimrc or a personal
`~/.vim/plugin/lyric-local.vim` file (substitute your own paths):

```vim
let g:lyric_root = '/path/to/lyric-next'
let g:lyric_dotnet = '/path/to/dotnet'
```

Settings must exist before opening the buffer. After changing them, run
`:compiler lyric` in existing Lyric buffers. Reopen existing files or run
`:set filetype=lyric` after first installation. The compiler plugin is buffer-local.

## Use

```vim
:write
:make
:copen
:cnext
:cprevious
```

`:make` builds the current Release compiler and checks the **saved current file**.
It does not compile generated C or execute your program. Use `:make!` to populate
the list without automatically jumping to the first error. `:cc` jumps to the
current entry; Enter on an entry in the quickfix window also opens its location.
A successful check replaces the old errors with an empty list. Lyric currently
reports the first diagnostic, so usually fix it and repeat; quickfix supports
multiple reports when available. No automatic buffer save is imposed.

The Python adapter decodes JSON-quoted compiler filenames and converts the
compiler's absolute byte offset to Vim's one-based byte column. Spaces, quotes,
and Unicode work. Tabs/newlines in filenames are explicitly unsupported by this
line-oriented quickfix transport. Build/setup failures remain visible in command output. Non-diagnostic lines
are excluded from quickfix; an empty list alone does not establish build success.
The adapter preserves failure exit status and never checks a stale assembly
after a failed build. The build changes normal `compiler/bin` and `compiler/obj`
products, just as a command-line build does.

Highlighting is lexical, not semantic validation: type names and some grammar
forms may be highlighted even when not yet supported by semantic checking.
Strings (including triple-quoted strings), byte/symbol literals, comments,
numbers, keywords and operators are recognized. Interpolated-string contents are
colored as string text, not parsed recursively as embedded expressions.

## Verify and remove

From the repository root:

```sh
DOTNET=/path/to/dotnet python3 editors/vim/test.py
```

The headless test checks detection against Vim's built-in `.ly` association,
syntax groups, a real unknown-name diagnostic with Unicode before the error and
a quoted filename, next/previous quickfix navigation, and a valid program. It
uses temporary files and the actual Release compiler; it never runs Lyric code.
This is not a visual assessment of your terminal colors or accessibility.

To uninstall, remove only the five files copied above and any local settings
file you created; restore their backups if you replaced previous versions.
The repository copy remains the source for updates. No automatic installer or
background service is involved.

## Existing Make targets

In a Lyric buffer you can use your own Makefile instead of the check adapter:

```vim
:setlocal makeprg=make
:make billtest
```

The compiler error format accepts raw `"file.ly":line:column: error ...`
diagnostics as well as adapter records, and excludes build chatter from quickfix.
Run `:compiler lyric` to restore the default check-only command. If your target
calls `./run`, it **will execute the program** after a successful compilation;
that is different from the default adapter. Your target controls SDK setup too.

Raw diagnostic parsing does not JSON-decode escaped filenames and treats columns
as byte columns. For unusual escaped paths or errors after multibyte characters,
use the default adapter for accurate navigation. No compiler format was changed.

## Optional no-red dark colorscheme

`colors/lyric-clear.vim` uses white, light blue, cyan, yellow and gray on a dark
background. Errors use bold/underline as well as color. It also covers search,
quickfix selection, diff and spelling groups instead of leaving their red defaults.
This is a starting point for users who have difficulty seeing red, not a guarantee
of accessibility for every person or terminal.

```sh
mkdir -p ~/.vim/colors
cp editors/vim/colors/lyric-clear.vim ~/.vim/colors/
```

Enable immediately with `:colorscheme lyric-clear`, and add `colorscheme
lyric-clear` to your vimrc to persist it. Remove that line or select another
colorscheme to undo. RGB and 256-color values are explicit; basic terminal mode
uses the terminal's own white/gray/blue/cyan/yellow palette, whose appearance can
vary. No `termguicolors` or terminal settings are forced. Plugins with their own
explicit colors may require separate overrides.
