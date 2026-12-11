package compiler;
import "common";

func semantic_unsupported(analysis: SemanticAnalysis, source: SourceFile,
    node: SyntaxNode) -> Status {
    let name = semantic_kind_name(node.kind);
    return semantic_error(analysis, source, semantic_position(source, node),
        306u32, f"Unsupported semantic construct: {name}.");
}

// Mechanical diagnostic names from Common's SyntaxKind vocabulary. Keep the
// exhaustive switch synchronized when adding syntax kinds; no grammar is here.
func semantic_kind_name(kind: SyntaxKind) -> [u8] {
    return match kind {
        AbstractRelation => { "AbstractRelation" }
        Adapter => { "Adapter" }
        Annotation => { "Annotation" }
        Array => { "Array" }
        ArrayType => { "ArrayType" }
        Assignment => { "Assignment" }
        Binary => { "Binary" }
        Binding => { "Binding" }
        Block => { "Block" }
        Break => { "Break" }
        Byte => { "Byte" }
        Call => { "Call" }
        Capability => { "Capability" }
        Cast => { "Cast" }
        Class => { "Class" }
        CleanupTemplate => { "CleanupTemplate" }
        Closure => { "Closure" }
        ConditionBinding => { "ConditionBinding" }
        Continue => { "Continue" }
        Dictionary => { "Dictionary" }
        DiscardResult => { "DiscardResult" }
        Else => { "Else" }
        Endpoint => { "Endpoint" }
        Entry => { "Entry" }
        Enum => { "Enum" }
        Expression => { "Expression" }
        ExpressionStatement => { "ExpressionStatement" }
        Extends => { "Extends" }
        Field => { "Field" }
        FieldBinding => { "FieldBinding" }
        FieldValue => { "FieldValue" }
        File => { "File" }
        Float => { "Float" }
        For => { "For" }
        Function => { "Function" }
        FunctionType => { "FunctionType" }
        Generic => { "Generic" }
        Global => { "Global" }
        Group => { "Group" }
        Guard => { "Guard" }
        If => { "If" }
        Impl => { "Impl" }
        Import => { "Import" }
        Package => { "Package" }
        PackageAlias => { "PackageAlias" }
        Index => { "Index" }
        Integer => { "Integer" }
        Interface => { "Interface" }
        InterfaceField => { "InterfaceField" }
        InterpolatedString => { "InterpolatedString" }
        Interpolation => { "Interpolation" }
        Iterable => { "Iterable" }
        IterationIndex => { "IterationIndex" }
        Literal => { "Literal" }
        LowerBound => { "LowerBound" }
        ManyEndpoint => { "ManyEndpoint" }
        Match => { "Match" }
        MatchArm => { "MatchArm" }
        Member => { "Member" }
        MethodBinding => { "MethodBinding" }
        Modifier => { "Modifier" }
        Name => { "Name" }
        OptionalType => { "OptionalType" }
        Parameter => { "Parameter" }
        Parameters => { "Parameters" }
        PatternArguments => { "PatternArguments" }
        PatternLiteral => { "PatternLiteral" }
        PatternName => { "PatternName" }
        PatternNegative => { "PatternNegative" }
        PatternTuple => { "PatternTuple" }
        Patterns => { "Patterns" }
        Postfix => { "Postfix" }
        Record => { "Record" }
        Relation => { "Relation" }
        RelationBinding => { "RelationBinding" }
        RelationKind => { "RelationKind" }
        RelationRoles => { "RelationRoles" }
        Requirement => { "Requirement" }
        ResultType => { "ResultType" }
        Return => { "Return" }
        Role => { "Role" }
        RoleBinding => { "RoleBinding" }
        Slice => { "Slice" }
        String => { "String" }
        StringText => { "StringText" }
        Struct => { "Struct" }
        Symbol => { "Symbol" }
        Tuple => { "Tuple" }
        TypeAlias => { "TypeAlias" }
        TypeApplication => { "TypeApplication" }
        TypeArguments => { "TypeArguments" }
        TypeGroup => { "TypeGroup" }
        TypeMember => { "TypeMember" }
        TypeName => { "TypeName" }
        TypeParameter => { "TypeParameter" }
        TypeParameters => { "TypeParameters" }
        TypePrefix => { "TypePrefix" }
        Unary => { "Unary" }
        UnionType => { "UnionType" }
        Unit => { "Unit" }
        UpperBound => { "UpperBound" }
        Variant => { "Variant" }
        VariantField => { "VariantField" }
        VariantFields => { "VariantFields" }
        VariantTest => { "VariantTest" }
        Visibility => { "Visibility" }
        Where => { "Where" }
        While => { "While" }
        Wildcard => { "Wildcard" }
        Yield => { "Yield" }
    };
}
