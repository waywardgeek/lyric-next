#!/usr/bin/env python3
"""Check exact unsigned wide products against independent Python integers.

Both emitted implementations are executed: the host extension and the portable
limb path forced with -U__SIZEOF_INT128__. Unsafe observations deliberately live
outside assertions, whose entire conditions are erased in unsafe programs.
"""
import argparse
from pathlib import Path
import random
import subprocess
import tempfile


def run(command, *, success=True):
    result = subprocess.run(command, text=True, capture_output=True)
    if success and result.returncode != 0:
        raise AssertionError(f"{command}\n{result.stdout}\n{result.stderr}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dotnet", required=True)
    parser.add_argument("--compiler", required=True)
    args = parser.parse_args()
    compiler = [args.dotnet, str(Path(args.compiler).resolve())]
    mask = (1 << 64) - 1
    edges = [0, 1, 2, (1 << 32) - 1, 1 << 32, (1 << 32) + 1,
             (1 << 63) - 1, 1 << 63, mask - 1, mask]
    pairs = [(a, b) for a in edges for b in edges]
    randomizer = random.Random(270064)
    pairs += [(randomizer.getrandbits(64), randomizer.getrandbits(64))
              for _ in range(128)]
    source = '''func product(a: u64, b: u64) -> (u64, u64) {
    return mul_wide_u64(a, b)
}
func operand(value: u64, marker: i32) -> u64 {
    if marker == 1 { println("left") }
    if marker == 2 { println("right") }
    return value
}
func verify(a: u64, b: u64, expected_low: u64, expected_high: u64) {
    let (low, high) = product(a, b)
    if low != expected_low { println("bad low") }
    if high != expected_high { println("bad high") }
}
func main() {
    let (low, high) = mul_wide_u64(operand(3, 1), operand(7, 2))
    if low != 21 { println("bad ordered low") }
    if high != 0 { println("bad ordered high") }
'''
    for left, right in pairs:
        value = left * right
        source += f"    verify({left}, {right}, {value & mask}, {value >> 64})\n"
    source += '    println("wide ok")\n}\n'
    executions = 0
    with tempfile.TemporaryDirectory(prefix="lyric-wide-multiply-") as directory:
        root = Path(directory)
        fixture = root / "wide.ly"
        fixture.write_text(source)
        for unsafe in (False, True):
            for soa in (False, True):
                for optimization in (0, 3):
                    options = [f"-O{optimization}"]
                    if unsafe:
                        options.append("--unsafe")
                    if soa:
                        options.append("--soa")
                    emitted = run(compiler + ["--emit-c", *options, str(fixture)])
                    c_file = root / "wide.c"
                    c_file.write_text(emitted.stdout)
                    for portable in (False, True):
                        executable = root / "wide"
                        command = ["cc", "-std=c11", f"-O{optimization}"]
                        if portable:
                            command.append("-U__SIZEOF_INT128__")
                        command += [str(c_file), "-lm", "-o", str(executable)]
                        run(command)
                        result = run([str(executable)])
                        assert result.stdout == "left\nright\nwide ok\n", result.stdout
                        assert result.stderr == "", result.stderr
                        executions += 1
        refusals = [
            'func main() { let _ = mul_wide_u64(1) }',
            'func main() { let _ = mul_wide_u64(1, 2, 3) }',
            'func main() { let x: i64 = 1; let _ = mul_wide_u64(x, 2) }',
            'func main() { let _ = mul_wide_u64(1.0, 2) }',
        ]
        for text in refusals:
            fixture.write_text(text + "\n")
            result = run(compiler + ["--check", str(fixture)], success=False)
            assert result.returncode != 0 and "LYC" in result.stderr, result.stderr
    print(f"wide multiply: {executions} executions, {len(pairs)} products each, "
          f"{len(refusals)} static refusals passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
