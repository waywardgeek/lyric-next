#!/usr/bin/env python3
"""Retained opaque declaration/value rejection checks.

Run: python3 graders/ch20/opaque_admission.py COMPILER [ARG ...]
Requires exit 1, empty stdout, and the stated diagnostic code/message on stderr.
Crashes, timeouts, and unrelated errors do not pass. No output normalization.
"""
import pathlib
import subprocess
import sys
import tempfile

CASES = [
    ("opaque-abi", 'extern "Rust" opaque Directory;', "LYC306", "Only the C foreign ABI"),
    ("opaque-parameter", 'extern "C" opaque Directory;\nfunc consume(value: Directory) {}', "LYC306", "Opaque types can only be used as pointer pointees"),
    ("opaque-field", 'extern "C" opaque Directory;\nstruct Holder { value: Directory; }', "LYC306", "Opaque types can only be used as pointer pointees"),
    ("opaque-array", 'extern "C" opaque Directory;\nfunc consume(value: [Directory]) {}', "LYC306", "Opaque types can only be used as pointer pointees"),
    ("opaque-nominal-mismatch", 'extern "C" opaque Directory;\nextern "C" opaque Context;\nfunc confuse(value: ptr<Directory>) -> ptr<Context> { return value; }', "LYC304", "Expected"),
    ("pointer-ordering", 'extern "C" opaque Directory; func less(a:ptr<Directory>, b:ptr<Directory>) -> bool { return a < b; }', "LYC313", "Comparison requires compatible numeric operands."),
    ("pointer-mixed-equality", 'extern "C" opaque Directory; extern "C" opaque Context; func same(a:ptr<Directory>, b:ptr<Context>) -> bool { return a == b; }', "LYC313", "Comparison requires compatible numeric operands."),
    ("opaque-indexing", 'extern "C" opaque Directory; ffi func invalid(handle:ptr<Directory>) { let _ = handle[0]; }', "LYC321", "Indexing requires an array value"),
]


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: opaque_admission.py COMPILER [ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric-opaque-admission-") as directory:
        for name, source, code, message in CASES:
            path = pathlib.Path(directory) / (name + ".ly")
            path.write_text(source + "\n", encoding="utf-8")
            result = subprocess.run(
                [*compiler, "--check-library", str(path)],
                capture_output=True, text=True, timeout=30,
            )
            if (result.returncode != 1 or result.stdout
                    or code not in result.stderr or message not in result.stderr):
                raise AssertionError(
                    f"{name}: expected exit 1, empty stdout, {code}: {message}\n"
                    f"exit={result.returncode}\nstdout={result.stdout}\nstderr={result.stderr}"
                )
            print("PASS " + name)
        path = pathlib.Path(directory) / "transport.ly"
        path.write_text('''extern "C" opaque Directory;
struct Holder { handle: ptr<Directory>; }
func relay(value: ptr<Directory>) -> ptr<Directory> { return value; }
func store(value: ptr<Directory>) -> Holder { return Holder{handle: relay(value)}; }
func array_relay(handle:ptr<Directory>) -> ptr<Directory> {
    let values = [handle];
    return values[0];
}
func absent(handle:ptr<Directory>) -> bool { return handle == null; }
func present(handle:ptr<Directory>) -> bool { return null != handle; }
func same(a:ptr<Directory>, b:ptr<Directory>) -> bool { return a == b; }

''', encoding="utf-8")
        result = subprocess.run(
            [*compiler, "--check-library", str(path)],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode != 0 or result.stdout or result.stderr:
            raise AssertionError(
                f"opaque transport: expected exit 0 and empty streams\n"
                f"exit={result.returncode}\nstdout={result.stdout}\nstderr={result.stderr}"
            )
        print("PASS opaque semantic transport")
    print(f"PASS opaque admission: {len(CASES)} specified rejections, 1 transport check")


if __name__ == "__main__":
    main()
