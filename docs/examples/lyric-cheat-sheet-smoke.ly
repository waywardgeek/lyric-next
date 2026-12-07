// Executable companion to docs/lyric-cheat-sheet.md.
// Assertions use the real one-argument builtin. No files or external resources.
const powers: [u64] = [1u64, 10u64, 100u64]
const rows: [[u64]] = [[1u64, 2u64], [3u64, 4u64]]
const negative_zero: f64 = -0.0f64

struct DecimalParts {
    significand: u64
    exponent: i32
}

struct Counter {
    amount: u64
    func read(self) -> u64 { return self.amount }
    func increment(self: ref Counter) { self.amount = self.amount + 1 }
    func zero() -> Counter { return Counter { amount: 0 } }
}

enum Choice {
    Number(value: i32)
    Missing
}

enum Packet<T> {
    Item(value: T)
    Empty
}

value class Box {
    payload: u64
    func Box(self, input: u64) { self.payload = input }
}

func lookup(words: const ref [u64], index: u64) -> u64 {
    let cell = const ref words[index]
    return cell
}

func bytes_equal(left_bytes: const ref [u8], right_bytes: const ref [u8]) -> bool {
    if len(left_bytes) != len(right_bytes) {
        return false
    }
    var offset: u64 = 0
    while offset < len(left_bytes) {
        let left_byte = const ref left_bytes[offset]
        let right_byte = const ref right_bytes[offset]
        if left_byte != right_byte {
            return false
        }
        offset += 1
    }
    return true
}

func identity<T>(input: T) -> T { return input }

func extract(choice: Choice) -> i32 {
    return match choice {
        Number(number) => { number }
        Missing => { 0 }
    }
}

func classify<T>(input: T) -> i32 {
    return matchtype<U> input {
        i32 => { 1 }
        [U] => { 2 }
        _ => { 3 }
    }
}

func ascending(start: u64, limit: u64) -> gen u64 {
    var cursor = start
    while cursor < limit {
        yield cursor
        cursor += 1
    }
}

func require_nonzero(input: u64) -> Result<u64> {
    if input == 0 {
        return Status.error(StatusCode.InvalidArgument, "zero")
    }
    return input
}

func perform() -> Status {
    let accepted = require_nonzero(7)?
    assert(accepted == 7)
}

func main() {
    assert(lookup(ref powers, 2) == 100)
    let row = const ref rows[1]
    let cell = const ref row[0]
    assert(cell == 3)
    var independent = rows
    independent[1][0] = 9
    assert(cell == 3)

    var values: [u64] = []
    values.reserve(32)
    assert(capacity(values) >= 32)
    values.push(7)
    values.resize(4)
    assert(values[1] == 0)
    values.truncate(1)
    let slot = ref values[0]
    slot += 1
    assert(slot == 8)
    for ref element in values {
        element += 1
    }
    assert(values[0] == 9)
    values.resize(0)
    assert(len(values) == 0 && capacity(values) == 0)

    let parts = DecimalParts { significand: 125, exponent: -2 }
    assert(parts.significand == 125 && parts.exponent == -2)
    var counter = Counter.zero()
    (ref counter).increment()
    assert(counter.read() == 1)
    let box = Box(5)
    let same_box = box
    same_box.payload = 6
    assert(box.payload == 6)

    let selected = if true { 1 } else { 2 }
    assert(selected == 1)
    let pair = (7, 8)
    let (first, second) = pair
    assert(first == 7 && second == pair.1)
    assert(extract(Choice.Number(42)) == 42)
    let packet = Packet<u64>.Item(identity<u64>(9))
    match packet {
        Item(item) => { assert(item == 9) }
        Empty => { assert(false) }
    }
    assert(classify(1) == 1)
    assert(classify([1]) == 2)
    var sum: u64 = 0
    for number in ascending(0, 4) { sum += number }
    assert(sum == 6)

    let left: u32 = 65536
    let right: u32 = 65536
    let wide_product = (left as u64) * (right as u64)
    assert(wide_product == 4294967296u64)
    assert((wide_product !as u32) == 0)
    assert((255u8 !+ 1u8) == 0)
    assert(-1i64 < 18446744073709551615u64)
    assert((-7 >> 1) == -4 && (-7 / 2) == -3)
    assert(((-0.75f64) as u8) == 0)
    assert(f32_bits(1.0f32) == 1065353216u32)
    assert(f64_bits(negative_zero) == 9223372036854775808u64)
    var uninitialized: i64
    let queried: typeof(uninitialized) = 7
    assert(queried == 7)

    let outcome = perform()
    assert((const ref outcome).is_ok())
    let failure = require_nonzero(0)
    match failure {
        Ok(unexpected) => { assert(unexpected == 0 && false) }
        Err(problem) => {
            assert((const ref problem).code() is StatusCode.InvalidArgument)
            match (const ref problem).message() {
                "zero" => {}
                _ => { assert(false) }
            }
        }
    }
    let text = f"{42:06d} {255u8:02X} {true:>5} {{{7}}}"
    match text {
        "000042 FF  true {7}" => {}
        _ => { assert(false) }
    }
    match to_string(-42) {
        "-42" => {}
        _ => { assert(false) }
    }
    let binary_left = [65u8, 0u8, 255u8]
    let binary_equal = [65u8, 0u8, 255u8]
    let binary_other = [65u8, 0u8, 254u8]
    let binary_short = [65u8]
    let binary_empty: [u8] = []
    assert(bytes_equal(ref binary_left, ref binary_equal))
    assert(!bytes_equal(ref binary_left, ref binary_other))
    assert(!bytes_equal(ref binary_left, ref binary_short))
    assert(bytes_equal(ref binary_empty, ref binary_empty))
    println("lyric-cheat-sheet: OK")
}
