using System;
using System.Collections.Generic;

namespace Lyric;

internal sealed partial class Compilation
{
    internal partial Diagnostic? LowerIr()
    {
        if (Analysis is null || Analysis.Destroyed)
        {
            throw new InvalidOperationException("Check before lowering IR.");
        }
        Analysis.ClearIr();
        IrProgram program = new(Analysis);
        try
        {
            // Establish every concrete body identity before lowering any calls.
            foreach (SourceFile source in Sources)
            {
                SyntaxNode root = source.SyntaxRoot()!;
                for (int i = 0; i < root.ChildCount(); i += 1)
                {
                    SyntaxNode declaration = root.ChildAt(i);
                    if (declaration.Kind == SyntaxKind.Class)
                    {
                        // Canonical identities below include specialization-owned roots.
                        continue;
                    }
                    if (declaration.Kind == SyntaxKind.Struct)
                    {
                        // Concrete struct bodies are registered below, including
                        // members of specializations discovered during checking.
                        continue;
                    }
                    if (declaration.Kind is SyntaxKind.Package or SyntaxKind.PackageAlias or SyntaxKind.Import
                        or SyntaxKind.Global or SyntaxKind.Constant)
                    {
                        // Discovery and checking consumed these declarations.
                        // Module values receive shared storage in emission; none of these
                        // declarations introduces a function-body operation.
                        continue;
                    }
                    if (declaration.Kind is SyntaxKind.Interface or SyntaxKind.Impl or SyntaxKind.Enum
                        or SyntaxKind.Opaque)
                    {
                        // Their concrete contributions were discovered through
                        // the owning classes; templates have no executable body.
                        continue;
                    }
                    if (declaration.Kind != SyntaxKind.Function)
                    {
                        UnsupportedLowering(declaration);
                    }
                    // The original member declaration registered this callable.
                    if (declaration.ImplementedSymbol is not null)
                    {
                        continue;
                    }
                    SemanticSymbol symbol = declaration.DeclaredSymbol!;
                    // Foreign declarations have native bodies, not Lyric IR bodies.
                    if (symbol.GenericParameters() is not null
                        || symbol.GeneratorYieldSyntax() is not null
                        || symbol.IsForeignFunction())
                    {
                        continue;
                    }
                    _ = new IrFunction(program, symbol);
                }
            }
            // Register concrete class callables before lowering any bodies.
            foreach (SemanticType type in Analysis.CanonicalTypes())
            {
                SemanticSymbol? nominal = type.Declaration;
                if (nominal is null || nominal.Kind != SymbolKind.Class ||
                    nominal.GenericParameters() is not null)
                {
                    continue;
                }
                // Permanent instances have no callable or cascading teardown.
                if (!nominal.IsCreateOnlyClass())
                {
                    _ = new IrFunction(program, nominal, IrFunctionKind.Destruction);
                }
                foreach (SemanticSymbol method in nominal.MemberScope!.Methods())
                {
                    _ = new IrFunction(program, method);
                }
            }
            // Canonical types lead to the declarations that own concrete member
            // scopes. Parsed templates do not contain specialization bodies.
            foreach (SemanticType type in Analysis.CanonicalTypes())
            {
                SemanticSymbol? structure = type.Declaration;
                if (structure?.Kind != SymbolKind.Struct
                    || (structure.Specialization is null && structure.GenericParameters() is not null))
                {
                    continue;
                }
                foreach (SemanticSymbol method in structure.MemberScope!.Methods())
                {
                    _ = new IrFunction(program, method);
                }
                foreach (SemanticSymbol field in structure.MemberScope!.Fields())
                {
                    if (field.InitializerScope is not null)
                    {
                        _ = new IrFunction(program, field, IrFunctionKind.FieldInitializer);
                    }
                }
            }
            foreach (GenericSpecialization specialization in Analysis.ConcreteFunctions())
            {
                SemanticSymbol function = specialization.Declaration!;
                if (function.GeneratorYieldSyntax() is not null)
                {
                    continue;
                }
                _ = new IrFunction(program, function);
            }
            for (int i = 0; i < program.FunctionCount(); i += 1)
            {
                IrFunction function = program.FunctionAt(i);
                if (function.Kind == IrFunctionKind.Destruction)
                {
                    LowerDestruction(function);
                }
                else
                {
                    LowerFunction(function);
                }
            }
            program.ValidateStructure();
            program.ValidateOperations();
            program.ValidateExecution();
            program.SimplifyOwnership();
            program.ValidateStructure();
            program.ValidateOperations();
            program.ValidateExecution();
            return null;
        }
        catch (SemanticFailure failure)
        {
            program.Destroy();
            return failure.Diagnostic;
        }
        catch
        {
            program.Destroy();
            throw;
        }

        void LowerDestruction(IrFunction function)
        {
            SemanticSymbol nominal = function.DestructionClass!;
            SemanticType receiverType = Analysis!.ClassType(nominal);
            SyntaxNode origin = nominal.Declaration!;
            IrNode body = new(function, IrKind.Region, IrRole.Body, origin: origin);
            function.AddBody(body);
            // Generated parameters have execution storage, not invented source symbols.
            IrNode receiver = new(function, IrKind.Local, result: IrResult.Address,
                type: receiverType, origin: origin);
            body.AddChild(receiver);
            if (nominal.FinalHook() is SemanticSymbol hook)
            {
                // The hook observes live fields. Keep only the stable handle across
                // its calls: class storage may grow before reclamation resumes.
                IrNode handle = new(function, IrKind.Load, result: IrResult.Value,
                    type: receiverType, origin: origin);
                body.AddChild(handle);
                _ = new IrOperand(handle, receiver);
                IrNode call = new(function, IrKind.Call, result: IrResult.Value,
                    type: Analysis!.ScalarType(ScalarKind.Unit), origin: origin, symbol: hook);
                body.AddChild(call);
                _ = new IrOperand(call, handle);
            }
            // A class may occupy both roles in independent bindings. Detach all
            // child occurrences before cleaning any parent occurrence, regardless
            // of declaration order. Calls borrow the live teardown receiver.
            foreach (ParticipantRole phase in new[] { ParticipantRole.Child, ParticipantRole.Parent })
            {
                foreach (SemanticSymbol fragment in nominal.MemberScope!.Methods())
                {
                    if (!fragment.IsDestructorFragment())
                    {
                        continue;
                    }
                    ParticipantBinding participant = fragment.ContributingParticipant!;
                    ParticipantRole role = participant.Instantiation!.Template!
                        .ParticipantRoleAt(participant.Position);
                    if (role != phase)
                    {
                        continue;
                    }
                    IrNode handle = new(function, IrKind.Load, result: IrResult.Value,
                        type: receiverType, origin: origin);
                    body.AddChild(handle);
                    _ = new IrOperand(handle, receiver);
                    IrNode call = new(function, IrKind.Call, result: IrResult.Value,
                        type: Analysis!.ScalarType(ScalarKind.Unit),
                        origin: fragment.Declaration, symbol: fragment);
                    body.AddChild(call);
                    _ = new IrOperand(call, handle);
                }
            }
            // Final observes live fields. Resolve each descriptor after the hook,
            // which may grow class storage; never retain an interior pointer across it.
            foreach (SemanticSymbol field in nominal.MemberScope!.Fields())
            {
                if (field.IsManagedHandle() || !SemanticTypes.HasOwnedContents(field.Type!))
                {
                    continue;
                }
                IrNode handle = new(function, IrKind.Load, result: IrResult.Value,
                    type: receiverType, origin: origin);
                body.AddChild(handle);
                _ = new IrOperand(handle, receiver);
                IrNode place = new(function, IrKind.SelectField, result: IrResult.Place,
                    type: field.Type, origin: field.Declaration, symbol: field);
                body.AddChild(place);
                _ = new IrOperand(place, handle);
                // Aggregate fields own their contents just as local holders do.
                // Keep recursive release explicit in IR, including counted members.
                IrKind releaseKind = field.Type!.ArrayDepth > 0
                    ? IrKind.FreeArray
                    : field.Type.Kind == SemanticTypeKind.Tuple
                        ? IrKind.DropTuple
                        : field.Type.Declaration?.Kind == SymbolKind.Struct
                            ? IrKind.DropStruct
                            : IrKind.Unref;
                IrNode release = new(function, releaseKind, origin: field.Declaration);
                body.AddChild(release);
                _ = new IrOperand(release, place);
            }
            IrNode reclaim = new(function, IrKind.ReclaimObject, origin: origin,
                symbol: nominal);
            body.AddChild(reclaim);
            _ = new IrOperand(reclaim, receiver);
            IrNode unit = new(function, IrKind.Constant, result: IrResult.Value,
                type: Analysis!.ScalarType(ScalarKind.Unit), origin: origin);
            body.AddChild(unit);
            IrNode finish = new(function, IrKind.Return, origin: origin);
            body.AddChild(finish);
            _ = new IrOperand(finish, unit);
        }
    }
}
