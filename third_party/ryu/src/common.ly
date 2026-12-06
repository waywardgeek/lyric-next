// Shared vocabulary and callable contracts for the single ryu module.
// Records are value-like: no identity, parent links, or owned resources.
// Functional files implement these contracts. Generated *_tables.ly files
// are immutable Common data companions, not runtime initialization modules.
package std.ryu

// Immutable decimal pairs, adapted from the pinned upstream digit table.
const decimal_pairs: [u8] = "00010203040506070809101112131415161718192021222324252627282930313233343536373839404142434445464748495051525354555657585960616263646566676869707172737475767778798081828384858687888990919293949596979899"

// Implemented in arithmetic.ly
// Return floor(m * factor / 2^shift) without a 96-bit integer type.
// Preconditions: m < 2^26, factor < 2^61, 33 <= shift <= 63,
// and the mathematical result fits u32. Violations are programming errors.
// This scalar operation owns no storage and performs no allocation.
pub func mul_shift_32(m: u32, factor: u64, shift: u32) -> u32;

// Test exact divisibility without constructing a potentially overflowing power.
// Domain: value is nonzero; exponent may be any u32, including zero.
// A nonzero u32 has at most thirteen factors of five, so even a very large
// exponent returns promptly when the remaining value is no longer divisible.
pub func multiple_of_power_of_5(value: u32, exponent: u32) -> bool;

// Zero is divisible by every supported power. Exponent zero uses mask zero.
// Reject exponent 32 or greater before shifting a u32 by its width.
pub func multiple_of_power_of_2(value: u32, exponent: u32) -> bool;

// Adapted from pinned ryu/common.h. These integer approximations are exact only
// on their stated domains; never remove the assertions merely because u32 fits.
// Bit length of 5^exponent, including bit length one for exponent zero.
pub func pow5_bits(exponent: u32) -> u32;

// floor(log10(2^exponent)); exponent zero returns zero.
pub func log10_pow2(exponent: u32) -> u32;

// floor(log10(5^exponent)); exponent zero returns zero.
pub func log10_pow5(exponent: u32) -> u32;


// Value-like digit-removal state. Trailing-zero flags are Ryu's guarded
// exactness state, not a general assertion that every false flag is inexact.
pub struct Decimal32Interval {
    pub lower: u32
    pub central: u32
    pub upper: u32
    pub decimal_exponent: i32
    pub accepts_endpoints: bool
    pub lower_trailing_zeros: bool
    pub central_trailing_zeros: bool
    pub last_removed_digit: u32
}


// Implemented in f32_decimal_interval.ly
// Scale a finite nonzero magnitude using the verified static factors. The
// binary interval constructor checks encoding fields before any table lookup.
pub func decimal32_interval(mantissa: u32, exponent_field: u32) -> Decimal32Interval;


// Value-like exact rounding interval, not an owning object. Each numerator
// multiplies 2^binary_exponent. Endpoints are included only for an even
// significand (round-to-nearest, ties-to-even). No allocations or borrows.
pub struct Binary32Interval {
    pub lower: u32
    pub central: u32
    pub upper: u32
    pub binary_exponent: i32
    pub accepts_endpoints: bool
}


// Implemented in f32_interval.ly
// Internal numerical building block, public for independent grading. Accepts
// the separate unsigned encoding fields of a finite, nonzero magnitude.
// Sign and special-value policy belong to the later conversion entry point.
pub func binary32_interval(mantissa: u32, exponent_field: u32) -> Binary32Interval;


// Implemented in f32_scaling.ly
// Scale using the upward-rounded inverse factor. The caller selects the
// exponent and shift from the conversion interval; mul_shift_32 checks bounds.
// Requires exponent < 55 and the mul_shift_32 numerator/shift/result bounds.
pub func mul_pow5_inv_div_pow2(m: u32, exponent: u32, shift: u32) -> u32;

// Scale using the truncated power factor. Borrow just one static element:
// ordinary value indexing would unnecessarily copy the table first.
// Requires exponent < 47 and the mul_shift_32 numerator/shift/result bounds.
pub func mul_pow5_div_pow2(m: u32, exponent: u32, shift: u32) -> u32;


// Value-like positive decimal: significand * 10^exponent. This is the numerical
// result, not a rendering policy. Sign and special encodings are handled later.
pub struct Decimal32 {
    pub significand: u32
    pub exponent: i32
}


// Implemented in f32_shortest.ly
// Finite nonzero binary32 magnitude, supplied as exact encoding fields. Returns
// the nearest shortest decimal in its round-to-nearest/ties-even interval.
pub func shortest32(mantissa: u32, exponent_field: u32) -> Decimal32;


// Value-like interval and rounding state; no references or owned buffers.
pub struct Decimal64Interval {
    pub lower: u64
    pub central: u64
    pub upper: u64
    pub decimal_exponent: i32
    pub accepts_endpoints: bool
    pub lower_trailing_zeros: bool
    pub central_trailing_zeros: bool
    pub last_removed_digit: u32
}


// Implemented in f64_decimal_interval.ly
// Nonzero values only. Repeated division terminates in at most 27 factors
// for any u64, even if an enormous exponent is requested.
pub func multiple_of_power_of_5_64(input: u64, exponent: u32) -> bool;


// Requires exponent < 64. Zero is divisible by every admitted power of two.
pub func multiple_of_power_of_2_64(input: u64, exponent: u32) -> bool;

// Positive finite nonzero magnitude fields, before decimal digit removal.
// Bounds are scaled separately for clarity; no shared-endpoint optimization.
pub func decimal64_interval(mantissa: u64, exponent_field: u32) -> Decimal64Interval;


// Implemented in f64_scaling.ly
// Numerical building blocks, not the final consumer formatting API.
// Borrow only the selected static tuple; no table value copy or allocation.
// Requires index < 342 and the mul_shift_64 numerator/shift/result bounds.
pub func mul_double_inverse(m: u64, index: u32, shift: u32) -> u64;


// Requires index < 326 and the mul_shift_64 numerator/shift/result bounds.
pub func mul_double_power(m: u64, index: u32, shift: u32) -> u64;


// Value-like positive decimal: significand * 10^exponent. This is the numerical
// result, not a rendering policy. Sign and special encodings are handled later.
pub struct Decimal64 {
    pub significand: u64
    pub exponent: i32
}


// Implemented in f64_shortest.ly
// Finite nonzero binary64 magnitude, supplied as exact encoding fields. Returns
// the nearest shortest decimal in its round-to-nearest/ties-even interval.
// Deliberately uses single-digit removal, not the optional two-digit shortcut.
pub func shortest64(mantissa: u64, exponent_field: u32) -> Decimal64;


// Implemented in fixed_text.ly
// Fixed precision rounds the original binary value, not its shortest decimal.
// Precision counts digits after the point. Output is owned; allocation failures
// follow the language's fatal allocation policy, not an invented Result path.
// Fresh owned fixed notation, precision digits after the point (including zero).
pub func fixed_f64(input: f64, precision: u32) -> [u8];

// Widening binary32 to binary64 is exact, so fixed decimal rounding is unchanged.
// Exact widening preserves the value for fixed rounding; fresh owned bytes.
pub func fixed_f32(input: f32, precision: u32) -> [u8];

// Write exactly count digits, including leading zeroes; count is at most nine.
func append_decimal_block(output: ref [u8], block: u32, count: u32);


func append_decimal_zeroes(output: ref [u8], count: u64);

// At a half-way value, inspect the last digit before changing any byte.
// Carry through nines may add a leading digit. Shift only after all element
// borrows end, so array growth cannot invalidate a live interior reference.
func round_decimal_bytes(output: ref [u8], tie: bool);


// precision is digits after the point; rounds original binary64 ties-to-even.
pub func fixed64_bits(encoding: u64, precision: u32) -> [u8];


// Implemented in general_text.ly
// General notation rounds to precision significant digits, then selects fixed
// notation for -4 <= exponent < precision. Precision must be at least one.
// Exact widening for general rounding; requires precision >= 1 significant digit.
pub func general_f32(input: f32, precision: u32) -> [u8];


// Fresh owned general notation; requires precision >= 1 significant digit.
pub func general_f64(input: f64, precision: u32) -> [u8];


// Requires precision >= 1 significant digit; violation asserts, not a recoverable error.
pub func general64_bits(encoding: u64, precision: u32) -> [u8];


// Implemented in precision_arithmetic.ly
// floor(m * (low + middle*2^64 + high*2^128) / 2^shift) mod 10^9.
// This is Ryu's three-product assembly, with portable base-2^32 reduction
// replacing platform-specific reciprocal multiplication. All u64 factors and
// numerators are supported; shift is restricted to upstream's 128..180.
pub func mul_shift_mod_billion(m: u64, low: u64, middle: u64, high: u64, shift: u32) -> u32;


// Implemented in scientific_text.ly
// Scientific precision counts digits after the leading digit. Widening f32
// preserves its exact value for precision rounding (unlike shortest selection).
// Exact widening preserves the value for scientific rounding; fresh owned bytes.
pub func scientific_f32(input: f32, precision: u32) -> [u8];


// Fresh owned scientific notation, precision digits after the point.
pub func scientific_f64(input: f64, precision: u32) -> [u8];

// Count a nonzero base-billion block's natural decimal width.
func decimal_block_width(block: u32) -> u32;


// precision is digits after the point; rounded exponent has sign and >= 2 digits.
pub func scientific64_bits(encoding: u64, precision: u32) -> [u8];


// Implemented in shortest_text.ly
// Text policy is separate from Ryu's numerical interval selection. These APIs
// return independent owned bytes, never a view into shared scratch storage.
// Original binary32 shortest conversion; fresh owned bytes, preserving signed zero.
pub func shortest_f32(input: f32) -> [u8];


// Original binary64 shortest conversion; fresh owned bytes, preserving signed zero.
pub func shortest_f64(input: f64) -> [u8];

// Encoding APIs also make all IEEE categories accessible without a reverse-bit
// intrinsic. NaN payload/sign are deliberately not represented in the text.
pub func shortest32_bits(encoding: u32) -> [u8];


pub func shortest64_bits(encoding: u64) -> [u8];

// Finite nonzero decimal pair from the numerical core. At most 17 digits and
// exponent range -324..308 keep all counting arithmetic comfortably in i32.
// Compare whole spellings: scientific includes e, its sign, and >=2 digits.
func decimal_text(significand: u64, exponent: i32, negative: bool) -> [u8];


// Shared typed ASCII notation bytes.
const ascii_minus: u8 = 45u8
const ascii_plus: u8 = 43u8
const ascii_zero: u8 = 48u8
const ascii_point: u8 = 46u8
const ascii_exponent: u8 = 101u8


// Value-like exact unsigned product, low + high * 2^64. No owned resources.
pub struct WideProduct {
    pub low: u64
    pub high: u64
}


// Implemented in wide_arithmetic.ly
// Full-domain 64-by-64 multiplication. Every partial product and carry sum
// fits u64. Only low-limb extraction intentionally discards bits.
pub func multiply_wide(left: u64, right: u64) -> WideProduct;

// Return the LOW 64 bits after shifting the pair right by 1..63 bits.
// This is not a checked conversion of the whole remaining wide value.
// Callers that need a fitting result must establish high >> distance == 0.
pub func shift_wide_low(product: WideProduct, distance: u32) -> u64;

// Exact floor(m * (factor_low + factor_high * 2^64) / 2^shift).
// The numerator is at most 55 bits; shift is 65..127 and the result must
// fit u64. These are checked preconditions, not silently truncated results.
pub func mul_shift_64(m: u64, factor_low: u64, factor_high: u64, shift: u32) -> u64;

// Workspace length is initialized, indexable storage; used counts completed output.
// Require used <= len(output). Grow before borrowing any destination, then publish
// used only after the write. buffer_block requires count <= 9 and block < 10^count
// (count zero is a no-op). Truncate to used before handing output to rounding or
// ordinary append operations. Implementations live in fixed_text.ly.
func buffer_room(output: ref [u8], required: u64);
func buffer_byte(output: ref [u8], used: ref u64, value: u8);
func buffer_zeroes(output: ref [u8], used: ref u64, count: u64);
func buffer_block(output: ref [u8], used: ref u64, block: u32, count: u32);
