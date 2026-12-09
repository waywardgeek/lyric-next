#!/usr/bin/env python3
"""Retained Ch20 integer-pointer transport: real C storage, no Lyric dereference.

Usage: python3 graders/ch20/integer_pointer.py COMPILER [ARG ...]
Compilation must exit zero with empty streams. Executables must exit zero,
print exactly 'integer pointers\n', and have empty stderr. Timeouts fail.
Native storage is static: no comparison observes an ended object lifetime.
"""
import pathlib
import subprocess
import sys
import tempfile


def run(command, stdout="", timeout=90):
    result = subprocess.run(command, text=True, capture_output=True, timeout=timeout)
    if result.returncode != 0 or result.stdout != stdout or result.stderr:
        raise AssertionError(f"{command!r}: exit={result.returncode}\n"
                             f"stdout={result.stdout!r}\nstderr={result.stderr!r}")


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: integer_pointer.py COMPILER [ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric integer pointer ") as temporary:
        root = pathlib.Path(temporary)
        source = root / "main.ly"
        adapter = root / "adapter.c"
        # These exclusions survive the later trusted memory-access slice.
        rejections = [
            ("boolean-pointee", "func reject(p:ptr<bool>) {}",
             "LYC306", "fixed-width numeric, plain-data record, or opaque pointee"),
            ("cross-width", "func reject(p:ptr<i8>) -> ptr<i16> { return p; }",
             "LYC304", "Expected"),
            ("ordering", "func reject(a:ptr<i8>, b:ptr<i8>) -> bool { return a < b; }",
             "LYC313", "Comparison requires compatible numeric operands."),
        ]
        for name, text, code, message in rejections:
            source.write_text(text + "\n", encoding="utf-8")
            result = subprocess.run(
                compiler + ["--check-library", str(source)],
                text=True, capture_output=True, timeout=30,
            )
            if (result.returncode != 1 or result.stdout
                    or code not in result.stderr or message not in result.stderr):
                raise AssertionError(f"{name}: expected exit 1, empty stdout, {code}: {message}\n"
                                     f"exit={result.returncode}\n{result.stdout}\n{result.stderr}")
            print("PASS integer-pointer rejection " + name)
        declarations = []
        statements = []
        native = ['#include "lyric_native.h"']
        # Different C widths exercise the generated shared prototype, not casts.
        for tag in ("i8", "u8", "i16", "u16", "i32", "u32", "i64", "u64"):
            ctype = ("int" if tag[0] == "i" else "uint") + tag[1:] + "_t"
            declarations.append(f'''extern "C" func get_{tag}() -> ptr<{tag}>
extern "C" func verify_{tag}(resource: ptr<{tag}>) -> i32
extern "C" func empty_{tag}() -> ptr<{tag}>
func relay_{tag}(resource: ptr<{tag}>) -> ptr<{tag}> {{
    return resource
}}
ffi func check_{tag}() -> i32 {{
    let resource = get_{tag}()
    if resource == null {{
        return 0
    }}
    let items = [relay_{tag}(resource)]
    if items[0] != resource {{
        return 0
    }}
    if empty_{tag}() != null {{
        return 0
    }}
    return verify_{tag}(items[0])
}}''')
            native.append(f'''static {ctype} storage_{tag} = 7;
{ctype} *get_{tag}(void) {{
    return &storage_{tag};
}}
{ctype} *empty_{tag}(void) {{
    return 0;
}}
int32_t verify_{tag}({ctype} *resource) {{
    return resource == &storage_{tag} && *resource == 7;
}}''')
            statements.append(f"    if check_{tag}() != 1 {{\n        return\n    }}")
        source.write_text("\n".join(declarations) + "\nfunc main() {\n" +
                          "\n".join(statements) + '\n    println("integer pointers")\n}\n')
        adapter.write_text("\n".join(native) + "\n")
        for modes in ([], ["--soa"], ["--debug"], ["--soa", "--debug"]):
            output = root / "program"
            run(compiler + [str(source)] + modes +
                ["--c-source", str(adapter), "-o", str(output)])
            run([str(output)], "integer pointers\n", 15)
            print("PASS integer-pointer transport " + (" ".join(modes) or "AoS"))
    print("PASS integer-pointer transport: eight widths, four layouts")


if __name__ == "__main__":
    main()
