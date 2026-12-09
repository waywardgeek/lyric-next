#!/usr/bin/env python3
"""Retained fixed-prototype floating ABI and discarded-result regression.

Usage: python3 graders/ch21/foreign_float.py COMPILER [ARG ...]
Requires cc. Each emitted program links with the C adapter at -O0 and -O2.
Success requires exit zero, exact stdout, empty stderr. No fast-math.
This checks the local C ABI, not every supported platform.
"""
import pathlib
import subprocess
import sys
import tempfile

SOURCE = r'''value class Discarded {
    func Discarded(self) {}
    final func finish(self) { println("discarded owner finalized"); }
}
func owned_result() -> Discarded { return Discarded(); }
struct Pair { small:f32; large:f64; }
struct Packet { tag:i32; pair:Pair; }
extern "C" func transform(value:Packet, small:f32, large:f64, tag:i32) -> Packet
extern "C" func tiny32() -> f32
extern "C" func tiny64() -> f64
extern "C" func negative32() -> f32
extern "C" func negative64() -> f64
extern "C" func negative_bits32(value:f32) -> i32
extern "C" func negative_bits64(value:f64) -> i32
extern "C" func verify32(value:f32) -> i32
extern "C" func verify64(value:f64) -> i32
extern "C" func get32() -> ptr<f32>
extern "C" func get64() -> ptr<f64>
extern "C" func pointer32(value:ptr<f32>) -> i32
extern "C" func pointer64(value:ptr<f64>) -> i32
extern "C" func tick(value:i32) -> i32
extern "C" func ticks() -> i32
ffi func main() {
    let p = Packet{tag:3i32, pair:Pair{small:1.5f32, large:2.25f64}};
    let q = transform(p, 0.5f32, 0.75f64, 4i32);
    assert(q.tag == 7i32);
    assert(q.pair.small == 2.0f32);
    assert(q.pair.large == 3.0f64);
    assert(verify32(tiny32()) == 1i32);
    assert(verify64(tiny64()) == 1i32);
    assert(negative_bits32(negative32()) == 1i32);
    assert(negative_bits64(negative64()) == 1i32);
    assert(pointer32(get32()) == 1i32);
    assert(pointer64(get64()) == 1i32);
    let single = get32();
    let twice = get64();
    assert(single[0] == 1.25f32);
    assert(twice[0] == 2.5f64);
    single[0] = 3.5f32;
    twice[0] = 7.25f64;
    assert(single[0] == 3.5f32);
    assert(twice[0] == 7.25f64);
    if true { tick(1i32); }
    if false { tick(100i32); } else { tick(2i32); }
    assert(ticks() == 3i32);
    if true { owned_result(); }
    println("floating ABI and discard");
}
'''

ADAPTER = r'''#include "lyric_native.h"
#include <float.h>
#include <string.h>
_Static_assert(sizeof(float) == 4 && FLT_MANT_DIG == 24, "binary32");
_Static_assert(sizeof(double) == 8 && DBL_MANT_DIG == 53, "binary64");
ly_native_main__Packet transform(ly_native_main__Packet p, float f, double d, int32_t tag) {
    p.item0 += tag;
    p.item1.item0 += f;
    p.item1.item1 += d;
    return p;
}
float tiny32(void) {
    uint32_t bits = 1;
    float v;
    memcpy(&v, &bits, sizeof(v));
    return v;
}
double tiny64(void) {
    uint64_t bits = 1;
    double v;
    memcpy(&v, &bits, sizeof(v));
    return v;
}
float negative32(void) { return -0.0f; }
double negative64(void) { return -0.0; }
int32_t verify32(float v) {
    uint32_t bits;
    memcpy(&bits, &v, sizeof(bits));
    return bits == 1;
}
int32_t verify64(double v) {
    uint64_t bits;
    memcpy(&bits, &v, sizeof(bits));
    return bits == 1;
}
/* Keep Chapter 23 bit intrinsics out of this Chapter 21 ABI test. */
int32_t negative_bits32(float value) {
    uint32_t bits;
    memcpy(&bits, &value, sizeof(bits));
    return bits == UINT32_C(0x80000000);
}
int32_t negative_bits64(double value) {
    uint64_t bits;
    memcpy(&bits, &value, sizeof(bits));
    return bits == UINT64_C(0x8000000000000000);
}
static float single = 1.25f;
static double twice = 2.5;
float *get32(void) { return &single; }
double *get64(void) { return &twice; }
int32_t pointer32(float *v) { return v == &single && *v == 1.25f; }
int32_t pointer64(double *v) { return v == &twice && *v == 2.5; }
static int32_t count;
int32_t tick(int32_t v) {
    count += v;
    return count;
}
int32_t ticks(void) { return count; }
'''


def run(command, expected=""):
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    if result.returncode != 0 or result.stdout != expected or result.stderr:
        raise AssertionError(f"{command!r}: exit={result.returncode}\n"
                             f"stdout={result.stdout!r}\nstderr={result.stderr!r}")
    return result


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit("usage: foreign_float.py COMPILER [ARG ...]")
    with tempfile.TemporaryDirectory(prefix="lyric floating ABI ") as directory:
        root = pathlib.Path(directory)
        source = root / "main.ly"
        source.write_text(SOURCE)
        generated = root / "generated.c"
        adapter = root / "adapter.c"
        adapter.write_text(ADAPTER)
        result = subprocess.run([*compiler, "--emit-c", str(source)],
                                capture_output=True, text=True, timeout=120)
        if result.returncode or result.stderr:
            raise AssertionError(f"emit: {result.returncode} {result.stderr}")
        generated.write_text(result.stdout)
        header = subprocess.run([*compiler, "--emit-c-header", str(source)],
                                capture_output=True, text=True, timeout=120)
        if header.returncode or header.stderr:
            raise AssertionError(f"header: {header.returncode} {header.stderr}")
        (root / "lyric_native.h").write_text(header.stdout)
        for optimization in ("-O0", "-O2"):
            output = root / "program"
            adapter_object = root / "adapter.o"
            run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", optimization,
                 "-c", str(adapter), "-o", str(adapter_object)])
            run(["cc", "-std=c11", optimization, str(generated),
                 str(adapter_object), "-lm", "-o", str(output)])
            run([str(output)], "discarded owner finalized\nfloating ABI and discard\n")
            print(f"PASS floating ABI and discard {optimization}")


if __name__ == "__main__":
    main()
