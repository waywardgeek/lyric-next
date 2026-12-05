namespace Lyric;

internal sealed partial class Compilation
{
    /// <summary>
    /// Lowers one admitted source function into its existing IR function owner.
    /// Temporary scheduling and cleanup state is local to this invocation.
    /// Failure propagates to LowerIr, which destroys the partial program.
    /// </summary>
    private partial void LowerFunction(IrFunction function);

    /// <summary>Throws the located unsupported-lowering diagnostic; never returns.</summary>
    private static partial void UnsupportedLowering(SyntaxNode node);
}
