#!/usr/bin/env python3
"""Retained default-local-borrow rejection checks.

Run: python3 graders/fixit-copy/local_borrow_safety.py DOTNET COMPILER_DLL
Requires exit 1, empty stdout and a source-located intended diagnostic; crashes
and unrelated rejections are not passes. No output normalization is performed.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

CASES = {
    "nested-temporary-reference-later-argument": (
        "struct View { cell:ref u32 }\n"
        "struct Wrapper { view:View }\n"
        "var values:[u32]\n"
        "func grow()->u32 { values.resize(9); return 0 }\n"
        "func consume(wrapper:Wrapper, marker:u32) { assert(wrapper.view.cell == 1) }\n"
        "func f() { values = [1]; consume(Wrapper{view:View{cell:ref values[0]}}, grow()) }", "LYC326"),
    "callee-invalidates-temporary-contained-reference": (
        "struct View { cell:ref u32 }\n"
        "var values:[u32]\n"
        "func consume(view:View) { values.resize(9); assert(view.cell == 1) }\n"
        "func f() { values = [1]; consume(View{cell:ref values[0]}) }", "LYC326"),

    "reference-bearing-wrapper-return-remains-forbidden": (
        "struct View { cell:ref u32 }\n"
        "func forward(view:View)->View { return copy view }", "LYC343"),

    "later-argument-invalidates-temporary-contained-reference": (
        "struct View { cell:ref u32 }\n"
        "var values:[u32]\n"
        "func grow()->u32 { values.resize(9); return 0 }\n"
        "func consume(view:View, marker:u32) { assert(view.cell == 1) }\n"
        "func f() { values = [1]; consume(View{cell:ref values[0]}, grow()) }", "LYC326"),

    "call-readonly-parameter": (
        "func change(bytes:[u8]) { bytes[0] = 2 }\n"
        "func f(bytes:const ref [u8]) { change(bytes) }", "LYC308"),
    "call-static-constant": (
        "const bytes:[u8] = [1]\n"
        "func change(value:[u8]) { value[0] = 2 }\n"
        "func f() { change(bytes) }", "LYC308"),
    "call-readonly-field": (
        "struct Box { bytes:[u8] }\n"
        "func change(value:[u8]) { value[0] = 2 }\n"
        "func f(box:const ref Box) { change(box.bytes) }", "LYC308"),
    "later-argument-invalidates-borrowed-descriptor": (
        "var rows:[[u8]]\n"
        "func grow()->u32 { rows.resize(9); return 0 }\n"
        "func consume(bytes:[u8], marker:u32) { assert(bytes[0] == 1) }\n"
        "func f() { rows = [[1]]; consume(rows[0], grow()) }", "LYC326"),
    "generator-consumer-invalidates-producer-element": (
        "func inspect(values:ref [u32])->gen u32 { "
        "let element = ref values[0]; yield element; assert(element == 1u32) }\n"
        "func main() { let values = [1u32]; "
        "for number in inspect(ref values) { values.push(number) } }", "LYC326"),
    "projected-descriptor-invalidated-during-index": (
        "struct Packet { bytes:[u8] }\n"
        "struct Envelope { packet:Packet }\n"
        "var rows:[Envelope]\n"
        "func index()->u64 { rows.resize(9); return 0 }\n"
        "func f() { rows = [Envelope{packet:Packet{bytes:[1]}}]; "
        "let value = rows[0].packet.bytes[index()] }", "LYC326"),
    "inner-descriptor-invalidated-during-index": (
        "var rows:[[u8]]\n"
        "func index()->u64 { rows.resize(9); return 0 }\n"
        "func f() { rows = [[1]]; let value = rows[0][index()] }", "LYC326"),
    "readonly-parameter": ("func f(value:const ref [u8]) { let alias = value }", "LYC308"),
    "static-constant": ("const bytes:[u8] = [1]\nfunc f() { let alias = bytes }", "LYC308"),
    "readonly-field": (
        "struct Box { bytes:[u8] }\n"
        "func f(value:const ref Box) { let alias = value.bytes }", "LYC308"),
    "element-invalidated-by-growth": (
        "func f() { let rows:[[u8]] = [[1]]; let alias = rows[0]; "
        "rows.resize(9); let item = alias[0] }", "LYC326"),
}


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: local_borrow_safety.py DOTNET COMPILER_DLL")
    with tempfile.TemporaryDirectory(prefix="lyric-local-borrow-safety-") as directory:
        for name, (text, code) in CASES.items():
            source = pathlib.Path(directory) / (name + ".ly")
            source.write_text(text + "\n", encoding="utf-8")
            result = subprocess.run(
                [*compiler, "--check-library", str(source)],
                capture_output=True, text=True, timeout=30,
            )
            located = re.escape('"' + str(source) + '"') + r":\d+:\d+: error " + code + ":"
            if result.returncode != 1 or result.stdout or not re.search(located, result.stderr):
                raise AssertionError(
                    f"{name}: expected exit 1, empty stdout and located {code}\n"
                    f"exit={result.returncode}\nstdout={result.stdout!r}\nstderr={result.stderr!r}"
                )
            print("PASS " + name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
