package compiler;
import "common";

// Permanent formatting bytes; no per-record literal allocation.
const scalar_prefix: [u8] = "{\"kind\":\"scalar\"";
const length_key: [u8] = ",\"byteLength\":";
const scalar_key: [u8] = ",\"scalar\":\"U+";
const scalar_suffix: [u8] = "\"}\n";
const end_prefix: [u8] = "{\"kind\":\"end\"";
const record_suffix: [u8] = "}\n";

func Compilation.Compilation(self, types: CanonicalTypes) {
    types.compilations.prepend(self);
}

func SourceFile.SourceFile(self, parent: Compilation, path: string) {
    self.path = copy path;
    self.bytes = [];
    self.syntax_root = null;
    parent.source_files.prepend(self);
}

func SourceFile.load(self) -> bool {
    match std.io.open_file(ref self.path) {
        Ok(file) => {
            var buffer: [u8] = [];
            buffer.resize(65536u64);
            var finished = false;
            var success = true;
            while !finished {
                match file.read(ref buffer) {
                    Ok(count) => {
                        if count == 0u64 {
                            finished = true;
                        } else {
                            var index = 0u64;
                            while index < count {
                                self.bytes.push(buffer[index]);
                                index = index + 1u64;
                            }
                        }
                    }
                    Err(error) => {
                        success = false;
                        finished = true;
                    }
                }
            }
            let closed = file.close();
            return success && (const ref closed).is_ok();
        }
        Err(error) => {
            return false;
        }
    }
}

func decode(bytes: [u8], offset: u64) -> DecodedScalar {
    let first = bytes[offset] as u32;
    if first < 128u32 {
        return DecodedScalar { value: first, width: 1u64 };
    }
    var width = 0u64;
    var value = 0u32;
    var minimum = 0u32;
    if first >= 194u32 && first <= 223u32 {
        width = 2u64;
        value = first - 192u32;
        minimum = 128u32;
    } else if first >= 224u32 && first <= 239u32 {
        width = 3u64;
        value = first - 224u32;
        minimum = 2048u32;
    } else if first >= 240u32 && first <= 244u32 {
        width = 4u64;
        value = first - 240u32;
        minimum = 65536u32;
    } else {
        return DecodedScalar { value: 0u32, width: 0u64 };
    }
    if len(bytes) - offset < width {
        return DecodedScalar { value: 0u32, width: 0u64 };
    }
    var index = 1u64;
    while index < width {
        let next = bytes[offset + index] as u32;
        if next < 128u32 || next > 191u32 {
            return DecodedScalar { value: 0u32, width: 0u64 };
        }
        value = value * 64u32 + next - 128u32;
        index = index + 1u64;
    }
    if value < minimum || value > 1114111u32 || (value >= 55296u32 && value <= 57343u32) {
        return DecodedScalar { value: 0u32, width: 0u64 };
    }
    return DecodedScalar { value: value, width: width };
}

func forbidden(value: u32) -> bool {
    var index = 0u64;
    while index < len(forbidden_ranges) {
        if value < forbidden_ranges[index] {
            return false;
        }
        if value <= forbidden_ranges[index + 1u64] {
            return true;
        }
        index = index + 2u64;
    }
    return false;
}

func SourceFile.scan(self, emit: bool) -> Diagnostic {
    var offset = 0u64;
    var line = 1u64;
    var column = 1u64;
    var output: [u8] = [];
    while offset < len(self.bytes) {
        let decoded = decode(self.bytes, offset);
        if decoded.width == 0u64 {
            return Diagnostic {
                code: 1u32,
                offset: offset,
                line: line,
                column: column,
                scalar: 0u32,
            };
        }
        let scalar = decoded.value;
        var width = decoded.width;
        var newline = false;
        if scalar == 13u32 {
            if offset + 1u64 >= len(self.bytes) || self.bytes[offset + 1u64] != 10u8 {
                return Diagnostic {
                    code: 3u32,
                    offset: offset,
                    line: line,
                    column: column,
                    scalar: scalar,
                };
            }
            width = 2u64;
            newline = true;
        } else if scalar == 10u32 {
            newline = true;
        } else if forbidden(scalar) {
            return Diagnostic {
                code: 2u32,
                offset: offset,
                line: line,
                column: column,
                scalar: scalar,
            };
        }
        if emit {
            output.truncate(0u64);
            append_text(ref output, ref scalar_prefix);
            append_position(ref output, offset, line, column);
            append_text(ref output, ref length_key);
            append_number(ref output, width);
            append_text(ref output, ref scalar_key);
            if newline {
                append_scalar(ref output, 10u32);
            } else {
                append_scalar(ref output, scalar);
            }
            append_text(ref output, ref scalar_suffix);
            if !write_bytes(1u32, output) {
                return Diagnostic {
                    code: 4u32,
                    offset: offset,
                    line: line,
                    column: column,
                    scalar: 0u32,
                };
            }
        }
        offset = offset + width;
        if newline {
            line = line + 1u64;
            column = 1u64;
        } else {
            column = column + 1u64;
        }
    }
    if emit {
        output.truncate(0u64);
        append_text(ref output, ref end_prefix);
        append_position(ref output, offset, line, column);
        append_text(ref output, ref record_suffix);
        if !write_bytes(1u32, output) {
            return Diagnostic {
                code: 4u32,
                offset: offset,
                line: line,
                column: column,
                scalar: 0u32,
            };
        }
    }
    return Diagnostic {
        code: 0u32,
        offset: offset,
        line: line,
        column: column,
        scalar: 0u32,
    };
}
