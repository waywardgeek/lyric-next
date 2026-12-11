package compiler
alias std.relations as relations

// Shared vocabulary only. The compilation owns sources; generated relationship
// cleanup destroys them and releases their buffers when the compilation dies.
class Compilation {
    // Fixed for one compilation; unsafe removes checks, never typing or ownership.
    unsafe_mode: bool
    func Compilation(self, types: CanonicalTypes, unsafe_mode: bool)
}

// Bytes remain unchanged after loading. Spelling and offsets always refer here.
class SourceFile {
    path: string
    bytes: [u8]
    // Direct counted holder; drafts are not retained in a source-wide arena.
    syntax_root: SyntaxNode?
    func SourceFile(self, parent: Compilation, path: string)
    // Load once before scanning; false means open/read/close failed.
    func load(self) -> bool
    // Validate without output first. Emission is permitted only after success.
    func scan(self, emit: bool) -> Diagnostic
    // Unicode request data bypasses source bans; validate all lines before emit.
    func inspect_unicode(self, emit: bool) -> bool
}
relation relations.LinkedList<Compilation:source_files, SourceFile:sources> owns

// Value-like result: code zero means success. No source handle is retained.
struct Diagnostic {
    code: u32,
    offset: u64,
    line: u64,
    column: u64,
    scalar: u32,
}

// OS boundary only: counted bytes, no Unicode or diagnostic interpretation.
extern "C" func host_arg_count() -> u64
extern "C" func host_arg_size(index: u64) -> u64
extern "C" func host_arg_copy(index: u64, target: ref [u8]) -> i32
extern "C" func host_write(channel: u32, bytes: [u8]) -> i32
extern "C" func host_status(status: i32) -> i32

// Value-like decoder result. Width zero means malformed UTF-8 at this byte.
struct DecodedScalar {
    value: u32
    width: u64
}
func decode(bytes: [u8], offset: u64) -> DecodedScalar
func forbidden(value: u32) -> bool
func append_number(target: ref [u8], value: u64)
func append_text(target: ref [u8], text: const ref [u8])
func append_json(target: ref [u8], text: [u8])
func append_position(target: ref [u8], offset: u64, line: u64, column: u64)
func write_bytes(channel: u32, bytes: [u8]) -> bool

func append_scalar(target: ref [u8], scalar: u32)

func append_json_span(target: ref [u8], text: [u8], start: u64, length: u64)
