#!/usr/bin/env python3
"""Retained integer digit core checks against the candidate's installed library.

Usage: integer_digits.py COMPILER [ARG ...] [--soa] [--debug]
A temporary candidate installation receives a test-only library forwarding
function. The application cannot claim the reserved std namespace. The forwarding
function contains no digit algorithm; public integration is checked separately.
"""
import importlib.util
from pathlib import Path
import sys
import shutil
import tempfile

spec = importlib.util.spec_from_file_location(
    "execution", Path(__file__).resolve().parents[1] / "ch05" / "run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

CASES = [
    ("join-fields", '''func main() {
    println(std.format.test_join(["", [65u8, 0u8, 255u8], "", "end"]))
    println(std.format.test_join([]))
}''', b"A\x00\xffend\n\n"),
    ("typed-fields", '''func main() {
    println(std.format.test_signed_field(42i64, 43u8))
    println(std.format.test_signed_field(-42i64, 43u8))
    println(std.format.test_signed_field(0i64, 32u8))
    println(std.format.test_unsigned_field(255u64))
    println(std.format.test_bool_field(true))
    println(std.format.test_bool_field(false))
    println(std.format.test_bytes_field("ok"))
}''', b"+00042\n-00042\n 00000\n+000FF\ntrue  \nfalse \n    ok\n"),
    ("byte-padding", '''func main() {
    println(std.format.test_pad("Ada", 6u32, true, false))
    println(std.format.test_pad("Ada", 6u32, false, false))
    println(std.format.test_pad("long", 2u32, false, false))
    println(std.format.test_pad("", 3u32, true, false))
    println(std.format.test_pad([65u8, 0u8, 255u8], 4u32, false, false))
}''', b"Ada   \n   Ada\nlong\n   \n A\x00\xff\n"),
    ("numeric-padding", '''func main() {
    println(std.format.test_pad("-42", 6u32, false, true))
    println(std.format.test_pad("+42", 6u32, false, true))
    println(std.format.test_pad(" 42", 6u32, false, true))
    println(std.format.test_pad("42", 6u32, false, true))
    println(std.format.test_pad("-42", 2u32, false, true))
    println(std.format.test_pad("42", 0u32, false, false))
}''', b"-00042\n+00042\n 00042\n000042\n-42\n42\n"),
    ("signed-endpoints", '''func main() {
    println(std.format.test_signed_digits(-9223372036854775808i64, 10u64, false))
    println(std.format.test_signed_digits(9223372036854775807i64, 10u64, false))
    println(std.format.test_signed_digits(-255i64, 16u64, true))
    println(std.format.test_signed_digits(0i64, 10u64, false))
    println(std.format.test_signed_digits(42i64, 10u64, false))
}''', b"-9223372036854775808\n9223372036854775807\n-FF\n0\n42\n"),
    ("decimal-endpoints", '''func main() {
    println(std.format.test_integer_digits(0u64, 10u64, false))
    println(std.format.test_integer_digits(18446744073709551615u64, 10u64, false))
}''', b"0\n18446744073709551615\n"),
    ("radices", '''func main() {
    println(std.format.test_integer_digits(255u64, 16u64, false))
    println(std.format.test_integer_digits(255u64, 16u64, true))
    println(std.format.test_integer_digits(255u64, 8u64, false))
    println(std.format.test_integer_digits(255u64, 2u64, false))
}''', b"ff\nFF\n377\n11111111\n"),
]

if __name__ == "__main__":
    options = []
    for option in ("--soa", "--debug"):
        if option in sys.argv:
            sys.argv.remove(option)
            options.append(option)
    dll_index = next((index for index, arg in enumerate(sys.argv)
                      if Path(arg).name == "Lyric.dll"), None)
    if dll_index is None:
        raise SystemExit("Supply the candidate dotnet command and Lyric.dll path.")
    original = Path(sys.argv[dll_index]).resolve()
    with tempfile.TemporaryDirectory(prefix="lyric-digits-") as temporary:
        installed = Path(temporary) / "compiler"
        shutil.copytree(original.parent, installed)
        library = installed / "stdlib"
        (library / "format-test.ly").write_text(
            "package std.format\n"
            "pub func test_join(parts: [[u8]]) -> [u8] {\n"
            "    return join_fields(parts)\n"
            "}\n"
            "pub func test_integer_digits(value: u64, radix: u64, upper: bool) -> [u8] {\n"
            "    return integer_digits(value, radix, upper)\n"
            "}\n"
            "pub func test_signed_digits(value: i64, radix: u64, upper: bool) -> [u8] {\n"
            "    return signed_digits(value, radix, upper)\n"
            "}\n"
            "pub func test_pad(value: [u8], width: u32, left: bool, zero: bool) -> [u8] {\n"
            "    return pad_field(ref value, width, left, zero)\n"
            "}\n"
            "pub func test_signed_field(value: i64, sign: u8) -> [u8] {\n"
            "    return format_signed(value, 10u64, false, sign, 6u32, false, true)\n"
            "}\n"
            "pub func test_unsigned_field(value: u64) -> [u8] {\n"
            "    return format_unsigned(value, 16u64, true, 43u8, 6u32, false, true)\n"
            "}\n"
            "pub func test_bool_field(value: bool) -> [u8] {\n"
            "    return format_bool(value, 6u32, true)\n"
            "}\n"
            "pub func test_bytes_field(value: [u8]) -> [u8] {\n"
            "    return format_bytes(ref value, 6u32, false)\n"
            "}\n", encoding="utf-8")
        sys.argv[dll_index] = str(installed / original.name)
        result = runner.main(cases=CASES, overflows=(), rejections=(),
                             emission_options=options)
    raise SystemExit(result)
