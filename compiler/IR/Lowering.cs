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
                        SemanticSymbol nominal = declaration.DeclaredSymbol!;
                        if (!ReferenceEquals(nominal.Declaration, declaration))
                        {
                            continue;
                        }
                        _ = new IrFunction(program, nominal, IrFunctionKind.Destruction);
                        // Contributions belong to semantic scopes, not the parsed
                        // class tree. Discover the actual concrete members once.
                        foreach (SemanticSymbol method in nominal.MemberScope!.Methods())
                        {
                            _ = new IrFunction(program, method);
                        }
                        continue;
                    }
                    if (declaration.Kind == SyntaxKind.Struct)
                    {
                        // Methods are ordinary functions; structs do not acquire a
                        // class destruction body or allocate an object receiver.
                        for (int m = 0; m < declaration.ChildCount(); m += 1)
                        {
                            SyntaxNode member = declaration.ChildAt(m);
                            if (member.DeclaredSymbol is SemanticSymbol method
                                && method.Kind == SymbolKind.Function)
                            {
                                _ = new IrFunction(program, method);
                            }
                        }
                        // Field defaults retain their distinct execution role.
                        foreach (SemanticSymbol field in declaration.DeclaredSymbol!.MemberScope!.Fields())
                        {
                            if (field.InitializerScope is not null)
                            {
                                _ = new IrFunction(program, field, IrFunctionKind.FieldInitializer);
                            }
                        }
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
                // Scalar counted fields own one handle; array fields own backing.
                // Both releases are explicit IR so validation and emission agree.
                IrKind releaseKind = field.Type!.ArrayDepth > 0
                    ? IrKind.FreeArray : IrKind.Unref;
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
