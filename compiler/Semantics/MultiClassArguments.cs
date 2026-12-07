using System;

namespace Lyric;

internal sealed partial class MultiClassArgument
{
    internal partial MultiClassArgument(MultiClassInstantiation owner, SemanticType type)
    {
        Position = owner.ArgumentCount();
        owner.AddArgument(this, type);
    }

    internal partial void Destroy()
    {
        if (Destroyed)
        {
            return;
        }
        if (Instantiation is { Destroyed: false } owner)
        {
            owner.Destroy();
            return;
        }
        Destroyed = true;
        Instantiation?.RemoveArgument(this);
    }
}

internal sealed partial class MultiClassInstantiation
{
    internal partial int ArgumentCount() => Arguments.Count;
    internal partial MultiClassArgument ArgumentAt(int index) => Arguments[index];

    internal partial void AddArgument(MultiClassArgument argument, SemanticType type)
    {
        if (Destroyed || Analysis is null || type.Destroyed || type.Analysis != Analysis
            || argument.Destroyed || argument.Instantiation is not null
            || argument.Type is not null || argument.Position != Arguments.Count)
        {
            throw new InvalidOperationException("Invalid interface type-argument attachment.");
        }
        // Validate before publication. Canonical types retain a reverse edge so
        // invalidating a component cannot leave an apparently live specialization.
        type.AddMultiClassArgument(argument);
        try
        {
            Arguments.Add(argument);
            argument.Instantiation = this;
        }
        catch
        {
            type.RemoveMultiClassArgument(argument);
            throw;
        }
    }

    internal partial void RemoveArgument(MultiClassArgument argument)
    {
        if (!Destroyed || !argument.Destroyed || argument.Instantiation != this
            || argument.Type is null || !Arguments.Contains(argument))
        {
            throw new InvalidOperationException("Different interface type-argument owner.");
        }
        argument.Type.RemoveMultiClassArgument(argument);
        Arguments.Remove(argument);
        argument.Instantiation = null;
    }
}

internal sealed partial class SemanticType
{
    internal partial void AddMultiClassArgument(MultiClassArgument argument)
    {
        if (Destroyed || argument.Type is not null || MultiClassArguments.Contains(argument))
        {
            throw new InvalidOperationException("Invalid canonical interface dependency.");
        }
        MultiClassArguments.Add(argument);
        argument.Type = this;
    }

    internal partial void RemoveMultiClassArgument(MultiClassArgument argument)
    {
        // An unpublished attachment may roll back before it acquires an instance.
        // A published dependency must remain intact until both owners' retirement
        // path has marked the instance and argument destroyed.
        bool retiring = argument.Instantiation is { Destroyed: true }
            && argument.Destroyed;
        bool unpublished = argument.Instantiation is null;
        if ((!unpublished && !retiring) || argument.Type != this
            || !MultiClassArguments.Contains(argument))
        {
            throw new InvalidOperationException("Different canonical interface dependency.");
        }
        MultiClassArguments.Remove(argument);
        argument.Type = null;
    }
}

internal sealed partial class SemanticSymbol
{
    internal partial bool IsParticipantParameter(int argumentPosition)
    {
        bool relationship = false;
        for (int index = 0; index < TypeArgumentArity(); index += 1)
        {
            if (ParameterRoleAt(index) != ParticipantRole.None)
            {
                relationship = true;
                break;
            }
        }
        // Existing unmarked multi-class interfaces still consist of participants.
        return !relationship || ParameterRoleAt(argumentPosition) != ParticipantRole.None;
    }

    internal partial int ParticipantArity()
    {
        int count = 0;
        for (int index = 0; index < TypeArgumentArity(); index += 1)
        {
            if (IsParticipantParameter(index))
            {
                count += 1;
            }
        }
        return count;
    }

    internal partial int ParticipantParameterIndex(int participantPosition)
    {
        int position = 0;
        for (int index = 0; index < TypeArgumentArity(); index += 1)
        {
            if (!IsParticipantParameter(index))
            {
                continue;
            }
            if (position == participantPosition)
            {
                return index;
            }
            position += 1;
        }
        throw new InvalidOperationException("Invalid relationship participant position.");
    }

    internal partial ParticipantRole ParticipantRoleAt(int participantPosition)
    {
        return ParameterRoleAt(ParticipantParameterIndex(participantPosition));
    }
}
