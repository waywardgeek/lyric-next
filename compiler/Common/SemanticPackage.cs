using System.Collections.Generic;

namespace Lyric;

/// <summary>
/// One logical naming/privacy boundary in an analysis, independent of directory modules.
/// Analysis owns the package. Source files and the declaration scope are weak members;
/// their reciprocal links are maintained by the operations below.
/// </summary>
internal sealed partial class SemanticPackage
{
    internal SemanticAnalysis? Analysis;
    internal readonly string Name;
    internal SemanticScope? Scope;
    internal readonly List<SourceFile> Sources = new();

    // Registers with analysis. The name is a nonempty canonical dotted package name.
    internal partial SemanticPackage(SemanticAnalysis analysis, string name);
    // Detaches all weak memberships, then removes analysis ownership; idempotent.
    internal partial void Destroy();
    // Requires an unassigned source in the same compilation; updates both endpoints.
    internal partial void AddSource(SourceFile source);
    internal partial void RemoveSource(SourceFile source);
    // Requires an unassigned scope in this analysis; updates both endpoints.
    internal partial void AddScope(SemanticScope scope);
    internal partial void RemoveScope(SemanticScope scope);
}
