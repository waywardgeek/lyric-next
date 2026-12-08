#!/usr/bin/env python3
"""Retained trusted native struct access, using live static C storage.

Run: python3 graders/ch20/struct_access.py COMPILER [ARG ...]
Requires cc. Successful compilation has exit 0 and empty streams; execution
has exit 0, exactly 'struct access\n' stdout and empty stderr. No normalization.
Timeouts and crashes fail. Rejections require exit 1 and the stated diagnostic.
"""
import pathlib
import subprocess
import sys
import tempfile


def success(command, expected="", timeout=90):
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0 or result.stdout != expected or result.stderr:
        raise AssertionError(f"{command!r}: exit={result.returncode}\n"
                             f"stdout={result.stdout!r}\nstderr={result.stderr!r}")


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: struct_access.py COMPILER [ARG ...]")
    declarations = '''struct Pair { signed:i16; unsigned:u64; }
struct Packet { tag:u8; pair:Pair; }
extern "C" func packets() -> ptr<Packet>
extern "C" func verify_packets() -> i32
'''
    with tempfile.TemporaryDirectory(prefix="lyric struct access ") as directory:
        root = pathlib.Path(directory)
        source = root / "main.ly"
        adapter = root / "adapter.c"
        source.write_text(declarations + '''func change_packet(value:Packet) {
    value.tag = 42;
}
func change_pair(value:Pair) {
    value.signed = 111;
}
ffi func exercise() -> i32 {
    let resource = packets();
    let snapshot = resource[0];
    resource[1] = snapshot;
    resource[0].pair.signed = -321;
    resource[1].tag = 9;
    if snapshot.pair.signed != -123 { return 0; }
    if snapshot.tag != 7 { return 0; }
    // Native reads are detached values even when an ordinary parameter borrows
    // its argument. Neither helper may acquire the native storage address.
    change_packet(resource[0]);
    change_pair((resource[1].pair));
    return verify_packets();
}
func main() {
    if exercise() != 1 { println("bad access"); return; }
    println("struct access");
}
''', encoding="utf-8")
        adapter.write_text('''#include "lyric_native.h"
static ly_native_main__Packet storage[2] = {
    {7, {-123, UINT64_C(18446744073709551600)}}, {0, {0, 0}}
};
ly_native_main__Packet *packets(void) { return storage; }
int32_t verify_packets(void) {
    return storage[0].item0 == 7 && storage[0].item1.item0 == -321
        && storage[1].item0 == 9 && storage[1].item1.item0 == -123
        && storage[0].item1.item1 == UINT64_C(18446744073709551600)
        && storage[1].item1.item1 == UINT64_C(18446744073709551600);
}
''', encoding="utf-8")
        for flags in ([], ["--soa"], ["--debug"], ["--soa", "--debug"]):
            output = root / "program"
            success(compiler + [str(source), *flags, "--c-source", str(adapter), "-o", str(output)])
            success([str(output)], "struct access\n", timeout=15)
            print("PASS struct access " + (" ".join(flags) or "default"))
        cases = [
            ("ordinary-read", "func read(resource:ptr<Packet>) -> Packet { return resource[0]; }", "LYC321", "trusted ffi"),
            ("ordinary-field-write", "func write(resource:ptr<Packet>) { resource[0].tag = 1; }", "LYC321", "trusted ffi"),
            ("whole-borrow", "ffi func borrow(resource:ptr<Packet>) { let location = ref resource[0]; }", "LYC323", "native"),
            ("nested-borrow", "ffi func borrow(resource:ptr<Packet>) { let location = ref resource[0].pair.signed; }", "LYC323", "native"),
        ]
        for name, body, code, text in cases:
            source.write_text(declarations + body + "\n", encoding="utf-8")
            result = subprocess.run(compiler + ["--check-library", str(source)], capture_output=True, text=True, timeout=30)
            if result.returncode != 1 or result.stdout or code not in result.stderr or text not in result.stderr:
                raise AssertionError(f"{name}: expected {code} {text}\nexit={result.returncode}\n{result.stdout}\n{result.stderr}")
            print("PASS struct access rejection " + name)


if __name__ == "__main__":
    main()
