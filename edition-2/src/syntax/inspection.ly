package compiler;
import "common";

const SYNTAX_KIND: [u8] = "{\"kind\":";
const SYNTAX_TEXT: [u8] = ",\"text\":";
const SYNTAX_CHILDREN: [u8] = ",\"children\":[";
const SYNTAX_NULL: [u8] = "null";
const SYNTAX_CLOSE: [u8] = "]}";

func syntax_kind_name(kind: SyntaxKind) -> [u8] {
    match kind {
        SyntaxKind.AbstractRelation => { return "abstract-relation"; }
        SyntaxKind.Adapter => { return "adapter"; }
        SyntaxKind.Annotation => { return "annotation"; }
        SyntaxKind.Array => { return "array"; }
        SyntaxKind.ArrayType => { return "array-type"; }
        SyntaxKind.Assignment => { return "assignment"; }
        SyntaxKind.Binary => { return "binary"; }
        SyntaxKind.Binding => { return "binding"; }
        SyntaxKind.Block => { return "block"; }
        SyntaxKind.Break => { return "break"; }
        SyntaxKind.Byte => { return "byte"; }
        SyntaxKind.Call => { return "call"; }
        SyntaxKind.Capability => { return "capability"; }
        SyntaxKind.Cast => { return "cast"; }
        SyntaxKind.Class => { return "class"; }
        SyntaxKind.CleanupTemplate => { return "cleanup-template"; }
        SyntaxKind.Closure => { return "closure"; }
        SyntaxKind.ConditionBinding => { return "condition-binding"; }
        SyntaxKind.Continue => { return "continue"; }
        SyntaxKind.Dictionary => { return "dictionary"; }
        SyntaxKind.DiscardResult => { return "discard-result"; }
        SyntaxKind.Else => { return "else"; }
        SyntaxKind.Endpoint => { return "endpoint"; }
        SyntaxKind.Entry => { return "entry"; }
        SyntaxKind.Enum => { return "enum"; }
        SyntaxKind.Expression => { return "expression"; }
        SyntaxKind.ExpressionStatement => { return "expression-statement"; }
        SyntaxKind.Extends => { return "extends"; }
        SyntaxKind.Field => { return "field"; }
        SyntaxKind.FieldBinding => { return "field-binding"; }
        SyntaxKind.FieldValue => { return "field-value"; }
        SyntaxKind.File => { return "file"; }
        SyntaxKind.Float => { return "float"; }
        SyntaxKind.For => { return "for"; }
        SyntaxKind.Function => { return "function"; }
        SyntaxKind.FunctionType => { return "function-type"; }
        SyntaxKind.Generic => { return "generic"; }
        SyntaxKind.Global => { return "global"; }
        SyntaxKind.Group => { return "group"; }
        SyntaxKind.Guard => { return "guard"; }
        SyntaxKind.If => { return "if"; }
        SyntaxKind.Impl => { return "impl"; }
        SyntaxKind.Import => { return "import"; }
        SyntaxKind.Package => { return "package"; }
        SyntaxKind.PackageAlias => { return "package-alias"; }
        SyntaxKind.Index => { return "index"; }
        SyntaxKind.Integer => { return "integer"; }
        SyntaxKind.Interface => { return "interface"; }
        SyntaxKind.InterfaceField => { return "interface-field"; }
        SyntaxKind.InterpolatedString => { return "interpolated-string"; }
        SyntaxKind.Interpolation => { return "interpolation"; }
        SyntaxKind.Iterable => { return "iterable"; }
        SyntaxKind.IterationIndex => { return "iteration-index"; }
        SyntaxKind.Literal => { return "literal"; }
        SyntaxKind.LowerBound => { return "lower-bound"; }
        SyntaxKind.ManyEndpoint => { return "many-endpoint"; }
        SyntaxKind.Match => { return "match"; }
        SyntaxKind.MatchArm => { return "match-arm"; }
        SyntaxKind.Member => { return "member"; }
        SyntaxKind.MethodBinding => { return "method-binding"; }
        SyntaxKind.Modifier => { return "modifier"; }
        SyntaxKind.Name => { return "name"; }
        SyntaxKind.OptionalType => { return "optional-type"; }
        SyntaxKind.Parameter => { return "parameter"; }
        SyntaxKind.Parameters => { return "parameters"; }
        SyntaxKind.PatternArguments => { return "pattern-arguments"; }
        SyntaxKind.PatternLiteral => { return "pattern-literal"; }
        SyntaxKind.PatternName => { return "pattern-name"; }
        SyntaxKind.PatternNegative => { return "pattern-negative"; }
        SyntaxKind.PatternTuple => { return "pattern-tuple"; }
        SyntaxKind.Patterns => { return "patterns"; }
        SyntaxKind.Postfix => { return "postfix"; }
        SyntaxKind.Record => { return "record"; }
        SyntaxKind.Relation => { return "relation"; }
        SyntaxKind.RelationBinding => { return "relation-binding"; }
        SyntaxKind.RelationKind => { return "relation-kind"; }
        SyntaxKind.RelationRoles => { return "relation-roles"; }
        SyntaxKind.Requirement => { return "requirement"; }
        SyntaxKind.ResultType => { return "result-type"; }
        SyntaxKind.Return => { return "return"; }
        SyntaxKind.Role => { return "role"; }
        SyntaxKind.RoleBinding => { return "role-binding"; }
        SyntaxKind.Slice => { return "slice"; }
        SyntaxKind.String => { return "string"; }
        SyntaxKind.StringText => { return "string-text"; }
        SyntaxKind.Struct => { return "struct"; }
        SyntaxKind.Symbol => { return "symbol"; }
        SyntaxKind.Tuple => { return "tuple"; }
        SyntaxKind.TypeAlias => { return "type-alias"; }
        SyntaxKind.TypeApplication => { return "type-application"; }
        SyntaxKind.TypeArguments => { return "type-arguments"; }
        SyntaxKind.TypeGroup => { return "type-group"; }
        SyntaxKind.TypeMember => { return "type-member"; }
        SyntaxKind.TypeName => { return "type-name"; }
        SyntaxKind.TypeParameter => { return "type-parameter"; }
        SyntaxKind.TypeParameters => { return "type-parameters"; }
        SyntaxKind.TypePrefix => { return "type-prefix"; }
        SyntaxKind.Unary => { return "unary"; }
        SyntaxKind.UnionType => { return "union-type"; }
        SyntaxKind.Unit => { return "unit"; }
        SyntaxKind.UpperBound => { return "upper-bound"; }
        SyntaxKind.Variant => { return "variant"; }
        SyntaxKind.VariantField => { return "variant-field"; }
        SyntaxKind.VariantFields => { return "variant-fields"; }
        SyntaxKind.VariantTest => { return "variant-test"; }
        SyntaxKind.Visibility => { return "visibility"; }
        SyntaxKind.Where => { return "where"; }
        SyntaxKind.While => { return "while"; }
        SyntaxKind.Wildcard => { return "wildcard"; }
        SyntaxKind.Yield => { return "yield"; }
    }
}

// Walk only this root's tree. Counted cursor holders preserve the current node;
// maintained links supply traversal, not an auxiliary stack of object handles.
ffi func inspect_syntax(source: SourceFile, expression: bool) -> bool {
    let root: SyntaxNode = source.syntax_root!;
    var node: SyntaxNode = root;
    var entering = true;
    var output: [u8] = [];
    while true {
        if entering {
            append_text(ref output, ref SYNTAX_KIND);
            let name = syntax_kind_name(node.kind);
            append_json(ref output, name);
            append_text(ref output, ref SYNTAX_TEXT);
            if node.has_text {
                append_json_span(ref output, source.bytes,
                    node.text_offset, node.text_length);
            } else {
                append_text(ref output, ref SYNTAX_NULL);
            }
            append_text(ref output, ref SYNTAX_CHILDREN);
            let child: SyntaxNode? = node.children.get_first();
            if child != null {
                node = child!;
                continue;
            }
        }
        append_text(ref output, ref SYNTAX_CLOSE);
        if node == root {
            break;
        }
        let next: SyntaxNode? = node.parent.get_next();
        if next != null {
            output.push(44u8);
            node = next!;
            entering = true;
        } else {
            node = node.parent.get_parent()!;
            entering = false;
        }
    }
    output.push(10u8);
    return write_bytes(1u32, output);
}
