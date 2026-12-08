#!/usr/bin/env python3
"""Exercise compiler representation checks against disposable library copies."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dotnet")
    parser.add_argument("assembly", type=Path)
    args = parser.parse_args()
    assembly = args.assembly.resolve()
    original = (assembly.parent / "stdlib/errors.ly").read_text()
    status_error = "LYC304: Standard-library Status requires one nullable counted-class field."
    result_error = "LYC304: Standard-library Result requires ordered Ok(T) and Err(Status) payloads."
    cases = [
        ("valid", None, None, None),
        ("status_extra_field", "details: ErrorDetails?", "details: ErrorDetails?\n    extra: i32", status_error),
        ("status_scalar", "details: ErrorDetails?", "details: i32", status_error),
        ("result_reordered", "Ok(value:T);\n    Err(error:Status);", "Err(error:Status);\n    Ok(value:T);", result_error),
        ("result_wrong_success", "Ok(value:T);", "Ok(value:bool);", result_error),
        ("result_wrong_error", "Err(error:Status);", "Err(error:i32);", result_error),
    ]
    with tempfile.TemporaryDirectory(prefix="lyric-ch19-contract-") as temporary:
        root = Path(temporary)
        deployed = root / "compiler"
        shutil.copytree(assembly.parent, deployed)
        source = root / "source.ly"
        source.write_text("func consume(value: Result<i32>) {}\nfunc main() {}\n")
        for name, old, new, diagnostic in cases:
            library = original
            if old is not None:
                assert library.count(old) == 1, (name, old)
                library = library.replace(old, new)
            (deployed / "stdlib/errors.ly").write_text(library)
            result = subprocess.run(
                [args.dotnet, str(deployed / assembly.name), "--check", str(source)],
                capture_output=True, text=True, timeout=60,
            )
            if diagnostic is None:
                assert (result.returncode, result.stdout, result.stderr) == (0, "", ""), (name, result)
            else:
                assert result.returncode == 1 and result.stdout == "", (name, result)
                # Exactly one located semantic diagnostic, not an unrelated crash.
                location = re.escape('"' + str(deployed / "stdlib/errors.ly") + '"')
                pattern = location + r":\d+:\d+: error " + re.escape(diagnostic)
                pattern += r" \(byte \d+\)\n"
                assert re.fullmatch(pattern, result.stderr), (name, result.stderr)
            print("PASS", name)
        # Payload spelling is not part of the validated representation contract.
        # These controls exercise actual success extraction and failure forwarding.
        controls = [
            (
                "renamed-status-field",
                original.replace("details", "payload"),
                "func success() -> Status {}\n"
                "func forward() -> Status { success()?; return }\n"
                'func main() { let status = forward(); assert((const ref status).is_ok()); println("ok") }\n',
            ),
            (
                "renamed-result-fields",
                original.replace("Ok(value:T)", "Ok(item:T)")
                        .replace("Err(error:Status)", "Err(problem:Status)"),
                'func good() -> Result<i32> { return Ok(7) }\n'
                'func bad() -> Result<i32> { return Err(Status.error(StatusCode.NotFound, "missing")) }\n'
                'func extract() -> Result<i32> { let n = good()?; return Ok(n) }\n'
                'func forward() -> Result<bool> { let n = bad()?; return Ok(n == 7) }\n'
                'func main() {\n'
                '    match extract() { Ok(n) => { assert(n == 7) }\nErr(e) => { assert(false) } }\n'
                '    match forward() { Ok(n) => { assert(false) }\nErr(e) => {\n'
                '        match (const ref e).code() { StatusCode.NotFound => {}\n_ => { assert(false) } }\n'
                '        println((const ref e).message())\n'
                '    } }\n'
                '    println("ok")\n'
                '}\n',
            ),
        ]
        for name, library, program in controls:
            (deployed / "stdlib/errors.ly").write_text(library)
            source.write_text(program)
            emitted = subprocess.run(
                [args.dotnet, str(deployed / assembly.name), "--emit-c", str(source)],
                capture_output=True, text=True, timeout=60,
            )
            assert emitted.returncode == 0 and emitted.stderr == "", (name, emitted)
            c_source = root / (name + ".c")
            c_source.write_text(emitted.stdout)
            for optimization in ("-O0", "-O2"):
                executable = root / (name + optimization)
                built = subprocess.run(
                    ["cc", "-std=c11", optimization, str(c_source), "-o", str(executable)],
                    capture_output=True, text=True, timeout=60,
                )
                assert built.returncode == 0, (name, built)
                ran = subprocess.run(
                    [str(executable)], capture_output=True, text=True, timeout=30,
                )
                expected = "missing\nok\n" if name == "renamed-result-fields" else "ok\n"
                assert (ran.returncode, ran.stdout, ran.stderr) == (0, expected, ""), (name, ran)
            print("PASS", name, "two emitted-C executions")
    print(f"Chapter 19 library contract: {len(cases)} layout cases; {len(controls)} renamed-field execution controls")


if __name__ == "__main__":
    main()
