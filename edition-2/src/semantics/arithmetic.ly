package compiler;
import "common";

// Only the Chapter 4 checked operators reach this function. Child facts have
// already been checked left-to-right; no variable initializer is propagated as
// a constant. Compute magnitudes without overflowing this compiler's arithmetic.
func semantic_arithmetic(analysis: SemanticAnalysis, source: SourceFile,
    node: SyntaxNode, left: SemanticFact, right: SemanticFact) -> Result<SemanticFact> {
    let left_type = left.semantic_type;
    let right_type = right.semantic_type;
    if (semantic_integer_width(left_type.kind) == 0u64 ||
        semantic_integer_width(right_type.kind) == 0u64) {
        return Result<SemanticFact>.Err(semantic_error(analysis, source,
            semantic_position(source, node), 312u32,
            "Arithmetic requires compatible numeric operands; wrapping and remainder require integers."));
    }
    let selected = semantic_arithmetic_type(left_type, right_type);
    if selected == null {
        let left_name = semantic_type_name(left_type.kind);
        let right_name = semantic_type_name(right_type.kind);
        return Result<SemanticFact>.Err(semantic_error(analysis, source,
            semantic_position(source, node), 312u32,
            f"No integer arithmetic type contains both {left_name} and {right_name}."));
    }
    var value = IntegerConstant { present: false, negative: false, magnitude: 0u64 };
    if left.integer.present && right.integer.present {
        value.present = true;
        let a = left.integer.magnitude;
        let b = right.integer.magnitude;
        let left_negative = left.integer.negative;
        var right_negative = right.integer.negative;
        let operation = source.bytes[node.text_offset];
        var oversized = false;
        if operation == 42u8 {
            // Multiplication: a zero result has no sign. Guard before multiplying.
            value.negative = left_negative != right_negative;
            if b != 0u64 && a > 18446744073709551615u64 / b {
                oversized = true;
            } else {
                value.magnitude = a * b;
            }
        } else {
            if operation == 45u8 && b != 0u64 {
                right_negative = !right_negative;
            }
            if left_negative == right_negative {
                value.negative = left_negative;
                if a > 18446744073709551615u64 - b {
                    oversized = true;
                } else {
                    value.magnitude = a + b;
                }
            } else if a >= b {
                value.negative = left_negative;
                value.magnitude = a - b;
            } else {
                value.negative = right_negative;
                value.magnitude = b - a;
            }
        }
        if value.magnitude == 0u64 {
            value.negative = false;
        }
        if oversized || !semantic_represents(selected!.kind, value) {
            let name = semantic_type_name(selected!.kind);
            return Result<SemanticFact>.Err(semantic_error(analysis, source,
                semantic_position(source, node), 311u32,
                f"Integer constant operation is outside {name} range."));
        }
    }
    return Result<SemanticFact>.Ok(SemanticFact(selected!, ValueCategory.Value, value));
}
