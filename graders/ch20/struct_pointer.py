#!/usr/bin/env python3
"""Retained native struct-pointer transport; no Lyric dereference.

Run: python3 graders/ch20/struct_pointer.py COMPILER [ARG ...]
Requires cc. Compile: exit 0, empty streams. Execute: exit 0, exactly
'struct pointers\n' stdout, empty stderr. Timeouts are failures.
All native pointers refer to static live C storage.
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
        raise SystemExit("usage: struct_pointer.py COMPILER [ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric struct pointer ") as directory:
        root = pathlib.Path(directory)
        source = root / "main.ly"
        adapter = root / "adapter.c"
        # Only pointer signatures expose Packet: discovery must follow pointees.
        body = '''extern "C" func packet_get() -> ptr<Packet>
extern "C" func packet_verify(resource:ptr<Packet>) -> i32
struct Holder { resource:ptr<Packet>; }
func relay(resource:ptr<Packet>) -> ptr<Packet> { return resource; }
ffi func test_packet() -> i32 {
    let resource = packet_get();
    if resource == null { return 0; }
    let holder = Holder{resource:relay(resource)};
    let values = [holder.resource];
    if values[0] != resource { return 0; }
    return packet_verify(values[0]);
}
func main() {
    if test_packet() != 1 { println("bad transport"); return; }
    println("struct pointers");
}
'''
        structures = '''struct Pair { signed:i16; unsigned:u64; }
struct Packet { tag:u8; pair:Pair; }
'''
        adapter.write_text('''#include "lyric_native.h"
static ly_native_main__Packet packet = {7, {-123, UINT64_C(18446744073709551600)}};
ly_native_main__Packet *packet_get(void) { return &packet; }
int32_t packet_verify(ly_native_main__Packet *resource) {
    return resource == &packet && resource->item0 == 7
        && resource->item1.item0 == -123
        && resource->item1.item1 == UINT64_C(18446744073709551600);
}
''', encoding="utf-8")
        for order, text in (("before", structures + body), ("after", body + structures)):
            source.write_text(text, encoding="utf-8")
            for flags in ([], ["--soa"], ["--debug"], ["--soa", "--debug"]):
                output = root / "program"
                success(compiler + [str(source), *flags, "--c-source", str(adapter), "-o", str(output)])
                success([str(output)], "struct pointers\n", timeout=15)
                print("PASS struct-pointer " + order + " " + (" ".join(flags) or "default"))
        # A pointer need not occur in a foreign signature. Internal layout
        # discovery must still provide its pointee's C spelling.
        source.write_text(structures + """var empty:ptr<Packet>
func main() {
    if empty != null { println("bad transport"); return; }
    println("struct pointers");
}
""", encoding="utf-8")
        for flags in ([], ["--soa"], ["--debug"], ["--soa", "--debug"]):
            output = root / "program"
            success(compiler + [str(source), *flags, "-o", str(output)])
            success([str(output)], "struct pointers\n", timeout=15)
            print("PASS struct-pointer internal " + (" ".join(flags) or "default"))
        # Unused ordinary fields must not bypass pointee eligibility validation.
        cases = [
            ("managed", "struct Bad { data:[u8]; }"),
            ("empty", "struct Bad {}"),
            ("pointer-field", 'extern "C" opaque Resource; struct Bad { data:ptr<Resource>; }'),
            ("nested-managed", "struct Bad { data:Inner; }\nstruct Inner { bytes:[u8]; }"),
        ]
        for name, declarations in cases:
            source.write_text("struct Unused { resource:ptr<Bad>; }\n" + declarations + "\n", encoding="utf-8")
            result = subprocess.run(compiler + ["--check-library", str(source)],
                                    capture_output=True, text=True, timeout=30)
            if (result.returncode != 1 or result.stdout
                    or "LYC306" not in result.stderr or "pointee" not in result.stderr):
                raise AssertionError(f"{name}: expected LYC306 pointee rejection\n"
                                     f"exit={result.returncode}\n{result.stdout}\n{result.stderr}")
            print("PASS struct-pointer rejection " + name)


if __name__ == "__main__":
    main()
