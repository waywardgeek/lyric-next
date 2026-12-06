#!/usr/bin/env python3
"""Independent full-integer oracle for portable wide multiplication and shifts."""
import argparse
from candidate_environment import stage_candidate
from pathlib import Path
import random
import re
import shutil
import subprocess
import tempfile


def run(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0 and result.stderr == '', result
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--dotnet', required=True)
    parser.add_argument('--compiler', required=True)
    parser.add_argument('--soa', action='store_true')
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    mask = (1 << 64) - 1
    boundaries = [0, 1, 2, (1 << 32) - 1, 1 << 32, (1 << 32) + 1,
                  (1 << 63) - 1, 1 << 63, mask - 1, mask]
    pairs = [(left, right) for left in boundaries for right in boundaries]
    rng = random.Random(64023)
    pairs.extend((rng.getrandbits(64), rng.getrandbits(64)) for _ in range(1000))
    scaled = []
    for index in range(4000):
        numerator = rng.getrandbits(55)
        factor = rng.getrandbits(128)
        distance = rng.randrange(65, 128)
        answer = (numerator * factor) >> distance
        if answer <= mask:
            scaled.append((numerator, factor & mask, factor >> 64, distance, answer))
    scaled_rows = ',\n'.join(f'({m}u64, {lo}u64, {hi}u64, {shift}u32)'
                             for m, lo, hi, shift, answer in scaled)
    rows = ',\n'.join(f'({left}u64, {right}u64)' for left, right in pairs)
    table_lines = []
    table_expected = []
    for inverse, count in [(True, 342), (False, 326)]:
        helper = 'mul_double_inverse' if inverse else 'mul_double_power'
        for index in range(count):
            power = 5 ** index
            bits = power.bit_length()
            if inverse:
                factor = (1 << (bits - 1 + 125)) // power + 1
            else:
                shift = bits - 125
                factor = power >> shift if shift >= 0 else power << -shift
            for numerator in [0, 1, (1 << 53) + 1, (1 << 55) - 1]:
                table_lines.append(f'    println(f"{{ryu.{helper}({numerator}u64, {index}u32, 125u32)}}")')
                table_expected.append(f'{(numerator * factor) >> 125}\n')
    source = '''alias std.ryu as ryu
const inputs: [(u64, u64)] = [ROWS]
const scaled_inputs: [(u64, u64, u64, u32)] = [SCALED]
func main() {
    for operands in inputs {
        let product = ryu.multiply_wide(operands.0, operands.1)
        println(f"{product.low} {product.high}")
        var distance: u32 = 1
        while distance < 64u32 {
            let shifted = ryu.shift_wide_low(product, distance)
            println(f"{shifted}")
            distance += 1
        }
    }
    for terms in scaled_inputs {
        let answer = ryu.mul_shift_64(terms.0, terms.1, terms.2, terms.3)
        println(f"{answer}")
    }
}
'''.replace('ROWS', rows).replace('SCALED', scaled_rows)
    source = source.rstrip()[:-1] + '\n' + '\n'.join(table_lines) + '\n}\n'
    expected = []
    for left, right in pairs:
        product = left * right
        expected.append(f'{product & mask} {product >> 64}\n')
        expected.extend(f'{(product >> distance) & mask}\n' for distance in range(1, 64))
    expected.extend(f'{answer}\n' for m, lo, hi, shift, answer in scaled)
    expected.extend(table_expected)
    with tempfile.TemporaryDirectory(prefix='ryu-wide-') as directory:
        root = Path(directory)
        staged_compiler = stage_candidate(root, Path(args.compiler), args.candidate)
        program = root / 'main.ly'
        program.write_text(source)
        executable = root / 'wide'
        command = [args.dotnet, str(staged_compiler), str(program), '-o', str(executable)]
        if args.soa:
            command.append('--soa')
        if args.debug:
            command.append('--debug')
        assert run(command) == ''
        assert run([str(executable)]) == ''.join(expected), 'wide arithmetic output mismatch'
        refusals = [
            'ryu.shift_wide_low(pair, 0u32)',
            'ryu.shift_wide_low(pair, 64u32)',
            'ryu.mul_shift_64(36028797018963968u64, 0u64, 0u64, 120u32)',
            'ryu.mul_shift_64(1u64, 0u64, 0u64, 64u32)',
            'ryu.mul_shift_64(1u64, 0u64, 0u64, 128u32)',
            'ryu.mul_shift_64(36028797018963967u64, 18446744073709551615u64, 18446744073709551615u64, 65u32)',
            'ryu.mul_double_inverse(1u64, 342u32, 125u32)',
            'ryu.mul_double_power(1u64, 326u32, 125u32)',
        ]
        for refusal in refusals:
            program.write_text('alias std.ryu as ryu\nfunc main() {\n'
                               '    let pair = ryu.multiply_wide(1u64, 1u64)\n'
                               f'    let invalid = {refusal}\n'
                               '    println(f"{invalid}")\n}\n')
            executable.unlink()
            assert run(command) == ''
            failure = subprocess.run([str(executable)], capture_output=True, text=True, timeout=120)
            assert failure.returncode == 1 and failure.stdout == '', failure
            lines = failure.stderr.splitlines()
            assert lines and re.fullmatch(r'"[^"]+":\d+:\d+: runtime error LYR010: assertion failed', lines[0]), lines
            assert all(re.fullmatch(r'  in "[^"]+"', line) for line in lines[1:]), lines
    print(f'PASS: {len(pairs)} full products, {len(pairs) * 63} shifts, {len(scaled)} scaled products, {len(table_expected)} table results; 8 intended rejections')


if __name__ == '__main__':
    main()
