package compiler
alias std.relations as relations

// One emitted byte-string constant belongs to its compilation. The permanent
// Sym supplies exact decoded-byte identity; ordinal names its C backing array,
// not a lookup key for recovering syntax or semantic facts. Pool membership is
// stable throughout emission, so ordinals are assigned once on first encounter.
class EmissionConstant {
    spelling: Sym
    ordinal: u64

    // Requires a missing key. Registers both owning endpoints before returning.
    func EmissionConstant(self, compilation: Compilation, spelling: Sym)
    pub func get_hash(self) -> u64
    pub func key_equals(self, key: Sym) -> bool
}

relation relations.HashIndex<Compilation:constants, EmissionConstant:compilation, Sym> owns

// Reuses an existing constant or constructs one after lookup. Decoded bytes may
// include zero; no source spelling, escaping, or Unicode normalization is used.
// The returned ordinary handle remains valid while its compilation owns it.
func emission_constant(compilation: Compilation, bytes: [u8]) -> EmissionConstant

// Formatting operations append to the caller's owning output buffer. C strings
// use fixed-width octal escapes for nonportable bytes, preserving UTF-8 and NUL.
func emission_c_type(kind: ScalarKind) -> [u8]
func emission_quote(output: ref [u8], bytes: [u8])
func emission_integer(output: ref [u8], value: IntegerConstant, kind: ScalarKind)

// Append the scalar runtime with the compilation's numeric-check policy.
func emission_runtime(output: ref [u8], unsafe_mode: bool)

// Requires successfully checked, unchanged syntax and tokens. Assign all user
// declaration names and collect decoded strings before writing C declarations.
func emission_prepare(compilation: Compilation)
// Find a literal's decoded token payload by ordered source offset. The syntax
// node and token stream must come from the same successful parse.
func emission_literal(source: SourceFile, node: SyntaxNode) -> EmissionConstant

// Value-only emission state. Output owns bytes; temporary numbers name generated
// C locals and are never keys for recovering compiler objects.
struct EmissionState {
    output: [u8]
    next_temporary: u64
}
// Append a C site using the shared semantic diagnostic anchor, without changing it.
func emission_site(output: ref [u8], source: SourceFile, node: SyntaxNode)
// Emission borrows a live checked source and its analysis. Expression success
// returns its emitted temporary ordinal; statement/program success returns unit.
// Unsupported lowering records LYC401 in that analysis and returns Err. Output
// may contain a prefix on failure: the caller must publish it only after success.
// Program emission resets output, temporary numbering, pool, and symbol ordinals.
func emission_expression(state: ref EmissionState, source: SourceFile,
    root: SyntaxNode) -> Result<u64>
func emission_statement(state: ref EmissionState, source: SourceFile,
    node: SyntaxNode) -> Result<unit>
func emission_program(compilation: Compilation, state: ref EmissionState) -> Result<unit>

// Emit a numeric operation on already evaluated temporary IDs, without a store.
// Assignment spelling shares the same arithmetic rules as binary expressions.
func emission_numeric(state: ref EmissionState, source: SourceFile,
    node: SyntaxNode, kind: ScalarKind, right_kind: ScalarKind,
    left: u64, right: u64, unary: bool)
