using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Numerics;
using System.Text;
using System.Text.Json;

namespace Lyric;

// This module emits validated structured IR and its checked semantic identities.
// Syntax supplies declaration metadata and diagnostic origins, never execution or
// cleanup reconstruction. All emission maps are transient; the analysis owns IR.
internal sealed partial class Compilation
{
    internal partial Diagnostic? EmitC(TextWriter output, bool structureOfArrays, bool debugChecks,
        TextWriter? nativeHeader, int optimizationLevel)
    {
        if (Analysis is null || Analysis.Destroyed)
        {
            throw new InvalidOperationException("Check before emitting C.");
        }
        Diagnostic? loweringFailure = LowerIr();
        if (loweringFailure is not null)
        {
            return loweringFailure;
        }
        return EmitIrC(output, structureOfArrays, debugChecks, nativeHeader, optimizationLevel);
    }

    internal partial Diagnostic? EmitIrC(TextWriter output, bool structureOfArrays, bool debugChecks,
        TextWriter? nativeHeader, int optimizationLevel)
    {
        if (Analysis?.Ir is not IrProgram program || Analysis.Destroyed)
        {
            throw new InvalidOperationException("Lower before emitting IR C.");
        }
        if (optimizationLevel < 0 || optimizationLevel > 3)
        {
            throw new ArgumentOutOfRangeException(nameof(optimizationLevel));
        }
        program.ValidateStructure();
        program.ValidateOperations();
        program.ValidateExecution();
        using StringWriter code = new(CultureInfo.InvariantCulture);
        bool unsafeMode = Analysis.Unsafe;
        // Debug explicitly requests the diagnostic cost even with optimization.
        bool traceCalls = optimizationLevel == 0 || debugChecks;
        if (unsafeMode)
        {
            code.WriteLine("/* UNSAFE: arithmetic and index checks disabled; invalid inputs inherit C behavior. */");
        }
        Dictionary<SemanticSymbol, string> names = new();
        List<SemanticSymbol> functions = new();
        // Temporary inventory; package symbols remain authoritative.
        // Native declarations have prototypes but no generated IR bodies.
        List<SemanticSymbol> foreignFunctions = new();
        // Native declarations share these exact lines with the self-contained C
        // output. Keep the header buffered until the whole emission succeeds.
        using StringWriter header = new(System.Globalization.CultureInfo.InvariantCulture);
        header.WriteLine("#ifndef LYRIC_NATIVE_H");
        header.WriteLine("#define LYRIC_NATIVE_H");
        header.WriteLine("#include <stdint.h>");
        header.WriteLine("#include <limits.h>");
        header.WriteLine("_Static_assert(CHAR_BIT == 8, \"Lyric requires eight-bit bytes\");");
        HashSet<SemanticType> nativeTypes = new();
        HashSet<SemanticType> nativeOpaqueTypes = new();
        foreach (SourceFile source in Sources)
        {
            SyntaxNode root = source.SyntaxRoot()!;
            for (int i = 0; i < root.ChildCount(); i += 1)
            {
                SemanticSymbol? symbol = root.ChildAt(i).DeclaredSymbol;
                if (symbol is not null && symbol.Kind == SymbolKind.Function
                    && symbol.IsForeignFunction())
                {
                    foreignFunctions.Add(symbol);
                }
            }
        }
        List<SemanticSymbol> globals = new();
        List<SemanticSymbol> constants = new();
        List<SemanticSymbol> classes = new();
        // Backend names are transient views of canonical identities. Component-first
        // ordering makes inline tuple fields complete C types before their use.
        Dictionary<SemanticType, string> aggregateNames = new();
        List<SemanticType> aggregateTypes = new();
        int temporary = 0;
        int staticBackingSequence = 0;
        int indentation = 0;
        SemanticSymbol? entry = null;
        foreach (SourceFile source in Sources)
        {
            SyntaxNode root = source.SyntaxRoot()!;
            for (int i = 0; i < root.ChildCount(); i += 1)
            {
                SyntaxNode declaration = root.ChildAt(i);
                if (declaration.DeclaredSymbol is SemanticSymbol global
                    && global.Kind == SymbolKind.Global)
                {
                    globals.Add(global);
                    Name(global);
                    continue;
                }
                if (declaration.DeclaredSymbol is SemanticSymbol constant
                    && constant.Kind == SymbolKind.Constant)
                {
                    constants.Add(constant);
                    Name(constant);
                    continue;
                }
                if (declaration.Kind is SyntaxKind.Class or SyntaxKind.Struct)
                {
                    continue;
                }
                if (declaration.DeclaredSymbol is not SemanticSymbol function
                    || function.Kind != SymbolKind.Function)
                {
                    continue;
                }
                // Entry selection is orchestration, not call resolution. The
                // checker already established the executable entry contract.
                if (function.Name == "main"
                    && function.Scope?.Package?.Name == Analysis!.EntryPackageName)
                {
                    entry = function;
                }
            }
        }
        // Concrete classes include roots owned by generic specializations.
        foreach (SemanticType type in Analysis!.CanonicalTypes())
        {
            SemanticSymbol? nominal = type.Declaration;
            if (nominal?.Kind == SymbolKind.Class && nominal.GenericParameters() is null &&
                !classes.Contains(nominal))
            {
                classes.Add(nominal);
                Name(nominal);
            }
        }
        // IR already contains every concrete callable, including discoveries
        // from generic bodies. Templates are not executable declarations.
        for (int index = 0; index < program.FunctionCount(); index += 1)
        {
            IrFunction body = program.FunctionAt(index);
            if (body.Kind == IrFunctionKind.Source)
            {
                SemanticSymbol function = body.Declaration!;
                functions.Add(function);
                Name(function);
            }
        }
        try
        {
            // Preprocessing removes unsafe guards even at C optimization level zero.
            // This emitted constant follows the Lyric mode; it is not a C build option.
            code.WriteLine($"#define LYRIC_SAFE_CHECKS {(unsafeMode ? 0 : 1)}");
            code.WriteLine($"#define LYRIC_TRACE_CALLS {(traceCalls ? 1 : 0)}");
            code.WriteLine("""
                #include <stdint.h>
                #include <math.h>
                #include <limits.h>
                /* sizeof(char) is always one; CHAR_BIT establishes byte width. */
                _Static_assert(CHAR_BIT == 8, "Lyric requires eight-bit bytes");
                #include <float.h>
                /* Format checks do not establish the process rounding mode.
                   Trusted native code must preserve the floating environment. */
                _Static_assert(sizeof(float) == 4 && FLT_RADIX == 2 && FLT_MANT_DIG == 24
                    && FLT_MIN_EXP == -125 && FLT_MAX_EXP == 128 && FLT_HAS_SUBNORM == 1,
                    "Lyric requires binary32 float with subnormal support");
                _Static_assert(sizeof(double) == 8 && DBL_MANT_DIG == 53
                    && DBL_MIN_EXP == -1021 && DBL_MAX_EXP == 1024 && DBL_HAS_SUBNORM == 1,
                    "Lyric requires binary64 double with subnormal support");
                #if defined(__FAST_MATH__) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__ != 0)
                #error "Lyric requires IEEE floating behavior; fast-math and finite-math-only are unsupported"
                #endif
                #include <stddef.h>
                #include <stdbool.h>
                #include <stdio.h>
                #include <stdlib.h>
                #include <signal.h>
                #include <string.h>

                /* Lyric requires checked arithmetic builtins, not plain C11 alone. */
                #ifndef __has_builtin
                #error "Lyric requires a compiler with checked arithmetic builtin detection"
                #else
                #if !__has_builtin(__builtin_add_overflow) || !__has_builtin(__builtin_sub_overflow) || !__has_builtin(__builtin_mul_overflow)
                #error "Lyric requires add/sub/mul overflow builtins"
                #endif
                #endif

                /* Numeric shape assertions above do not establish integer/float byte
                   ordering. Check a known encoding before exposing representation bits.
                   memcpy avoids strict-aliasing violations and does no numeric conversion. */
                static uint32_t ly_f32_bits(float value)
                {
                #if LYRIC_SAFE_CHECKS
                    float probe = -2.5;
                    uint32_t encoding;
                    memcpy(&encoding, &probe, sizeof encoding);
                    if (encoding != UINT32_C(0xc0200000))
                    {
                        fputs("Lyric requires IEEE binary32 integer-compatible bit encoding\n", stderr);
                        exit(1);
                    }
                #endif
                    uint32_t bits;
                    memcpy(&bits, &value, sizeof bits);
                    return bits;
                }

                /* Exact unsigned product. Output parameters use the caller's canonical tuple
                 * fields, avoiding a second aggregate ABI. Every fallback intermediate fits in
                 * uint64_t: 32-bit limbs bound the products and the two carry additions.
                 * Portable arithmetic adapted from Ryu umul128, Copyright 2018 Ulf Adams,
                 * under Apache-2.0. Pinned source and license: third_party/ryu/PROVENANCE.md,
                 * third_party/ryu/LICENSE-APACHE. */
                static void ly_mul_wide_u64(uint64_t left, uint64_t right, uint64_t *low, uint64_t *high)
                {
                #if defined(__SIZEOF_INT128__) && __SIZEOF_INT128__ == 16
                    unsigned __int128 product = (unsigned __int128)left * (unsigned __int128)right;
                    *low = (uint64_t)product;
                    *high = (uint64_t)(product >> 64);
                #else
                    uint64_t mask = UINT64_C(0xffffffff);
                    uint64_t left_low = left & mask;
                    uint64_t left_high = left >> 32;
                    uint64_t right_low = right & mask;
                    uint64_t right_high = right >> 32;
                    uint64_t bottom = left_low * right_low;
                    uint64_t middle = left_high * right_low + (bottom >> 32);
                    uint64_t middle_low = middle & mask;
                    uint64_t middle_high = middle >> 32;
                    middle_low += left_low * right_high;
                    *low = (middle_low << 32) | (bottom & mask);
                    *high = left_high * right_high + middle_high + (middle_low >> 32);
                #endif
                }

                static uint64_t ly_f64_bits(double value)
                {
                #if LYRIC_SAFE_CHECKS
                    double probe = -2.5;
                    uint64_t encoding;
                    memcpy(&encoding, &probe, sizeof encoding);
                    if (encoding != UINT64_C(0xc004000000000000))
                    {
                        fputs("Lyric requires IEEE binary64 integer-compatible bit encoding\n", stderr);
                        exit(1);
                    }
                #endif
                    uint64_t bits;
                    memcpy(&bits, &value, sizeof bits);
                    return bits;
                }

                typedef struct { unsigned char unused; } ly_unit;
                typedef struct { void *data; uint64_t length; uint64_t capacity; } ly_array;

                /* Empty buffers may have null data. Do not pass those pointers
                   to memcmp; equal length zero already establishes equality. */
                static bool ly_bytes_equal(const ly_array *left, const ly_array *right)
                {
                    if (left->length != right->length) {
                        return false;
                    }
                    if (left->length == 0) {
                        return true;
                    }
                    return memcmp(left->data, right->data, (size_t)left->length) == 0;
                }

                /* memcmp compares unsigned bytes. Equal prefixes are ordered
                   by length, including empty buffers with null data. */
                static bool ly_bytes_less(const ly_array *left, const ly_array *right)
                {
                    uint64_t common = left->length < right->length ? left->length : right->length;
                    if (common != 0) {
                        int order = memcmp(left->data, right->data, (size_t)common);
                        if (order != 0) {
                            return order < 0;
                        }
                    }
                    return left->length < right->length;
                }

                /* FNV-1a hashes exact bytes with defined unsigned wraparound.
                   This is deterministic, not cryptographic; collisions must
                   still be resolved by equality. No buffer ownership changes. */
                static uint64_t ly_bytes_hash(const ly_array *value)
                {
                    const uint8_t *bytes = (const uint8_t *)value->data;
                    uint64_t hash = UINT64_C(14695981039346656037);
                    for (uint64_t i = 0; i < value->length; i++) {
                        hash ^= bytes[i];
                        hash *= UINT64_C(1099511628211);
                    }
                    return hash;
                }

                /* Automatic frames form a single-threaded Lyric call trace.
                   Fatal exits deliberately do not unwind language cleanup. */
                #if LYRIC_TRACE_CALLS
                typedef struct ly_frame {
                    const char *name;
                    struct ly_frame *parent;
                } ly_frame;
                static ly_frame *ly_current_frame;
                #endif

                /* Safe assertions survive optimization and C NDEBUG. Unsafe
                   assertions and their arguments are removed during lowering. */
                #if LYRIC_SAFE_CHECKS
                static ly_unit ly_assert(bool condition, const char *file, int line, int column)
                {
                    if (!condition)
                    {
                        fprintf(stderr, "%s:%d:%d: runtime error LYR010: assertion failed\n",
                            file, line, column);
                        #if LYRIC_TRACE_CALLS
                        for (ly_frame *frame = ly_current_frame; frame != NULL; frame = frame->parent)
                        {
                            fprintf(stderr, "  in %s\n", frame->name);
                        }
                        #endif
                        exit(1);
                    }
                    return (ly_unit){0};
                }

                #endif

                static void ly_overflow(const char *file, int line, int column, const char *operation)
                {
                    fprintf(stderr, "%s:%d:%d: runtime error LYR001: integer overflow in %s\n",
                        file, line, column, operation);
                    #if LYRIC_TRACE_CALLS
                    for (ly_frame *frame = ly_current_frame; frame != NULL; frame = frame->parent)
                    {
                        fprintf(stderr, "  in %s\n", frame->name);
                    }
                    #endif
                    exit(1);
                }

                static void ly_zero_divisor(const char *file, int line, int column)
                {
                    fprintf(stderr, "%s:%d:%d: runtime error LYR003: integer division or remainder by zero\n",
                        file, line, column);
                    #if LYRIC_TRACE_CALLS
                    for (ly_frame *frame = ly_current_frame; frame != NULL; frame = frame->parent)
                    {
                        fprintf(stderr, "  in %s\n", frame->name);
                    }
                    #endif
                    exit(1);
                }

                static void ly_shift_count(const char *file, int line, int column)
                {
                    fprintf(stderr, "%s:%d:%d: runtime error LYR004: integer shift count outside operand width\n",
                        file, line, column);
                    #if LYRIC_TRACE_CALLS
                    for (ly_frame *frame = ly_current_frame; frame != NULL; frame = frame->parent)
                    {
                        fprintf(stderr, "  in %s\n", frame->name);
                    }
                    #endif
                    exit(1);
                }

                static void ly_conversion(const char *file, int line, int column, const char *type)
                {
                    fprintf(stderr, "%s:%d:%d: runtime error LYR005: integer conversion outside %s range\n",
                        file, line, column, type);
                    #if LYRIC_TRACE_CALLS
                    for (ly_frame *frame = ly_current_frame; frame != NULL; frame = frame->parent)
                    {
                        fprintf(stderr, "  in %s\n", frame->name);
                    }
                    #endif
                    exit(1);
                }

                /* Metadata is unsigned 64-bit, but allocations must also fit the
                   target size_t. Validate before narrowing or multiplying. */
                static void ly_array_failure(const char *file, int line, int column, const char *message)
                {
                    fprintf(stderr, "%s:%d:%d: runtime error %s\n", file, line, column, message);
                    #if LYRIC_TRACE_CALLS
                    for (ly_frame *frame = ly_current_frame; frame != NULL; frame = frame->parent)
                    {
                        fprintf(stderr, "  in %s\n", frame->name);
                    }
                    #endif
                    exit(1);
                }

                /* Allocation size and failure checks remain mandatory in unsafe mode. */
                static ly_array ly_array_new(uint64_t count, size_t stride,
                    const char *file, int line, int column)
                {
                    if (count > SIZE_MAX / stride)
                    {
                        ly_array_failure(file, line, column, "LYR007: array allocation size overflow");
                    }
                    ly_array result = {NULL, 0, count};
                    if (count != 0)
                    {
                        result.data = malloc((size_t)count * stride);
                        if (result.data == NULL)
                        {
                            ly_array_failure(file, line, column, "LYR008: out of memory");
                        }
                    }
                    return result;
                }

                /* Geometric growth is an implementation policy, not array semantics.
                   Keep the original pointer until realloc succeeds. Spare capacity
                   contains no live values and is never traversed by cleanup. */
                static void ly_array_reserve(ly_array *array, uint64_t required, size_t stride,
                    const char *file, int line, int column)
                {
                    uint64_t limit = SIZE_MAX / stride;
                    if (required > limit)
                    {
                        ly_array_failure(file, line, column, "LYR007: array allocation size overflow");
                    }
                    if (required <= array->capacity)
                    {
                        return;
                    }
                    uint64_t increment = array->capacity / 2;
                    if (increment == 0)
                    {
                        increment = 1;
                    }
                    uint64_t capacity = increment > limit - array->capacity
                        ? limit : array->capacity + increment;
                    if (capacity < required)
                    {
                        capacity = required;
                    }
                    void *replacement = realloc(array->data, (size_t)capacity * stride);
                    if (replacement == NULL)
                    {
                        ly_array_failure(file, line, column, "LYR008: out of memory");
                    }
                    array->data = replacement;
                    array->capacity = capacity;
                }

                /* Class buffers double independently of ordinary array policy.
                   Growth is requested only after their old slot capacity is used.
                   Do not initialize spare slots: untouched pages may remain lazy.
                   Reuse the checked allocator rather than duplicate realloc/errors. */
                static void ly_class_reserve(ly_array *array, uint64_t required, size_t stride,
                    const char *file, int line, int column)
                {
                    if (required <= array->capacity)
                    {
                        return;
                    }
                    uint64_t limit = SIZE_MAX / stride;
                    uint64_t capacity = array->capacity > limit - array->capacity
                        ? limit : array->capacity + array->capacity;
                    if (capacity < required)
                    {
                        capacity = required;
                    }
                    ly_array_reserve(array, capacity, stride, file, line, column);
                }

                /* Only initialized elements are traversed; spare slots never own
                   children. Resetting after release makes moved/empty slots safe. */
                static void ly_array_drop(ly_array *array, unsigned depth)
                {
                    if (depth > 1)
                    {
                        ly_array *children = array->data;
                        for (uint64_t i = 0; i < array->length; i += 1)
                        {
                            ly_array_drop(&children[i], depth - 1);
                        }
                    }
                    free(array->data);
                    *array = (ly_array){0};
                }

                static ly_array ly_array_copy(ly_array source, unsigned depth, size_t scalar_size,
                    const char *file, int line, int column)
                {
                    size_t stride = depth > 1 ? sizeof(ly_array) : scalar_size;
                    ly_array result = ly_array_new(source.length, stride, file, line, column);
                    if (depth > 1)
                    {
                        ly_array *from = source.data;
                        ly_array *to = result.data;
                        for (uint64_t i = 0; i < source.length; i += 1)
                        {
                            to[i] = ly_array_copy(from[i], depth - 1, scalar_size, file, line, column);
                            result.length += 1;
                        }
                    }
                    else if (source.length != 0)
                    {
                        memcpy(result.data, source.data, (size_t)source.length * stride);
                        result.length = source.length;
                    }
                    return result;
                }

                /* Length-based output preserves arbitrary bytes, including NUL.
                   Flush here so a buffered write failure cannot become success. */
                static ly_unit ly_print(ly_array text, bool newline, const char *file, int line, int column)
                {
                    if ((text.length != 0 && fwrite(text.data, 1, text.length, stdout) != text.length)
                        || (newline && fputc('\n', stdout) == EOF)
                        || fflush(stdout) == EOF)
                    {
                        fprintf(stderr, "%s:%d:%d: runtime error LYR002: output failure\n",
                            file, line, column);
                        #if LYRIC_TRACE_CALLS
                        for (ly_frame *frame = ly_current_frame; frame != NULL; frame = frame->parent)
                        {
                            fprintf(stderr, "  in %s\n", frame->name);
                        }
                        #endif
                        exit(1);
                    }
                    return (ly_unit){0};
                }
                """);
            if (!structureOfArrays && !debugChecks)
            {
                // Nominal pointers can cross class/tuple declaration order without
                // exposing definitions early or erasing types through void pointers.
                foreach (SemanticSymbol owner in classes)
                {
                    Line($"typedef struct {Name(owner)}_record {Name(owner)}_record;");
                }
            }
            AggregateLayouts();
            AggregatePrototypes();
            ArithmeticHelpers();
            foreach (SemanticSymbol foreign in foreignFunctions)
            {
                Line(Signature(foreign) + ";");
                header.WriteLine(Signature(foreign) + ";");
            }
            // Generated destructors call hooks; declarations precede storage
            // routines, while checked method bodies are emitted below them.
            foreach (SemanticSymbol function in functions)
            {
                Line(Signature(function) + ";");
            }
            // Initializers have real field identities and no source parameters.
            // Publish all prototypes before any body can invoke another body.
            for (int i = 0; i < Analysis.Ir!.FunctionCount(); i += 1)
            {
                IrFunction initializer = Analysis.Ir.FunctionAt(i);
                if (initializer.Kind == IrFunctionKind.FieldInitializer)
                {
                    SemanticSymbol field = initializer.Declaration!;
                    Line($"static {CType(field.Type!)} {(field.IsReference ? "*" : "")}{Name(field)}_initialize(void);");
                }
            }
            foreach (SemanticSymbol classSymbol in classes)
            {
                if (!classSymbol.IsCreateOnlyClass())
                {
                    Line($"static ly_unit {Name(classSymbol)}_destroy_body({HandleType(classSymbol)} index);");
                }
            }
            foreach (SemanticSymbol classSymbol in classes)
            {
                ClassStorage(classSymbol);
            }
            foreach (SemanticSymbol classSymbol in classes)
            {
                if (classSymbol.IsCountedClass())
                {
                    CountedArrays(classSymbol);
                }
            }
            AggregateHelpers();
            foreach (SemanticSymbol global in globals)
            {
                Line($"static {CType(global.Type!)} {Name(global)};");
            }
            foreach (SemanticSymbol constant in constants)
            {
                // Static backing has no startup assignment or cleanup registration.
                string initializer = StaticInitializer(constant.Declaration!.ChildAt(2));
                Line($"static const {CType(constant.Type!)} {Name(constant)} = {initializer};");
            }
            foreach (SemanticSymbol classSymbol in classes)
            {
                if (!classSymbol.IsCreateOnlyClass())
                {
                    Line($"static ly_unit {Name(classSymbol)}_destroy_body({HandleType(classSymbol)} index)");
                    EmitIr(classSymbol.IrDestruction!);
                }
            }
            foreach (SemanticSymbol function in functions)
            {
                Line(Signature(function));
                EmitIr(function.IrBody!);
            }
            for (int i = 0; i < Analysis.Ir!.FunctionCount(); i += 1)
            {
                IrFunction initializer = Analysis.Ir.FunctionAt(i);
                if (initializer.Kind == IrFunctionKind.FieldInitializer)
                {
                    SemanticSymbol field = initializer.Declaration!;
                    Line($"static {CType(field.Type!)} {(field.IsReference ? "*" : "")}{Name(field)}_initialize(void)");
                    EmitIr(initializer);
                }
            }
            Line("int main(void)");
            Line("{");
            indentation += 1;
            // Inert defaults only, including debug null sentinels. No exit sweep.
            foreach (SemanticSymbol global in globals)
            {
                Line($"{Name(global)} = {DefaultExpression(global.Type!)};");
            }
            // POSIX may signal before stdio can report a broken pipe. This is
            // executable startup, not a hidden library-wide signal change.
            Line("#ifdef SIGPIPE");
            Line("if (signal(SIGPIPE, SIG_IGN) == SIG_ERR)");
            Line("{");
            Line("    fputs(\"Lyric runtime error: cannot configure output signal handling\\n\", stderr);");
            Line("    return 1;");
            Line("}");
            Line("#endif");
            Line($"(void){Name(entry!)}();");
            Line("return 0;");
            indentation -= 1;
            Line("}");
        }
        catch (SemanticFailure failure)
        {
            return failure.Diagnostic;
        }
        header.WriteLine("#endif");
        output.Write(code.ToString());
        nativeHeader?.Write(header.ToString());
        return null;

        void EmitIr(IrFunction function)
        {
            // Validate supported vocabulary before writing a body. C is buffered
            // until all emission succeeds; incomplete output is never published.
            for (int i = 0; i < function.NodeCount(); i += 1)
            {
                IrNode node = function.NodeAt(i);
                if (node.Kind is not (IrKind.Region or IrKind.Constant or IrKind.EnumValue or IrKind.EnumIs or IrKind.EnumPayload
                    or IrKind.UnionValue or IrKind.UnionIs or IrKind.UnionPayload or IrKind.Local or IrKind.Global or IrKind.StaticConstant
                    or IrKind.Load or IrKind.Store or IrKind.Call or IrKind.CallInitializer or IrKind.Return
                    or IrKind.NullHandle or IrKind.NullPointer or IrKind.WrapNullable or IrKind.UnwrapNullable
                    or IrKind.Unary or IrKind.Binary or IrKind.Convert
                    or IrKind.If or IrKind.While or IrKind.Yield or IrKind.Break or IrKind.Continue
                    or IrKind.Scope or IrKind.Leave
                    or IrKind.NewArray or IrKind.Copy or IrKind.Move or IrKind.FreeArray
                    or IrKind.NewTuple or IrKind.SelectTuple or IrKind.DropTuple
                    or IrKind.NewStruct or IrKind.SelectStruct or IrKind.DropStruct or IrKind.DropEnum or IrKind.DropUnion
                    or IrKind.ArrayLength or IrKind.ArrayCapacity
                    or IrKind.Borrow or IrKind.SelectIndex or IrKind.SelectNativeIndex
                    or IrKind.ArrayReserve or IrKind.ArrayResize or IrKind.ArrayTruncate or IrKind.ArrayPush
                    or IrKind.SelectField or IrKind.AddressOf or IrKind.Ref or IrKind.Unref
                    or IrKind.MembershipRetain or IrKind.MembershipRelease
                    or IrKind.NewObject or IrKind.DestroyObject or IrKind.ReclaimObject))
                {
                    throw new InvalidOperationException($"Unsupported validated IR operation: {node.Kind}.");
                }
            }
            SemanticSymbol? declaration = function.Declaration;
            bool generated = function.Kind == IrFunctionKind.Destruction;
            Dictionary<IrNode, string> values = new();
            Line("{");
            indentation += 1;
            Line("/* Body emitted from validated structured IR. */");
            string display = CString(JsonSerializer.Serialize(generated
                ? function.DestructionClass!.Name + ".destroy" : declaration!.Name));
            if (traceCalls)
            {
                Line($"ly_frame ly_activation = {{{display}, ly_current_frame}};");
                Line("ly_current_frame = &ly_activation;");
            }
            Dictionary<IrNode, string> labels = new();
            HashSet<IrNode> parameters = new();
            // Declare storage once, but execute each assignment only at its IR
            // position. Condition definitions can outlive their C region block.
            for (int i = 0; i < function.NodeCount(); i += 1)
            {
                IrNode node = function.NodeAt(i);
                string name = "ly_ir" + temporary.ToString(CultureInfo.InvariantCulture);
                temporary += 1;
                labels.Add(node, name);
                if (node.Result == IrResult.None)
                {
                    continue;
                }
                bool parameter = false;
                SemanticScope? scope = function.Kind == IrFunctionKind.FieldInitializer
                    ? declaration!.InitializerScope : declaration?.FunctionScope;
                if (generated && node.Kind == IrKind.Local && node.Symbol is null)
                {
                    values.Add(node, "index");
                    parameters.Add(node);
                    continue;
                }
                if (node.Kind == IrKind.SelectField)
                {
                    // A place saves a handle, not an interior pointer. Every use
                    // resolves current class storage through that saved handle.
                    Line($"{HandleType(node.Symbol!.Scope!.Class!)} {name};");
                    values.Add(node, FieldStorage(node.Symbol!, name, Location(node.Origin!)));
                    continue;
                }
                if (node.Kind is IrKind.Local or IrKind.Borrow)
                {
                    for (int p = 0; p < scope!.ParameterCount(); p += 1)
                    {
                        parameter |= ReferenceEquals(node.Symbol, scope.ParameterAt(p));
                    }
                }
                if (parameter)
                {
                    values.Add(node, node.Kind == IrKind.Borrow
                        ? $"(*{Name(node.Symbol!)})" : Name(node.Symbol!));
                    parameters.Add(node);
                }
                else
                {
                    // A fixed address stores a pointer; Local instead owns the slot itself.
                    bool pointer = node.Result == IrResult.Address && node.Kind != IrKind.Local;
                    Line($"{CType(node.Type!)} {(pointer ? "*" : "")}{name};");
                    values.Add(node, pointer ? $"(*{name})" : name);
                }

            }
            Stack<Action> work = new();
            void Region(IrNode region, string? destination)
            {
                work.Push(() => Line(labels[region] + "_end: ;"));
                for (int i = region.ChildCount() - 1; i >= 0; i -= 1)
                {
                    IrNode child = region.ChildAt(i);
                    work.Push(() => Instruction(child, region, destination));
                }
            }
            IrNode Part(IrNode node, IrRole role)
            {
                for (int i = 0; i < node.ChildCount(); i += 1)
                {
                    if (node.ChildAt(i).Role == role)
                    {
                        return node.ChildAt(i);
                    }
                }
                throw new InvalidOperationException("Validated IR region missing.");
            }
            void Instruction(IrNode node, IrNode region, string? destination)
            {
                string Operand(int index) => values[node.OperandAt(index).Definition!];
                if (node.Kind == IrKind.Global)
                {
                    Line($"{labels[node]} = &{Name(node.Symbol!)};");
                    return;
                }
                if (node.Kind == IrKind.StaticConstant)
                {
                    // Internal references erase C qualifiers. Semantic permissions
                    // forbid writes; the actual static backing remains const.
                    Line($"{labels[node]} = ({CType(node.Type!)} *)&{Name(node.Symbol!)};");
                    return;
                }
                if (node.Kind == IrKind.Local)
                {
                    if (Aggregate(node.Type!) && !parameters.Contains(node))
                    {
                        Line($"{values[node]} = {aggregateNames[node.Type!]}_empty();");
                    }
                    else if (node.Type!.ArrayDepth > 0 && !parameters.Contains(node))
                    {
                        Line($"{values[node]} = (ly_array){{0}};");
                    }
                    else if ((Counted(node.Type!) || node.Type!.Kind == SemanticTypeKind.Nullable)
                        && !parameters.Contains(node))
                    {
                        Line($"{values[node]} = {EmptyHandle()};");
                    }
                    return;
                }
                if (node.Kind == IrKind.SelectField)
                {
                    Line($"{labels[node]} = {Operand(0)};");
                    return;
                }
                if (node.Kind == IrKind.ReclaimObject)
                {
                    string owner = Name(node.Symbol!);
                    string slotIndex = Operand(0);
                    if (debugChecks)
                    {
                        // User cleanup is complete. Resolve again because allocation
                        // may have moved metadata, then retire the identity forever.
                        slotIndex = labels[node] + "_slot";
                        Line($"uint64_t {slotIndex} = {owner}_resolve({Operand(0)}, {Location(node.Origin!)}, \"LYR009: invalid object reclamation\");");
                        if (node.Symbol!.IsCountedClass())
                        {
                            // Reselect metadata after all user cleanup: allocation
                            // during a hook may have relocated the slots array.
                            Line($"if ((({owner}_slot *){owner}_slots.data)[{slotIndex}].references != 1)");
                            Line("{");
                            Line($"    ly_array_failure({Location(node.Origin!)}, \"LYR009: unbalanced destruction references\");");
                            Line("}");
                        }
                        Line($"(({owner}_slot *){owner}_slots.data)[{slotIndex}].state = {owner}_free_state;");
                        Line($"((uint64_t *){owner}_identities.data)[{Operand(0)}] = UINT64_MAX;");
                    }
                    Line($"{MetadataStorage(owner, slotIndex, "next_free")} = {owner}_free;");
                    Line($"{owner}_free = {slotIndex};");
                    return;
                }
                if (node.Kind is IrKind.Borrow or IrKind.AddressOf)
                {
                    if (!parameters.Contains(node))
                    {
                        Line($"{labels[node]} = &{Operand(0)};");
                    }
                    return;
                }
                if (node.Kind == IrKind.SelectNativeIndex)
                {
                    // No descriptor, length or managed-owner promise exists here.
                    // Capture once before later expressions can change the pointer.
                    Line($"{labels[node]} = &({Operand(0)})[{Operand(1)}];");
                    return;
                }
                if (node.Kind == IrKind.SelectIndex)
                {
                    // Capture the fixed pointer now, before subsequent arguments or
                    // assignment effects. Never re-resolve it at the eventual use.
                    IrNode index = node.OperandAt(1).Definition!;
                    if (!unsafeMode)
                    {
                        string negative = SemanticTypes.IsSigned(index.Type!)
                            ? $"{Operand(1)} < 0 || " : "";
                        Line($"if ({negative}(uint64_t){Operand(1)} >= {Operand(0)}.length)");
                        Line("{");
                        Line($"    ly_array_failure({Location(node.Origin!)}, \"LYR006: array index out of bounds\");");
                        Line("}");
                    }
                    Line($"{labels[node]} = &(({CType(node.Type!)} *){Operand(0)}.data)[{Operand(1)}];");
                    return;
                }
                if (node.Kind == IrKind.If)
                {
                    Line($"if ({Operand(0)}) {{");
                    work.Push(() => Line("}"));
                    work.Push(() => Region(Part(node, IrRole.Else), values[node]));
                    work.Push(() => Line("} else {"));
                    Region(Part(node, IrRole.Then), values[node]);
                    return;
                }
                if (node.Kind == IrKind.Scope)
                {
                    Line("{");
                    work.Push(() => Line(labels[node] + "_exit: ;"));
                    work.Push(() => Line("}"));
                    Region(Part(node, IrRole.Body), null);
                    return;
                }
                if (node.Kind == IrKind.While)
                {
                    string loop = labels[node];
                    Line(loop + "_condition: ;");
                    Line("{");
                    Line($"bool {loop}_test;");
                    work.Push(() => Line(loop + "_exit: ;"));
                    work.Push(() => Line("}"));
                    work.Push(() => Line($"goto {loop}_condition;"));
                    work.Push(() => Region(Part(node, IrRole.Body), null));
                    work.Push(() => Line($"if (!{loop}_test) goto {loop}_exit;"));
                    Region(Part(node, IrRole.Condition), loop + "_test");
                    return;
                }
                if (node.Kind is IrKind.Break or IrKind.Continue or IrKind.Leave)
                {
                    string suffix = node.Kind == IrKind.Continue ? "_condition" : "_exit";
                    Line($"goto {labels[node.Target!]}{suffix};");
                    return;
                }
                if (node.Kind == IrKind.Yield)
                {
                    if (destination is not null)
                    {
                        Line($"{destination} = {Operand(0)};");
                    }
                    Line($"goto {labels[region]}_end;");
                    return;
                }
                if (node.Kind == IrKind.Store)
                {
                    Line($"{Operand(0)} = {Operand(1)};");
                    return;
                }
                if (node.Kind == IrKind.Return)
                {
                    if (traceCalls)
                    {
                        Line("ly_current_frame = ly_activation.parent;");
                    }
                    bool addressReturn = function.Kind == IrFunctionKind.FieldInitializer
                        && function.Declaration!.IsReference;
                    Line($"return {(addressReturn ? "&" : "")}{Operand(0)};");
                    return;
                }
                if (node.Kind is IrKind.NewTuple or IrKind.NewStruct)
                {
                    for (int i = 0; i < node.OperandCount(); i += 1)
                    {
                        string value = Operand(i);
                        if (ReferenceComponent(node.Type!, i))
                        {
                            value = $"&({value})";
                        }
                        Line($"{values[node]}.item{i} = {value};");
                    }
                    return;
                }
                if (node.Kind == IrKind.SelectStruct)
                {
                    List<SemanticSymbol> fields = Fields(node.OperandAt(0).Definition!.Type!.Declaration!);
                    int index = fields.IndexOf(node.Symbol!);
                    string field = $"({Operand(0)}).item{index}";
                    // Reference fields already contain the fixed target address.
                    string address = node.Symbol!.IsReference ? field : $"&{field}";
                    Line($"{labels[node]} = {address};");
                    return;
                }
                if (node.Kind == IrKind.SelectTuple)
                {
                    string index = node.Literal!.Integer.ToString(CultureInfo.InvariantCulture);
                    Line($"{labels[node]} = &({Operand(0)}).item{index};");
                    return;
                }
                if (node.Kind == IrKind.NewArray)
                {
                    SemanticType element = SemanticTypes.ElementOf(node.Type!);
                    bool bytes = node.Literal?.Kind == IrLiteralKind.Bytes;
                    int count = bytes ? node.Literal!.ByteCount() : node.OperandCount();
                    string array = values[node];
                    Line($"{array} = ly_array_new({count}, sizeof({CType(element)}), {Location(node.Origin!)});");
                    for (int i = 0; i < count; i += 1)
                    {
                        string value = bytes
                            ? node.Literal!.ByteAt(i).ToString(CultureInfo.InvariantCulture)
                            : Operand(i);
                        Line($"(({CType(element)} *){array}.data)[{i}] = {value};");
                        Line($"{array}.length += 1;");
                    }
                    return;
                }
                if (node.Kind is IrKind.ArrayReserve or IrKind.ArrayResize
                    or IrKind.ArrayTruncate or IrKind.ArrayPush)
                {
                    // The descriptor selection and argument effects have already
                    // executed in IR order. The helper does not acquire ownership.
                    string pointer = labels[node] + "_array";
                    Line($"ly_array *{pointer} = &{Operand(0)};");
                    string result = EmitArrayMutation(node.Kind, pointer, Operand(1),
                        node.OperandAt(0).Definition!.Type!, node.Origin!);
                    Line($"{values[node]} = {result};");
                    return;
                }
                if (node.Kind is IrKind.MembershipRetain or IrKind.MembershipRelease)
                {
                    SemanticSymbol childClass = node.OperandAt(0).Definition!.Type!.Class!;
                    string className = Name(childClass);
                    if (node.Kind == IrKind.MembershipRetain)
                    {
                        Line($"(void){className}_retain({Operand(0)}, {Location(node.Origin!)});");
                    }
                    else
                    {
                        // _release empties its input holder. The membership is
                        // being released, not the operation's child parameter.
                        string membership = labels[node] + "_membership";
                        Line($"{HandleType(childClass)} {membership} = {Operand(0)};");
                        Line($"{className}_release(&{membership}, {Location(node.Origin!)});");
                    }
                    return;
                }
                if (node.Kind == IrKind.Move)
                {
                    Line($"{values[node]} = {Operand(0)};");
                    Moved(Operand(0), node.Type!);
                    return;
                }
                if (node.Kind is IrKind.FreeArray or IrKind.Unref or IrKind.DropTuple or IrKind.DropStruct or IrKind.DropEnum or IrKind.DropUnion)
                {
                    IrNode holder = node.OperandAt(0).Definition!;
                    Drop(Operand(0), holder.Type!, Location(node.Origin!));
                    return;
                }
                string expression;
                if (node.Kind == IrKind.Constant)
                {
                    expression = node.Literal?.Kind switch
                    {
                        IrLiteralKind.Integer => Integer(node.Literal.Integer),
                        // Scientific notation remains a C floating literal even
                        // for whole values; round-trip digits preserve the payload.
                        IrLiteralKind.Floating => node.Type!.Scalar == ScalarKind.F32
                            ? ((float)node.Literal.Floating).ToString("E9", System.Globalization.CultureInfo.InvariantCulture) + "f"
                            : node.Literal.Floating.ToString("E17", System.Globalization.CultureInfo.InvariantCulture),
                        IrLiteralKind.Boolean => node.Literal.Boolean ? "true" : "false",
                        _ => "(ly_unit){0}",
                    };
                }
                else if (node.Kind == IrKind.UnionValue)
                {
                    int tag = (int)node.Literal!.Integer;
                    Line($"{values[node]} = {aggregateNames[node.Type!]}_empty();");
                    Line($"{values[node]}.payload.item{tag} = {Operand(0)};");
                    // Publish only after the selected payload is initialized.
                    Line($"{values[node]}.tag = UINT32_C({tag});");
                    return;
                }
                else if (node.Kind == IrKind.UnionIs)
                {
                    expression = $"({Operand(0)}.tag == UINT32_C({node.Literal!.Integer}))";
                }
                else if (node.Kind == IrKind.UnionPayload)
                {
                    int tag = (int)node.Literal!.Integer;
                    string value = Operand(0);
                    if (!unsafeMode)
                    {
                        Line($"if ({value}.tag != UINT32_C({tag})) {{ ly_array_failure({Location(node.Origin!)}, \"LYR014: wrong union alternative\"); }}");
                    }
                    expression = CopyAt($"{value}.payload.item{tag}", node.Type!, Location(node.Origin!));
                }
                else if (node.Kind == IrKind.EnumPayload)
                {
                    SemanticSymbol field = node.Symbol!;
                    SemanticSymbol variant = field.Scope!.MemberOwner!;
                    int tag = variant.VariantOrdinal();
                    int fieldIndex = Fields(variant).IndexOf(field);
                    string value = Operand(0);
                    if (!unsafeMode)
                    {
                        Line($"if ({value}.tag != UINT32_C({tag})) {{ ly_array_failure({Location(node.Origin!)}, \"LYR014: wrong enum variant\"); }}");
                    }
                    expression = CopyAt($"{value}.payload.variant{tag}.item{fieldIndex}",
                        field.Type!, Location(node.Origin!));
                }
                else if (node.Kind == IrKind.EnumIs)
                {
                    expression = $"({Operand(0)}.tag == UINT32_C({node.Symbol!.VariantOrdinal()}))";
                }
                else if (node.Kind == IrKind.EnumValue)
                {
                    int tag = node.Symbol!.VariantOrdinal();
                    // Explicit constructors and implicit wrapping share this path.
                    // Safe mode checks before publishing the error. Unsafe trusts
                    // this precondition; an OK Status is still valid data in Ok.
                    if (!unsafeMode && SemanticTypes.ResultValueType(node.Type!) is not null && node.Symbol.Name == "Err")
                    {
                        string status = Operand(0);
                        Line($"if (({status}).item0 == {EmptyHandle()}) ly_array_failure({Location(node.Origin!)}, \"LYR015: Result.Err requires a non-OK status\");");
                    }
                    Line($"{values[node]} = {aggregateNames[node.Type!]}_empty();");
                    for (int fieldIndex = 0; fieldIndex < node.OperandCount(); fieldIndex += 1)
                    {
                        Line($"{values[node]}.payload.variant{tag}.item{fieldIndex} = {Operand(fieldIndex)};");
                    }
                    // Publish the tag only after its complete payload is initialized.
                    Line($"{values[node]}.tag = UINT32_C({tag});");
                    return;
                }
                else if (node.Kind == IrKind.NullPointer)
                {
                    expression = "NULL";
                }
                else if (node.Kind == IrKind.NullHandle)
                {
                    expression = EmptyHandle();
                }
                else if (node.Kind is IrKind.WrapNullable or IrKind.UnwrapNullable)
                {
                    // IR has already sequenced the input and either transferred
                    // ownership or preserved a borrowed observation. No retain here.
                    string handle = Operand(0);
                    if (node.Kind == IrKind.UnwrapNullable && !unsafeMode)
                    {
                        // Safe execution checks this application precondition.
                        // Unsafe execution trusts it; ownership/evaluation stay intact.
                        Line($"if ({handle} == {EmptyHandle()}) {{ ly_array_failure({Location(node.Origin!)}, \"LYR013: null handle unwrap\"); }}");
                    }
                    expression = handle;
                }
                else if (node.Kind is IrKind.Copy or IrKind.Ref)
                {
                    expression = Copy(Operand(0), node.Type!, node.Origin!);
                }
                else if (node.Kind == IrKind.CallInitializer)
                {
                    expression = $"{Name(node.Symbol!)}_initialize()";
                }
                else if (node.Kind == IrKind.NewObject)
                {
                    expression = $"{Name(node.Symbol!)}_allocate({Location(node.Origin!)})";
                }
                else if (node.Kind == IrKind.DestroyObject)
                {
                    expression = $"{Name(node.Symbol!)}_destroy({Operand(0)}, {Location(node.Origin!)})";
                }
                else if (node.Kind is IrKind.ArrayLength or IrKind.ArrayCapacity)
                {
                    string member = node.Kind == IrKind.ArrayLength ? "length" : "capacity";
                    expression = $"{Operand(0)}.{member}";
                }
                else if (node.Kind == IrKind.Load)
                {
                    expression = Operand(0);
                }
                else if (node.Kind is IrKind.Unary or IrKind.Binary or IrKind.Convert)
                {
                    string right = node.OperandCount() == 2 ? Operand(1) : "";
                    expression = IrScalarExpression(node, Operand(0), right);
                }
                else
                {
                    SemanticSymbol target = node.Symbol!;
                    List<string> arguments = new();
                    for (int a = 0; a < node.OperandCount(); a += 1)
                    {
                        SemanticSymbol parameter = target.FunctionScope!.ParameterAt(a);
                        if (parameter.IsForeignByteBuffer())
                        {
                            // The descriptor stays private. Only its byte storage and
                            // initialized length cross this synchronous native boundary.
                            string buffer = Operand(a);
                            string bytePointer = parameter.IsReference && parameter.Mutable
                        ? "uint8_t *" : "const uint8_t *";
                            arguments.Add($"({bytePointer})({buffer}).data");
                            arguments.Add($"({buffer}).length");
                        }
                        else
                        {
                            arguments.Add(parameter.IsReference ? $"&{Operand(a)}" : Operand(a));
                        }
                    }
                    if (target.Builtin == BuiltinKind.MulWideU64)
                    {
                        // Operands have already been evaluated in source order.
                        // Populate the ordinary tuple result without a duplicate C type.
                        string product = values[node];
                        Line($"ly_mul_wide_u64({arguments[0]}, {arguments[1]}, &{product}.item0, &{product}.item1);");
                        return;
                    }
                    expression = target.Builtin switch
                    {
                        // Ordinary call lowering sequenced both scalar operands.
                        BuiltinKind.PrimitiveZero => $"(({CType(node.Type!)})0)",
                        BuiltinKind.PrimitiveOne => $"(({CType(node.Type!)})1)",
                        BuiltinKind.ByteArrayEquals => $"ly_bytes_equal({arguments[0]}, {arguments[1]})",
                        BuiltinKind.ByteArrayLess => $"ly_bytes_less({arguments[0]}, {arguments[1]})",
                        BuiltinKind.ByteArrayHash => $"ly_bytes_hash({arguments[0]})",
                        BuiltinKind.PrimitiveEquals => $"({arguments[0]} == {arguments[1]})",
                        BuiltinKind.PrimitiveHash => $"((uint64_t){arguments[0]})",
                        // Relational comparisons avoid overflow at integer extremes.
                        BuiltinKind.PrimitiveLess => $"({arguments[0]} < {arguments[1]})",
                        BuiltinKind.PrimitiveAdd => ScalarArithmetic(node.Type!, "+",
                            arguments[0], arguments[1], Location(node.Origin!)),
                        BuiltinKind.PrimitiveMultiply => ScalarArithmetic(node.Type!, "*",
                            arguments[0], arguments[1], Location(node.Origin!)),
                        BuiltinKind.Assert => $"ly_assert({arguments[0]}, {Location(node.Origin!)})",
                        BuiltinKind.F32Bits => $"ly_f32_bits({arguments[0]})",
                        BuiltinKind.F64Bits => $"ly_f64_bits({arguments[0]})",
                        BuiltinKind.Print => $"ly_print({arguments[0]}, false, {Location(node.Origin!)})",
                        BuiltinKind.Println => $"ly_print({arguments[0]}, true, {Location(node.Origin!)})",
                        _ => $"{Name(target)}({string.Join(", ", arguments)})",
                    };
                }
                // Each read/call is sequenced in its own C statement. C argument
                // evaluation order therefore cannot reorder source-language effects.
                // Address expressions are normally represented as dereferenced
                // lvalues. A reference initializer call instead assigns the pointer.
                string destinationValue = node.Kind == IrKind.CallInitializer
                    && node.Result == IrResult.Address ? labels[node] : values[node];
                Line($"{destinationValue} = {expression};");
            }
            Region(function.Body!, null);
            while (work.Count != 0)
            {
                work.Pop()();
            }
            indentation -= 1;
            Line("}");
        }

        string IrScalarExpression(IrNode node, string left, string right)
        {
            SemanticType type = node.Type!;
            SemanticType leftType = node.OperandAt(0).Definition!.Type!;
            string operation = node.Operator!;
            string typeName = SemanticTypes.Name(type);
            string location = Location(node.Origin!);
            if (node.Kind == IrKind.Convert)
            {
                if (SemanticTypes.IsFloat(leftType) && SemanticTypes.IsInteger(type))
                {
                    if (unsafeMode)
                    {
                        // C truncates valid inputs toward zero. Unsafe mode assumes
                        // validity; invalid inputs may inherit C undefined behavior.
                        return $"({CType(type)})({left})";
                    }
                    // Safe mode truncates before testing exact half-open bounds.
                    int bits = SemanticTypes.IntegerWidth(type);
                    bool signed = SemanticTypes.IsSigned(type);
                    string upper = "0x1p" + (signed ? bits - 1 : bits).ToString(CultureInfo.InvariantCulture);
                    string lower = signed ? "-" + upper : "0.0";
                    string truncated = $"trunc((double)({left}))";
                    Line($"if (!({truncated} >= {lower} && {truncated} < {upper}))");
                    Line("{");
                    Line($"    ly_conversion({location}, {CString(typeName)});");
                    Line("}");
                    return $"({CType(type)})({truncated})";
                }
                if (SemanticTypes.IsFloat(type))
                {
                    return $"({CType(type)})({left})";
                }
                if (operation == "!as")
                {
                    return $"ly_{typeName}_bits((uint64_t){left})";
                }
                if (operation != "widen" && !unsafeMode)
                {
                    string outside = $"(uint64_t){left} > {Integer(SemanticTypes.Maximum(type))}";
                    if (SemanticTypes.IsSigned(leftType))
                    {
                        outside = SemanticTypes.IsSigned(type)
                            ? $"{left} < 0 ? (int64_t){left} < {Integer(SemanticTypes.Minimum(type))} : ({outside})"
                            : $"{left} < 0 || ({outside})";
                    }
                    Line($"if ({outside})");
                    Line("{");
                    Line($"    ly_conversion({location}, {CString(typeName)});");
                    Line("}");
                }
                return $"({CType(type)}){left}";
            }
            if (node.Kind == IrKind.Unary)
            {
                if (operation == "-" && SemanticTypes.IsFloat(type))
                {
                    return $"(-{left})";
                }
                return operation switch
                {
                    "!" => $"!{left}",
                    "!-" => $"ly_{typeName}_wrap_sub(0, {left})",
                    "-" when unsafeMode => $"(-{left})",
                    "-" => $"ly_{typeName}_sub(0, {left}, {location})",
                    _ => throw new InvalidOperationException("Invalid IR unary operation."),
                };
            }
            SemanticType rightType = node.OperandAt(1).Definition!.Type!;
            if (operation is "==" or "!=" or "<" or "<=" or ">" or ">=")
            {
                // Floating operands use IEEE comparison, including unordered
                // NaNs; integer sign/magnitude conversion would lose that meaning.
                if (SemanticTypes.IsFloat(leftType)
                    || leftType == Analysis!.ScalarType(ScalarKind.Bool)
                    || SemanticTypes.CanCompareHandleIdentity(leftType, rightType)
                    || (leftType.Kind == SemanticTypeKind.NativePointer
                        && ReferenceEquals(leftType, rightType)
                        && operation is "==" or "!="))
                {
                    // Values were sequenced separately; equality neither unwraps
                    // a nullable handle nor consumes its counted owner.
                    return $"({left} {operation} {right})";
                }
                bool leftSigned = SemanticTypes.IsSigned(leftType);
                bool rightSigned = SemanticTypes.IsSigned(rightType);
                if (leftSigned == rightSigned)
                {
                    string wide = leftSigned ? "int64_t" : "uint64_t";
                    return $"(({wide}){left} {operation} ({wide}){right})";
                }
                // A negative signed value is smaller than every unsigned value.
                // Only the nonnegative case may be compared as uint64 magnitudes.
                string signed = leftSigned ? left : right;
                bool negative = operation switch
                {
                    "!=" => true,
                    "<" or "<=" => leftSigned,
                    ">" or ">=" => rightSigned,
                    _ => false,
                };
                string negativeText = negative ? "true" : "false";
                return $"({signed} < 0 ? {negativeText} : ((uint64_t){left} {operation} (uint64_t){right}))";
            }
            if (operation is "<<" or ">>")
            {
                string outside = $"(uint64_t){right} >= UINT64_C({SemanticTypes.IntegerWidth(type)})";
                if (SemanticTypes.IsSigned(rightType))
                {
                    outside = $"{right} < 0 || " + outside;
                }
                if (!unsafeMode)
                {
                    Line($"if ({outside})");
                    Line("{");
                    Line($"    ly_shift_count({location});");
                    Line("}");
                }
                string direction = operation == "<<" ? "shl" : "shr";
                return unsafeMode && operation == ">>"
                    ? $"({left} >> {right})"
                    : $"ly_{typeName}_{direction}({left}, (uint64_t){right})";
            }
            if (operation is "&" or "|" or "^")
            {
                return $"ly_{typeName}_bits((uint64_t){left} {operation} (uint64_t){right})";
            }
            return ScalarArithmetic(type, operation, left, right, location);
        }

        // Operators and primitive methods share one arithmetic policy. Their
        // operands are already captured, so helper selection adds no evaluation.
        string ScalarArithmetic(SemanticType type, string operation,
            string left, string right, string location)
        {
            string typeName = SemanticTypes.Name(type);
            // IEEE floating division must not use integer zero/overflow traps.
            if (SemanticTypes.IsFloat(type))
            {
                return $"({left} {operation} {right})";
            }
            bool wrapping = operation is "!+" or "!-" or "!*";
            string helper = operation switch
            {
                "+" or "!+" => "add",
                "-" or "!-" => "sub",
                "*" or "!*" => "mul",
                "/" => "div",
                "%" => "rem",
                _ => throw new InvalidOperationException("Invalid IR binary operation."),
            };
            if (wrapping)
            {
                return $"ly_{typeName}_wrap_{helper}({left}, {right})";
            }
            return unsafeMode
                ? UncheckedArithmetic(type, operation, left, right)
                : $"ly_{typeName}_{helper}({left}, {right}, {location})";
        }

        void Line(string text)
        {
            code.Write(new string(' ', indentation * 4));
            code.WriteLine(text);
        }
        string Name(SemanticSymbol symbol)
        {
            if (symbol.IsForeignFunction())
            {
                return symbol.Name;
            }
            if (!names.TryGetValue(symbol, out string? name))
            {
                name = "ly_s" + names.Count.ToString(CultureInfo.InvariantCulture);
                names.Add(symbol, name);
            }
            return name;
        }
        // These views use canonical identities and actual declaration fields.
        // They are emission-local traversal data, not a second type registry.
        bool Aggregate(SemanticType type)
        {
            return type.Kind is SemanticTypeKind.Tuple or SemanticTypeKind.Union
                || type.Declaration?.Kind is SymbolKind.Struct or SymbolKind.Enum;
        }
        List<SemanticType> Components(SemanticType type)
        {
            List<SemanticType> components = new();
            if (type.Kind is SemanticTypeKind.Tuple or SemanticTypeKind.Union)
            {
                for (int i = 0; i < type.ComponentCount(); i += 1)
                {
                    components.Add(type.ComponentAt(i));
                }
            }
            else if (type.Declaration?.Kind == SymbolKind.Enum)
            {
                // Layout discovery includes every possible payload. Runtime
                // copy/drop separately select only the active variant.
                foreach (SemanticSymbol variant in type.Declaration.Variants())
                {
                    foreach (SemanticSymbol field in variant.MemberScope!.Fields())
                    {
                        components.Add(field.Type!);
                    }
                }
            }
            else
            {
                foreach (SemanticSymbol field in type.Declaration!.MemberScope!.Fields())
                {
                    components.Add(field.Type!);
                }
            }
            return components;
        }
        bool ReferenceComponent(SemanticType type, int index)
        {
            if (type.Kind is SemanticTypeKind.Tuple or SemanticTypeKind.Union || type.Declaration?.Kind == SymbolKind.Enum)
            {
                return false;
            }
            return Fields(type.Declaration!)[index].IsReference;
        }
        string NativeStructName(SemanticType type)
        {
            static string Encode(string name)
            {
                System.Text.StringBuilder encoded = new();
                foreach (byte value in System.Text.Encoding.UTF8.GetBytes(name))
                {
                    if (value is >= (byte)'a' and <= (byte)'z'
                        or >= (byte)'A' and <= (byte)'Z'
                        or >= (byte)'0' and <= (byte)'9')
                    {
                        encoded.Append((char)value);
                    }
                    else
                    {
                        encoded.Append('_');
                        encoded.Append(value.ToString("x2", System.Globalization.CultureInfo.InvariantCulture));
                    }
                }
                return encoded.ToString();
            }
            SemanticSymbol declaration = type.Declaration!;
            return "ly_native_" + Encode(declaration.Scope!.Package!.Name)
                + "__" + Encode(declaration.Name);
        }

        // Collect reachable layouts and assign names in inline-dependency order.
        // These remain the emission invocation's authoritative inventories;
        // the traversal sets below exist only while discovering that order.
        void DiscoverAggregateLayouts()
        {
            // Discovery crosses array descriptors; inline layout ordering does
            // not. Separating them permits A -> [B] with B -> A inline.
            HashSet<SemanticType> discovered = new();
            List<SemanticType> records = new();
            Stack<SemanticType> pending = new();
            foreach (SemanticSymbol function in foreignFunctions)
            {
                pending.Push(function.Type!);
                for (int index = 0; index < function.FunctionScope!.ParameterCount(); index += 1)
                {
                    pending.Push(function.FunctionScope.ParameterAt(index).Type!);
                }
            }
            // Foreign signatures are additional discovery roots, even when no
            // Lyric call uses them. Their nested structs share the public ABI.
            while (pending.Count > 0)
            {
                SemanticType nativeType = pending.Pop();
                if (nativeType.Kind == SemanticTypeKind.NativePointer)
                {
                    if (nativeType.Element!.Declaration?.Kind == SymbolKind.Opaque)
                    {
                        nativeOpaqueTypes.Add(nativeType.Element);
                    }
                    else if (nativeType.Element!.Declaration?.Kind == SymbolKind.Struct)
                    {
                        pending.Push(nativeType.Element);
                    }
                    continue;
                }
                if (nativeType.Kind != SemanticTypeKind.Nominal
                    || nativeType.Declaration?.Kind != SymbolKind.Struct
                    || !nativeTypes.Add(nativeType))
                {
                    continue;
                }
                foreach (SemanticType component in Components(nativeType))
                {
                    pending.Push(component);
                }
            }
            foreach (SemanticType nativeType in nativeTypes)
            {
                pending.Push(nativeType);
            }
            foreach (SemanticSymbol global in globals)
            {
                pending.Push(global.Type!);
            }
            IrProgram program = Analysis.Ir!;
            for (int f = 0; f < program.FunctionCount(); f += 1)
            {
                IrFunction function = program.FunctionAt(f);
                for (int n = 0; n < function.NodeCount(); n += 1)
                {
                    if (function.NodeAt(n).Type is SemanticType type)
                    {
                        pending.Push(type);
                    }
                }
            }
            while (pending.Count > 0)
            {
                SemanticType type = pending.Pop();
                if (!discovered.Add(type))
                {
                    continue;
                }
                if (type.Kind == SemanticTypeKind.NativePointer)
                {
                    if (type.Element!.Declaration?.Kind == SymbolKind.Opaque)
                    {
                        nativeOpaqueTypes.Add(type.Element);
                    }
                    else if (type.Element!.Declaration?.Kind == SymbolKind.Struct)
                    {
                        pending.Push(type.Element);
                    }
                }
                else if (type.Kind == SemanticTypeKind.Array)
                {
                    pending.Push(type.Element!);
                }
                else if (Aggregate(type))
                {
                    records.Add(type);
                    foreach (SemanticType component in Components(type))
                    {
                        pending.Push(component);
                    }
                }
            }
            HashSet<SemanticType> ordered = new();
            Stack<(SemanticType Type, bool Complete)> work = new();
            foreach (SemanticType root in records)
            {
                work.Push((root, false));
                while (work.Count > 0)
                {
                    (SemanticType type, bool complete) = work.Pop();
                    if (!complete)
                    {
                        if (!ordered.Add(type))
                        {
                            continue;
                        }
                        work.Push((type, true));
                        List<SemanticType> components = Components(type);
                        for (int i = 0; i < components.Count; i += 1)
                        {
                            // A pointer needs a declared name, not a complete
                            // record definition. It cannot form an inline cycle.
                            if (!ReferenceComponent(type, i) && Aggregate(components[i]))
                            {
                                work.Push((components[i], false));
                            }
                        }
                        continue;
                    }
                    string prefix = type.Kind switch
                    {
                        SemanticTypeKind.Tuple => "ly_tuple",
                        SemanticTypeKind.Union => "ly_union",
                        _ => "ly_struct",
                    };
                    string name = nativeTypes.Contains(type) ? NativeStructName(type) : prefix + aggregateTypes.Count.ToString(CultureInfo.InvariantCulture);
                    aggregateNames.Add(type, name);
                    aggregateTypes.Add(type);
                }
            }
        }

        void AggregateLayouts()
        {
            DiscoverAggregateLayouts();

            // Incomplete native identities need names, not layouts. Pointer
            // copies do not own or finalize the native resources they address.
            foreach (SemanticType opaque in nativeOpaqueTypes)
            {
                string name = NativeStructName(opaque);
                string declaration = $"typedef struct {name} {name};";
                Line(declaration);
                header.WriteLine(declaration);
            }
            // Publish every record name before defining fields. References may
            // point to an incomplete record; inline fields still require the
            // dependency order established above.
            foreach (SemanticType type in aggregateTypes)
            {
                string name = aggregateNames[type];
                Line($"typedef struct {name} {name};");
                if (nativeTypes.Contains(type))
                {
                    header.WriteLine($"typedef struct {name} {name};");
                }
            }
            foreach (SemanticType type in aggregateTypes)
            {
                string name = aggregateNames[type];
                List<SemanticType> components = Components(type);
                if (type.Kind == SemanticTypeKind.Union)
                {
                    Line($"struct {name} {{");
                    Line("    uint32_t tag;");
                    Line("    union {");
                    for (int i = 0; i < components.Count; i += 1)
                    {
                        Line($"        {CType(components[i])} item{i};");
                    }
                    Line("    } payload;");
                    Line("};");
                    continue;
                }
                if (type.Declaration?.Kind == SymbolKind.Enum)
                {
                    Line($"struct {name} {{");
                    Line("    uint32_t tag;");
                    Line("    union {");
                    foreach (SemanticSymbol variant in type.Declaration.Variants())
                    {
                        Line("        struct {");
                        int fieldIndex = 0;
                        foreach (SemanticSymbol field in variant.MemberScope!.Fields())
                        {
                            Line($"            {CType(field.Type!)} item{fieldIndex};");
                            fieldIndex += 1;
                        }
                        if (fieldIndex == 0)
                        {
                            Line("            unsigned char unused;");
                        }
                        Line($"        }} variant{variant.VariantOrdinal()};");
                    }
                    Line("    } payload;");
                    Line("};");
                    continue;
                }
                void DeclarationLine(string text)
                {
                    Line(text);
                    if (nativeTypes.Contains(type))
                    {
                        header.WriteLine(text);
                    }
                }
                DeclarationLine($"struct {name} {{");
                if (components.Count == 0)
                {
                    // C11 forbids empty records. This byte is not a Lyric field.
                    DeclarationLine("    unsigned char empty_storage;");
                }
                List<SemanticSymbol>? nativeFields = null;
                if (nativeTypes.Contains(type))
                {
                    nativeFields = new List<SemanticSymbol>(type.Declaration!.MemberScope!.Fields());
                }
                for (int i = 0; i < components.Count; i += 1)
                {
                    string pointer = ReferenceComponent(type, i) ? " *" : " ";
                    string sourceField = "";
                    if (nativeFields is not null)
                    {
                        sourceField = $" /* {nativeFields[i].Name} */";
                    }
                    DeclarationLine($"    {CType(components[i])}{pointer}item{i};{sourceField}");
                }
                DeclarationLine("};");
            }
        }
        // Source types and ownership stay authoritative in IR. These queries only
        // select the physical object representation for the emitted C program.
        string HandleType(SemanticSymbol owner)
        {
            if (debugChecks)
            {
                return "uint64_t";
            }
            return structureOfArrays ? "uint32_t" : $"{Name(owner)}_record *";
        }
        string EmptyHandle()
        {
            if (debugChecks)
            {
                return "UINT64_MAX";
            }
            return structureOfArrays ? "UINT32_C(0)" : "NULL";
        }
        string CType(SemanticType type)
        {
            if (type.Kind == SemanticTypeKind.NativePointer)
            {
                SemanticType pointee = type.Element!;
                string pointeeName = pointee.Declaration?.Kind == SymbolKind.Opaque
                    ? NativeStructName(pointee)
                    : CType(pointee);
                return pointeeName + " *";
            }
            if (Aggregate(type))
            {
                return aggregateNames[type];
            }
            if (type.ArrayDepth > 0)
            {
                return "ly_array";
            }
            if (type.Class is not null)
            {
                return HandleType(type.Class);
            }
            return type.Scalar switch
            {
                ScalarKind.Unit => "ly_unit",
                ScalarKind.Bool => "bool",
                ScalarKind.F32 => "float",
                ScalarKind.F64 => "double",
                _ => (SemanticTypes.IsSigned(type) ? "int" : "uint")
                    + SemanticTypes.IntegerWidth(type).ToString(CultureInfo.InvariantCulture) + "_t",
            };
        }
        string Location(SyntaxNode node)
        {
            Diagnostic location = node.Source!.SemanticDiagnostic(node, "", "");
            return $"{CString(JsonSerializer.Serialize(node.Source.Path))}, {location.Line}, {location.Column}";
        }
        // These lists and emitted names are temporary backend work, not another
        // semantic owner. Every field identity comes from its checked declaration.
        List<SemanticSymbol> Fields(SemanticSymbol owner)
        {
            List<SemanticSymbol> fields = new();
            fields.AddRange(owner.MemberScope!.Fields());
            return fields;
        }
        string FieldStorage(SemanticSymbol field, string index, string? location = null)
        {
            string owner = Name(field.Scope!.Class!);
            if (debugChecks && location is not null)
            {
                // Resolve on use, not only selection: intervening trusted calls
                // can destroy an object or reuse its physical slot.
                index = $"{owner}_resolve({index}, {location}, \"LYR009: invalid object access\")";
            }
            if (structureOfArrays)
            {
                return $"(({CType(field.Type!)} *){Name(field)}_storage.data)[{index}]";
            }
            if (!debugChecks)
            {
                return $"({index})->{Name(field)}";
            }
            return $"(({owner}_record **){owner}_chunks.data)[{index} / 64][{index} % 64].{Name(field)}";
        }
        // Production SoA keeps compiler-generated fields in parallel arrays too.
        // Debug uses its separate identity-to-slot representation intentionally.
        string MetadataStorage(string owner, string index, string field)
        {
            if (structureOfArrays && !debugChecks)
            {
                string element = field == "next_free" ? "uint32_t" : "uint64_t";
                return $"(({element} *){owner}_{field}.data)[{index}]";
            }
            if (!debugChecks)
            {
                return $"({index})->{field}";
            }
            return $"(({owner}_slot *){owner}_slots.data)[{index}].{field}";
        }
        void ClassStorage(SemanticSymbol owner)
        {
            string name = Name(owner);
            List<SemanticSymbol> fields = Fields(owner);
            // The high-water mark must represent one past the largest handle.
            // Keep it wide and check the limit before converting to a handle.
            Line($"static uint64_t {name}_next = {(structureOfArrays && !debugChecks ? "1" : "0")};");
            // Production AoS embeds metadata; SoA stores each metadata field in
            // its own array. Debug slots are private movable allocator storage.
            // All modes reuse reclaimed objects before extending their high water.
            if (debugChecks)
            {
                Line($"enum {{ {name}_free_state, {name}_live_state, {name}_destroying_state }};");
            }
            if (structureOfArrays && !debugChecks)
            {
                Line($"static ly_array {name}_next_free;");
                if (owner.IsCountedClass())
                {
                    Line($"static ly_array {name}_references;");
                }
            }
            else if (debugChecks)
            {
                Line($"typedef struct {name}_slot {{");
                indentation += 1;
                Line("uint64_t next_free;");
                Line("unsigned char state;");
                if (owner.IsCountedClass())
                {
                    Line("uint64_t references;");
                }
                indentation -= 1;
                Line($"}} {name}_slot;");
                Line($"static ly_array {name}_slots;");
            }
            Line($"static {HandleType(owner)} {name}_free = {EmptyHandle()};");
            if (structureOfArrays)
            {
                foreach (SemanticSymbol field in fields)
                {
                    Line($"static ly_array {Name(field)}_storage;");
                }
            }
            else
            {
                // The directory can move, but each separately allocated fixed
                // chunk remains at its original address for its entire lifetime.
                Line(debugChecks
                    ? $"typedef struct {name}_record {{"
                    : $"struct {name}_record {{");
                indentation += 1;
                if (!debugChecks)
                {
                    Line($"{name}_record *next_free;");
                    if (owner.IsCountedClass())
                    {
                        Line("uint64_t references;");
                    }
                }
                if (fields.Count == 0 && debugChecks)
                {
                    Line("unsigned char unused;");
                }
                foreach (SemanticSymbol field in fields)
                {
                    Line($"{CType(field.Type!)} {Name(field)};");
                }
                indentation -= 1;
                Line(debugChecks ? $"}} {name}_record;" : "};");
                Line($"static ly_array {name}_chunks;");
            }
            if (debugChecks)
            {
                // Identities never repeat, including after slot reuse. Tombstones
                // intentionally consume debug memory until process exit. Exhaustion
                // fails rather than wrapping and making a stale identity valid.
                Line($"static ly_array {name}_identities;");
                Line($"static uint64_t {name}_identity_next;");
                Line($"static uint64_t {name}_resolve(uint64_t handle, const char *file, int line, int column, const char *message)");
                Line("{");
                indentation += 1;
                Line($"if (handle >= {name}_identity_next)");
                Line("{");
                Line("    ly_array_failure(file, line, column, message);");
                Line("}");
                Line($"uint64_t index = ((uint64_t *){name}_identities.data)[handle];");
                Line($"if (index == UINT64_MAX || index >= {name}_next || (({name}_slot *){name}_slots.data)[index].state == {name}_free_state)");
                Line("{");
                Line("    ly_array_failure(file, line, column, message);");
                Line("}");
                Line("return index;");
                indentation -= 1;
                Line("}");
            }
            Line($"static {HandleType(owner)} {name}_allocate(const char *file, int line, int column)");
            Line("{");
            indentation += 1;
            Line("uint64_t index;");
            if (!structureOfArrays && !debugChecks)
            {
                Line($"{name}_record *handle;");
            }
            Line($"if ({name}_free != {EmptyHandle()})");
            Line("{");
            indentation += 1;
            string allocated = !structureOfArrays && !debugChecks ? "handle" : "index";
            Line($"{allocated} = {name}_free;");
            Line($"{name}_free = {MetadataStorage(name, allocated, "next_free")};");
            indentation -= 1;
            Line("}");
            Line("else");
            Line("{");
            indentation += 1;
            string exhausted = structureOfArrays && !debugChecks
                ? $"{name}_next > UINT32_MAX"
                : $"{name}_next == UINT64_MAX";
            Line($"if ({exhausted})");
            Line("{");
            Line("    ly_array_failure(file, line, column, \"LYR007: class allocation size overflow\");");
            Line("}");
            Line($"index = {name}_next;");
            if (structureOfArrays && !debugChecks)
            {
                Line($"ly_class_reserve(&{name}_next_free, index + 1, sizeof(uint32_t), file, line, column);");
                if (owner.IsCountedClass())
                {
                    Line($"ly_class_reserve(&{name}_references, index + 1, sizeof(uint64_t), file, line, column);");
                }
            }
            else if (debugChecks)
            {
                Line($"ly_class_reserve(&{name}_slots, index + 1, sizeof({name}_slot), file, line, column);");
            }
            if (structureOfArrays)
            {
                foreach (SemanticSymbol field in fields)
                {
                    Line($"ly_class_reserve(&{Name(field)}_storage, index + 1, sizeof({CType(field.Type!)}), file, line, column);");
                }
            }
            else
            {
                Line("if (index % 64 == 0)");
                Line("{");
                indentation += 1;
                Line($"ly_class_reserve(&{name}_chunks, index / 64 + 1, sizeof({name}_record *), file, line, column);");
                Line($"ly_array chunk = ly_array_new(64, sizeof({name}_record), file, line, column);");
                Line($"(({name}_record **){name}_chunks.data)[index / 64] = chunk.data;");
                indentation -= 1;
                Line("}");
            }
            if (!structureOfArrays && !debugChecks)
            {
                Line($"handle = &(({name}_record **){name}_chunks.data)[index / 64][index % 64];");
            }
            Line($"{name}_next = index + 1;");
            indentation -= 1;
            Line("}");
            if (debugChecks)
            {
                Line($"(({name}_slot *){name}_slots.data)[index].state = {name}_live_state;");
            }
            if (owner.IsCountedClass())
            {
                // Construction returns the first owning holder. Reused slots
                // start a new count rather than inheriting their old occupancy.
                Line($"{MetadataStorage(name, allocated, "references")} = 1;");
            }
            foreach (SemanticSymbol field in fields)
            {
                // Empty backing storage is not source-level initialization.
                // The first owning store may release this slot, so handles must
                // start with the current empty sentinel, including reused slots.
                string empty = field.Type!.ArrayDepth == 0 && field.Type.Class is not null
                    ? EmptyHandle() : $"({CType(field.Type!)}){{0}}";
                Line($"{FieldStorage(field, allocated)} = {empty};");
            }
            if (debugChecks)
            {
                Line($"if ({name}_identity_next == UINT64_MAX)");
                Line("{");
                Line("    ly_array_failure(file, line, column, \"LYR007: debug object identity exhaustion\");");
                Line("}");
                Line($"uint64_t handle = {name}_identity_next;");
                Line($"ly_class_reserve(&{name}_identities, handle + 1, sizeof(uint64_t), file, line, column);");
                Line($"((uint64_t *){name}_identities.data)[handle] = index;");
                Line($"{name}_identity_next = handle + 1;");
                Line("return handle;");
            }
            else
            {
                Line($"return ({HandleType(owner)}){allocated};");
            }
            indentation -= 1;
            Line("}");
            // Process-lifetime objects expose allocation, but no destruction or
            // retain/release entry points. Their ordinary fields remain checked.
            if (owner.IsCreateOnlyClass())
            {
                return;
            }

            Line($"static ly_unit {name}_destroy({HandleType(owner)} index, const char *file, int line, int column)");
            Line("{");
            indentation += 1;
            // This guard is defensive; static analysis must reject stale source
            // uses. Slot reuse does not make an old source handle valid again.
            if (debugChecks)
            {
                Line($"uint64_t slot_index = {name}_resolve(index, file, line, column, \"LYR009: invalid object destruction\");");
                Line($"if ((({name}_slot *){name}_slots.data)[slot_index].state != {name}_live_state)");
                Line("{");
                Line("    ly_array_failure(file, line, column, \"LYR009: invalid object destruction\");");
                Line("}");
            }
            if (debugChecks)
            {
                Line($"(({name}_slot *){name}_slots.data)[slot_index].state = {name}_destroying_state;");
            }
            // The validated generated body alone owns hook/field/reclaim order.
            Line($"return {name}_destroy_body(index);");
            indentation -= 1;
            Line("}");
            if (owner.IsCountedClass())
            {
                // Empty bits depend on the physical handle format. Nonnullable
                // retain requires a live handle; nullable copy skips empty handles.
                // Source definite initialization is independent of these bits.
                Line($"static inline {HandleType(owner)} {name}_retain({HandleType(owner)} index, const char *file, int line, int column)");
                Line("{");
                indentation += 1;
                if (debugChecks)
                {
                    Line($"uint64_t slot_index = {name}_resolve(index, file, line, column, \"LYR009: invalid object retain\");");
                }
                string metadataIndex = debugChecks ? "slot_index" : "index";
                string count = !debugChecks ? "*references" : "slot->references";
                if (!debugChecks)
                {
                    Line($"uint64_t *references = &{MetadataStorage(name, metadataIndex, "references")};");
                }
                else
                {
                    Line($"{name}_slot *slot = &(({name}_slot *){name}_slots.data)[{metadataIndex}];");
                }
                // Omit only failure detection; retaining still changes ownership.
                if (!unsafeMode)
                {
                    Line($"if ({count} == UINT64_MAX)");
                    Line("{");
                    Line("    ly_array_failure(file, line, column, \"LYR012: object reference count overflow\");");
                    Line("}");
                }
                Line($"{count} += 1;");
                Line("return index;");
                indentation -= 1;
                Line("}");
                Line($"static inline void {name}_release({HandleType(owner)} *holder, const char *file, int line, int column)");
                Line("{");
                indentation += 1;
                Line($"{HandleType(owner)} index = *holder;");
                Line($"if (index == {EmptyHandle()})");
                Line("{");
                Line("    return;");
                Line("}");
                if (debugChecks)
                {
                    Line($"uint64_t slot_index = {name}_resolve(index, file, line, column, \"LYR009: invalid object release\");");
                }
                if (!debugChecks)
                {
                    Line($"uint64_t *references = &{MetadataStorage(name, metadataIndex, "references")};");
                }
                else
                {
                    Line($"{name}_slot *slot = &(({name}_slot *){name}_slots.data)[{metadataIndex}];");
                }
                if (debugChecks)
                {
                    Line($"if ({count} == 0)");
                    Line("{");
                    Line("    ly_array_failure(file, line, column, \"LYR009: empty object reference count\");");
                    Line("}");
                }
                Line($"*holder = {EmptyHandle()};");
                Line($"{count} -= 1;");
                Line($"if ({count} == 0)");
                Line("{");
                // Restore the last reference only on the destruction path. It
                // protects balanced temporary owners during final/fragment calls;
                // ReclaimObject frees directly rather than releasing this hold.
                Line($"    {count} = 1;");
                // Destruction can call user code and relocate SoA/debug metadata.
                // Never dereference the saved count pointer after this boundary.
                Line($"    (void){name}_destroy(index, file, line, column);");
                Line("}");
                indentation -= 1;
                Line("}");
            }
        }
        // The element class is known at compile time. Recursive array ownership
        // uses its existing retain/release operations, not a runtime type registry.
        void CountedArrays(SemanticSymbol owner)
        {
            string name = Name(owner);
            code.WriteLine($$"""
                static void {{name}}_array_drop(ly_array *array, unsigned depth,
                    const char *file, int line, int column)
                {
                    if (depth > 1)
                    {
                        ly_array *children = array->data;
                        for (uint64_t i = 0; i < array->length; i += 1)
                        {
                            {{name}}_array_drop(&children[i], depth - 1, file, line, column);
                        }
                    }
                    else
                    {
                        {{HandleType(owner)}} *elements = array->data;
                        for (uint64_t i = 0; i < array->length; i += 1)
                        {
                            {{name}}_release(&elements[i], file, line, column);
                        }
                    }
                    free(array->data);
                    *array = (ly_array){0};
                }

                static ly_array {{name}}_array_copy(ly_array source, unsigned depth, bool nullable,
                    const char *file, int line, int column)
                {
                    size_t stride = depth > 1 ? sizeof(ly_array) : sizeof({{HandleType(owner)}});
                    ly_array result = ly_array_new(source.length, stride, file, line, column);
                    if (depth > 1)
                    {
                        ly_array *from = source.data;
                        ly_array *to = result.data;
                        for (uint64_t i = 0; i < source.length; i += 1)
                        {
                            to[i] = {{name}}_array_copy(from[i], depth - 1, nullable, file, line, column);
                            result.length += 1;
                        }
                    }
                    else
                    {
                        {{HandleType(owner)}} *from = source.data;
                        {{HandleType(owner)}} *to = result.data;
                        for (uint64_t i = 0; i < source.length; i += 1)
                        {
                            // Null has no reference to retain. Nonnullable arrays retain
                            // their strict invalid-empty-holder check.
                            to[i] = nullable && from[i] == {{EmptyHandle()}}
                                ? {{EmptyHandle()}}
                                : {{name}}_retain(from[i], file, line, column);
                            result.length += 1;
                        }
                    }
                    return result;
                }
                """);
        }
        void AggregatePrototypes()
        {
            foreach (SemanticType type in aggregateTypes)
            {
                string name = aggregateNames[type];
                Line($"static {name} {name}_empty(void);");
                if (SemanticTypes.HasDefaultValue(type))
                {
                    Line($"static {name} {name}_default(void);");
                }
                Line($"static {name} {name}_copy({name} source, const char *file, int line, int column);");
                Line($"static void {name}_drop({name} *value, const char *file, int line, int column);");
                Line($"static ly_array {name}_array_copy(ly_array source, unsigned depth, const char *file, int line, int column);");
                Line($"static void {name}_array_drop(ly_array *array, unsigned depth, const char *file, int line, int column);");
            }
        }
        void EnumHelpers(SemanticType type, string name)
        {
            Line($"static {name} {name}_empty(void)");
            Line("{");
            Line($"    {name} result = {{0}};");
            Line("    result.tag = UINT32_MAX;");
            Line("    return result;");
            Line("}");
            Line($"static {name} {name}_copy({name} source, const char *file, int line, int column)");
            Line("{");
            Line($"    {name} result = {name}_empty();");
            Line("    switch (source.tag) {");
            foreach (SemanticSymbol variant in type.Declaration!.Variants())
            {
                int tag = variant.VariantOrdinal();
                Line($"    case {tag}:");
                int fieldIndex = 0;
                foreach (SemanticSymbol field in variant.MemberScope!.Fields())
                {
                    string path = $"payload.variant{tag}.item{fieldIndex}";
                    Line($"        result.{path} = {CopyAt("source." + path, field.Type!, "file, line, column")};");
                    fieldIndex += 1;
                }
                Line("        result.tag = source.tag;");
                Line("        break;");
            }
            Line("    default: break;");
            Line("    }");
            Line("    return result;");
            Line("}");
            Line($"static void {name}_drop({name} *value, const char *file, int line, int column)");
            Line("{");
            Line("    switch (value->tag) {");
            foreach (SemanticSymbol variant in type.Declaration.Variants())
            {
                int tag = variant.VariantOrdinal();
                Line($"    case {tag}:");
                int fieldIndex = 0;
                foreach (SemanticSymbol field in variant.MemberScope!.Fields())
                {
                    Drop($"value->payload.variant{tag}.item{fieldIndex}", field.Type!, "file, line, column");
                    fieldIndex += 1;
                }
                Line("        break;");
            }
            Line("    default: break;");
            Line("    }");
            Line($"    *value = {name}_empty();");
            Line("}");
        }

        // Observable defaults must not reuse an enum's invalid cleanup tag.
        // Nullable leaves retain the selected runtime representation, including debug.
        string DefaultExpression(SemanticType type)
        {
            if (type.Kind == SemanticTypeKind.NativePointer)
            {
                return "NULL";
            }
            if (type.ArrayDepth > 0)
            {
                return "(ly_array){0}";
            }
            if (Aggregate(type))
            {
                return $"{aggregateNames[type]}_default()";
            }
            if (type.Kind == SemanticTypeKind.Nullable)
            {
                return EmptyHandle();
            }
            return $"({CType(type)}){{0}}";
        }

        void AggregateDefault(SemanticType type)
        {
            if (!SemanticTypes.HasDefaultValue(type))
            {
                return;
            }
            string name = aggregateNames[type];
            Line($"static {name} {name}_default(void)");
            Line("{");
            Line($"    {name} result = {name}_empty();");
            if (type.Declaration?.Kind == SymbolKind.Enum)
            {
                foreach (SemanticSymbol variant in type.Declaration.Variants())
                {
                    if (variant.VariantOrdinal() != 0)
                    {
                        continue;
                    }
                    int index = 0;
                    foreach (SemanticSymbol field in variant.MemberScope!.Fields())
                    {
                        Line($"    result.payload.variant0.item{index} = {DefaultExpression(field.Type!)};");
                        index += 1;
                    }
                }
                Line("    result.tag = 0;");
            }
            else
            {
                List<SemanticType> components = Components(type);
                for (int i = 0; i < components.Count; i += 1)
                {
                    Line($"    result.item{i} = {DefaultExpression(components[i])};");
                }
            }
            Line("    return result;");
            Line("}");
        }

        void AggregateHelpers()
        {
            foreach (SemanticType type in aggregateTypes)
            {
                string name = aggregateNames[type];
                List<SemanticType> components = Components(type);
                AggregateDefault(type);
                if (type.Kind == SemanticTypeKind.Union)
                {
                    // Only the active alternative owns initialized storage.
                    // The empty tag is internal holder state, not a source value.
                    Line($"static {name} {name}_empty(void)");
                    Line("{");
                    Line($"    {name} result = {{0}};");
                    Line("    result.tag = UINT32_MAX;");
                    Line("    return result;");
                    Line("}");
                    Line($"static {name} {name}_copy({name} value, const char *file, int line, int column)");
                    Line("{");
                    Line($"    {name} result = {name}_empty();");
                    Line("    result.tag = value.tag;");
                    Line("    switch (value.tag) {");
                    for (int index = 0; index < type.ComponentCount(); index += 1)
                    {
                        string payload = CopyAt($"value.payload.item{index}",
                            type.ComponentAt(index), "file, line, column");
                        Line($"    case {index}: result.payload.item{index} = {payload}; break;");
                    }
                    Line("    default: break;");
                    Line("    }");
                    Line("    return result;");
                    Line("}");
                    Line($"static void {name}_drop({name} *value, const char *file, int line, int column)");
                    Line("{");
                    Line($"    {name} old = *value;");
                    Line($"    *value = {name}_empty();");
                    Line("    switch (old.tag) {");
                    for (int index = 0; index < type.ComponentCount(); index += 1)
                    {
                        Line($"    case {index}:");
                        Drop($"old.payload.item{index}", type.ComponentAt(index), "file, line, column");
                        Line("        break;");
                    }
                    Line("    default: break;");
                    Line("    }");
                    Line("}");
                }
                else if (type.Declaration?.Kind == SymbolKind.Enum)
                {
                    EnumHelpers(type, name);
                }
                else
                {
                    Line($"static {name} {name}_empty(void)");
                    Line("{");
                    Line($"    {name} result = {{0}};");
                    // Zero initializes scalars and array descriptors, but counted
                    // handles need their sentinel, including inside nested tuples.
                    for (int i = 0; i < components.Count; i += 1)
                    {
                        SemanticType component = components[i];
                        if (!ReferenceComponent(type, i) && (Counted(component) || component.Kind == SemanticTypeKind.Nullable || Aggregate(component)))
                        {
                            Moved($"result.item{i}", component);
                        }
                    }
                    Line("    return result;");
                    Line("}");
                    Line($"static {name} {name}_copy({name} source, const char *file, int line, int column)");
                    Line("{");
                    Line($"    {name} result = {{0}};");
                    for (int i = 0; i < components.Count; i += 1)
                    {
                        string source = $"source.item{i}";
                        string copied = ReferenceComponent(type, i)
                            ? source
                            : CopyAt(source, components[i], "file, line, column");
                        Line($"    result.item{i} = {copied};");
                    }
                    Line("    return result;");
                    Line("}");
                    Line($"static void {name}_drop({name} *value, const char *file, int line, int column)");
                    Line("{");
                    for (int i = 0; i < components.Count; i += 1)
                    {
                        if (!ReferenceComponent(type, i))
                        {
                            Drop($"value->item{i}", components[i], "file, line, column");
                        }
                    }
                    Line($"    *value = {name}_empty();");
                    Line("}");
                }
                // Array nesting retains the existing descriptor recursion. Only
                // the leaf operation differs: each aggregate copies/drops its active contents.
                code.WriteLine($$"""
                    static ly_array {{name}}_array_copy(ly_array source, unsigned depth,
                        const char *file, int line, int column)
                    {
                        size_t stride = depth > 1 ? sizeof(ly_array) : sizeof({{name}});
                        ly_array result = ly_array_new(source.length, stride, file, line, column);
                        for (uint64_t i = 0; i < source.length; i += 1)
                        {
                            if (depth > 1)
                            {
                                ((ly_array *)result.data)[i] = {{name}}_array_copy(
                                    ((ly_array *)source.data)[i], depth - 1, file, line, column);
                            }
                            else
                            {
                                (({{name}} *)result.data)[i] = {{name}}_copy(
                                    (({{name}} *)source.data)[i], file, line, column);
                            }
                            result.length += 1;
                        }
                        return result;
                    }
                    static void {{name}}_array_drop(ly_array *array, unsigned depth,
                        const char *file, int line, int column)
                    {
                        for (uint64_t i = 0; i < array->length; i += 1)
                        {
                            if (depth > 1)
                            {
                                {{name}}_array_drop(&((ly_array *)array->data)[i],
                                    depth - 1, file, line, column);
                            }
                            else
                            {
                                {{name}}_drop(&(({{name}} *)array->data)[i], file, line, column);
                            }
                        }
                        free(array->data);
                        *array = (ly_array){0};
                    }
                    """);
            }
        }
        bool Counted(SemanticType type)
        {
            return type.ArrayDepth == 0 && type.Class is SemanticSymbol owner
                && owner.IsCountedClass();
        }
        string Copy(string value, SemanticType type, SyntaxNode node)
        {
            return CopyAt(value, type, Location(node));
        }
        string CopyAt(string value, SemanticType type, string location)
        {
            if (Aggregate(type))
            {
                return $"{aggregateNames[type]}_copy({value}, {location})";
            }
            if (!SemanticTypes.HasOwnedContents(type))
            {
                return value;
            }
            if (Counted(type))
            {
                string retained = $"{Name(type.Class!)}_retain({value}, {location})";
                if (type.Kind == SemanticTypeKind.Nullable)
                {
                    // The value is an already sequenced IR holder, never a source
                    // expression. Null owns no reference and must not be retained.
                    return $"(({value}) == {EmptyHandle()} ? {EmptyHandle()} : {retained})";
                }
                return retained;
            }
            if (type.Class is SemanticSymbol owner && owner.IsCountedClass())
            {
                SemanticType leaf = type;
                while (leaf.Kind == SemanticTypeKind.Array)
                {
                    leaf = SemanticTypes.ElementOf(leaf);
                }
                string nullable = leaf.Kind == SemanticTypeKind.Nullable ? "true" : "false";
                return $"{Name(owner)}_array_copy({value}, {type.ArrayDepth}, {nullable}, {location})";
            }
            SemanticType baseType = type;
            while (baseType.ArrayDepth > 0)
            {
                baseType = SemanticTypes.ElementOf(baseType);
            }
            if (Aggregate(baseType))
            {
                return $"{aggregateNames[baseType]}_array_copy({value}, {type.ArrayDepth}, {location})";
            }
            string scalar = CType(baseType);
            return $"ly_array_copy({value}, {type.ArrayDepth}, sizeof({scalar}), {location})";
        }
        void Moved(string name, SemanticType type)
        {
            if (Aggregate(type))
            {
                Line($"{name} = {aggregateNames[type]}_empty();");
            }
            else if (Counted(type) || type.Kind == SemanticTypeKind.Nullable)
            {
                Line($"{name} = {EmptyHandle()};");
            }
            else if (type.ArrayDepth > 0)
            {
                Line($"{name} = (ly_array){{0}};");
            }
        }
        void Drop(string name, SemanticType type, string location)
        {
            if (Aggregate(type))
            {
                Line($"{aggregateNames[type]}_drop(&{name}, {location});");
            }
            else if (Counted(type))
            {
                Line($"{Name(type.Class!)}_release(&{name}, {location});");
            }
            else if (type.ArrayDepth > 0)
            {
                if (type.Class is SemanticSymbol owner && owner.IsCountedClass())
                {
                    Line($"{Name(owner)}_array_drop(&{name}, {type.ArrayDepth}, {location});");
                }
                else
                {
                    SemanticType leaf = type;
                    while (leaf.Kind == SemanticTypeKind.Array)
                    {
                        leaf = leaf.Element!;
                    }
                    if (Aggregate(leaf))
                    {
                        Line($"{aggregateNames[leaf]}_array_drop(&{name}, {type.ArrayDepth}, {location});");
                    }
                    else
                    {
                        Line($"ly_array_drop(&{name}, {type.ArrayDepth});");
                    }
                }
            }
        }
        string Signature(SemanticSymbol function)
        {
            List<string> parameters = new();
            SemanticScope scope = function.FunctionScope!;
            for (int i = 0; i < scope.ParameterCount(); i += 1)
            {
                SemanticSymbol parameter = scope.ParameterAt(i);
                if (parameter.IsForeignByteBuffer())
                {
                    string bytePointer = parameter.IsReference && parameter.Mutable
                        ? "uint8_t *" : "const uint8_t *";
                    parameters.Add(bytePointer + Name(parameter));
                    parameters.Add("uint64_t " + Name(parameter) + "_length");
                }
                else
                {
                    string pointer = parameter.IsReference ? " *" : " ";
                    parameters.Add(CType(parameter.Type!) + pointer + Name(parameter));
                }
            }
            string arguments = parameters.Count == 0 ? "void" : string.Join(", ", parameters);
            string linkage = function.IsForeignFunction() ? "extern" : "static";
            return $"{linkage} {CType(function.Type!)} {Name(function)}({arguments})";
        }
        string StaticInitializer(SyntaxNode expression)
        {
            // Eligibility and acyclicity were checked before IR construction.
            // C const objects are not themselves integer constant expressions.
            if (expression.Kind == SyntaxKind.Group)
            {
                return StaticInitializer(expression.ChildAt(0));
            }
            SemanticFact fact = expression.Fact!;
            if (fact.Symbol is SemanticSymbol referenced
                && referenced.Kind == SymbolKind.Constant)
            {
                return StaticInitializer(referenced.Declaration!.ChildAt(2));
            }
            if (expression.Kind == SyntaxKind.Tuple)
            {
                List<string> items = new();
                for (int index = 0; index < expression.ChildCount(); index++)
                {
                    items.Add(StaticInitializer(expression.ChildAt(index)));
                }
                return "{ " + string.Join(", ", items) + " }";
            }
            if (expression.Kind == SyntaxKind.Record)
            {
                List<string> items = new();
                // Named source fields may appear in any order; C storage uses
                // canonical declaration order, as does ordinary record lowering.
                foreach (SemanticSymbol field in Fields(fact.Type!.Declaration!))
                {
                    SyntaxNode? initializer = null;
                    for (int index = 1; index < expression.ChildCount(); index++)
                    {
                        SyntaxNode candidate = expression.ChildAt(index);
                        if (candidate.Fact!.Symbol == field)
                        {
                            initializer = candidate.ChildAt(0);
                            break;
                        }
                    }
                    if (initializer is null)
                    {
                        throw new InvalidOperationException("Checked static field is missing.");
                    }
                    items.Add(StaticInitializer(initializer));
                }
                if (items.Count == 0)
                {
                    items.Add("0");
                }
                return "{ " + string.Join(", ", items) + " }";
            }
            if (expression.Kind is SyntaxKind.Array or SyntaxKind.String)
            {
                // Children precede parents in C declaration order. Static backing
                // is borrowed only; value reads use the ordinary recursive copy.
                SemanticType element = fact.Type!.Element!;
                List<string> items = new();
                if (expression.Kind == SyntaxKind.String)
                {
                    foreach (byte item in expression.Source!.LiteralBytes(expression.TextOffset, expression.TextLength))
                    {
                        items.Add(item.ToString(CultureInfo.InvariantCulture));
                    }
                }
                else
                {
                    for (int index = 0; index < expression.ChildCount(); index++)
                    {
                        items.Add(StaticInitializer(expression.ChildAt(index)));
                    }
                }
                if (items.Count == 0)
                {
                    return "{ NULL, UINT64_C(0), UINT64_C(0) }";
                }
                string backing = $"ly_static_backing_{staticBackingSequence++}";
                Line($"static const {CType(element)} {backing}[] = {{ {string.Join(", ", items)} }};");
                return $"{{ (void *){backing}, UINT64_C({items.Count}), UINT64_C({items.Count}) }}";
            }
            if (fact.IntegerConstant is BigInteger integer)
            {
                return Integer(integer);
            }
            if (fact.FloatingConstant is double floating)
            {
                // Match executable literal spelling without runtime initialization.
                // The checked fact preserves original-width rounding and signed zero.
                return fact.Type!.Scalar == ScalarKind.F32
                    ? ((float)floating).ToString("E9", CultureInfo.InvariantCulture) + "f"
                    : floating.ToString("E17", CultureInfo.InvariantCulture);
            }
            if (expression.Kind == SyntaxKind.Literal)
            {
                string spelling = expression.Source!.SourceText(expression.TextOffset, expression.TextLength);
                if (spelling is "true" or "false")
                {
                    return spelling == "true" ? "1" : "0";
                }
            }
            throw new InvalidOperationException("A checked scalar constant requires a static literal.");
        }
        string Integer(BigInteger value)
        {
            if (value == long.MinValue)
            {
                // The positive magnitude is not a signed C constant.
                return "(-INT64_C(9223372036854775807) - INT64_C(1))";
            }
            if (value < 0)
            {
                return "(-INT64_C(" + BigInteger.Abs(value).ToString(CultureInfo.InvariantCulture) + "))";
            }
            return "UINT64_C(" + value.ToString(CultureInfo.InvariantCulture) + ")";
        }
        string CString(string text)
        {
            return CBytes(Encoding.UTF8.GetBytes(text));
        }
        string CBytes(ReadOnlySpan<byte> bytes)
        {
            // Keep ordinary text readable without changing arbitrary byte values.
            // End each hex escape with a literal boundary: C otherwise consumes
            // following hexadecimal characters as part of the same escape.
            StringBuilder escaped = new("\"");
            foreach (byte value in bytes)
            {
                switch (value)
                {
                    case (byte)'"':
                        escaped.Append("\\\"");
                        break;
                    case (byte)'\\':
                        escaped.Append("\\\\");
                        break;
                    case (byte)'?':
                        // Avoid C11 trigraph interpretation before escape parsing.
                        escaped.Append("\\?");
                        break;
                    case 10:
                        escaped.Append("\\n");
                        break;
                    case 13:
                        escaped.Append("\\r");
                        break;
                    case 9:
                        escaped.Append("\\t");
                        break;
                    default:
                        if (value >= 32 && value <= 126)
                        {
                            escaped.Append((char)value);
                        }
                        else
                        {
                            escaped.Append("\\x");
                            escaped.Append(value.ToString("X2", CultureInfo.InvariantCulture));
                            escaped.Append("\"\"");
                        }
                        break;
                }
            }
            escaped.Append('"');
            return escaped.ToString();
        }
        string UncheckedArithmetic(SemanticType type, string operation, string left, string right)
        {
            // Cast to the selected Lyric type before C's usual conversions.
            // Narrow unsigned multiplication is widened to avoid signed int
            // promotion. Invalid safe-mode inputs otherwise inherit C behavior.
            string ctype = CType(type);
            string a = $"(({ctype}){left})";
            string b = $"(({ctype}){right})";
            if (operation == "*" && !SemanticTypes.IsSigned(type)
                && SemanticTypes.IntegerWidth(type) < 32)
            {
                a = $"((uint32_t){left})";
                b = $"((uint32_t){right})";
            }
            string result = $"({a} {operation} {b})";
            if (operation == "%" && SemanticTypes.IsSigned(type))
            {
                // This is valid Lyric even in safe mode, so unsafe must preserve
                // zero rather than execute C's undefined MIN % -1 operation.
                string minimum = Integer(SemanticTypes.Minimum(type));
                result = $"({a} == ({ctype}){minimum} && {b} == -1 ? 0 : {result})";
            }
            return result;
        }
        void ArithmeticHelpers()
        {
            foreach (SemanticType type in Analysis!.PredefinedTypes())
            {
                if (!SemanticTypes.IsInteger(type))
                {
                    continue;
                }
                string kind = SemanticTypes.Name(type);
                string ctype = CType(type);
                string maximum = Integer(SemanticTypes.Maximum(type));
                string minimum = Integer(SemanticTypes.Minimum(type));
                // Cast representable bounds to the actual operand type. In
                // particular a UINT64_C positive spelling must not turn signed
                // comparisons or divisions into unsigned arithmetic.
                string low = $"(({ctype}){minimum})";
                int width = SemanticTypes.IntegerWidth(type);
                string mask = Integer((BigInteger.One << width) - 1);
                // Unsigned arithmetic is defined modulo 2^64. Masking preserves
                // exactly the low N bits, also for the narrower Lyric types.
                Line($"static inline {ctype} ly_{kind}_bits(uint64_t bits)");
                Line("{");
                indentation += 1;
                Line($"bits &= {mask};");
                if (SemanticTypes.IsSigned(type))
                {
                    Line($"if (bits > {maximum})");
                    Line("{");
                    indentation += 1;
                    // The complement fits the signed positive range. Unlike a
                    // direct cast of bits, this conversion is always representable.
                    Line($"return ({ctype})(-INT64_C(1) - (int64_t)((~bits) & {mask}));");
                    indentation -= 1;
                    Line("}");
                }
                Line($"return ({ctype})bits;");
                indentation -= 1;
                Line("}");
                foreach (string operation in new[] { "add", "sub", "mul" })
                {
                    string symbol = operation == "add" ? "+" : operation == "sub" ? "-" : "*";
                    Line($"static inline {ctype} ly_{kind}_wrap_{operation}({ctype} a, {ctype} b)");
                    Line("{");
                    indentation += 1;
                    Line($"return ly_{kind}_bits((uint64_t)a {symbol} (uint64_t)b);");
                    indentation -= 1;
                    Line("}");
                }
                // The expression site validates the independently typed count
                // before conversion in safe mode. Unsafe invalid counts have no
                // promised result; valid counts preserve these same bit semantics.
                foreach (string operation in new[] { "shl", "shr" })
                {
                    Line($"static inline {ctype} ly_{kind}_{operation}({ctype} a, uint64_t count)");
                    Line("{");
                    indentation += 1;
                    Line($"uint64_t bits = ((uint64_t)a) & {mask};");
                    if (operation == "shl")
                    {
                        Line("bits <<= count;");
                    }
                    else
                    {
                        Line("bits >>= count;");
                        if (SemanticTypes.IsSigned(type))
                        {
                            Line("if (a < 0 && count != 0)");
                            Line("{");
                            indentation += 1;
                            Line($"bits |= {mask} ^ ({mask} >> count);");
                            indentation -= 1;
                            Line("}");
                        }
                    }
                    Line($"return ly_{kind}_bits(bits);");
                    indentation -= 1;
                    Line("}");
                }
                // Guard both C division and remainder: MIN % -1 is undefined
                // in C too, although Lyric defines its result as zero.
                foreach (string operation in new[] { "div", "rem" })
                {
                    string symbol = operation == "div" ? "/" : "%";
                    Line($"static inline {ctype} ly_{kind}_{operation}({ctype} a, {ctype} b, const char *file, int line, int column)");
                    Line("{");
                    indentation += 1;
                    Line("if (b == 0) { ly_zero_divisor(file, line, column); }");
                    if (SemanticTypes.IsSigned(type))
                    {
                        Line($"if (a == {low} && b == -1)");
                        Line("{");
                        indentation += 1;
                        if (operation == "rem")
                        {
                            Line("return 0;");
                        }
                        else
                        {
                            Line($"ly_overflow(file, line, column, \"{kind} division\");");
                        }
                        indentation -= 1;
                        Line("}");
                    }
                    Line($"return ({ctype})(a {symbol} b);");
                    indentation -= 1;
                    Line("}");
                }
                foreach (string operation in new[] { "add", "sub", "mul" })
                {
                    string description = operation switch
                    {
                        "add" => "addition",
                        "sub" => "subtraction",
                        _ => "multiplication"
                    };
                    // The destination pointer sets the checked width, even when
                    // C would promote narrow operands. The builtin reports overflow
                    // without executing an undefined signed arithmetic operation.
                    Line($"static inline {ctype} ly_{kind}_{operation}({ctype} a, {ctype} b, const char *file, int line, int column)");
                    Line("{");
                    indentation += 1;
                    Line($"{ctype} result;");
                    Line($"if (__builtin_{operation}_overflow(a, b, &result))");
                    Line("{");
                    indentation += 1;
                    Line($"ly_overflow(file, line, column, \"{kind} {description}\");");
                    indentation -= 1;
                    Line("}");
                    Line("return result;");
                    indentation -= 1;
                    Line("}");
                }
            }
        }
        // Emit only the concrete descriptor operation. Evaluation order and ownership
        // transfer are supplied by the caller; IR already expresses both explicitly.
        string EmitArrayMutation(IrKind operation, string pointer, string argument,
            SemanticType arrayType, SyntaxNode node)
        {
            SemanticType elementType = SemanticTypes.ElementOf(arrayType);
            string element = CType(elementType);
            if (operation == IrKind.ArrayPush)
            {
                Line($"if ({pointer}->length == UINT64_MAX)");
                Line("{");
                indentation += 1;
                Line($"ly_array_failure({Location(node)}, \"LYR007: array allocation size overflow\");");
                indentation -= 1;
                Line("}");
                Line($"ly_array_reserve({pointer}, {pointer}->length + 1, sizeof({element}), {Location(node)});");
                Line($"(({element} *){pointer}->data)[{pointer}->length] = {argument};");
                Line($"{pointer}->length += 1;");
            }
            else if (operation == IrKind.ArrayReserve)
            {
                Line($"ly_array_reserve({pointer}, {argument}, sizeof({element}), {Location(node)});");
            }
            else
            {
                bool hasDefault = SemanticTypes.HasDefaultValue(elementType);
                if (operation == IrKind.ArrayResize && !hasDefault && !unsafeMode)
                {
                    // Handles and structs (including those inside tuples) cannot grow
                    // observable elements. Unsafe trusts this dynamic precondition.
                    Line($"if ({argument} > {pointer}->length)");
                    Line("{");
                    indentation += 1;
                    Line($"ly_array_failure({Location(node)}, \"LYR011: array element has no default value\");");
                    indentation -= 1;
                    Line("}");
                }
                // Shrink first, releasing each removed owning child exactly once.
                Line($"while ({pointer}->length > {argument})");
                Line("{");
                indentation += 1;
                Line($"{pointer}->length -= 1;");
                Drop($"(({element} *){pointer}->data)[{pointer}->length]", elementType, Location(node));
                indentation -= 1;
                Line("}");
                if (operation == IrKind.ArrayResize)
                {
                    // Unlike truncate, resize(0) gives up even an empty reservation.
                    Line($"if ({argument} == 0)");
                    Line("{");
                    indentation += 1;
                    Drop($"(*{pointer})", arrayType, Location(node));
                    indentation -= 1;
                    Line("}");
                    if (hasDefault)
                    {
                        Line($"ly_array_reserve({pointer}, {argument}, sizeof({element}), {Location(node)});");
                        if (elementType.Kind == SemanticTypeKind.Scalar
                            && elementType.ScalarTag == ScalarKind.U8)
                        {
                            // Bytes have zero defaults and no element constructors.
                            // Fill the complete new suffix before publishing its length.
                            // Guard empty growth: an empty descriptor may have null data.
                            Line($"if ({pointer}->length < {argument})");
                            Line("{");
                            indentation += 1;
                            Line($"memset((uint8_t *){pointer}->data + {pointer}->length, 0, (size_t)({argument} - {pointer}->length));");
                            Line($"{pointer}->length = {argument};");
                            indentation -= 1;
                            Line("}");
                        }
                        else
                        {
                            Line($"while ({pointer}->length < {argument})");
                            Line("{");
                            indentation += 1;
                            // Publish the length only after initializing the complete element.
                            // Use the format's null value, including inside tuples.
                            // Debug null is not zero, and reused slots are dirty.
                            string initial = DefaultExpression(elementType);
                            Line($"(({element} *){pointer}->data)[{pointer}->length] = {initial};");
                            Line($"{pointer}->length += 1;");
                            indentation -= 1;
                            Line("}");
                        }
                    }
                }
            }
            string result = "ly_t" + temporary.ToString(CultureInfo.InvariantCulture);
            temporary += 1;
            Line($"ly_unit {result} = {{0}};");
            return result;
        }
    }
}
