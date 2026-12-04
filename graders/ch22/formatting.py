#!/usr/bin/env python3
"""Retained eager-formatting behavior; exact binary stdout at C -O0 and -O2."""
import importlib.util
import pathlib
import sys

RUNNER = pathlib.Path(__file__).resolve().parents[1] / "ch05" / "run.py"
spec = importlib.util.spec_from_file_location("lyric_format_runner", RUNNER)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

CASES = [
    # Every integer width must select the correct signed/unsigned helper and
    # widen without changing the value. Check interpolation and direct conversion.
    ("all-integer-widths", 'func main() {\n    let a:i8=-128; let b:i16=-32768; let c:i32=-2147483647-1;\n    let d:i64=-9223372036854775807-1;\n    let e:u8=255; let f:u16=65535; let g:u32=4294967295;\n    let h:u64=18446744073709551615;\n    print(f"{a}|{b}|{c}|{d}|{e}|{f}|{g}|{h}\\n");\n    print(to_string(a)); print("|"); print(to_string(b)); print("|");\n    print(to_string(c)); print("|"); print(to_string(d)); print("|");\n    print(to_string(e)); print("|"); print(to_string(f)); print("|");\n    print(to_string(g)); print("|"); print(to_string(h));\n}\n',
     b"-128|-32768|-2147483648|-9223372036854775808|255|65535|4294967295|18446744073709551615\n"
     b"-128|-32768|-2147483648|-9223372036854775808|255|65535|4294967295|18446744073709551615"),
    # Default conversion shares interpolation's typed policy. Byte conversion
    # returns an independent value, not an alias to the caller's storage.
    ("to-string-defaults", '''func main() {
    let low:i64 = -9223372036854775807 - 1;
    let high:u64 = 18446744073709551615;
    print(to_string(low));
    print("|");
    print(to_string(high));
    print("|");
    print(to_string(true));
    print("|");
    var bytes:[u8]=[65,0,255];
    let snapshot=to_string(bytes);
    bytes[0]=90;
    print(snapshot);
}
''', b"-9223372036854775808|18446744073709551615|true|A\x00\xff"),
    ("literal-braces", 'func main() { print(f"left {{middle}} right"); }', b"left {middle} right"),
    ("binary-bytes", 'func main() { let bytes:[u8]=[65,0,255]; print(f"<{bytes}>"); }', b"<A\x00\xff>"),
    ("byte-width-and-bool", 'func main() { print(f"[{\"x\":<3s}][{true:>6}][{false}]"); }', b"[x  ][  true][false]"),
    ("integer-presentations", 'func main() { let n:i32 = -42; let bits:u32=255; print(f"{n:+06d}|{bits:x}|{bits:X}|{bits:o}|{bits:b}"); }', b"-00042|ff|FF|377|11111111"),
    # The first field is an independent array value, not a borrowed view that
    # observes mutations performed by evaluation of the second field.
    ("capture-before-later-mutation", '''func change(bytes:ref [u8])->i32 {
    bytes[0]=90;
    return 7;
}
func main() {
    var bytes:[u8]=[65];
    let result=f"{bytes}/{change(ref bytes)}/{bytes}";
    print(result);
}
''', b"A/7/Z"),
    # Marker output makes both evaluation order and exactly-once evaluation
    # observable, separately from the returned formatted values.
    ("fields-once-left-to-right", '''func field(value:i32)->i32 {
    if value==1 { print("A"); } else { print("B"); }
    return value;
}
func main() { print(f"{field(1)}:{field(2)}"); }
''', b"AB1:2"),
    ("later-field-propagates", '''func fail()->Result<[u8]> {
    return Status.error(StatusCode.InvalidArgument, "stop");
}
func render()->Status {
    let text=f"{\"captured\"}/{fail()?}";
    print(text);
    return;
}
func main() {
    let status=render();
    if !status.is_ok() { print("failed"); }
}
''', b"failed"),
]

if __name__ == "__main__":
    emission_options = []
    for option in ("--soa", "--debug"):
        if option in sys.argv:
            sys.argv.remove(option)
            emission_options.append(option)
    raise SystemExit(runner.main(
        cases=CASES, overflows=(), rejections=(),
        emission_options=emission_options))
