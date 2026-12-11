package compiler
import "common"
import "source"
import "output"
import "unicode"
import "lexer"
import "syntax"
import "parser"
import "semantics"
import "emission"

// Fixed diagnostic fragments are immutable borrowed storage.
const coordinate_separator: [u8] = ":"
const malformed_message: [u8] = ": error LYC001: Malformed UTF-8 sequence."
const carriage_message: [u8] = ": error LYC003: Lone U+000D; use LF or CRLF."
const forbidden_message: [u8] = ": error LYC002: Forbidden source character U+"
const property_prefix: [u8] = " ("
const control_property: [u8] = "General_Category=Cc"
const ignorable_property: [u8] = "Default_Ignorable_Code_Point"
const property_suffix: [u8] = ")."
const byte_prefix: [u8] = " (byte "
const diagnostic_suffix: [u8] = ")\n"

// Byte equality for command-line options; no allocation or character normalization.
func same_bytes(left: [u8], right: [u8]) -> bool {
    if len(left) != len(right) {
        return false
    }
    var index = 0u64
    while index < len(left) {
        if left[index] != right[index] {
            return false
        }
        index = index + 1u64
    }
    return true
}

// The driver alone chooses process status and command-line behavior.
ffi func main() {
    let count = host_arg_count()
    var option: [u8] = []
    if count > 1u64 {
        option.resize(host_arg_size(1u64))
        let copied = host_arg_copy(1u64, ref option)
        if copied != 0 {
            let status = host_status(1)
            return
        }
    }
    if count == 2u64 && same_bytes(option, "--unicode-version") {
        let written = write_bytes(1u32, "16.0.0\n")
        if !written {
            let status = host_status(1)
        }
        return
    }
    let unicode_mode = same_bytes(option, "--inspect-unicode")
    let token_mode = same_bytes(option, "--inspect-tokens")
    let inspect_expression = same_bytes(option, "--inspect-expression")
    let expression_mode = inspect_expression || same_bytes(option, "--parse-expression")
    let inspect_file = same_bytes(option, "--inspect-syntax")
    let library_mode = same_bytes(option, "--check-library")
    let emit_mode = same_bytes(option, "--emit-c")
    let check_mode = emit_mode || library_mode || same_bytes(option, "--check")
    let parser_mode = expression_mode || inspect_file || same_bytes(option, "--parse") || check_mode
    var unsafe_mode = false
    var path_index = 2u64
    if count == 4u64 && check_mode {
        var policy: [u8] = []
        policy.resize(host_arg_size(2u64))
        let copied = host_arg_copy(2u64, ref policy)
        if copied != 0 {
            let status = host_status(1)
            return
        }
        unsafe_mode = same_bytes(policy, "--unsafe")
        if unsafe_mode {
            path_index = 3u64
        }
    }
    if count != path_index + 1u64 || (!same_bytes(option, "--inspect-source") && !unicode_mode && !token_mode && !parser_mode) {
        let written = write_bytes(2u32, "Usage: Lyric --inspect-source FILE | --unicode-version\n")
        let status = host_status(2)
        return
    }
    var path: [u8] = []
    path.resize(host_arg_size(path_index))
    let copied = host_arg_copy(path_index, ref path)
    if copied != 0 {
        let status = host_status(1)
        return
    }
    let types = CanonicalTypes()
    let compilation = Compilation(types, unsafe_mode)
    let source = SourceFile(compilation, path)
    if !source.load() {
        let written = write_bytes(2u32, "error LYC004: Cannot read source file.\n")
        compilation.destroy()
        let status = host_status(1)
        return
    }
    if unicode_mode {
        if !source.inspect_unicode(false) {
            let written = write_bytes(2u32, "error LYC005: Invalid Unicode inspection data.\n")
            compilation.destroy()
            let status = host_status(1)
            return
        }
        let emitted = source.inspect_unicode(true)
        compilation.destroy()
        if !emitted {
            let status = host_status(1)
        }
        return
    }
    // Validation must finish before the first output byte is published.
    let diagnostic = source.scan(false)
    if diagnostic.code != 0u32 {
        var message: [u8] = []
        append_json(ref message, path)
        append_text(ref message, ref coordinate_separator)
        append_number(ref message, diagnostic.line)
        append_text(ref message, ref coordinate_separator)
        append_number(ref message, diagnostic.column)
        if diagnostic.code == 1u32 {
            append_text(ref message, ref malformed_message)
        } else if diagnostic.code == 3u32 {
            append_text(ref message, ref carriage_message)
        } else {
            append_text(ref message, ref forbidden_message)
            append_scalar(ref message, diagnostic.scalar)
            append_text(ref message, ref property_prefix)
            let scalar = diagnostic.scalar
            if scalar < 32u32 || (scalar >= 127u32 && scalar <= 159u32) {
                append_text(ref message, ref control_property)
            } else {
                append_text(ref message, ref ignorable_property)
            }
            append_text(ref message, ref property_suffix)
        }
        append_text(ref message, ref byte_prefix)
        append_number(ref message, diagnostic.offset)
        append_text(ref message, ref diagnostic_suffix)
        let written = write_bytes(2u32, message)
        compilation.destroy()
        let status = host_status(1)
        return
    }
    if token_mode || parser_mode {
        let result = tokenize(source)
        if result.code != 0u32 {
            var message: [u8] = []
            append_json(ref message, path)
            append_text(ref message, ref coordinate_separator)
            append_number(ref message, result.position.line)
            append_text(ref message, ref coordinate_separator)
            append_number(ref message, result.position.column)
            append_text(ref message, ref lexer_error_prefix)
            append_number(ref message, result.code as u64)
            append_text(ref message, ref lexer_error_separator)
            append_text(ref message, ref result.message)
            append_text(ref message, ref byte_prefix)
            append_number(ref message, result.position.offset)
            append_text(ref message, ref diagnostic_suffix)
            let written = write_bytes(2u32, message)
            compilation.destroy()
            let status = host_status(1)
            return
        }
        if parser_mode {
            var emission = EmissionState { output: [], next_temporary: 0u64 }
            var parsed = parse_syntax(source, expression_mode)
            if parsed.code == 0u32 && check_mode {
                let analysis = SemanticAnalysis(compilation)
                match semantic_check(analysis, !library_mode) {
                    Ok(value) => {}
                    Err(error) => { parsed = copy analysis.diagnostic; }
                }
                if emit_mode && parsed.code == 0u32 {
                    match emission_program(compilation, ref emission) {
                        Ok(ignored) => {}
                        Err(status) => { parsed = copy analysis.diagnostic; }
                    }
                }
            }
            if parsed.code != 0u32 {
                var message: [u8] = []
                append_json(ref message, path)
                append_text(ref message, ref coordinate_separator)
                append_number(ref message, parsed.position.line)
                append_text(ref message, ref coordinate_separator)
                append_number(ref message, parsed.position.column)
                append_text(ref message, ref lexer_error_prefix)
                append_number(ref message, parsed.code as u64)
                append_text(ref message, ref lexer_error_separator)
                append_text(ref message, ref parsed.message)
                append_text(ref message, ref byte_prefix)
                append_number(ref message, parsed.position.offset)
                append_text(ref message, ref diagnostic_suffix)
                let written = write_bytes(2u32, message)
                compilation.destroy()
                let status = host_status(1)
                return
            }
            var emitted = true
            if inspect_expression || inspect_file {
                emitted = inspect_syntax(source, true)
            } else if emit_mode {
                emitted = write_bytes(1u32, emission.output)
            }
            compilation.destroy()
            if !emitted {
                let status = host_status(1)
            }
            return
        }
        let written = inspect_tokens(source)
        compilation.destroy()
        if !written {
            let status = host_status(1)
        }
        return
    }
    let emitted = source.scan(true)
    let failed = emitted.code != 0u32
    compilation.destroy()
    if failed {
        let status = host_status(1)
    }
}

const lexer_error_prefix: [u8] = ": error LYC"
const lexer_error_separator: [u8] = ": "
