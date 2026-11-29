#!/usr/bin/env python3
"""Build and check one saved file, translating JSON diagnostic paths for Vim.

The compiler owns diagnostic meaning. This adapter only translates its transport
and Unicode character columns to Vim byte columns; it never executes user code.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def diagnostic(line):
    """Return a quickfix record, or None for non-diagnostic output."""
    try:
        filename, end = json.JSONDecoder().raw_decode(line)
    except ValueError:
        return None
    if not isinstance(filename, str):
        return None
    match = re.fullmatch(r':(\d+):(\d+): (error .*) \(byte (\d+)\)', line[end:])
    if match is None:
        return None
    if any(character in filename for character in '\t\r\n'):
        raise ValueError('quickfix paths cannot contain tabs or newlines')
    line_number, _, message, offset = match.groups()
    data = Path(filename).read_bytes()
    offset = int(offset)
    # ByteOffset is zero-based; Vim columns are one-based byte positions.
    column = offset - data.rfind(b'\n', 0, offset)
    return f'{filename}\t{line_number}\t{column}\t{message}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path)
    parser.add_argument('--dotnet', default=os.environ.get('DOTNET', 'dotnet'))
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    root = args.root.resolve() if args.root else next(
        (parent for parent in source.parents
         if (parent / 'compiler/Lyric.csproj').is_file()), None)
    if root is None or not (root / 'compiler/Lyric.csproj').is_file():
        raise ValueError('set g:lyric_root to the Lyric checkout for external files')
    # No automatic package restore/download. Follow the repo prerequisite setup.
    build = subprocess.run(
        [args.dotnet, 'build', str(root / 'compiler/Lyric.csproj'), '-c', 'Release',
         '--no-restore', '--nologo', '--tl:off'], cwd=root,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if build.returncode:
        print(build.stdout, end='')
        return build.returncode
    result = subprocess.run(
        [args.dotnet, str(root / 'compiler/bin/Release/net10.0/Lyric.dll'),
         '--check', str(source)], cwd=root, capture_output=True, text=True)
    for line in (result.stdout + result.stderr).splitlines():
        print(diagnostic(line) or line)
    return result.returncode


if __name__ == '__main__':
    try:
        status = main()
    except (OSError, ValueError) as error:
        print(f'lyric-check: {error}')
        status = 2
    sys.exit(status if status >= 0 else 128 - status)
