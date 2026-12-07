#!/usr/bin/env python3
"""Retained relationship-array initialization and ordinary-value boundary checks."""
from relationship_parameters import CONTRACT, PROGRAM, main

ARRAY_MEMBERS = """
        bytes: [u8]

        pub func verify_array(self) -> bool {
            let initially_empty = len(self.bytes) == 0u64
            self.bytes.resize(1)
            self.bytes[0] = 7u8
            var independent = copy self.bytes
            independent[0] = 9u8
            return initially_empty && self.bytes[0] == 7u8 && independent[0] == 9u8
        }
"""

CASES = [
    (
        "relationship-ordinary-array-empty-independent-copy",
        CONTRACT.replace("class P {", "class P {" + ARRAY_MEMBERS)
        + PROGRAM.replace(
            "    graph.destroy()",
            '    println(f"{graph.slot.verify_array()}")\n    graph.destroy()',
        ),
        b"7 true\ntrue\n",
    ),
]
NEGATIVE_CASES = [
    (
        "ordinary-class-array-still-needs-initialization",
        """
class Uninitialized {
    bytes: [u8]
    func Uninitialized(self) {}
}
func main() {
    let value = Uninitialized()
    value.destroy()
}
""",
        "LYC328",
    ),
]

if __name__ == "__main__":
    raise SystemExit(main(CASES, NEGATIVE_CASES))
