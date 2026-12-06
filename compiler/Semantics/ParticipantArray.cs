namespace Lyric;

internal sealed partial class SemanticType
{
    internal partial bool IsParticipantHandleArray(MultiClassInstantiation relationship)
    {
        if (relationship.Policy == RelationshipPolicy.None
            || Kind != SemanticTypeKind.Array
            || Element is null
            || Element.ArrayDepth != 0
            || Element.Class is not SemanticSymbol elementClass)
        {
            return false;
        }
        for (int index = 0; index < relationship.ParticipantCount(); index++)
        {
            if (relationship.ParticipantAt(index).ConcreteClass == elementClass)
            {
                return true;
            }
        }
        return false;
    }
}
