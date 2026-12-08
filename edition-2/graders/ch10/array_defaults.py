#!/usr/bin/env python3
"""Retained Ch10 array-default checks; run from root with COMPILER [ARG ...].

Valid cases run at O0/O2 in both modes; invalid growth runs only safe.
Chapter 27 unsafe trusts this precondition. Success requires
exit 0, exact stdout and empty stderr. Runtime rejection requires exit 1, empty
stdout, and the exact located LYR011 diagnostic plus the sole main frame.
The shared tuple runner implements these comparisons. No normalization/downloads.
"""
import sys
import tuples

# Observe results outside assert: unsafe erases assertion arguments entirely.
# Every identifier is retained. These are language defaults, not empty cleanup
# holders. In particular, reserving capacity must not invoke field initializers.
CASES = [
    ('default-tuple-scalars', '''func main() {
        var rows:[(i32,bool,(u8,))]=[]
        rows.resize(2)
        if !(len(rows)==2u64) { println("mismatch"); }
        if !(rows[0].0==0) { println("mismatch"); }
        if !(rows[1].1==false) { println("mismatch"); }
        if !(rows[1].2.0==0u8) { println("mismatch"); }
        print("ok")
    }''', b'ok'),
    ('default-tuple-regrowth', '''func main() {
        var rows:[(i32,bool)]=[(7,true),(8,true)]
        rows.reserve(8)
        rows.truncate(1)
        rows.resize(2)
        if !(rows[0].0==7) { println("mismatch"); }
        if !(rows[1].0==0) { println("mismatch"); }
        if !(rows[1].1==false) { println("mismatch"); }
        rows.resize(0)
        if !(capacity(rows)==0u64) { println("mismatch"); }
        rows.resize(1)
        if !(rows[0].0==0) { println("mismatch"); }
        print("ok")
    }''', b'ok'),
    ('default-tuple-owned-regrowth', '''func main() {
        var rows:[([i32],bool)]=[([7,8],true)]
        rows.reserve(4)
        rows.truncate(0)
        rows.resize(2)
        if !(len(rows[0].0)==0u64) { println("mismatch"); }
        if !(capacity(rows[1].0)==0u64) { println("mismatch"); }
        if !(rows[0].1==false) { println("mismatch"); }
        print("ok")
    }''', b'ok'),
    ('default-array-boundary', '''struct Point { x:i32 }
    func main() {
        var rows:[([Point],i32)]=[]
        rows.resize(2)
        if !(len(rows[0].0)==0u64) { println("mismatch"); }
        if !(rows[1].1==0) { println("mismatch"); }
        print("ok")
    }''', b'ok'),
    ('default-struct-explicit-operations', '''func next()->i32 { print("default"); return 9 }
    struct Point { x:i32=next() }
    func main() {
        var rows:[Point]=[]
        rows.reserve(8)
        rows.resize(0)
        rows.push(Point {x:7})
        rows.resize(1)
        if !(rows[0].x==7) { println("mismatch"); }
        rows.truncate(0)
        rows.push(Point {x:8})
        rows.resize(0)
        if !(capacity(rows)==0u64) { println("mismatch"); }
        print("ok")
    }''', b'ok'),
    ('default-handle-tuple-explicit-operations', '''value class Box {
        func Box(self) {}
        final func finish(self) { print("drop") }
    }
    func main() {
        var rows:[(Box,bool)]=[]
        rows.reserve(4)
        rows.push((Box(),true))
        rows.resize(1)
        rows.resize(0)
        print("ok")
    }''', b'dropok'),
]
# These four checks describe the Chapter 10 milestone. Chapter 18 deliberately
# admits recursively defaultable structs without running field initializers.
CHAPTER_ONLY_RUNTIME_CASES = [
    ('default-struct-forbidden', '''struct Point { x:i32 }
    func main() { var rows:[Point]=[]; rows.resize(1) }''', None),
    ('default-declared-initializers-forbidden', '''func next()->i32 { print("wrong"); return 9 }
    struct Point { x:i32=next() }
    func main() { var rows:[Point]=[]; rows.resize(1) }''', None),
    ('default-empty-struct-forbidden', '''struct Empty {}
    func main() { var rows:[Empty]=[]; rows.resize(1) }''', None),
    ('default-tuple-struct-forbidden', '''struct Point { x:i32=0 }
    func main() { var rows:[(bool,(Point,))]=[]; rows.resize(1) }''', None),
]

# Nonnullable handles remain nondefaultable in later chapters.
RUNTIME_CASES = [
    ('default-tuple-handle-forbidden', '''class Item { func Item(self) {} }
    func main() { var rows:[(bool,(Item,))]=[]; rows.resize(1) }''', None),
    ('default-tuple-counted-forbidden', '''value class Box { func Box(self) {} }
    func main() { var rows:[(Box,)]=[]; rows.resize(1) }''', None),
]

if __name__ == '__main__':
    chapter_only = '--chapter-only' in sys.argv
    if chapter_only:
        sys.argv.remove('--chapter-only')
    runtime_cases = list(RUNTIME_CASES)
    if chapter_only:
        runtime_cases.extend(CHAPTER_ONLY_RUNTIME_CASES)
    failed = 0
    for unsafe in (False, True):
        options = ('--unsafe',) if unsafe else ()
        mode = 'unsafe' if unsafe else 'safe'
        failed |= tuples.main(CASES, [], 'array-default-' + mode,
                              runtime_cases=runtime_cases if not unsafe else [], emission_options=options)
    sys.exit(failed)
