#!/usr/bin/env python3
"""Headless integration checks; requires Vim, Python 3 and the repo's .NET SDK."""
import os
from pathlib import Path
import subprocess
import tempfile

runtime = Path(__file__).resolve().parent
root = runtime.parents[1]
dotnet = os.environ.get('DOTNET', 'dotnet')


def vim_string(text):
    return "'" + str(text).replace("'", "''") + "'"


with tempfile.TemporaryDirectory(prefix='lyric-vim-') as directory:
    directory = Path(directory)
    source = directory / 'a "quoted" file.ly'
    # Unicode before the error distinguishes character columns from byte columns.
    source.write_text('func main() { let café = 1; missing() }\n')
    script = directory / 'test.vim'
    report = directory / 'errors.txt'
    lines = [
        'set nomore',
        'set runtimepath^=' + str(runtime),
        'filetype plugin on',
        'let g:lyric_root = ' + vim_string(root),
        'let g:lyric_dotnet = ' + vim_string(dotnet),
        'execute "edit " . fnameescape(' + vim_string(source) + ')',
        "call assert_equal('lyric', &filetype)",
        "call assert_equal('lyric', b:current_syntax)",
        "call assert_equal('// %s', &commentstring)",
        "call assert_equal('lyricKeyword', synIDattr(synID(1, 1, 1), 'name'))",
        # Test actual keyword resolution, not merely a defined palette group.
        'set t_Co=256',
        'colorscheme lyric-clear',
        'let keyword = synIDtrans(synID(1, 1, 1))',
        "call assert_equal('Statement', synIDattr(keyword, 'name'))",
        "call assert_equal('75', synIDattr(keyword, 'fg', 'cterm'))",
        "call assert_equal('1', synIDattr(keyword, 'bold', 'cterm'))",
        'set t_Co=16',
        'colorscheme lyric-clear',
        "call assert_equal('12', synIDattr(synIDtrans(synID(1, 1, 1)), 'fg', 'cterm'))",

        'silent make!',
        'let entries = filter(getqflist(), "v:val.valid")',
        'call assert_equal(1, len(entries))',
        'if len(entries) == 1',
        '  call assert_equal(' + vim_string(source) + ', bufname(entries[0].bufnr))',
        '  call assert_equal(1, entries[0].lnum)',
        f'  call assert_equal({source.read_bytes().index(b"missing") + 1}, entries[0].col)',
        "  call assert_match('LYC', entries[0].text)",
        'endif',
        # Raw compiler output from a Make target must exclude build chatter.
        # This ordinary path intentionally differs from the JSON-escaped adapter test.
        'let raw = \'"match.ly":17:32: error LYC201: Expected a statement separator. (byte 378)\'',
        "call setqflist([], 'r', {'lines': ['./run match.ly', 'Build succeeded.', '    0 Warning(s)', 'Time Elapsed 00:00:01', raw, 'make: *** [billtest] Error 1'], 'efm': &l:errorformat})",
        'call assert_equal(1, len(getqflist()))',
        'call assert_equal(1, getqflist()[0].valid)',
        "call assert_equal('match.ly', fnamemodify(bufname(getqflist()[0].bufnr), ':t'))",
        'call assert_equal(17, getqflist()[0].lnum)',
        'call assert_equal(32, getqflist()[0].col)',
        # Independently exercise multiple quickfix records and next/previous.
        "let record = " + vim_string(source) + ' . "\t1\t1\terror LYC201: first"',
        "call setqflist([], 'r', {'lines': [record, substitute(record, 'first', 'second', '')], 'efm': &l:errorformat})",
        'cfirst', 'cnext', "call assert_equal(2, getqflist({'idx': 0}).idx)",
        'cprevious', "call assert_equal(1, getqflist({'idx': 0}).idx)",
        'call setline(1, \'let value: u32 = 12u32 // note\')',
        "call assert_equal('lyricType', synIDattr(synID(1, 12, 1), 'name'))",
        "call assert_equal('lyricNumber', synIDattr(synID(1, 18, 1), 'name'))",
        "call assert_equal('lyricComment', synIDattr(synID(1, 24, 1), 'name'))",
        'call writefile(v:errors, ' + vim_string(report) + ')',
        'if !empty(v:errors) | cquit | endif', 'qa!',
    ]
    script.write_text('\n'.join(lines) + '\n')
    result = subprocess.run(['vim', '-Nu', 'NONE', '-n', '-es', '-S', str(script)])
    if report.exists():
        print(report.read_text(), end='')
    if result.returncode:
        raise SystemExit(result.returncode)
    source.write_text('func main() {}\n')
    valid = subprocess.run(['python3', str(runtime / 'lyric-check.py'),
                            '--root', str(root), '--dotnet', dotnet, str(source)],
                           capture_output=True, text=True)
    assert valid.returncode == 0, valid.stdout + valid.stderr
    assert not valid.stdout.strip(), valid.stdout
print('PASS: detection, syntax, real diagnostic path/byte column, quickfix navigation, valid source')
