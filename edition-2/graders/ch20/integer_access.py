#!/usr/bin/env python3
"""Retained Ch20 trusted integer-pointer access.

Usage: python3 graders/ch20/integer_access.py COMPILER [ARG ...]
Compile: exit 0, empty stdout/stderr. Execute: exit 0, exact stdout
'native access\n', empty stderr. Four runtime layouts; timeouts fail.
Native static arrays supply valid bounds/lifetimes; no invalid access is executed.
"""
import pathlib
import subprocess
import sys
import tempfile


def run(command, stdout="", timeout=90):
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0 or result.stdout != stdout or result.stderr:
        raise AssertionError(f"{command!r}: exit={result.returncode}\n"
                             f"stdout={result.stdout!r}\nstderr={result.stderr!r}")


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: integer_access.py COMPILER [ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric native access ") as temporary:
        root = pathlib.Path(temporary)
        source = root / "main.ly"
        adapter = root / "adapter.c"
        declarations = []
        calls = []
        native = ['#include "lyric_native.h"']
        for tag in ("i8", "u8", "i16", "u16", "i32", "u32", "i64", "u64"):
            ctype = ("int" if tag[0] == "i" else "uint") + tag[1:] + "_t"
            before = "-7" if tag[0] == "i" else "137"
            after = "-9" if tag[0] == "i" else "193"
            declarations.append(f'''extern "C" func memory_{tag}() -> ptr<{tag}>
extern "C" func verify_{tag}() -> i32
ffi func access_{tag}() -> bool {{
    let memory = memory_{tag}()
    if memory[1] != {before} {{ return false }}
    memory[1] = {after}
    if memory[1] != {after} {{ return false }}
    return verify_{tag}() == 1
}}''')
            native.append(f'''static {ctype} data_{tag}[3] = {{ 3, {before}, 5 }};
{ctype} *memory_{tag}(void) {{ return data_{tag}; }}
int32_t verify_{tag}(void) {{
    return data_{tag}[0] == 3 && data_{tag}[1] == {after} && data_{tag}[2] == 5;
}}''')
            calls.append(f"    if !access_{tag}() {{ return }}")
        # Separate native counters expose duplicate evaluation of both operands.
        declarations.append('''extern "C" func selected_memory() -> ptr<i32>
extern "C" func selected_index() -> i32
extern "C" func selected_value() -> i32
extern "C" func verify_selection() -> i32
func split_read(p:ptr<i32>) -> i32
ffi func split_read(p:ptr<i32>) -> i32 { return p[0]; }
ffi func access_once() -> bool {
    selected_memory()[selected_index()] = selected_value()
    return verify_selection() == 1
}''')
        native.append('''static int32_t selected[2] = { 11, 13 };
static int32_t pointer_calls;
static int32_t index_calls;
static int32_t evaluation_order;
int32_t *selected_memory(void) {
    ++pointer_calls;
    evaluation_order = evaluation_order * 10 + 1;
    return selected;
}
int32_t selected_index(void) {
    ++index_calls;
    evaluation_order = evaluation_order * 10 + 2;
    return 1;
}
int32_t selected_value(void) {
    evaluation_order = evaluation_order * 10 + 3;
    return 29;
}
int32_t verify_selection(void) {
    return pointer_calls == 1 && index_calls == 1 && evaluation_order == 123
        && selected[0] == 11 && selected[1] == 29;
}''')
        calls.append("    if !access_once() { return }")
        source.write_text("\n".join(declarations) + "\nfunc main() {\n" +
                          "\n".join(calls) + '\n    println("native access")\n}\n', encoding="utf-8")
        adapter.write_text("\n".join(native) + "\n", encoding="utf-8")
        for modes in ([], ["--soa"], ["--debug"], ["--soa", "--debug"]):
            output = root / "program"
            run(compiler + [str(source)] + modes + ["--c-source", str(adapter), "-o", str(output)])
            run([str(output)], "native access\n", 15)
            print("PASS native access " + (" ".join(modes) or "AoS"))
        rejections = [
            ("ordinary-read", "func read(p:ptr<i32>) -> i32 { return p[0]; }",
             "LYC321", "trusted ffi body"),
            ("untrusted-separate-body", "ffi func read(p:ptr<i32>) -> i32;\nfunc read(p:ptr<i32>) -> i32 { return p[0]; }",
             "LYC321", "trusted ffi body"),
            ("ordinary-write", "func write(p:ptr<i32>) { p[0] = 1; }",
             "LYC321", "trusted ffi body"),
            ("checked-reference", "ffi func borrow(p:ptr<i32>) { let r = ref p[0]; }",
             "LYC323", "native pointer"),
        ]
        for name, text, code, message in rejections:
            source.write_text(text + "\n", encoding="utf-8")
            result = subprocess.run(compiler + ["--check-library", str(source)],
                                    capture_output=True, text=True, timeout=30)
            if result.returncode != 1 or result.stdout or code not in result.stderr or message not in result.stderr:
                raise AssertionError(f"{name}: expected exit 1, empty stdout, {code}: {message}\n"
                                     f"exit={result.returncode}\n{result.stdout}\n{result.stderr}")
            print("PASS native access rejection " + name)
    print("PASS native access: eight widths, single evaluation, four layouts, four rejections")


if __name__ == "__main__":
    main()
