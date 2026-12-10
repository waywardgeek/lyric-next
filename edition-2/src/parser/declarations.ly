package compiler;
import "common";

const DECL_SEMICOLON: [u8] = ";";
const DECL_TYPE: [u8] = "type";
const DECL_EQUAL: [u8] = "=";
const DECL_PUB: [u8] = "pub";
const DECL_PRIVATE: [u8] = "private";
const DECL_CREATE_ONLY: [u8] = "create_only";

// Newlines separate statements without changing block values. Semicolons are
// explicit syntax because later checking uses them to discard a block result.
func parse_separators(source: SourceFile, state: ref ParseState,
    parent: SyntaxNode) -> bool {
    var consumed = false;
    var marked = false;
    while state.code == 0u32 && !state.half_close {
        let token = parse_current(source, ref state);
        if parse_take(source, ref state, ref PARSE_NEWLINE) {
            consumed = true;
            continue;
        }
        if !parse_take(source, ref state, ref DECL_SEMICOLON) {
            break;
        }
        if !marked {
            parent.children.append(parse_leaf(token, SyntaxKind.DiscardResult));
            marked = true;
        }
        consumed = true;
    }
    return consumed;
}

// A declaration owns only completed detached drafts. No failed alternative
// changes an already accepted declaration or publishes a source root.
func parse_declaration(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    var visibility: SyntaxNode? = null;
    if (parse_at(source, ref state, ref DECL_PUB)
        || parse_at(source, ref state, ref DECL_PRIVATE)) {
        let token = parse_current(source, ref state);
        state.index = state.index + 1u64;
        visibility = parse_leaf(token, SyntaxKind.Visibility);
    }
    if (parse_at(source, ref state, ref FUN_WORD)
        || parse_at(source, ref state, ref FUN_SAFE)
        || parse_at(source, ref state, ref FUN_FINAL)) {
        let function = parse_function(source, ref state)?;
        if visibility != null {
            function.children.append(visibility!);
        }
        return Result<SyntaxNode>.Ok(function);
    }
    if parse_at(source, ref state, ref RELATION_WORD) {
        if visibility != null {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        return parse_relation(source, ref state);
    }
    var aggregate: SyntaxNode? = null;
    var aggregate_selected = true;
    if parse_at(source, ref state, ref DECL_STRUCT) {
        aggregate = parse_aggregate(source, ref state, SyntaxKind.Struct, false, false, null)?;
    } else if parse_at(source, ref state, ref DECL_CLASS) {
        aggregate = parse_aggregate(source, ref state, SyntaxKind.Class, false, false, null)?;
    } else if parse_at(source, ref state, ref DECL_ENUM) {
        aggregate = parse_aggregate(source, ref state, SyntaxKind.Enum, true, false, null)?;
    } else if parse_at(source, ref state, ref DECL_INTERFACE) {
        aggregate = parse_aggregate(source, ref state, SyntaxKind.Interface, false, true, null)?;
    } else if (parse_at(source, ref state, ref DECL_VALUE)
        || parse_at(source, ref state, ref DECL_CREATE_ONLY)) {
        let marker = parse_current(source, ref state);
        state.index = state.index + 1u64;
        if !parse_at(source, ref state, ref DECL_CLASS) {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        let modifier = parse_leaf(marker, SyntaxKind.Modifier);
        aggregate = parse_aggregate(source, ref state, SyntaxKind.Class, false, false, modifier)?;
    } else {
        aggregate_selected = false;
    }
    if aggregate_selected {
        if visibility != null {
            aggregate!.children.append(visibility!);
        }
        return Result<SyntaxNode>.Ok(aggregate!);
    }
    if parse_at(source, ref state, ref DECL_IMPORT) {
        if visibility != null {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        return parse_import(source, ref state);
    }
    if (parse_at(source, ref state, ref DECL_PACKAGE)
        || parse_at(source, ref state, ref DECL_ALIAS)) {
        if visibility != null {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        return parse_package(source, ref state);
    }
    if (parse_at(source, ref state, ref ST_LET)
        || parse_at(source, ref state, ref ST_VAR)
        || parse_at(source, ref state, ref DECL_CONST)) {
        let global = parse_global(source, ref state)?;
        if visibility != null {
            global.children.append(visibility!);
        }
        return Result<SyntaxNode>.Ok(global);
    }
    parse_expect(source, ref state, ref DECL_TYPE)?;
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let name = parse_current(source, ref state);
    state.index = state.index + 1u64;
    let declaration = parse_leaf(name, SyntaxKind.TypeAlias);
    if visibility != null {
        declaration.children.append(visibility!);
    }
    parse_expect(source, ref state, ref DECL_EQUAL)?;
    let target = parse_type(source, ref state, true)?;
    declaration.children.append(target);
    return Result<SyntaxNode>.Ok(declaration);
}

func parse_file(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let root = parse_wrapper(source, ref state, SyntaxKind.File);
    parse_skip_separators(source, ref state);
    while state.code == 0u32 && !parse_is_end(source, ref state) {
        // Capture before dispatch so visibility and class modifiers are included.
        let declaration_start = parse_current(source, ref state).span.start;
        let declaration = parse_declaration(source, ref state)?;
        parse_finish_span(source, ref state, declaration, declaration_start);
        root.children.append(declaration);
        let separated = parse_separators(source, ref state, root);
        if !separated && !parse_is_end(source, ref state) {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
    }
    // A file covers all bytes, including leading and trailing trivia.
    root.span.start.offset = 0u64;
    root.span.start.line = 1u64;
    root.span.start.column = 1u64;
    root.span.byte_length = len(source.bytes);
    return Result<SyntaxNode>.Ok(root);
}

const DECL_IMPORT: [u8] = "import";
const DECL_PACKAGE: [u8] = "package";
const DECL_ALIAS: [u8] = "alias";
const DECL_AS: [u8] = "as";

// Keep quoted source spelling; module resolution belongs to a later stage.
func parse_import(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    state.index = state.index + 1u64;
    let path = parse_current(source, ref state);
    match path.kind {
        TokenKind.String => { }
        _ => {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
    }
    let offset = path.span.start.offset;
    if path.span.byte_length >= 3u64 {
        if (source.bytes[offset] == 34u8
            && source.bytes[offset + 1u64] == 34u8
            && source.bytes[offset + 2u64] == 34u8) {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
    }
    state.index = state.index + 1u64;
    let result = parse_wrapper(source, ref state, SyntaxKind.Import);
    result.children.append(parse_leaf(path, SyntaxKind.String));
    return Result<SyntaxNode>.Ok(result);
}

// Paths retain flat ordered names, not nested expression-member nodes.
func parse_package(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let is_alias = parse_at(source, ref state, ref DECL_ALIAS);
    state.index = state.index + 1u64;
    var kind = SyntaxKind.Package;
    if is_alias {
        kind = SyntaxKind.PackageAlias;
    }
    let result = parse_wrapper(source, ref state, kind);
    while true {
        if !parse_identifier(source, ref state) {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        let name = parse_current(source, ref state);
        state.index = state.index + 1u64;
        result.children.append(parse_leaf(name, SyntaxKind.Name));
        if !parse_take(source, ref state, ref PARSE_DOT) {
            break;
        }
    }
    if is_alias {
        parse_expect(source, ref state, ref DECL_AS)?;
        if !parse_identifier(source, ref state) {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
        let local_name = parse_current(source, ref state);
        state.index = state.index + 1u64;
        result.children.append(parse_leaf(local_name, SyntaxKind.Name));
    }
    return Result<SyntaxNode>.Ok(result);
}

const DECL_CONST: [u8] = "const";

// Globals name one storage location rather than a destructuring pattern.
// A type or initializer is required, and a constant always has an initializer.
func parse_global(source: SourceFile, state: ref ParseState) -> Result<SyntaxNode> {
    let constant = parse_at(source, ref state, ref DECL_CONST);
    let keyword = parse_current(source, ref state);
    state.index = state.index + 1u64;
    let result = parse_leaf(keyword, SyntaxKind.Global);
    if !parse_identifier(source, ref state) {
        parse_fail(source, ref state);
        return Result<SyntaxNode>.Err(parse_error(ref state));
    }
    let name = parse_current(source, ref state);
    state.index = state.index + 1u64;
    result.children.append(parse_leaf(name, SyntaxKind.Name));
    var annotated = false;
    if parse_take(source, ref state, ref PARSE_COLON) {
        let value_type = parse_type(source, ref state, true)?;
        let annotation = parse_wrapper(source, ref state, SyntaxKind.Annotation);
        annotation.children.append(value_type);
        annotation.span = value_type.span;
        result.children.append(annotation);
        annotated = true;
    }
    if parse_take(source, ref state, ref DECL_EQUAL) {
        let value = parse_expression(source, ref state, 1u64)?;
        result.children.append(value);
    } else {
        if constant || !annotated {
            parse_fail(source, ref state);
            return Result<SyntaxNode>.Err(parse_error(ref state));
        }
    }
    return Result<SyntaxNode>.Ok(result);
}
