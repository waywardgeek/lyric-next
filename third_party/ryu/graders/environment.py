#!/usr/bin/env python3
"""Retained setup regression: isolate candidates and fingerprint consumed inputs.

The file-copy checks use a tiny working filesystem fixture. The optional real
compiler probe proves candidate selection through a named lexical diagnostic;
it does not execute malformed Lyric or count arbitrary process failure as success.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile

from candidate_environment import compiler_environment_hashes, stage_candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='ryu-environment-') as temporary:
        root = Path(temporary)
        installed = root / 'installed'
        installed.mkdir()
        compiler = installed / 'lyric.dll'
        compiler.write_bytes(b'filesystem fixture, not an executable')
        library = installed / 'stdlib'
        (library / 'ryu').mkdir(parents=True)
        (library / 'ryu' / 'old.ly').write_text('old')
        formatter = library / 'format.ly'
        formatter.write_text('format')
        before = compiler_environment_hashes(compiler)
        (library / 'ryu' / 'old.ly').write_text('replaced bundled source')
        assert compiler_environment_hashes(compiler) == before
        formatter.write_text('changed formatter')
        assert compiler_environment_hashes(compiler) != before
        candidate = root / 'candidate'
        candidate.mkdir()
        (candidate / 'new.ly').write_text('candidate')
        (root / 'fixture').mkdir()
        staged = stage_candidate(root / 'fixture', compiler, candidate)
        assert (staged.parent / 'stdlib/ryu/new.ly').read_text() == 'candidate'
        assert not (staged.parent / 'stdlib/ryu/old.ly').exists()
        assert (library / 'ryu/old.ly').exists()

        # Use the real candidate for all normal declarations, with one additional
        # lexically invalid file. The diagnostic must identify that supplied file.
        (root / 'real').mkdir()
        staged = stage_candidate(root / 'real', args.compiler, args.candidate)
        marker = staged.parent / 'stdlib/ryu/candidate_marker.ly'
        marker.write_text('package std.ryu\n`\n')
        client = root / 'main.ly'
        client.write_text('package main\nfunc main() {}\n')
        result = subprocess.run(
            [args.dotnet, str(staged), '--check', str(client)],
            capture_output=True, text=True, timeout=120)
        assert result.returncode != 0, 'malformed supplied candidate was ignored'
        assert 'candidate_marker.ly' in result.stderr, result.stderr
        assert 'LYC' in result.stderr, result.stderr
    print('PASS candidate replacement, installation isolation, environment hashing, and real candidate selection')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
