#!/usr/bin/env python3
"""Retained: ownership transfer does not bypass finalizer lifetime effects.

Compile only: these hazards must never be executed. The existing conservative
same-class destruction rule applies even when the finalizer destroys a newly
created instance rather than the particular reference carried by the result.
Usage: cleanup_rejections.py COMPILER [COMPILER_ARGUMENT ...]
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PREFIX = """
class Item {
    n:i32
    func Item(self) { self.n=7 }
}
value class Drop {
    func Drop(self) {}
    final func finish(self) {
        let other=Item()
        other.destroy()
    }
}
"""
CASES = {
    # Returning the named owner must still check effects of remaining cleanup
    # against counted references nested inside the transferred result.
    "return-cleanup": PREFIX + """
struct Payload { items:[Item] }
func make()->Payload {
    let cleanup=Drop()
    let payload=Payload{items:[Item()]}
    return payload
}
""",
    # Releasing the old global contents can invoke Drop. Transfer does not
    # suppress that effect or make the caller's Item reference safe afterward.
    "global-replacement-cleanup": PREFIX + """
struct Payload { drop:Drop; item:Item }
var saved:[Payload]
func replace() {
    let item=Item()
    let payload=[Payload{drop:Drop(),item:item}]
    saved=payload
    assert(item.n==7)
}
""",
}


def main():
    compiler = sys.argv[1:]
    if not compiler:
        raise SystemExit(__doc__)
    failures = []
    with tempfile.TemporaryDirectory(prefix="lyric-ch25-cleanup-") as directory:
        for name, source in CASES.items():
            path = Path(directory) / (name + ".ly")
            path.write_text(source)
            result = subprocess.run(
                compiler + ["--check-library", str(path)],
                capture_output=True, text=True, timeout=30,
            )
            located = re.search(
                r'"' + re.escape(str(path)) + r'":\d+:\d+: error LYC330: '
                r'Object reference may have been invalidated\.', result.stderr,
            )
            if result.returncode != 1 or result.stdout or not located:
                failures.append(name)
                print(f"FAIL {name}: exit={result.returncode}\n"
                      f"stdout={result.stdout!r}\nstderr={result.stderr}")
    print(f"cleanup refusals: {len(CASES)-len(failures)}/{len(CASES)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
