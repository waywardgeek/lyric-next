#!/usr/bin/env python3
"""Grade a supplied Lyric Ryu source directory using Python exact integers.

The compiler is supplied separately. No reference implementation fallback is
permitted. Copying the candidate into a disposable project supplies the module
layout; it does not alter the candidate or implement its arithmetic.
"""
import argparse
from candidate_environment import stage_candidate
from pathlib import Path
import random
import re
import shutil
import subprocess
import tempfile


def cases():
    # Word boundaries and numerator extremes exercise carry and discarded bits.
    numerators = [0, 1, 3, (1 << 24) - 1, (1 << 26) - 1]
    factors = [0, 1, (1 << 32) - 1, 1 << 32, (1 << 32) + 1,
               (1 << 59) - 1, (1 << 61) - 1]
    shifts = [33, 34, 51, 52, 57, 60, 63]
    result = []
    for m in numerators:
        for factor in factors:
            for shift in shifts:
                expected = (m * factor) >> shift
                if expected < (1 << 32):
                    result.append((m, factor, shift, expected))
    rng = random.Random(2301)
    while len(result) < 400:
        m = rng.randrange(1 << 26)
        factor = rng.randrange(1 << 61)
        shift = rng.randrange(33, 64)
        expected = (m * factor) >> shift
        if expected < (1 << 32):
            result.append((m, factor, shift, expected))
    return result


def checked(command, cwd):
    completed = subprocess.run(command, cwd=cwd, capture_output=True, timeout=180)
    if completed.returncode != 0:
        raise AssertionError(
            f"Command failed ({completed.returncode}): {command}\n"
            f"stdout={completed.stdout!r}\nstderr={completed.stderr!r}")
    return completed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dotnet', required=True, type=Path)
    parser.add_argument('--compiler', required=True, type=Path)
    parser.add_argument('--candidate', required=True, type=Path,
                        help='Candidate library source directory containing arithmetic.ly')
    parser.add_argument('--soa', action='store_true')
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    dotnet = args.dotnet.resolve(strict=True)
    compiler = args.compiler.resolve(strict=True)
    candidate = args.candidate.resolve(strict=True)
    assert (candidate / 'arithmetic.ly').is_file()
    samples = cases()
    with tempfile.TemporaryDirectory(prefix='ryu-arithmetic-') as temporary:
        root = Path(temporary)
        compiler = stage_candidate(root, compiler, candidate)
        lines = ['alias std.ryu as ryu', 'func main() {']
        for m, factor, shift, _ in samples:
            lines.append(
                f'    println(to_string(ryu.mul_shift_32({m}u32, {factor}u64, {shift}u32)))')
        # Exact powers/remainders provide an oracle independent of the port.
        rng = random.Random(2302)
        values = [0, 1, 2, 5, 25, 125, 5 ** 13, 1 << 31, (1 << 32) - 1]
        values += [rng.randrange(1 << 32) for _ in range(64)]
        divisibility = []
        for value in values:
            for exponent in [0, 1, 2, 5, 13, 14, 31]:
                answer = value % (2 ** exponent) == 0
                divisibility.append(answer)
                lines.append(f'    println(to_string(ryu.multiple_of_power_of_2({value}u32, {exponent}u32)))')
            if value != 0:
                for exponent in [0, 1, 2, 5, 13, 14, 31, (1 << 32) - 1]:
                    # 5**14 exceeds u32.max; avoid constructing a gigantic power.
                    answer = exponent < 14 and value % (5 ** exponent) == 0
                    divisibility.append(answer)
                    lines.append(f'    println(to_string(ryu.multiple_of_power_of_5({value}u32, {exponent}u32)))')
        scales = []
        for helper, limit, base, bits in [
            ('pow5_bits', 3528, 5, True),
            ('log10_pow2', 1650, 2, False),
            ('log10_pow5', 2620, 5, False),
        ]:
            variable = f'exponent_{helper}'
            lines += [f'    var {variable} = 0u32',
                      f'    while {variable} <= {limit}u32 {{',
                      f'        println(to_string(ryu.{helper}({variable})))',
                      f'        {variable} = {variable} + 1u32', '    }']
            for exponent in range(limit + 1):
                power = base ** exponent
                scales.append(power.bit_length() if bits else len(str(power)) - 1)
        tables = []
        for inverse, count in [(True, 55), (False, 47)]:
            helper = 'mul_pow5_inv_div_pow2' if inverse else 'mul_pow5_div_pow2'
            for exponent in range(count):
                power = 5 ** exponent
                if inverse:
                    factor = (1 << (power.bit_length() - 1 + 59)) // power + 1
                else:
                    shift = power.bit_length() - 61
                    factor = power >> shift if shift >= 0 else power << -shift
                for numerator in [0, 1, 1234567, (1 << 26) - 1]:
                    tables.append((numerator * factor) >> 60)
                    lines.append(
                        f'    println(to_string(ryu.{helper}('
                        f'{numerator}u32, {exponent}u32, 60u32)))')
        lines.append('}')
        (root / 'main.ly').write_text('\n'.join(lines) + '\n')
        command = [str(dotnet), str(compiler), str(root / 'main.ly'), '-o', str(root / 'probe')]
        if args.soa:
            command.append('--soa')
        if args.debug:
            command.append('--debug')
        built = checked(command, root)
        assert built.stdout == b'' and built.stderr == b'', (built.stdout, built.stderr)
        executed = checked([str(root / 'probe')], root)
        expected = ''.join(f'{value}\n' for _, _, _, value in samples).encode('ascii')
        expected += ''.join(str(value).lower() + '\n' for value in divisibility).encode('ascii')
        expected += ''.join(f'{value}\n' for value in scales).encode('ascii')
        expected += ''.join(f'{value}\n' for value in tables).encode('ascii')
        assert executed.stderr == b'', executed.stderr
        assert executed.stdout == expected, (
            'Exact arithmetic output mismatch', executed.stdout, expected)
        # These are programming-error contracts, not arbitrary failure tests.
        invalid = [
            ('numerator-bound', 1 << 26, 0, 33, 'LYR010', 'assertion failed'),
            ('factor-bound', 0, 1 << 61, 33, 'LYR010', 'assertion failed'),
            ('shift-low', 1, 1, 32, 'LYR010', 'assertion failed'),
            ('shift-high', 1, 1, 64, 'LYR010', 'assertion failed'),
            ('result-overflow', (1 << 26) - 1, (1 << 61) - 1, 33,
             'LYR005', 'integer conversion outside u32 range'),
        ]
        invalid = [
            (name, f'ryu.mul_shift_32({m}u32, {factor}u64, {shift}u32)', code, message)
            for name, m, factor, shift, code, message in invalid
        ]
        invalid += [
            ('inverse-index', 'ryu.mul_pow5_inv_div_pow2(1u32, 55u32, 60u32)', 'LYR010', 'assertion failed'),
            ('power-index', 'ryu.mul_pow5_div_pow2(1u32, 47u32, 60u32)', 'LYR010', 'assertion failed'),
            ('five-zero', 'ryu.multiple_of_power_of_5(0u32, 0u32)', 'LYR010', 'assertion failed'),
            ('two-shift-width', 'ryu.multiple_of_power_of_2(1u32, 32u32)', 'LYR010', 'assertion failed'),
            ('pow5-bits-bound', 'ryu.pow5_bits(3529u32)', 'LYR010', 'assertion failed'),
            ('log2-bound', 'ryu.log10_pow2(1651u32)', 'LYR010', 'assertion failed'),
            ('log5-bound', 'ryu.log10_pow5(2621u32)', 'LYR010', 'assertion failed'),
        ]
        for name, expression, code, message in invalid:
            (root / 'main.ly').write_text(
                'alias std.ryu as ryu\nfunc main() {\n'
                f'    println(to_string({expression}))\n'
                '}\n')
            (root / 'probe').unlink()
            built = checked(command, root)
            assert built.stdout == b'' and built.stderr == b'', (name, built)
            rejected = subprocess.run([str(root / 'probe')], cwd=root,
                                      capture_output=True, timeout=180)
            assert rejected.returncode == 1, (name, rejected.returncode, rejected.stderr)
            assert rejected.stdout == b'', (name, rejected.stdout)
            lines = rejected.stderr.decode('utf-8', errors='strict').splitlines()
            diagnostic = (r'"[^"]+":\d+:\d+: runtime error '
                          + re.escape(code + ': ' + message))
            assert lines and re.fullmatch(diagnostic, lines[0]), (name, lines)
            assert all(re.fullmatch(r'  in "[^"]+"', line) for line in lines[1:]), (name, lines)
    print(f'PASS: {len(samples)} multiply/shift + {len(divisibility)} divisibility + {len(scales)} scale + {len(tables)} table cases; {len(invalid)} intended rejections')


if __name__ == '__main__':
    main()
