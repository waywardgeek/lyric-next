package compiler;
import "common";

// Value state for one parse. The source passed to each operation owns the token
// stream. Draft syntax nodes are counted locals, never an allocation ledger here.
// Node-producing parser operations return Result<SyntaxNode>. Ordinary callers
// propagate with ?. ParseState owns diagnostic position/message and sticky LYC203;
// propagated Status values carry only the corresponding recovery category.
// Only recovery boundaries inspect errors; depth wrappers balance before returning.
struct ParseState {
    index: u64,
    half_close: bool,
    depth: u64,
    code: u32,
    error_position: Position,
    message: [u8],
}

// A checkpoint restores recognition state, not tree structure. Alternatives
// must not attach drafts to a preexisting tree before committing their choice.
struct ParseCheckpoint {
    index: u64,
    half_close: bool,
    code: u32,
    error_position: Position,
    message: [u8],
}

const PARSE_RESOURCE_MESSAGE: [u8] = "Parser nesting limit exceeded.";
const PARSE_UNEXPECTED_MESSAGE: [u8] = "Unexpected syntax.";
const PARSE_CLOSE: [u8] = ">";
const PARSE_DOUBLE_CLOSE: [u8] = ">>";

func parse_current(source: SourceFile, state: ref ParseState) -> Token {
    return source.tokens.get_at(state.index);
}

func parse_position(source: SourceFile, state: ref ParseState) -> Position {
    let token = parse_current(source, ref state);
    var position = copy token.span.start;
    if state.half_close {
        position.offset = position.offset + 1u64;
        position.column = position.column + 1u64;
    }
    return position;
}

// Compare authoritative source bytes without allocating a token spelling.
func parse_at(source: SourceFile, state: ref ParseState,
    spelling: const ref [u8]) -> bool {
    if state.half_close {
        return false;
    }
    let token = parse_current(source, ref state);
    // Newline category normalizes LF and CRLF without changing source spans.
    if len(spelling) == 1u64 && spelling[0u64] == 10u8 {
        match token.kind {
            TokenKind.Newline => {
                return true;
            }
            _ => {
                return false;
            }
        }
    }
    if token.span.byte_length != len(spelling) {
        return false;
    }
    var offset = 0u64;
    while offset < len(spelling) {
        if source.bytes[token.span.start.offset + offset] != spelling[offset] {
            return false;
        }
        offset = offset + 1u64;
    }
    return true;
}

func parse_fail(source: SourceFile, state: ref ParseState) {
    if state.code == 0u32 {
        state.error_position = parse_position(source, ref state);
        state.code = 201u32;
        state.message = copy PARSE_UNEXPECTED_MESSAGE;
    }
}

func parse_take(source: SourceFile, state: ref ParseState,
    spelling: const ref [u8]) -> bool {
    if state.code != 0u32 || !parse_at(source, ref state, ref spelling) {
        return false;
    }
    state.index = state.index + 1u64;
    return true;
}

// Only type syntax can split >>. The lexer token remains unchanged, allowing a
// failed generic alternative to restore the same token as a shift operator.
func parse_type_close(source: SourceFile, state: ref ParseState) -> bool {
    if state.code != 0u32 {
        return false;
    }
    if state.half_close {
        state.half_close = false;
        state.index = state.index + 1u64;
        return true;
    }
    if parse_take(source, ref state, ref PARSE_CLOSE) {
        return true;
    }
    if parse_at(source, ref state, ref PARSE_DOUBLE_CLOSE) {
        state.half_close = true;
        return true;
    }
    parse_fail(source, ref state);
    return false;
}

func parse_checkpoint(state: ref ParseState) -> ParseCheckpoint {
    return ParseCheckpoint {
        index: state.index,
        half_close: state.half_close,
        code: state.code,
        error_position: copy state.error_position,
        message: copy state.message,
    };
}

// Resource exhaustion must never become an ordinary failed grammar choice.
func parse_restore(state: ref ParseState, saved: ref ParseCheckpoint) {
    if state.code != 203u32 {
        state.index = saved.index;
        state.half_close = saved.half_close;
        state.code = saved.code;
        state.error_position = copy saved.error_position;
        state.message = copy saved.message;
    }
}

// Recursive grammar entries balance this with a decrement on every exit.
// Flat operator chains use loops and do not consume one depth slot per term.
func parse_enter(source: SourceFile, state: ref ParseState) -> bool {
    if state.code != 0u32 {
        return false;
    }
    if state.depth >= 128u64 {
        state.error_position = parse_position(source, ref state);
        state.code = 203u32;
        state.message = copy PARSE_RESOURCE_MESSAGE;
        return false;
    }
    state.depth = state.depth + 1u64;
    return true;
}

func parse_is_end(source: SourceFile, state: ref ParseState) -> bool {
    if state.half_close {
        return false;
    }
    let token = parse_current(source, ref state);
    match token.kind {
        TokenKind.End => {
            return true;
        }
        _ => {
            return false;
        }
    }
}

const EXPECT_EXPRESSION: [u8] = "Expected an expression.";
const EXPECT_IDENTIFIER: [u8] = "Expected an identifier.";
const EXPECT_BLOCK_CLOSE: [u8] = "Expected '}'.";

func parse_fail_message(source: SourceFile, state: ref ParseState, message: const ref [u8]) {
    if state.code == 0u32 {
        parse_fail(source, ref state);
        state.message = copy message;
    }
}

// Finish a production from its captured start, independently of its text anchor.
// The cursor points at the next token, whose leading whitespace is not part of
// this production. A split >> has consumed only the first closing byte.
func parse_finish_span(source: SourceFile, state: ref ParseState,
    node: SyntaxNode, start: Position) {
    var end = start.offset;
    if state.half_close {
        end = parse_current(source, ref state).span.start.offset + 1u64;
    } else if state.index > 0u64 {
        let previous = source.tokens.get_at(state.index - 1u64);
        let previous_end = previous.span.start.offset + previous.span.byte_length;
        if previous_end > end {
            end = previous_end;
        }
    }
    node.span.start = copy start;
    node.span.byte_length = end - start.offset;
}

// Require and consume one identifier. Refusal leaves the cursor unchanged and
// records the caller's existing diagnostic; lookahead still uses the predicate.
func parse_require_identifier(source: SourceFile, state: ref ParseState,
    message: const ref [u8]) -> Result<unit> {
    if !parse_identifier(source, ref state) {
        parse_fail_message(source, ref state, ref message);
        return Result<unit>.Err(parse_error(ref state));
    }
    state.index = state.index + 1u64;
    return Result<unit>.Ok(());
}

// Record the ordinary syntax failure and return its recovery status together.
// parse_fail preserves an earlier diagnostic, including a sticky depth failure;
// parse_error therefore retains the authoritative recovery category as well.
func parse_failure(source: SourceFile, state: ref ParseState) -> Status {
    parse_fail(source, ref state);
    return parse_error(ref state);
}
