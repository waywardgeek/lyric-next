#!/usr/bin/env python3
"""Demonstrate Chapter 21 floating-point behavior using a Release compiler.

Build first with make spin21. Uses only local tools and temporary files; it
never runs invalid unsafe code. This walkthrough is not the full grader suite.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile


VALUES = '''func main() {
    let rounded = 16777217f32;
    if rounded == 16777216f32 {
        println("binary32 rounds at its own width");
    }
    let negative_zero = -0.0f64;
    if 1f64 / negative_zero < 0f64 {
        println("negative zero keeps its sign");
    }
    let fraction = -0.75f64;
    if (fraction as u8) == 0u8 {
        println("truncate before checking the range");
    }
}
'''

REJECTION = '''func narrow(value: f64) -> i8 {
    return value as i8;
}
func main() {
    let rejected = narrow(128f64);
    println("unexpected success");
}
'''

EXPECTED = (
    b"binary32 rounds at its own width\n"
    b"negative zero keeps its sign\n"
    b"truncate before checking the range\n"
)


def run(command):
    return subprocess.run(command, capture_output=True, timeout=30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dotnet", help="installed dotnet executable")
    parser.add_argument("--candidate-root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    assembly = args.candidate_root.resolve() / "compiler/bin/Release/net10.0/Lyric.dll"
    compiler = [args.dotnet, str(assembly)]

    # Context-manager cleanup also runs when compilation or an assertion fails.
    with tempfile.TemporaryDirectory(prefix="lyric-spin21-") as temporary:
        root = Path(temporary)
        for name, text in (("values", VALUES), ("reject", REJECTION)):
            source = root / f"{name}.ly"
            source.write_text(text, encoding="utf-8")
            # No --unsafe: the rejection demonstration requires safe mode.
            built = run(compiler + [str(source), "-o", str(root / name)])
            if built.returncode != 0 or built.stdout or built.stderr:
                raise SystemExit(f"Native build failed for {name}: {built}")

        values = run([str(root / "values")])
        if (values.returncode, values.stdout, values.stderr) != (0, EXPECTED, b""):
            raise SystemExit(f"Unexpected floating-point results: {values}")
        print(values.stdout.decode("utf-8"), end="", flush=True)

        # Demand the intended located failure, including both stack frames.
        # Arbitrary nonzero exits, timeouts, or crashes are not successful checks.
        rejected = run([str(root / "reject")])
        diagnostics = (
            b"LYR005: integer conversion outside i8 range",
            b'reject.ly":2:18:',
            b'  in "narrow"\n  in "main"\n',
        )
        if (rejected.returncode != 1 or rejected.stdout
                or any(fragment not in rejected.stderr for fragment in diagnostics)):
            raise SystemExit(f"Unexpected conversion rejection: {rejected}")
        print("out-of-range conversion rejected before the C integer cast", flush=True)
    print("Temporary sources and executables removed.", flush=True)


if __name__ == "__main__":
    main()
