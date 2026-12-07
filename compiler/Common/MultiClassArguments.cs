using System.Collections.Generic;

namespace Lyric;

// One ordered interface type argument. The instance strongly owns the binding;
// the canonical type retains a reverse dependency, not ownership of the instance.
// Losing either relationship retires the complete instance before detachment.
internal sealed partial class MultiClassArgument
{
    internal MultiClassInstantiation? Instantiation;
    internal SemanticType? Type;
    internal readonly int Position;
    internal bool Destroyed;
    internal partial MultiClassArgument(MultiClassInstantiation owner, SemanticType type);
    internal partial void Destroy();
}

internal sealed partial class MultiClassInstantiation
{
    // Includes participant types and ordinary arguments in declaration order.
    // Participants remains the distinct list of actual class endpoint occurrences.
    private readonly List<MultiClassArgument> Arguments = new();
    internal partial int ArgumentCount();
    internal partial MultiClassArgument ArgumentAt(int index);
    // Establish/clear both owner and dependency memberships before returning.
    internal partial void AddArgument(MultiClassArgument argument, SemanticType type);
    internal partial void RemoveArgument(MultiClassArgument argument);
}

internal sealed partial class SemanticType
{
    private readonly List<MultiClassArgument> MultiClassArguments = new();
    internal partial void AddMultiClassArgument(MultiClassArgument argument);
    internal partial void RemoveMultiClassArgument(MultiClassArgument argument);
}

internal sealed partial class SemanticSymbol
{
    // Argument positions describe syntax; participant positions describe only
    // actual class endpoints. Ordinary relationship type parameters are skipped.
    internal partial int ParticipantArity();
    internal partial bool IsParticipantParameter(int argumentPosition);
    internal partial int ParticipantParameterIndex(int participantPosition);
    internal partial ParticipantRole ParticipantRoleAt(int participantPosition);
}
