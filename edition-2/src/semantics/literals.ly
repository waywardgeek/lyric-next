package compiler;
// Literal facts use permanent type identities and value-only constant payloads.
// Source validation and lexing have already checked spelling and separators.
import "common"

func semantic_integer(analysis: SemanticAnalysis, source: SourceFile,
    location: SyntaxNode, literal: SyntaxNode, negative: bool,
    expected: SemanticType?) -> Result<SemanticFact> {
    var offset = literal.text_offset
    let end = offset + literal.text_length
    var magnitude = 0u64
    var oversized = false
    while offset < end {
        let byte = source.bytes[offset]
        if byte == 95u8 {
            offset += 1u64
            continue
        }
        if byte < 48u8 || byte > 57u8 {
            break
        }
        let digit = (byte - 48u8) as u64
        // Once too large for u64, keep scanning to discover the diagnostic type.
        // Never perform an overflowing host multiply or addition.
        if !oversized {
            if magnitude > (18446744073709551615u64 - digit) / 10u64 {
                oversized = true
            } else {
                magnitude = magnitude * 10u64 + digit
            }
        }
        offset += 1u64
    }

    let compilation = analysis.compilation.get_parent()!
    let types = compilation.types.get_parent()!
    var selected = canonical_type(types, ScalarKind.I32)
    if offset < end {
        let signed = source.bytes[offset] == 105u8
        offset += 1u64
        var width = 0u64
        while offset < end {
            width = width * 10u64 + ((source.bytes[offset] - 48u8) as u64)
            offset += 1u64
        }
        let kind = match width {
            8u64 => {
                if signed {
                    ScalarKind.I8
                } else {
                    ScalarKind.U8
                }
            }
            16u64 => {
                if signed {
                    ScalarKind.I16
                } else {
                    ScalarKind.U16
                }
            }
            32u64 => {
                if signed {
                    ScalarKind.I32
                } else {
                    ScalarKind.U32
                }
            }
            default => {
                if signed {
                    ScalarKind.I64
                } else {
                    ScalarKind.U64
                }
            }
        }
        selected = canonical_type(types, kind)
    } else if expected != null {
        if semantic_integer_width(expected!.kind) != 0u64 {
            selected = expected!
        }
    }
    let value = IntegerConstant {
        present: true, negative: negative && magnitude != 0u64, magnitude: magnitude
    }
    if oversized || !semantic_represents(selected.kind, value) {
        let name = semantic_type_name(selected.kind)
        let message = f"Integer literal is outside {name} range."
        return Result<SemanticFact>.Err(semantic_error(analysis, source,
            semantic_position(source, location), 310u32, message));
    }
    return Result<SemanticFact>.Ok(
        SemanticFact(selected, ValueCategory.Value, value))
}

// Valid integer suffixes have one or two width digits. Inspect only the tail:
// unsuffixed arbitrarily large decimal spellings must not overflow hint discovery.
func semantic_integer_hint(table: CanonicalTypes, source: SourceFile,
    node: SyntaxNode) -> SemanticType? {
    let end = node.text_offset + node.text_length;
    if node.text_length < 2u64 {
        return null;
    }
    var marker = end - 2u64;
    var width = 8u64;
    if source.bytes[end - 1u64] != 56u8 {
        if node.text_length < 3u64 {
            return null;
        }
        marker = end - 3u64;
        // Decode width only after establishing the suffix marker below.
        width = 0u64;
    }
    let prefix = source.bytes[marker];
    if prefix != 105u8 && prefix != 117u8 {
        return null;
    }
    if width == 0u64 {
        width = ((source.bytes[end - 2u64] - 48u8) as u64) * 10u64;
        width += (source.bytes[end - 1u64] - 48u8) as u64;
    }
    let signed = prefix == 105u8;
    let kind = match width {
        8u64 => {
            if signed {
                ScalarKind.I8
            } else {
                ScalarKind.U8
            }
        }
        16u64 => {
            if signed {
                ScalarKind.I16
            } else {
                ScalarKind.U16
            }
        }
        32u64 => {
            if signed {
                ScalarKind.I32
            } else {
                ScalarKind.U32
            }
        }
        default => {
            if signed {
                ScalarKind.I64
            } else {
                ScalarKind.U64
            }
        }
    };
    return canonical_type(table, kind);
}
