package compiler
import "common"

// This runtime has no dynamic owners. Byte constants have static backing, and
// each active generated function owns one automatic linked call frame. Arithmetic
// guards precede checked C operations in safe mode. Unsafe mode removes those
// guards while retaining explicitly defined wrapping and remainder behavior. Native C compilation is deliberately outside the compiler CLI here.
const EMISSION_RUNTIME: [u8] = """
#include <stdbool.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>

#if LY_SAFE
#ifndef __has_builtin
#error "Lyric requires checked arithmetic builtins"
#else
#if !__has_builtin(__builtin_add_overflow) || !__has_builtin(__builtin_sub_overflow) || !__has_builtin(__builtin_mul_overflow)
#error "Lyric requires checked addition, subtraction, and multiplication builtins"
#endif
#endif
#endif

typedef struct { unsigned char dummy; } ly_unit;
typedef struct { const unsigned char *data; uint64_t length; } ly_bytes;
typedef struct { const char *file; uint64_t line; uint64_t column; } ly_site;
typedef struct ly_frame {
    const char *name;
    struct ly_frame *previous;
} ly_frame;
static ly_frame *ly_active = NULL;

// Negatives precede nonnegatives. Conversion to uint64_t preserves order within
// either sign group, including INT64_MIN, without negation or overflowing math.
static inline int ly_compare_integer(int a_negative, uint64_t a, int b_negative, uint64_t b) {
    if (a_negative != b_negative) {
        return a_negative ? -1 : 1;
    }
    if (a < b) {
        return -1;
    }
    if (a > b) {
        return 1;
    }
    return 0;
}

// bits is already masked to width. In the negative case the complemented
// magnitude-minus-one fits int64_t, including the signed-minimum boundary.
static inline int64_t ly_signed_bits(uint64_t bits, unsigned width) {
    uint64_t mask = width == 64 ? UINT64_MAX : (UINT64_C(1) << width) - 1;
    if ((bits & (UINT64_C(1) << (width - 1))) != 0) {
        return -INT64_C(1) - (int64_t)((~bits) & mask);
    }
    return (int64_t)bits;
}

static void ly_fail(const char *code, ly_site site, const char *message) {
    fprintf(stderr, "%s:%" PRIu64 ":%" PRIu64 ": runtime error %s: %s\n",
        site.file, site.line, site.column, code, message);
    for (ly_frame *frame = ly_active; frame != NULL; frame = frame->previous) {
        fprintf(stderr, "  in %s\n", frame->name);
    }
    exit(1);
}

// Establish predictable pipe failure before any user code executes.
static void ly_init(ly_site site) {
#ifdef SIGPIPE
    if (signal(SIGPIPE, SIG_IGN) == SIG_ERR) {
        ly_fail("LYR002", site, "output failure");
    }
#else
    (void)site;
#endif
}

static void ly_overflow(const char *type, const char *operation, ly_site site) {
    char message[80];
    snprintf(message, sizeof message, "integer overflow in %s %s", type, operation);
    ly_fail("LYR001", site, message);
}

static ly_unit ly_print(ly_bytes bytes, bool newline, ly_site site) {
    uint64_t offset = 0;
    while (offset < bytes.length) {
        uint64_t remaining = bytes.length - offset;
        size_t chunk = remaining > SIZE_MAX ? SIZE_MAX : (size_t)remaining;
        size_t written = fwrite(bytes.data + offset, 1, chunk, stdout);
        if (written == 0 || ferror(stdout)) {
            ly_fail("LYR002", site, "output failure");
        }
        offset += written;
    }
    if (newline && fputc('\n', stdout) == EOF) {
        ly_fail("LYR002", site, "output failure");
    }
    if (fflush(stdout) == EOF) {
        ly_fail("LYR002", site, "output failure");
    }
    return (ly_unit){0};
}

static ly_unit ly_assert(bool condition, ly_site site) {
    if (!condition) {
        ly_fail("LYR010", site, "assertion failed");
    }
    return (ly_unit){0};
}

/* Validate before shifting: C requires a count below the promoted width.
   Unsigned low-bit operations define left shift and explicit signed-right fill. */
static inline uint64_t ly_shift(uint64_t value, uint64_t count, int negative_count,
                                unsigned width, int right, int signed_value, ly_site site) {
#if LY_SAFE
    if (negative_count || count >= width) {
        ly_fail("LYR004", site, "integer shift count outside operand width");
    }
#endif
    uint64_t mask = width == 64 ? UINT64_MAX : (UINT64_C(1) << width) - 1;
    uint64_t bits = value & mask;
    if (!right) { return (bits << count) & mask; }
    uint64_t result = bits >> count;
    if (signed_value && count != 0 && (bits & (UINT64_C(1) << (width - 1)))) {
        result |= mask ^ (mask >> count);
    }
    return result;
}
/* Unsigned negation obtains magnitude even for INT64_MIN. The checked path
   validates the mathematical value before masking and signed reconstruction. */
static inline uint64_t ly_convert(uint64_t bits, bool negative, unsigned width,
                                  bool target_signed, bool checked,
                                  const char *type, ly_site site) {
    uint64_t mask = width == 64 ? UINT64_MAX : (UINT64_C(1) << width) - 1;
#if LY_SAFE
    if (checked) {
        uint64_t magnitude = negative ? UINT64_C(0) - bits : bits;
        uint64_t limit = mask;
        if (target_signed) {
            limit = UINT64_C(1) << (width - 1);
            if (!negative) {
                limit -= 1;
            }
        }
        if ((negative && !target_signed) || magnitude > limit) {
            char message[96];
            snprintf(message, sizeof message, "integer conversion outside %s range", type);
            ly_fail("LYR005", site, message);
        }
    }
 #endif
    return bits & mask;
}
/* Division checks precede the operation. Remainder handles min/-1 without
   executing C's undefined signed remainder operation. */
static inline int64_t ly_idiv(int64_t a, int64_t b, int64_t minimum,
    int64_t maximum, const char *type, ly_site site) {
    (void)maximum;
#if LY_SAFE
    if (b == 0) {
        ly_fail("LYR003", site, "integer division or remainder by zero");
    }
#endif
#if LY_SAFE
    if (a == minimum && b == -1) {
        ly_overflow(type, "division", site);
    }
#endif
    return a / b;
}

static inline int64_t ly_irem(int64_t a, int64_t b, int64_t minimum,
    int64_t maximum, const char *type, ly_site site) {
    (void)maximum;
    (void)type;
#if LY_SAFE
    if (b == 0) {
        ly_fail("LYR003", site, "integer division or remainder by zero");
    }
#endif
    if (a == minimum && b == -1) {
        return 0;
    }
    return a % b;
}

static inline uint64_t ly_udiv(uint64_t a, uint64_t b, uint64_t maximum,
    const char *type, ly_site site) {
    (void)maximum;
    (void)type;
#if LY_SAFE
    if (b == 0) {
        ly_fail("LYR003", site, "integer division or remainder by zero");
    }
#endif
    return a / b;
}

static inline uint64_t ly_urem(uint64_t a, uint64_t b, uint64_t maximum,
    const char *type, ly_site site) {
    (void)maximum;
    (void)type;
#if LY_SAFE
    if (b == 0) {
        ly_fail("LYR003", site, "integer division or remainder by zero");
    }
#endif
    return a % b;
}

"""

func emission_runtime(output: ref [u8], unsafe_mode: bool) {
    if unsafe_mode {
        append_text(ref output, "/* UNSAFE: numeric checks and assertion evaluation removed. */\n#define LY_SAFE 0\n")
    } else {
        append_text(ref output, "#define LY_SAFE 1\n")
    }
    append_text(ref output, EMISSION_RUNTIME)
    output.push(10u8)
    emission_checked_helpers(ref output, ScalarKind.I8, unsafe_mode)
    emission_checked_helpers(ref output, ScalarKind.I16, unsafe_mode)
    emission_checked_helpers(ref output, ScalarKind.I32, unsafe_mode)
    emission_checked_helpers(ref output, ScalarKind.I64, unsafe_mode)
    emission_checked_helpers(ref output, ScalarKind.U8, unsafe_mode)
    emission_checked_helpers(ref output, ScalarKind.U16, unsafe_mode)
    emission_checked_helpers(ref output, ScalarKind.U32, unsafe_mode)
    emission_checked_helpers(ref output, ScalarKind.U64, unsafe_mode)
}

// One template emits exact-width helpers. The builtin result pointer fixes
// the overflow boundary even when C promotes narrow arithmetic operands.
// No manual-guard fallback remains alongside this implementation.
func emission_checked_helpers(output: ref [u8], kind: ScalarKind, unsafe_mode: bool) {
    let c_type = emission_c_type(kind)
    let name = semantic_type_name(kind)
    var operation = 0u64
    while operation < 3u64 {
        let suffix = if operation == 0u64 {
            "add"
        } else if operation == 1u64 {
            "sub"
        } else {
            "mul"
        }
        let description = if operation == 0u64 {
            "addition"
        } else if operation == 1u64 {
            "subtraction"
        } else {
            "multiplication"
        }
        append_text(ref output, f"static inline {c_type} ly_{name}_{suffix}({c_type} a, {c_type} b, ly_site site) {{\n")
        if unsafe_mode {
            // Unsigned 64-bit operations avoid narrow integer promotions and
            // signed overflow. Reconstruct signed results only after masking.
            let operator = if operation == 0u64 { "+" } else if operation == 1u64 { "-" } else { "*" }
            let width = semantic_integer_width(kind)
            let mask = if width == 64u64 { "UINT64_MAX" } else { f"((UINT64_C(1) << {width}) - 1)" }
            append_text(ref output, f"    uint64_t bits = ((uint64_t)a {operator} (uint64_t)b) & {mask};\n")
            if semantic_signed(kind) {
                append_text(ref output, f"    return ({c_type})ly_signed_bits(bits, {width});\n")
            } else {
                append_text(ref output, f"    return ({c_type})bits;\n")
            }
            append_text(ref output, "}\n\n")
        } else {
            append_text(ref output, f"    {c_type} result;\n")
            append_text(ref output, f"    if (__builtin_{suffix}_overflow(a, b, &result)) {{\n")
            append_text(ref output, f"        ly_overflow(\"{name}\", \"{description}\", site);\n")
            append_text(ref output, "    }\n    return result;\n}\n\n")
        }
        operation += 1u64
    }
}
