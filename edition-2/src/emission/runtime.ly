package compiler;
import "common";

// This runtime has no dynamic owners. Byte constants have static backing, and
// each active generated function owns one automatic linked call frame. Arithmetic
// guards precede the C operation: neither checking nor computing invokes signed
// overflow. Native C compilation is deliberately outside the compiler CLI here.
const EMISSION_RUNTIME: [u8] = """
#include <stdbool.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>

typedef struct { unsigned char dummy; } ly_unit;
typedef struct { const unsigned char *data; uint64_t length; } ly_bytes;
typedef struct { const char *file; uint64_t line; uint64_t column; } ly_site;
typedef struct ly_frame {
    const char *name;
    struct ly_frame *previous;
} ly_frame;
static ly_frame *ly_active = NULL;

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

static int64_t ly_iadd(int64_t a, int64_t b, int64_t minimum,
    int64_t maximum, const char *type, ly_site site) {
    if ((b > 0 && a > maximum - b) || (b < 0 && a < minimum - b)) {
        ly_overflow(type, "addition", site);
    }
    return a + b;
}

static int64_t ly_isub(int64_t a, int64_t b, int64_t minimum,
    int64_t maximum, const char *type, ly_site site) {
    if ((b > 0 && a < minimum + b) || (b < 0 && a > maximum + b)) {
        ly_overflow(type, "subtraction", site);
    }
    return a - b;
}

static int64_t ly_imul(int64_t a, int64_t b, int64_t minimum,
    int64_t maximum, const char *type, ly_site site) {
    bool overflow = false;
    if (a > 0) {
        if (b > 0) {
            overflow = a > maximum / b;
        } else if (b < 0) {
            overflow = b < minimum / a;
        }
    } else if (a < 0) {
        if (b > 0) {
            overflow = a < minimum / b;
        } else if (b < 0) {
            overflow = a < maximum / b;
        }
    }
    if (overflow) {
        ly_overflow(type, "multiplication", site);
    }
    return a * b;
}

static uint64_t ly_uadd(uint64_t a, uint64_t b, uint64_t maximum,
    const char *type, ly_site site) {
    if (a > maximum - b) {
        ly_overflow(type, "addition", site);
    }
    return a + b;
}

static uint64_t ly_usub(uint64_t a, uint64_t b, uint64_t maximum,
    const char *type, ly_site site) {
    (void)maximum;
    if (a < b) {
        ly_overflow(type, "subtraction", site);
    }
    return a - b;
}

static uint64_t ly_umul(uint64_t a, uint64_t b, uint64_t maximum,
    const char *type, ly_site site) {
    if (b != 0 && a > maximum / b) {
        ly_overflow(type, "multiplication", site);
    }
    return a * b;
}
""";

func emission_runtime(output: ref [u8]) {
    append_text(ref output, EMISSION_RUNTIME);
    output.push(10u8);
}
