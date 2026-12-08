#!/usr/bin/env python3
"""Retained read-only reference semantics and native execution checks.

Usage: python3 graders/ch20/const_ref.py COMPILER [ARG ...]
Positive checks require exit zero and empty stdout/stderr, without normalization.
Native cases require exit zero, exact marker stdout and empty stderr in four layouts.
"""
import pathlib
import subprocess
import sys
import tempfile


POSITIVE = [
    ("generic-const", "func inspect<T>(item:const ref T)->T { return item }\nfunc f()->u8 { let n:u8 = 7; return inspect(const ref n) }"),
    ("split-const", "func inspect(item:const ref u8)->u8\nfunc inspect(item:const ref u8)->u8 { return item }\nfunc f()->u8 { let n:u8 = 7; return inspect(const ref n) }"),
    ("immutable-array", """
func first(bytes:const ref [u8])->u8 { return bytes[0]; }
func exercise()->u8 {
    let storage:[u8] = [65];
    let bytes = const ref storage;
    return first(const ref bytes);
}
"""),
    ("const-forwarding", """
func first(bytes:const ref [u8])->u8 { return bytes[0]; }
func relay(bytes:const ref [u8])->u8 {
    let view = const ref bytes;
    return first(const ref view);
}
"""),
    ("writable-to-const", """
func first(bytes:const ref [u8])->u8 { return bytes[0]; }
func relay(bytes:ref [u8])->u8 { return first(ref bytes); }
"""),
]


# The parameter contract supplies permission for plain ref call arguments.
# Keep the earlier explicit const-ref cases as compatibility checks.
POSITIVE += [
    (name + "-plain-ref", source.replace("(const ref ", "(ref "))
    for name, source in list(POSITIVE)
]
POSITIVE.append(("immutable-field", """
struct Input { bytes:[u8] }
func first(bytes:const ref [u8])->u8 { return bytes[0] }
func f()->u8 {
    let storage = Input { bytes:[65] };
    let input = const ref storage;
    return first(ref input.bytes);
}
"""))

# Permission failures must be diagnosed, not accepted or reported as crashes.
NEGATIVE = {
    "const-field-deferred": ("struct View { item:const ref u8 }", "LYC306"),
    "generic-split-mode": ("func inspect<T>(item:const ref T)->T\nfunc inspect<T>(item:T)->T { return item }", "LYC342"),
    "later-growth": (
        "func grow(bytes:ref [u8])->u8 { bytes.resize(9); return 0 }\n"
        "func use(item:const ref u8, ignored:u8)->u8 { return item }\n"
        "func f()->u8 { var bytes:[u8] = [7]; return use(const ref bytes[0], grow(ref bytes)) }", "LYC326"),
    "plain-ref-later-growth": (
        "func grow(bytes:ref [u8])->u8 { bytes.resize(9); return 0 }\n"
        "func use(item:const ref u8, ignored:u8)->u8 { return item }\n"
        "func f()->u8 { var bytes:[u8] = [7]; return use(ref bytes[0], grow(ref bytes)) }", "LYC326"),
    "immutable-to-writable": (
        "func sink(bytes:ref [u8]) {}\n"
        "func f() { let storage:[u8] = [7]; let bytes = const ref storage; sink(ref bytes) }", "LYC308"),
    "element-write": ("func f(bytes:const ref [u8]) { bytes[0] = 7 }", "LYC308"),
    "resize": ("func f(bytes:const ref [u8]) { bytes.resize(2) }", "LYC308"),
    "derived-writable-alias": (
        "func f(bytes:const ref [u8]) { let item = ref bytes[0] }", "LYC308"),
    "forward-const-as-writable": (
        "func sink(bytes:ref [u8]) {}\n"
        "func f(bytes:const ref [u8]) { sink(const ref bytes) }", "LYC325"),
    "reacquire-writable": (
        "func sink(bytes:ref [u8]) {}\n"
        "func f(bytes:const ref [u8]) { sink(ref bytes) }", "LYC308"),
    "annotated-escalation": (
        "func f(bytes:const ref [u8]) { let alias:ref [u8] = const ref bytes }", "LYC325"),
    "alias-write": (
        "func f(bytes:const ref [u8]) { let alias = const ref bytes; alias[0] = 9 }", "LYC308"),
}



# Const references observe original storage; explicit copies remain snapshots.
NATIVE = """
#include "lyric_native.h"
int32_t const_alias(const uint8_t *view, uint64_t view_count,
                    uint8_t *writable, uint64_t writable_count) {
    if (view_count != 1 || writable_count != 1) { return 0; }
    writable[0] = 73;
    return view[0] == 73;
}
"""

EXECUTION = """
extern "C" func const_alias(view:const ref [u8], writable:ref [u8])->i32
ffi func native_view(view:const ref [u8], writable:ref [u8])->i32 {
    return const_alias(ref view, ref writable);
}
func inspect<T>(item:const ref T)->T { return item; }
func observe(view:const ref [u8], writable:ref [u8])->u8 {
    writable[0] = 91;
    let alias = const ref view;
    return alias[0];
}
func snapshot(value:[u8], writable:ref [u8])->u8 {
    writable[0] = 42;
    return value[0];
}
func main() {
    var bytes:[u8] = [65];
    if observe(ref bytes, ref bytes) != 91 { println("bad borrow"); }
    if snapshot(copy bytes, ref bytes) != 91 { println("bad snapshot"); }
    if bytes[0] != 42 { println("bad write"); }
    if inspect(ref bytes[0]) != 42 { println("bad generic"); }
    if native_view(ref bytes, ref bytes) != 1 { println("bad native borrow"); }
    println("const references");
}
"""


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: const_ref.py COMPILER [ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric-const-ref-") as directory:
        for name, source in POSITIVE:
            path = pathlib.Path(directory) / (name + ".ly")
            path.write_text(source, encoding="utf-8")
            result = subprocess.run(
                [*compiler, "--check-library", str(path)],
                capture_output=True, text=True, timeout=30,
            )
            if result.returncode != 0 or result.stdout or result.stderr:
                raise AssertionError(
                    f"{name}: expected exit zero and empty streams\n"
                    f"exit={result.returncode}\nstdout={result.stdout}\nstderr={result.stderr}"
                )
            print("PASS " + name)
        for name, (text, diagnostic) in NEGATIVE.items():
            source = pathlib.Path(directory) / (name + ".ly")
            source.write_text(text + "\n", encoding="utf-8")
            result = subprocess.run(
                [*compiler, "--check-library", str(source)],
                capture_output=True, text=True, timeout=30)
            expected = ("error " + diagnostic + ":")
            if result.returncode != 1 or result.stdout or expected not in result.stderr:
                raise AssertionError(
                    f"{name}: expected exit 1 and {diagnostic}\n"
                    f"exit={result.returncode}\nstdout={result.stdout!r}\nstderr={result.stderr!r}")
            print("PASS " + name)
        source = pathlib.Path(directory) / "execution.ly"
        source.write_text(EXECUTION, encoding="utf-8")
        adapter = pathlib.Path(directory) / "native.c"
        adapter.write_text(NATIVE, encoding="utf-8")
        for index, flags in enumerate([[], ["--soa"], ["--debug"], ["--soa", "--debug"]]):
            executable = pathlib.Path(directory) / ("execution-" + str(index))
            build = subprocess.run(
                [*compiler, str(source), *flags, "--c-source", str(adapter), "-o", str(executable)],
                capture_output=True, text=True, timeout=60)
            if build.returncode != 0 or build.stdout or build.stderr:
                raise AssertionError(f"native build {flags}: {build}")
            run = subprocess.run([str(executable)], capture_output=True, timeout=30)
            if run.returncode != 0 or run.stdout != b"const references\n" or run.stderr:
                raise AssertionError(f"native execution {flags}: {run}")
            print("PASS native " + str(flags))


if __name__ == "__main__":
    main()
