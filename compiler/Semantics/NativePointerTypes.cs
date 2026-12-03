using System;

namespace Lyric;

// A native pointer is a canonical type dependency, not a managed ownership edge.
// Source admission decides which pointees may cross the C boundary. In particular,
// creating this model node does not grant dereference, lifetime or bounds authority.
internal sealed partial class SemanticAnalysis
{
    internal partial SemanticType NativePointerType(SemanticType element)
    {
        if (Destroyed || Compilation is null || element.Destroyed || element.Analysis != this)
        {
            throw new InvalidOperationException("Native pointers require a live pointee in this analysis.");
        }
        return InternType(SemanticTypeKind.NativePointer, ScalarKind.Unit, element, null);
    }
}

internal sealed partial class SemanticType
{
    internal partial void AddNativePointer(SemanticType pointer)
    {
        // Validate before changing either end. Construction has not published the
        // pointer yet; its immutable canonical key is registered after attachment.
        if (Destroyed || Analysis is null || Analysis.Destroyed
            || pointer.Destroyed || pointer.Kind != SemanticTypeKind.NativePointer
            || pointer.Element is not null || pointer.Analysis is not null)
        {
            throw new InvalidOperationException("Cannot attach native pointee dependency.");
        }
        NativePointerUses.EnsureCapacity(NativePointerUses.Count + 1);
        NativePointerUses.Add(pointer);
        pointer.Element = this;
    }

    internal partial void RemoveNativePointer(SemanticType pointer)
    {
        int index = NativePointerUses.IndexOf(pointer);
        if (!pointer.Destroyed || pointer.Element != this || index < 0)
        {
            throw new InvalidOperationException("Different native pointee dependency.");
        }
        NativePointerUses.RemoveAt(index);
        pointer.Element = null;
    }
}
