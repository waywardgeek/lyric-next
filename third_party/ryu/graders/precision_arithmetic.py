#!/usr/bin/env python3
"""Independent full-product oracle for Ryu precision block arithmetic."""
import argparse
from candidate_environment import stage_candidate
from pathlib import Path
import random
import re
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--compiler', required=True)
    parser.add_argument('--soa', action='store_true')
    parser.add_argument('--debug', action='store_true')
    parser.add_argument('--unsafe', action='store_true')
    parser.add_argument('--optimization', choices=('0', '1', '2', '3'), default='0')
    args = parser.parse_args()
    rng = random.Random(192128)
    maximum = (1 << 64) - 1
    rows = []
    for shift in range(128, 181):
        rows.extend([(0, maximum, maximum, maximum, shift),
                     (maximum, maximum, maximum, maximum, shift),
                     (maximum, 0, maximum, 0, shift),
                     (maximum, maximum, 0, maximum, shift)])
        for _ in range(30):
            rows.append(tuple(rng.getrandbits(64) for _ in range(4)) + (shift,))
    # Construct factors whose shifted products land exactly beside decimal
    # quotient boundaries. This checks reciprocal rounding, not only random
    # multiplication. ceil(v*2^shift/maximum) is a fitting factor whenever v
    # is in the reachable range; the oracle verifies the construction too.
    for shift in range(128, 181):
        largest = (maximum * ((1 << 192) - 1)) >> shift
        targets = [0, 1, (1 << 32), (1 << 64), largest]
        targets += [rng.randrange(largest + 1) for _ in range(40)]
        for target in targets:
            multiple = (target // 1_000_000_000) * 1_000_000_000
            for value in (target, multiple - 1, multiple, multiple + 1):
                if not 0 <= value <= largest:
                    continue
                factor = ((value << shift) + maximum - 1) // maximum
                assert factor < (1 << 192)
                assert (maximum * factor) >> shift == value
                rows.append((maximum, factor & maximum,
                             (factor >> 64) & maximum, factor >> 128, shift))
    expected = []
    for numerator, low, middle, high, shift in rows:
        factor = low + (middle << 64) + (high << 128)
        expected.append(str(((numerator * factor) >> shift) % 1_000_000_000))
    source = 'alias std.ryu as ryu\nconst rows: [(u64,u64,u64,u64,u32)] = [\n'
    source += ',\n'.join('(' + ','.join(f'{value}u{32 if i == 4 else 64}' for i, value in enumerate(row)) + ')' for row in rows)
    source += ''']
func main() {
    for row in rows {
        let result = ryu.mul_shift_mod_billion(row.0, row.1, row.2, row.3, row.4)
        println(f"{result}")
    }
}
'''
    flags = (['--soa'] if args.soa else []) + (['--debug'] if args.debug else [])
    flags += ['-O' + args.optimization]
    if args.unsafe:
        flags.append('--unsafe')
    with tempfile.TemporaryDirectory(prefix='ryu-precision-arithmetic-') as directory:
        root = Path(directory)
        staged_compiler = stage_candidate(root, Path(args.compiler), args.candidate)
        program = root / 'main.ly'
        executable = root / 'program'
        def compile_program(text):
            program.write_text(text)
            result = subprocess.run([args.dotnet, str(staged_compiler), str(program), '-o', str(executable)] + flags, capture_output=True, timeout=300)
            assert result.returncode == 0 and not result.stdout and not result.stderr, result
        compile_program(source)
        actual = subprocess.run([str(executable)], capture_output=True, timeout=120)
        assert actual.returncode == 0 and not actual.stderr, actual
        wanted = ('\n'.join(expected) + '\n').encode()
        assert actual.stdout == wanted, 'precision full-product mismatch'
        # Invalid unsafe inputs are outside the contract, not diagnostic tests.
        for invalid in (() if args.unsafe else (127, 181)):
            compile_program('alias std.ryu as ryu\nfunc main() { let result = ryu.mul_shift_mod_billion(1, 1, 1, 1, ' + str(invalid) + '); println(f"{result}") }\n')
            rejected = subprocess.run([str(executable)], capture_output=True, timeout=30)
            assert rejected.returncode == 1 and not rejected.stdout, rejected
            diagnostic = rejected.stderr.decode()
            assert re.fullmatch(r'.+:\d+:\d+: runtime error LYR010: assertion failed\n(?:  in "[^"\n]+"\n)*', diagnostic), diagnostic
    refusals = 0 if args.unsafe else 2
    print(f'PASS: {len(rows)} exact precision products; {refusals} intended refusals')


if __name__ == '__main__':
    main()
