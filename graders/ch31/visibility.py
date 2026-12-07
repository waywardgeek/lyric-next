#!/usr/bin/env python3
"""Retained static-capability visibility checks using a real imported module.

Pass SDK and compiler DLL as separate positional arguments. The shared runner
checks exact stdout at native O0/O2 and located compile refusals. Library files
are disposable inputs, not changes to the candidate's installed standard library.
"""
import importlib.util
from pathlib import Path
import tempfile

spec = importlib.util.spec_from_file_location(
    "tuples", Path(__file__).resolve().parents[1] / "ch10" / "tuples.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

LIBRARY = """package codes
pub interface HasCode<Self> {
    class Self { func code(self) -> u64; }
}
pub interface DerivedCode<Self> extends HasCode<Self> {}
pub value class PublicKey {
    pub func PublicKey(self) {}
    pub func code(self) -> u64 { return 7u64 }
}
pub value class PrivateKey {
    pub func PrivateKey(self) {}
    func code(self) -> u64 { return 8u64 }
}
"""


def main():
    with tempfile.TemporaryDirectory(prefix="lyric-capability-library-") as directory:
        library = Path(directory)
        (library / "codes.ly").write_text(LIBRARY, encoding="utf-8")
        prefix = f'import "{library}"\n' + """
func read_code<T>(value:T) -> u64 where T: codes.HasCode {
    return value.code()
}
"""
        cases = [(
            "public-imported-capability",
            prefix + """func main() {
    println(f"{read_code<codes.PublicKey>(codes.PublicKey())}")
}
""",
            b"7\n",
        )]
        negatives = [(
            "private-imported-method",
            prefix + """func main() {
    let result = read_code<codes.PrivateKey>(codes.PrivateKey())
}
""",
            "LYC303",
        )]
        # The annotation spelling must use the same import/privacy rules.
        old_signature = "read_code<T>(value:T) -> u64 where T: codes.HasCode"
        new_signature = "read_code<T: codes.HasCode>(value:T) -> u64"
        for collection in (cases, negatives):
            name, source, expected = collection[0]
            assert old_signature in source
            collection.append((
                name + "-annotation",
                source.replace(old_signature, new_signature),
                expected,
            ))
        # Inheritance must preserve the original constraint's access context.
        # A contract library cannot import every module implementing its API.
        for collection in (cases, negatives):
            for name, source, expected in list(collection):
                collection.append((
                    name + "-inherited",
                    source.replace("codes.HasCode", "codes.DerivedCode"),
                    expected,
                ))
        caller_type = """
value class CallerKey {
    func CallerKey(self) {}
    pub func code(self) -> u64 { return 9u64 }
}
"""
        for contract in ("HasCode", "DerivedCode"):
            cases.append((
                "caller-defined-" + contract,
                prefix.replace("codes.HasCode", "codes." + contract)
                + caller_type + """func main() {
    println(f"{read_code<CallerKey>(CallerKey())}")
}
""",
                b"9\n",
            ))
        return runner.main(cases, negatives, "Chapter 31 capability visibility")


if __name__ == "__main__":
    raise SystemExit(main())
