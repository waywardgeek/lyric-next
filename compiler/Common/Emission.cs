using System;
using System.IO;

namespace Lyric;

internal sealed partial class Compilation
{
    // Requires successful executable checking of the current sources. Builds a
    // complete translation unit before publishing any output. Backend limitations
    // return a located diagnostic and leave output empty. Debug checks add allocator
    // invariant metadata/assertions; required language checks are independent.
    // When supplied, nativeHeader receives the matching public native declarations
    // from the same generator, not an independently reconstructed layout. Both
    // writers remain empty on an emission diagnostic; writer I/O failures propagate.
    // Optimization levels 0–3 omit diagnostic call-stack tracking above zero
    // unless debug diagnostics explicitly request it.
    internal partial Diagnostic? EmitC(TextWriter output, bool structureOfArrays = false, bool debugChecks = false,
        TextWriter? nativeHeader = null, int optimizationLevel = 0);
    // Emit the current structured IR after all three validation passes. Does not
    // lower or repair the graph; diagnostic tools and future transformations use
    // the same backend as EmitC. No output is published before successful emission.
    internal partial Diagnostic? EmitIrC(TextWriter output, bool structureOfArrays = false, bool debugChecks = false,
        TextWriter? nativeHeader = null, int optimizationLevel = 0);
}

internal sealed partial class SourceFile
{
    // Read-only access to already-decoded literal data by its exact source span.
    // The span is temporary and cannot outlive source/token mutation. No source
    // spelling is reparsed and no persistent token relationship is introduced.
    internal partial ReadOnlySpan<byte> LiteralBytes(int offset, int length);
}
