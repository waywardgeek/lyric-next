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
                        Unsupported(declaration);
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

        void Unsupported(SyntaxNode node)
        {
            throw new SemanticFailure(node.Source!.SemanticDiagnostic(node, "LYC340",
                "This construct is not supported by the current IR lowering slice."));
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
        void LowerFunction(IrFunction function)
        {
            SemanticSymbol declaration = function.Declaration!;
            SyntaxNode source = declaration.BodySyntax()!;
            // Visibility and other declaration metadata may follow the body.
            // Select the checked block by role, not by its incidental child index.
            SyntaxNode? selectedBody = null;
            if (function.Kind == IrFunctionKind.FieldInitializer)
            {
                selectedBody = source.ChildAt(1);
            }
            else
            {
                for (int index = 0; index < source.ChildCount(); index += 1)
                {
                    SyntaxNode child = source.ChildAt(index);
                    if (child.Kind == SyntaxKind.Block)
                    {
                        selectedBody = child;
                    }
                }
            }
            if (selectedBody is null)
            {
                Unsupported(source);
            }
            SyntaxNode block = selectedBody!;
            IrNode body = new(function, IrKind.Region, IrRole.Body, origin: block);
            function.AddBody(body);
            Dictionary<SemanticSymbol, IrNode> storage = new();
            Dictionary<GeneratorExpansion, IrNode> generatorScopes = new();
            Dictionary<IrNode, IrNode> consumerScopes = new();
            // Transient lowering bookkeeping only. The resulting Move/release
            // operations are the persistent account of ownership and cleanup.
            Dictionary<IrNode, List<IrNode>> owners = new();
            // These actions and maps are transient algorithm work, not model
            // relationships. Every scheduled action drains before this returns.
            // Scheduling avoids recursion even for deeply nested expressions.
            Stack<Action> work = new();
            SemanticScope parameters = function.Kind == IrFunctionKind.FieldInitializer
                ? declaration.InitializerScope! : declaration.FunctionScope!;
            for (int p = 0; p < parameters.ParameterCount(); p += 1)
            {
                SemanticSymbol parameter = parameters.ParameterAt(p);
                IrNode local = Add(body, parameter.IsReference ? IrKind.Borrow : IrKind.Local,
                    parameter.Declaration!,
                    parameter.Type, IrResult.Address, symbol: parameter);
                // Constructors/final hooks borrow self. Relationship participant
                // parameters also borrow; unrelated value parameters remain owners.
                bool borrowedSelf = p == 0 && declaration.Scope!.Class is SemanticSymbol owner
                    && (declaration.Name == owner.Name || declaration.IsFinalHook()
                        || declaration.IsDestructorFragment());
                if ((borrowedSelf || declaration.BorrowsParticipantParameter(parameter))
                    && Owned(parameter.Type))
                {
                    owners[body].Remove(local);
                }
                storage.Add(parameter, local);
            }
            if (function.Kind == IrFunctionKind.FieldInitializer)
            {
                // The final field child is its checked default expression. Use
                // the same cleanup ordering as source functions. Reference fields
                // return a fixed address instead of converting or moving a value.
                Expression(block, body, null,
                    value => End(body, IrKind.Return, block, value, declaration.Type!));
            }
            else
            {
                Block(block, body, null, IrKind.Return, declaration.Type!);
            }
            while (work.Count != 0)
            {
                work.Pop()();
            }

            bool Counted(SemanticType? type)
            {
                return type is SemanticType value && value.ArrayDepth == 0
                    && value.Class?.IsCountedClass() == true;
            }
            bool Owned(SemanticType? type)
            {
                return type is not null && SemanticTypes.HasOwnedContents(type);
            }
            IrKind ReadKind(SemanticType type)
            {
                if (type.ArrayDepth > 0 || type.Kind is SemanticTypeKind.Tuple or SemanticTypeKind.Union
                    || type.Declaration?.Kind is SymbolKind.Struct or SymbolKind.Enum)
                {
                    return IrKind.Copy;
                }
                return Counted(type) ? IrKind.Ref : IrKind.Load;
            }
            IrKind DropKind(SemanticType type)
            {
                // Both replacement and scope exit release the same kind of holder.
                // Tuple cleanup recursively releases its owned components.
                if (type.Kind == SemanticTypeKind.Tuple)
                {
                    return IrKind.DropTuple;
                }
                if (type.Kind == SemanticTypeKind.Union)
                {
                    return IrKind.DropUnion;
                }
                if (type.Declaration?.Kind == SymbolKind.Enum)
                {
                    return IrKind.DropEnum;
                }
                if (type.Declaration?.Kind == SymbolKind.Struct)
                {
                    return IrKind.DropStruct;
                }
                return Counted(type) ? IrKind.Unref : IrKind.FreeArray;
            }
            IrNode Add(IrNode region, IrKind kind, SyntaxNode origin,
                SemanticType? type = null, IrResult result = IrResult.None,
                string? operation = null, SemanticSymbol? symbol = null,
                IrLiteral? literal = null, bool registerOwner = true)
            {
                IrNode node = new(function, kind, result: result, type: type,
                    origin: origin, symbol: symbol, literal: literal, operation: operation);
                region.AddChild(node);
                bool borrowedLocal = kind == IrKind.Local
                    && declaration.BorrowsParticipantLocal(symbol);
                if (registerOwner && !borrowedLocal && Owned(type) && (kind is IrKind.Local or IrKind.Copy or IrKind.Ref
                    or IrKind.NewArray or IrKind.NewTuple or IrKind.NewStruct or IrKind.EnumValue or IrKind.EnumPayload
                    or IrKind.UnionValue or IrKind.UnionPayload or IrKind.NewObject
                    or IrKind.Call or IrKind.NullHandle or IrKind.WrapNullable or IrKind.UnwrapNullable
                    || kind == IrKind.CallInitializer && result == IrResult.Value))
                {
                    Own(region, node);
                }
                return node;
            }
            void Own(IrNode region, IrNode holder)
            {
                if (!owners.TryGetValue(region, out List<IrNode>? list))
                {
                    list = new();
                    owners.Add(region, list);
                }
                list.Add(holder);
            }
            IrNode Transfer(IrNode region, SyntaxNode origin, IrNode value)
            {
                if (!Owned(value.Type))
                {
                    return value;
                }
                // A scalar Load and its nullable conversions observe without
                // owning the object. Owning boundaries acquire a holder first;
                // moving the borrowed observation would steal someone else's count.
                if (value.IsBorrowedHandleValue())
                {
                    IrNode retained = Add(region, IrKind.Ref, origin, value.Type, IrResult.Value);
                    Input(retained, value);
                    value = retained;
                }
                // Move produces a transient transfer value and empties the source
                // holder. Its designated consumer establishes the next owner; cleanup may intervene.
                IrNode move = Add(region, IrKind.Move, origin, value.Type, IrResult.Value);
                Input(move, value);
                return move;
            }
            void ReleaseBorrowedArguments(IrNode region, SyntaxNode origin,
                SemanticSymbol target, IrNode[] arguments)
            {
                // Borrowing changes the callee contract, not the lifetime of the
                // caller's evaluated argument holders. Keep those through the
                // call, then empty them at the former consuming-call boundary.
                // A direct borrowed value is not registered here and is untouched.
                if (!owners.TryGetValue(region, out List<IrNode>? holders))
                {
                    return;
                }
                for (int index = arguments.Length - 1; index >= 0; index -= 1)
                {
                    SemanticSymbol parameter = target.FunctionScope!.ParameterAt(index);
                    IrNode argument = arguments[index];
                    if (target.BorrowsParticipantParameter(parameter)
                        && holders.Contains(argument))
                    {
                        IrNode release = Add(region, DropKind(argument.Type!), origin);
                        Input(release, argument);
                    }
                }
            }
            void Cleanup(IrNode output, IrNode scope, SyntaxNode origin, int firstOwner = 0)
            {
                if (!owners.TryGetValue(scope, out List<IrNode>? list))
                {
                    return;
                }
                // Preserve reverse declaration order, as in the existing emitter.
                // Empty holders are valid: transfers have already cleared them.
                for (int i = list.Count - 1; i >= firstOwner; i -= 1)
                {
                    IrNode release = Add(output,
                        DropKind(list[i].Type!), origin);
                    Input(release, list[i]);
                }
            }
            void Input(IrNode consumer, IrNode value)
            {
                _ = new IrOperand(consumer, value);
            }
            IrNode Region(IrNode owner, IrRole role, SyntaxNode origin)
            {
                IrNode region = new(function, IrKind.Region, role, origin: origin);
                owner.AddChild(region);
                return region;
            }
            IrNode Unit(IrNode region, SyntaxNode origin)
            {
                return Add(region, IrKind.Constant, origin, Analysis!.ScalarType(ScalarKind.Unit), IrResult.Value);
            }
            // Observable implicit success must not use cleanup-empty aggregate holders.
            // NullHandle preserves the diagnostic layout's nonzero null sentinel.
            IrNode SuccessfulReturn(IrNode region, SyntaxNode origin)
            {
                SemanticType type = declaration.Type!;
                if (SemanticTypes.IsStatus(type))
                {
                    // Layout validation guarantees one field; its private spelling
                    // is not a compiler contract. Keep the actual field identity.
                    var fields = new List<SemanticSymbol>(type.Declaration!.MemberScope!.Fields());
                    SemanticSymbol details = fields[0];
                    IrNode absent = Add(region, IrKind.NullHandle, origin,
                        details.Type, IrResult.Value);
                    IrNode transferred = Transfer(region, origin, absent);
                    IrNode status = Add(region, IrKind.NewStruct, origin,
                        type, IrResult.Value, symbol: type.Declaration);
                    Input(status, transferred);
                    return status;
                }
                IrNode unit = Unit(region, origin);
                if (SemanticTypes.ResultValueType(type) == unit.Type)
                {
                    SemanticSymbol variant = type.Declaration!.MemberScope!.LookupMember("Ok")!;
                    IrNode result = Add(region, IrKind.EnumValue, origin,
                        type, IrResult.Value, symbol: variant);
                    Input(result, unit);
                    return result;
                }
                return unit;
            }
            IrNode Widen(IrNode region, SyntaxNode origin, IrNode value, SemanticType type)
            {
                if (value.Type == type)
                {
                    return value;
                }
                if (SemanticTypes.CanWidenUnion(value.Type!, type))
                {
                    // Source and destination may assign different internal tags.
                    // Test the saved source once per branch and re-inject its exact
                    // payload; never copy tags between canonical union layouts.
                    SemanticType source = value.Type!;
                    IrNode current = region;
                    List<(IrNode Choice, IrNode Otherwise)> joins = new();
                    for (int index = 0; index < source.ComponentCount(); index++)
                    {
                        IrNode selected = current;
                        if (index + 1 < source.ComponentCount())
                        {
                            IrNode test = Add(current, IrKind.UnionIs, origin,
                                Analysis!.ScalarType(ScalarKind.Bool), IrResult.Value,
                                literal: new IrLiteral(index));
                            Input(test, value);
                            IrNode choice = Add(current, IrKind.If, origin, type, IrResult.Value);
                            Input(choice, test);
                            selected = Region(choice, IrRole.Then, origin);
                            IrNode otherwise = Region(choice, IrRole.Else, origin);
                            joins.Add((choice, otherwise));
                            current = otherwise;
                        }
                        SemanticType payloadType = source.ComponentAt(index);
                        IrNode payload = Add(selected, IrKind.UnionPayload, origin,
                            payloadType, IrResult.Value, literal: new IrLiteral(index));
                        Input(payload, value);
                        // Subset widening maps exact identities, not compatible
                        // injection. A destination may contain both T and T?.
                        int targetIndex = SemanticTypes.UnionAlternativeIndex(payloadType, type);
                        IrNode transferredPayload = Transfer(selected, origin, payload);
                        IrNode wrappedPayload = Add(selected, IrKind.UnionValue, origin,
                            type, IrResult.Value, literal: new IrLiteral(targetIndex));
                        Input(wrappedPayload, transferredPayload);
                        End(selected, IrKind.Yield, origin, wrappedPayload, type);
                    }
                    // The innermost else already yields the final payload. Outer
                    // else regions yield their nested decision, from inside out.
                    for (int index = joins.Count - 2; index >= 0; index--)
                    {
                        End(joins[index].Otherwise, IrKind.Yield, origin,
                            joins[index + 1].Choice, type);
                    }
                    return joins[0].Choice;
                }
                int alternative = SemanticTypes.UnionInjectionIndex(value.Type!, type);
                if (alternative >= 0)
                {
                    // Convert the already-evaluated source before installing its
                    // descriptor. Nullable conversion transfers the same owner.
                    SemanticType payloadType = type.ComponentAt(alternative);
                    IrNode convertedPayload = Widen(region, origin, value, payloadType);
                    IrNode payload = Transfer(region, origin, convertedPayload);
                    IrNode wrapped = Add(region, IrKind.UnionValue, origin, type,
                        IrResult.Value, literal: new IrLiteral(alternative));
                    Input(wrapped, payload);
                    return wrapped;
                }
                SemanticSymbol? variant = SemanticTypes.WrappingVariant(value.Type!, type);
                if (variant is not null)
                {
                    // The operand is already evaluated. Injection builds a tagged
                    // value, never a numeric cast or a second source evaluation.
                    // Selection guarantees exactly one field and at most a direct
                    // nullable conversion. Convert before publishing the payload.
                    SemanticType payloadType = value.Type!;
                    foreach (SemanticSymbol field in variant.MemberScope!.Fields())
                    {
                        payloadType = field.Type!;
                    }
                    IrNode convertedPayload = Widen(region, origin, value, payloadType);
                    IrNode payload = Transfer(region, origin, convertedPayload);
                    IrNode wrapped = Add(region, IrKind.EnumValue, origin, type,
                        IrResult.Value, symbol: variant);
                    Input(wrapped, payload);
                    return wrapped;
                }
                if (!SemanticTypes.CanWiden(value.Type!, type))
                {
                    throw new InvalidOperationException("Checked IR widening is invalid.");
                }
                if (type.Kind == SemanticTypeKind.Nullable)
                {
                    bool borrowed = value.IsBorrowedHandleValue();
                    IrNode transferred = borrowed ? value : Transfer(region, origin, value);
                    IrNode wrapped = Add(region, IrKind.WrapNullable, origin, type,
                        IrResult.Value, registerOwner: !borrowed);
                    Input(wrapped, transferred);
                    return wrapped;
                }
                IrNode converted = Add(region, IrKind.Convert, origin, type,
                    IrResult.Value, operation: "widen");
                Input(converted, value);
                return converted;
            }
            void End(IrNode region, IrKind kind, SyntaxNode origin, IrNode value, SemanticType type)
            {
                bool addressReturn = kind == IrKind.Return
                    && function.Kind == IrFunctionKind.FieldInitializer && declaration.IsReference;
                IrNode converted = value;
                if (addressReturn)
                {
                    // The borrow survives only if semantic checking proved it valid
                    // after cleanup. Its referent never becomes an owned return value.
                    if (value.Result != IrResult.Address || value.Type != type)
                    {
                        throw new InvalidOperationException("Reference initializer requires an exact address.");
                    }
                }
                else
                {
                    converted = Widen(region, origin, value, type);
                    converted = Transfer(region, origin, converted);
                }
                // A loop condition's holders survive its yielded boolean and
                // remain live through the selected body. Other yields exit scope.
                if (region.Role != IrRole.Condition || kind == IrKind.Return)
                {
                    Cleanup(region, region, origin);
                }
                if (kind == IrKind.Return)
                {
                    for (IrNode? parent = region.Parent; parent is not null; parent = parent.Parent)
                    {
                        if (parent.Kind == IrKind.Region)
                        {
                            Cleanup(region, parent, origin);
                        }
                        else if (parent.Kind == IrKind.While)
                        {
                            Cleanup(region, parent.ChildAt(0), origin);
                        }
                    }
                }
                IrNode end = Add(region, kind, origin);
                Input(end, converted);
            }
            string Text(SyntaxNode node)
            {
                return node.Source!.SourceText(node.TextOffset, node.TextLength);
            }
            IrNode Storage(SyntaxNode node, IrNode region)
            {
                while (node.Kind == SyntaxKind.Group)
                {
                    node = node.ChildAt(0);
                }
                if (node.Fact?.Symbol is SemanticSymbol global
                    && global.Kind is SymbolKind.Global or SymbolKind.Constant)
                {
                    IrKind storageKind = global.Kind == SymbolKind.Constant
                        ? IrKind.StaticConstant : IrKind.Global;
                    IrNode address = Add(region, storageKind, node, global.Type!, IrResult.Address);
                    global.AddIrSymbol(address);
                    return address;
                }
                if (node.Kind != SyntaxKind.Name || node.Fact?.Symbol is not SemanticSymbol symbol
                    || !storage.TryGetValue(symbol, out IrNode? local))
                {
                    Unsupported(node);
                    throw new InvalidOperationException("Unreachable.");
                }
                return local;
            }
            // Selecting writable storage is not an ordinary array read: copying
            // here would redirect the assignment into a disposable temporary.
            // Each selection executes before the next index or assignment RHS.
            void SelectStorage(SyntaxNode node, IrNode region, IrNode? loop,
                Action<IrNode> done, bool allowComputed = false, List<IrNode>? computedOwners = null)
            {
                work.Push(() =>
                {
                    if (node.Kind == SyntaxKind.Group)
                    {
                        SelectStorage(node.ChildAt(0), region, loop, done, allowComputed, computedOwners);
                    }
                    else if (node.Fact?.Symbol?.Kind is SymbolKind.Global or SymbolKind.Constant)
                    {
                        done(Storage(node, region));
                    }
                    else if (node.Kind == SyntaxKind.Member)
                    {
                        if (node.ChildAt(0).Fact!.Type.Kind == SemanticTypeKind.Tuple
                            || node.ChildAt(0).Fact!.Type.Declaration?.Kind == SymbolKind.Struct)
                        {
                            SelectStorage(node.ChildAt(0), region, loop, receiver =>
                            {
                                bool tuple = node.ChildAt(0).Fact!.Type.Kind == SemanticTypeKind.Tuple;
                                IrLiteral? selector = tuple
                                    ? new IrLiteral(new System.Numerics.BigInteger(int.Parse(Text(node),
                                        System.Globalization.CultureInfo.InvariantCulture)))
                                    : null;
                                IrNode selected = Add(region,
                                    tuple ? IrKind.SelectTuple : IrKind.SelectStruct, node,
                                    node.Fact!.Type, IrResult.Address,
                                    literal: selector, symbol: tuple ? null : node.Fact.Symbol);
                                Input(selected, receiver);
                                done(selected);
                            }, allowComputed, computedOwners);
                            return;
                        }
                        // Snapshot the handle, not a pointer into movable class storage.
                        Receiver(node.ChildAt(0), region, loop, receiver =>
                        {
                            IrNode place = Add(region, IrKind.SelectField, node,
                                node.Fact!.Type, IrResult.Place, symbol: node.Fact.Symbol);
                            Input(place, receiver);
                            done(place);
                        });
                    }
                    else if (node.Kind == SyntaxKind.Index)
                    {
                        if (node.ChildAt(0).Fact!.Type.Kind == SemanticTypeKind.NativePointer)
                        {
                            Expression(node.ChildAt(0), region, loop, container =>
                            {
                                Expression(node.ChildAt(1), region, loop, index =>
                                {
                                    IrNode selected = SelectIndex(node, region, container, index);
                                    if (allowComputed)
                                    {
                                        // A native read is a detached value, not managed storage
                                        // that an ordinary aggregate parameter may borrow directly.
                                        // Materialize before continuing through nested projections.
                                        SemanticType type = node.Fact!.Type;
                                        IrNode value = Add(region, ReadKind(type),
                                            node, type, IrResult.Value);
                                        Input(value, selected);
                                        IrNode owner = Add(region, IrKind.Local, node,
                                            value.Type, IrResult.Address);
                                        Store(owner, value, node, region);
                                        computedOwners?.Add(owner);
                                        selected = owner;
                                    }
                                    done(selected);
                                });
                            });
                        }
                        else
                        {
                            SelectStorage(node.ChildAt(0), region, loop, container =>
                            {
                                Expression(node.ChildAt(1), region, loop, index =>
                                {
                                    done(SelectIndex(node, region, container, index));
                                });
                            }, allowComputed, computedOwners);
                        }
                    }
                    else if (allowComputed && node.Kind != SyntaxKind.Name)
                    {
                        // Metadata may observe computed array values. They retain
                        // their ordinary ownership; writable selection has no fallback.
                        Expression(node, region, loop, value =>
                        {
                            if (computedOwners is not null)
                            {
                                // A projected field borrows from this whole computed owner.
                                IrNode owner = Add(region, IrKind.Local, node, value.Type, IrResult.Address);
                                Store(owner, value, node, region);
                                computedOwners.Add(owner);
                                value = owner;
                            }
                            done(value);
                        });
                    }
                    else
                    {
                        done(Storage(node, region));
                    }
                });
            }
            void Receiver(SyntaxNode node, IrNode region, IrNode? loop, Action<IrNode> done)
            {
                while (node.Kind == SyntaxKind.Group
                    || node.Fact?.Symbol?.Kind == SymbolKind.MemberNamespace)
                {
                    node = node.ChildAt(0);
                }
                if (node.Kind == SyntaxKind.Name)
                {
                    // Field selection snapshots identity without acquiring ownership.
                    // This also permits field access through final-hook borrowed self.
                    IrNode handle = Add(region, IrKind.Load, node, node.Fact!.Type, IrResult.Value);
                    Input(handle, Storage(node, region));
                    done(handle);
                }
                else
                {
                    Expression(node, region, loop, done);
                }
            }
            IrNode SelectIndex(SyntaxNode node, IrNode region, IrNode container, IrNode index)
            {
                // Both operations capture the address now. Only array selection
                // checks initialized length; native validity belongs to trusted code.
                IrKind kind = container.Type!.Kind == SemanticTypeKind.NativePointer
                    ? IrKind.SelectNativeIndex
                    : IrKind.SelectIndex;
                IrNode selected = Add(region, kind, node,
                    node.Fact!.Type, IrResult.Address);
                Input(selected, container);
                Input(selected, index);
                return selected;
            }
            // Convert a captured value through the same library contract for both
            // interpolation and to_string. Borrowed bytes retain their local owner;
            // scalar widening and literal default options do not duplicate formatting policy.
            // Computed arguments keep one owner in the current cleanup scope;
            // existing storage is selected once and never copied for the borrow.
            void BorrowArgument(SyntaxNode argument, IrNode region, IrNode? loop,
                Action<IrNode> done, List<IrNode>? computedOwners = null)
            {
                SyntaxNode selected = argument;
                while (selected.Kind == SyntaxKind.Group)
                {
                    selected = selected.ChildAt(0);
                }
                if (selected.Kind == SyntaxKind.Unary
                    && (Text(selected) == "ref" || Text(selected) == "const"))
                {
                    Expression(argument, region, loop, done);
                    return;
                }
                SelectStorage(argument, region, loop, value =>
                {
                    IrNode address = value;
                    if (value.Result == IrResult.Value)
                    {
                        address = Add(region, IrKind.Local, argument, value.Type, IrResult.Address);
                        Store(address, value, argument, region);
                    }
                    else if (value.Result != IrResult.Address)
                    {
                        address = Add(region, IrKind.AddressOf, argument, value.Type, IrResult.Address);
                        Input(address, value);
                    }
                    done(address);
                }, allowComputed: true, computedOwners: computedOwners);
            }
            IrNode FormatCaptured(IrNode region, SyntaxNode origin, IrNode captured,
                SemanticSymbol formatter, FormattingOptions options, SemanticType resultType)
            {
                bool bytesField = captured.Type!.ArrayDepth > 0;
                bool boolean = captured.Type == Analysis!.ScalarType(ScalarKind.Bool);
                var arguments = new List<IrNode>();
                if (bytesField)
                {
                    // This private owner supplies stable addressable storage.
                    IrNode holder = Add(region, IrKind.Local, origin,
                        captured.Type, IrResult.Address);
                    Store(holder, captured, origin, region);
                    arguments.Add(holder);
                }
                else
                {
                    SemanticType parameterType = formatter.FunctionScope!.ParameterAt(0).Type!;
                    arguments.Add(Widen(region, origin, captured, parameterType));
                }
                void Number(ScalarKind kind, ulong value)
                {
                    arguments.Add(Add(region, IrKind.Constant, origin,
                        Analysis!.ScalarType(kind), IrResult.Value,
                        literal: new IrLiteral(new System.Numerics.BigInteger(value))));
                }
                void Boolean(bool value)
                {
                    arguments.Add(Add(region, IrKind.Constant, origin,
                        Analysis!.ScalarType(ScalarKind.Bool), IrResult.Value,
                        literal: new IrLiteral(value)));
                }
                if (!bytesField && !boolean)
                {
                    ulong radix = options.Presentation switch
                    {
                        'x' or 'X' => 16,
                        'o' => 8,
                        'b' => 2,
                        _ => 10
                    };
                    Number(ScalarKind.U64, radix);
                    Boolean(options.Presentation == 'X');
                    Number(ScalarKind.U8, options.Sign);
                }
                Number(ScalarKind.U32, options.Width ?? 0);
                Boolean(options.Alignment == '<'
                    || (options.Alignment == '\0' && (bytesField || boolean)));
                if (!bytesField && !boolean)
                {
                    Boolean(options.ZeroPadding);
                }
                IrNode converted = Add(region, IrKind.Call, origin,
                    resultType, IrResult.Value, symbol: formatter);
                foreach (IrNode argument in arguments)
                {
                    Input(converted, argument);
                }
                return converted;
            }

            void Expression(SyntaxNode node, IrNode region, IrNode? loop, Action<IrNode> done)
            {
                work.Push(() =>
                {
                    SemanticFact fact = node.Fact!;
                    if (node.Kind is SyntaxKind.Name or SyntaxKind.Member
                        && fact.Symbol?.Kind == SymbolKind.Variant)
                    {
                        // The checker admits this spelling only for zero payloads.
                        // Keep the ordinary enum result ownership and cleanup path.
                        done(Add(region, IrKind.EnumValue, node, fact.Type,
                            IrResult.Value, symbol: fact.Symbol));
                        return;
                    }
                    // Computed floating facts support static cast diagnostics.
                    // Only source literals take this shortcut: preserve runtime
                    // operations and their target-width rounding for expressions.
                    if (node.Kind == SyntaxKind.Float && fact.FloatingConstant is not null)
                    {
                        done(Add(region, IrKind.Constant, node, fact.Type, IrResult.Value,
                            literal: new IrLiteral(fact.FloatingConstant.Value)));
                        return;
                    }
                    if (fact.IntegerConstant is not null)
                    {
                        done(Add(region, IrKind.Constant, node, fact.Type, IrResult.Value,
                            literal: new IrLiteral(fact.IntegerConstant.Value)));
                        return;
                    }
                    switch (node.Kind)
                    {
                        case SyntaxKind.Unit:
                            done(Unit(region, node));
                            return;
                        case SyntaxKind.Postfix when Text(node) == "?":
                            Expression(node.ChildAt(0), region, loop, operand =>
                            {
                                SemanticType operandType = operand.Type!;
                                SemanticType? payloadType = SemanticTypes.ResultValueType(operandType);
                                SemanticType boolean = Analysis!.ScalarType(ScalarKind.Bool);
                                IrNode success;
                                SemanticSymbol? okVariant = null;
                                SemanticSymbol? errorVariant = null;
                                if (payloadType is not null)
                                {
                                    okVariant = operandType.Declaration!.MemberScope!.LookupMember("Ok")!;
                                    errorVariant = operandType.Declaration.MemberScope.LookupMember("Err")!;
                                    success = Add(region, IrKind.EnumIs, node, boolean,
                                        IrResult.Value, symbol: okVariant);
                                    Input(success, operand);
                                }
                                else
                                {
                                    // Status success is a local nullable-handle test. Do not
                                    // call the by-value library helper or dereference details.
                                    var fields = new List<SemanticSymbol>(
                                        operandType.Declaration!.MemberScope!.Fields());
                                    SemanticSymbol details = fields[0];
                                    IrNode selected = Add(region, IrKind.SelectStruct, node,
                                        details.Type, IrResult.Address, symbol: details);
                                    Input(selected, operand);
                                    IrNode handle = Add(region, IrKind.Load, node,
                                        details.Type, IrResult.Value);
                                    Input(handle, selected);
                                    IrNode absent = Add(region, IrKind.NullHandle, node,
                                        details.Type, IrResult.Value);
                                    success = Add(region, IrKind.Binary, node, boolean,
                                        IrResult.Value, operation: "==");
                                    Input(success, handle);
                                    Input(success, absent);
                                }
                                IrNode choice = Add(region, IrKind.If, node, fact.Type, IrResult.Value);
                                Input(choice, success);
                                IrNode yes = Region(choice, IrRole.Then, node);
                                IrNode no = Region(choice, IrRole.Else, node);
                                IrNode value;
                                IrNode error;
                                if (payloadType is not null)
                                {
                                    // Each validated variant has one payload; private field names may vary.
                                    var valueFields = new List<SemanticSymbol>(okVariant!.MemberScope!.Fields());
                                    SemanticSymbol valueField = valueFields[0];
                                    value = Add(yes, IrKind.EnumPayload, node, payloadType,
                                        IrResult.Value, symbol: valueField);
                                    Input(value, operand);
                                    var errorFields = new List<SemanticSymbol>(errorVariant!.MemberScope!.Fields());
                                    SemanticSymbol errorField = errorFields[0];
                                    error = Add(no, IrKind.EnumPayload, node, errorField.Type,
                                        IrResult.Value, symbol: errorField);
                                    Input(error, operand);
                                }
                                else
                                {
                                    value = Unit(yes, node);
                                    error = Add(no, ReadKind(operandType), node,
                                        operandType, IrResult.Value);
                                    Input(error, operand);
                                }
                                SemanticType resultType = declaration.Type!;
                                if (SemanticTypes.ResultValueType(resultType) is not null)
                                {
                                    SemanticSymbol variant = resultType.Declaration!.MemberScope!
                                        .LookupMember("Err")!;
                                    IrNode transferredError = Transfer(no, node, error);
                                    IrNode wrapped = Add(no, IrKind.EnumValue, node,
                                        resultType, IrResult.Value, symbol: variant);
                                    Input(wrapped, transferredError);
                                    error = wrapped;
                                }
                                End(no, IrKind.Return, node, error, resultType);
                                End(yes, IrKind.Yield, node, value, fact.Type);
                                if (Owned(fact.Type))
                                {
                                    Own(region, choice);
                                }
                                done(choice);
                            });
                            return;
                        case SyntaxKind.Postfix when Text(node) == "!":
                            Expression(node.ChildAt(0), region, loop, nullable =>
                            {
                                bool borrowed = nullable.IsBorrowedHandleValue();
                                IrNode transferred = borrowed ? nullable : Transfer(region, node, nullable);
                                IrNode unwrapped = Add(region, IrKind.UnwrapNullable,
                                    node, fact.Type, IrResult.Value, registerOwner: !borrowed);
                                Input(unwrapped, transferred);
                                done(unwrapped);
                            });
                            return;
                        case SyntaxKind.Literal:
                            if (Text(node) == "null")
                            {
                                IrKind nullKind = fact.Type.Kind == SemanticTypeKind.NativePointer
                                    ? IrKind.NullPointer
                                    : IrKind.NullHandle;
                                done(Add(region, nullKind, node, fact.Type, IrResult.Value));
                                return;
                            }
                            if (fact.Type.ArrayDepth > 0)
                            {
                                Unsupported(node);
                            }
                            done(Add(region, IrKind.Constant, node, fact.Type, IrResult.Value,
                                literal: new IrLiteral(Text(node) == "true")));
                            return;
                        case SyntaxKind.InterpolatedString:
                        {
                            // Keep all field snapshots owned before converting any field.
                            // A later ? therefore uses the ordinary return cleanup frontier.
                            var captures = new Dictionary<SyntaxNode, IrNode>();
                            int fieldIndex = 0;
                            void CaptureNext()
                            {
                                while (fieldIndex < node.ChildCount()
                                    && node.ChildAt(fieldIndex).Kind == SyntaxKind.StringText)
                                {
                                    fieldIndex++;
                                }
                                if (fieldIndex < node.ChildCount())
                                {
                                    SyntaxNode field = node.ChildAt(fieldIndex++);
                                    Expression(field.ChildAt(0), region, loop, captured =>
                                    {
                                        captures.Add(field, captured);
                                        work.Push(CaptureNext);
                                    });
                                    return;
                                }
                                var pieces = new List<IrNode>();
                                for (int partIndex = 0; partIndex < node.ChildCount(); partIndex++)
                                {
                                    SyntaxNode part = node.ChildAt(partIndex);
                                    if (part.Kind == SyntaxKind.StringText)
                                    {
                                        byte[] segmentBytes = part.Source!.LiteralBytes(
                                            part.TextOffset, part.TextLength).ToArray();
                                        IrNode textPart = Add(region, IrKind.NewArray, part,
                                            fact.Type, IrResult.Value, literal: new IrLiteral(segmentBytes));
                                        pieces.Add(textPart);
                                        continue;
                                    }
                                    SemanticFact fieldFact = part.Fact!;
                                    FormattingOptions options = fieldFact.Formatting!.Value;
                                    SemanticSymbol formatter = fieldFact.Symbol!;
                                    IrNode captured = captures[part];
                                    pieces.Add(FormatCaptured(region, part, captured,
                                        formatter, options, fact.Type!));
                                }
                                // Operands must execute before their consuming operation.
                                var transferredPieces = new List<IrNode>();
                                foreach (IrNode piece in pieces)
                                {
                                    transferredPieces.Add(Transfer(region, node, piece));
                                }
                                IrNode parts = Add(region, IrKind.NewArray, node,
                                    SemanticTypes.ArrayOf(fact.Type!), IrResult.Value);
                                foreach (IrNode piece in transferredPieces)
                                {
                                    Input(parts, piece);
                                }
                                // Keep the pieces owned by this scope while the joiner borrows them.
                                IrNode partsStorage = Add(region, IrKind.Local, node,
                                    parts.Type, IrResult.Address);
                                Store(partsStorage, parts, node, region);
                                IrNode joined = Add(region, IrKind.Call, node,
                                    fact.Type, IrResult.Value, symbol: fact.Symbol);
                                Input(joined, partsStorage);
                                done(joined);
                            }
                            work.Push(CaptureNext);
                            return;
                        }
                        case SyntaxKind.String:
                            // The source already owns decoded bytes. Keep an immutable
                            // payload in IR, but allocate a fresh owning value whenever
                            // this operation executes (including on loop backedges).
                            byte[] bytes = node.Source!.LiteralBytes(
                                node.TextOffset, node.TextLength).ToArray();
                            done(Add(region, IrKind.NewArray, node, fact.Type,
                                IrResult.Value, literal: new IrLiteral(bytes)));
                            return;
                        case SyntaxKind.Member when fact.Symbol?.Kind is SymbolKind.Global or SymbolKind.Constant:
                        case SyntaxKind.Name:
                            // Participant values and aliases to their borrowed
                            // storage observe without acquiring ownership. Follow
                            // the actual address chain, not the local's spelling.
                            // Transfer retains at a later owning boundary.
                            IrNode namedStorage = Storage(node, region);
                            IrKind read = declaration.BorrowsParticipantParameter(fact.Symbol)
                                || namedStorage.IsManagedHandleStorage()
                                ? IrKind.Load : ReadKind(fact.Type);
                            IrNode load = Add(region, read,
                                node, fact.Type, IrResult.Value);
                            Input(load, namedStorage);
                            done(load);
                            return;
                        case SyntaxKind.Member:
                            if (fact.Type.Kind == SemanticTypeKind.Scalar
                                && fact.Type.ArrayDepth == 0
                                            && (node.ChildAt(0).Fact!.Type.Kind == SemanticTypeKind.Tuple
                                    || node.ChildAt(0).Fact!.Type.Declaration?.Kind == SymbolKind.Struct))
                            {
                                // Select inline storage rather than copying unrelated
                                // aggregate fields. Computed receivers stay owned until
                                // the selected scalar has been read.
                                SelectStorage(node, region, loop, selected =>
                                {
                                    IrNode value = Add(region, ReadKind(fact.Type),
                                        node, fact.Type, IrResult.Value);
                                    Input(value, selected);
                                    done(value);
                                }, allowComputed: true);
                                return;
                            }
                            if (fact.Symbol?.Kind == SymbolKind.MemberNamespace)
                            {
                                // Namespace placement has no runtime representation.
                                Expression(node.ChildAt(0), region, loop, done);
                                return;
                            }
                            if (node.ChildAt(0).Fact!.Type.Kind == SemanticTypeKind.Tuple
                                || node.ChildAt(0).Fact!.Type.Declaration?.Kind == SymbolKind.Struct)
                            {
                                // Read from one evaluated receiver snapshot. Writable
                                // component selection has a separate storage path.
                                Expression(node.ChildAt(0), region, loop, receiver =>
                                {
                                    bool tuple = node.ChildAt(0).Fact!.Type.Kind == SemanticTypeKind.Tuple;
                                    IrLiteral? selector = tuple
                                        ? new IrLiteral(new System.Numerics.BigInteger(int.Parse(Text(node),
                                            System.Globalization.CultureInfo.InvariantCulture)))
                                        : null;
                                    IrNode selected = Add(region,
                                        tuple ? IrKind.SelectTuple : IrKind.SelectStruct, node,
                                        fact.Type, IrResult.Address,
                                        literal: selector, symbol: tuple ? null : fact.Symbol);
                                    Input(selected, receiver);
                                    IrNode value = Add(region, ReadKind(fact.Type), node, fact.Type, IrResult.Value);
                                    Input(value, selected);
                                    done(value);
                                });
                                return;
                            }
                            SelectStorage(node, region, loop, selected =>
                            {
                                // Only this relationship's participant fields are
                                // borrowed here. Application reads and unrelated
                                // counted types still acquire ordinary owners.
                                SemanticSymbol? field = selected.Symbol;
                                bool borrowed = field?.IsManagedHandle() == true
                                    && field.ParticipantView is ParticipantBinding participant
                                    && participant.Instantiation == declaration.ContributingParticipant?.Instantiation
                                    && participant.AcceptsViewType(fact.Type);
                                IrKind read = borrowed ? IrKind.Load : ReadKind(fact.Type);
                                IrNode value = Add(region, read,
                                    node, fact.Type, IrResult.Value);
                                Input(value, selected);
                                done(value);
                            });
                            return;
                        case SyntaxKind.Index:
                            if (fact.Type.Kind == SemanticTypeKind.Scalar
                                && fact.Type.ArrayDepth == 0
                                && node.ChildAt(0).Fact!.Type.Kind != SemanticTypeKind.NativePointer)
                            {
                                // Reading one scalar needs the selected storage, not an
                                // independently owned snapshot of the entire container.
                                SelectStorage(node, region, loop, selected =>
                                {
                                    IrNode value = Add(region, ReadKind(fact.Type),
                                        node, fact.Type, IrResult.Value);
                                    Input(value, selected);
                                    done(value);
                                }, allowComputed: true);
                                return;
                            }
                            Expression(node.ChildAt(0), region, loop, container =>
                            {
                                Expression(node.ChildAt(1), region, loop, index =>
                                {
                                    IrNode selected = SelectIndex(node, region, container, index);
                                    IrNode value = Add(region,
                                        ReadKind(fact.Type),
                                        node, fact.Type, IrResult.Value);
                                    Input(value, selected);
                                    done(value);
                                });
                            });
                            return;
                        case SyntaxKind.Group:
                            Expression(node.ChildAt(0), region, loop, done);
                            return;
                        case SyntaxKind.VariantTest:
                            // Inspect only the tag of the once-evaluated subject.
                            // Its normal owning region retains responsibility for cleanup.
                            Expression(node.ChildAt(0), region, loop, subject =>
                            {
                                IrNode test = Add(region, IrKind.EnumIs, node, fact.Type,
                                    IrResult.Value, symbol: fact.Symbol);
                                Input(test, subject);
                                done(test);
                            });
                            return;
                        case SyntaxKind.MatchType:
                            SelectedBlock(node, region, loop, done);
                            return;
                        case SyntaxKind.Match:
                            Expression(node.ChildAt(0), region, loop, scrutinee =>
                            {
                                SemanticType boolean = Analysis!.ScalarType(ScalarKind.Bool);
                                void Arm(int armIndex, IrNode destination, Action<IrNode> finished)
                                {
                                    SyntaxNode arm = node.ChildAt(armIndex);
                                    SyntaxNode body = arm.ChildAt(arm.ChildCount() - 1);
                                    List<IrNode> bindings = new();
                                    SyntaxNode first = node.ChildAt(armIndex).ChildAt(0).ChildAt(0);
                                    void DeclareBinding(SyntaxNode binding)
                                    {
                                        if (binding.Fact?.Symbol?.Kind == SymbolKind.Variant)
                                        {
                                            if (binding.ChildCount() == 2)
                                            {
                                                SyntaxNode arguments = binding.ChildAt(1);
                                                for (int index = 0; index < arguments.ChildCount(); index += 1)
                                                {
                                                    DeclareBinding(arguments.ChildAt(index));
                                                }
                                            }
                                            return;
                                        }
                                        if (binding.Kind is SyntaxKind.Wildcard or SyntaxKind.PatternLiteral or SyntaxKind.PatternNegative)
                                        {
                                            return;
                                        }
                                        if (binding.Kind == SyntaxKind.PatternTuple)
                                        {
                                            for (int index = 0; index < binding.ChildCount(); index += 1)
                                            {
                                                DeclareBinding(binding.ChildAt(index));
                                            }
                                            return;
                                        }
                                        SemanticSymbol symbol = binding.Fact!.Symbol!;
                                        IrNode holder = Add(destination, IrKind.Local, binding,
                                            symbol.Type, IrResult.Address, symbol: symbol,
                                            registerOwner: false);
                                        storage.Add(symbol, holder);
                                        bindings.Add(holder);
                                    }
                                    if (first.Kind is SyntaxKind.PatternTuple or SyntaxKind.PatternTyped
                                        || first.Fact?.Symbol?.Kind == SymbolKind.Local)
                                    {
                                        DeclareBinding(first);
                                    }
                                    else if (first.ChildCount() == 2)
                                    {
                                        for (int index = 0; index < first.ChildAt(1).ChildCount(); index += 1)
                                        {
                                            DeclareBinding(first.ChildAt(1).ChildAt(index));
                                        }
                                    }
                                    void OwnBindings(IrNode owner)
                                    {
                                        foreach (IrNode holder in bindings)
                                        {
                                            if (Owned(holder.Type!))
                                            {
                                                Own(owner, holder);
                                            }
                                        }
                                    }
                                    // Short-circuit alternatives before evaluating the guard.
                                    // Each extraction uses its own variant fields, but writes
                                    // the same arm locals. A false guard never retries a pattern.
                                    void Select(int index, IrNode output, Action<IrNode> selected)
                                    {
                                        SyntaxNode pattern = node.ChildAt(armIndex).ChildAt(0).ChildAt(index);
                                        if (pattern.Kind == SyntaxKind.Wildcard)
                                        {
                                            selected(Add(output, IrKind.Constant, pattern, boolean,
                                                IrResult.Value, literal: new IrLiteral(true)));
                                            return;
                                        }
                                        // Test selective leaves before installing any owning
                                        // bindings. Failed alternatives leave shared holders empty.
                                        void TestLeaves(SyntaxNode part, IrNode value, IrNode output,
                                            List<IrNode> tests)
                                        {
                                            if (part.Kind == SyntaxKind.PatternTyped)
                                            {
                                                // Selection reads only the tag. Copy the payload later,
                                                // after all structural tests for this alternative succeed.
                                                IrNode subject = value;
                                                if (value.Result == IrResult.Address)
                                                {
                                                    subject = Add(output, IrKind.Load, part, value.Type, IrResult.Value);
                                                    Input(subject, value);
                                                }
                                                int alternative = SemanticTypes.UnionAlternativeIndex(part.Fact!.Type, subject.Type!);
                                                IrNode tag = Add(output, IrKind.UnionIs, part, boolean,
                                                    IrResult.Value, literal: new IrLiteral(alternative));
                                                Input(tag, subject);
                                                tests.Add(tag);
                                                return;
                                            }
                                            if (part.Fact?.Symbol?.Kind == SymbolKind.Variant)
                                            {
                                                // Every nested payload read is dominated by its own
                                                // tag check. Temporary copies die before this test
                                                // yields; successful leaf bindings are copied later.
                                                IrNode subject = value;
                                                if (value.Result == IrResult.Address)
                                                {
                                                    subject = Add(output, IrKind.Load, part, value.Type, IrResult.Value);
                                                    Input(subject, value);
                                                }
                                                IrNode tag = Add(output, IrKind.EnumIs, part, boolean,
                                                    IrResult.Value, symbol: part.Fact.Symbol);
                                                Input(tag, subject);
                                                IrNode choice = Add(output, IrKind.If, part, boolean, IrResult.Value);
                                                Input(choice, tag);
                                                IrNode yes = Region(choice, IrRole.Then, part);
                                                IrNode no = Region(choice, IrRole.Else, part);
                                                IrNode rejected = Add(no, IrKind.Constant, part, boolean,
                                                    IrResult.Value, literal: new IrLiteral(false));
                                                End(no, IrKind.Yield, part, rejected, boolean);
                                                List<IrNode> nestedTests = new();
                                                List<SemanticSymbol> fields = new(part.Fact.Symbol.MemberScope!.Fields());
                                                for (int index = 0; index < fields.Count; index += 1)
                                                {
                                                    SyntaxNode child = part.ChildAt(1).ChildAt(index);
                                                    if (child.Kind is SyntaxKind.Wildcard
                                                        || child.Fact?.Symbol?.Kind == SymbolKind.Local)
                                                    {
                                                        continue;
                                                    }
                                                    IrNode payload = Add(yes, IrKind.EnumPayload, child,
                                                        fields[index].Type, IrResult.Value, symbol: fields[index]);
                                                    Input(payload, subject);
                                                    TestLeaves(child, payload, yes, nestedTests);
                                                }
                                                IrNode All(int index, IrNode region)
                                                {
                                                    if (index == nestedTests.Count)
                                                    {
                                                        return Add(region, IrKind.Constant, part, boolean,
                                                            IrResult.Value, literal: new IrLiteral(true));
                                                    }
                                                    IrNode both = Add(region, IrKind.If, part, boolean, IrResult.Value);
                                                    Input(both, nestedTests[index]);
                                                    IrNode next = Region(both, IrRole.Then, part);
                                                    IrNode failed = Region(both, IrRole.Else, part);
                                                    IrNode rest = All(index + 1, next);
                                                    End(next, IrKind.Yield, part, rest, boolean);
                                                    IrNode negative = Add(failed, IrKind.Constant, part, boolean,
                                                        IrResult.Value, literal: new IrLiteral(false));
                                                    End(failed, IrKind.Yield, part, negative, boolean);
                                                    return both;
                                                }
                                                IrNode result = All(0, yes);
                                                Cleanup(yes, yes, part);
                                                End(yes, IrKind.Yield, part, result, boolean);
                                                tests.Add(choice);
                                                return;
                                            }
                                            if (part.Kind is SyntaxKind.PatternLiteral or SyntaxKind.PatternNegative)
                                            {
                                                SemanticType literalType = part.Fact!.Type;
                                                if (value.Result == IrResult.Address)
                                                {
                                                    IrNode loaded = Add(output, IrKind.Load, part, literalType, IrResult.Value);
                                                    Input(loaded, value);
                                                    value = loaded;
                                                }
                                                // Compare decoded content without allocating a literal array. The
                                                // length branch dominates every byte read, including in unsafe code.
                                                if (Text(part).StartsWith("\"", StringComparison.Ordinal))
                                                {
                                                    byte[] bytes = part.Source!.LiteralBytes(part.TextOffset, part.TextLength).ToArray();
                                                    SemanticType sizeType = Analysis!.ScalarType(ScalarKind.U64);
                                                    SemanticType byteType = Analysis!.ScalarType(ScalarKind.U8);
                                                    IrNode length = Add(output, IrKind.ArrayLength, part, sizeType, IrResult.Value);
                                                    Input(length, value);
                                                    IrNode wanted = Add(output, IrKind.Constant, part, sizeType, IrResult.Value,
                                                        literal: new IrLiteral(new System.Numerics.BigInteger(bytes.Length)));
                                                    IrNode sameLength = Add(output, IrKind.Binary, part, boolean, IrResult.Value, operation: "==");
                                                    Input(sameLength, length);
                                                    Input(sameLength, wanted);
                                                    IrNode choice = Add(output, IrKind.If, part, boolean, IrResult.Value);
                                                    Input(choice, sameLength);
                                                    IrNode yes = Region(choice, IrRole.Then, part);
                                                    IrNode no = Region(choice, IrRole.Else, part);
                                                    IrNode rejected = Add(no, IrKind.Constant, part, boolean, IrResult.Value,
                                                        literal: new IrLiteral(false));
                                                    End(no, IrKind.Yield, part, rejected, boolean);
                                                    IrNode allBytesEqual = Add(yes, IrKind.Constant, part, boolean, IrResult.Value,
                                                        literal: new IrLiteral(true));
                                                    for (int index = 0; index < bytes.Length; index += 1)
                                                    {
                                                        IrNode offset = Add(yes, IrKind.Constant, part, sizeType, IrResult.Value,
                                                            literal: new IrLiteral(new System.Numerics.BigInteger(index)));
                                                        IrNode address = Add(yes, IrKind.SelectIndex, part, byteType, IrResult.Address);
                                                        Input(address, value);
                                                        Input(address, offset);
                                                        IrNode actual = Add(yes, IrKind.Load, part, byteType, IrResult.Value);
                                                        Input(actual, address);
                                                        IrNode expectedByte = Add(yes, IrKind.Constant, part, byteType, IrResult.Value,
                                                            literal: new IrLiteral(new System.Numerics.BigInteger(bytes[index])));
                                                        IrNode byteEqual = Add(yes, IrKind.Binary, part, boolean, IrResult.Value, operation: "==");
                                                        Input(byteEqual, actual);
                                                        Input(byteEqual, expectedByte);
                                                        IrNode combined = Add(yes, IrKind.If, part, boolean, IrResult.Value);
                                                        Input(combined, allBytesEqual);
                                                        IrNode matched = Region(combined, IrRole.Then, part);
                                                        IrNode mismatched = Region(combined, IrRole.Else, part);
                                                        End(matched, IrKind.Yield, part, byteEqual, boolean);
                                                        IrNode unequal = Add(mismatched, IrKind.Constant, part, boolean,
                                                            IrResult.Value, literal: new IrLiteral(false));
                                                        End(mismatched, IrKind.Yield, part, unequal, boolean);
                                                        allBytesEqual = combined;
                                                    }
                                                    End(yes, IrKind.Yield, part, allBytesEqual, boolean);
                                                    tests.Add(choice);
                                                    return;
                                                }
                                                IrNode expected;
                                                if (Text(part) == "null")
                                                {
                                                    // Use the normal typed null handle so each C layout
                                                    // supplies its own null representation.
                                                    expected = Add(output, IrKind.NullHandle, part,
                                                        literalType, IrResult.Value);
                                                }
                                                else
                                                {
                                                    IrLiteral literal = part.Fact!.IntegerConstant is { } integer
                                                        ? new IrLiteral(integer)
                                                        : new IrLiteral(Text(part) == "true");
                                                    expected = Add(output, IrKind.Constant, part, literalType,
                                                        IrResult.Value, literal: literal);
                                                }
                                                IrNode equal = Add(output, IrKind.Binary, part, boolean,
                                                    IrResult.Value, operation: "==");
                                                Input(equal, value);
                                                Input(equal, expected);
                                                tests.Add(equal);
                                            }
                                            else if (part.Kind == SyntaxKind.PatternTuple)
                                            {
                                                for (int index = 0; index < part.ChildCount(); index += 1)
                                                {
                                                    SyntaxNode child = part.ChildAt(index);
                                                    if (child.Kind is not (SyntaxKind.PatternTuple or SyntaxKind.PatternLiteral or SyntaxKind.PatternNegative or SyntaxKind.PatternTyped)
                                                        && child.Fact?.Symbol?.Kind != SymbolKind.Variant)
                                                    {
                                                        continue;
                                                    }
                                                    IrNode address = TupleAddress(output, child, value, index);
                                                    TestLeaves(child, address, output, tests);
                                                }
                                            }
                                        }
                                        void Payload(IrNode output, Action<IrNode> selected)
                                        {
                                            // Tuple selection can share an enclosing region. Only
                                            // release owners introduced by this selection itself.
                                            int firstTemporary = owners.TryGetValue(output, out List<IrNode>? priorOwners)
                                                ? priorOwners.Count : 0;
                                            List<IrNode> tests = new();
                                            if (pattern.Kind is SyntaxKind.PatternTuple or SyntaxKind.PatternLiteral or SyntaxKind.PatternNegative
                                                || pattern.Kind == SyntaxKind.PatternTyped)
                                            {
                                                TestLeaves(pattern, scrutinee, output, tests);
                                            }
                                            else if (pattern.Kind != SyntaxKind.PatternTyped && pattern.ChildCount() == 2)
                                            {
                                                List<SemanticSymbol> fields = new(pattern.Fact!.Symbol!.MemberScope!.Fields());
                                                SyntaxNode arguments = pattern.ChildAt(1);
                                                for (int index = 0; index < arguments.ChildCount(); index += 1)
                                                {
                                                    SyntaxNode part = arguments.ChildAt(index);
                                                    if (part.Kind is not (SyntaxKind.PatternLiteral or SyntaxKind.PatternNegative or SyntaxKind.PatternTuple)
                                                        && part.Kind != SyntaxKind.PatternTyped
                                                        && part.Fact?.Symbol?.Kind != SymbolKind.Variant)
                                                    {
                                                        continue;
                                                    }
                                                    IrNode value = Add(output, IrKind.EnumPayload, part,
                                                        fields[index].Type, IrResult.Value, symbol: fields[index]);
                                                    Input(value, scrutinee);
                                                    TestLeaves(part, value, output, tests);
                                                }
                                            }
                                            void BindSelected(IrNode target)
                                            {
                                                CopyPatternBinding(pattern, scrutinee, target, existingStorage: true);
                                            }
                                            void Accept(IrNode target, Action<IrNode> finish)
                                            {
                                                int firstCopy = owners.TryGetValue(target, out List<IrNode>? priorCopies)
                                                    ? priorCopies.Count : 0;
                                                BindSelected(target);
                                                Cleanup(target, target, pattern, firstCopy);
                                                IrNode accepted = Add(target, IrKind.Constant, pattern, boolean,
                                                    IrResult.Value, literal: new IrLiteral(true));
                                                finish(accepted);
                                            }
                                            void Test(int index, IrNode target, Action<IrNode> finish)
                                            {
                                                if (index == tests.Count)
                                                {
                                                    Accept(target, finish);
                                                    return;
                                                }
                                                IrNode choice = Add(target, IrKind.If, pattern, boolean, IrResult.Value);
                                                Input(choice, tests[index]);
                                                IrNode yes = Region(choice, IrRole.Then, pattern);
                                                IrNode no = Region(choice, IrRole.Else, pattern);
                                                IrNode rejected = Add(no, IrKind.Constant, pattern, boolean,
                                                    IrResult.Value, literal: new IrLiteral(false));
                                                End(no, IrKind.Yield, pattern, rejected, boolean);
                                                work.Push(() => finish(choice));
                                                Test(index + 1, yes,
                                                    value => End(yes, IrKind.Yield, pattern, value, boolean));
                                            }
                                            Test(0, output, value =>
                                            {
                                                Cleanup(output, output, pattern, firstTemporary);
                                                selected(value);
                                            });
                                        }
                                        // Select one alternative structurally. Its guard is evaluated
                                        // only after this chain succeeds, never once per alternative.
                                        void Next(IrNode matched)
                                        {
                                            IrNode choice = Add(output, IrKind.If, pattern, boolean, IrResult.Value);
                                            Input(choice, matched);
                                            IrNode yes = Region(choice, IrRole.Then, pattern);
                                            IrNode no = Region(choice, IrRole.Else, pattern);
                                            IrNode accepted = Add(yes, IrKind.Constant, pattern, boolean,
                                                IrResult.Value, literal: new IrLiteral(true));
                                            End(yes, IrKind.Yield, pattern, accepted, boolean);
                                            work.Push(() => selected(choice));
                                            if (index + 1 < node.ChildAt(armIndex).ChildAt(0).ChildCount())
                                            {
                                                Select(index + 1, no,
                                                    value => End(no, IrKind.Yield, pattern, value, boolean));
                                            }
                                            else
                                            {
                                                IrNode rejected = Add(no, IrKind.Constant, pattern, boolean,
                                                    IrResult.Value, literal: new IrLiteral(false));
                                                End(no, IrKind.Yield, pattern, rejected, boolean);
                                            }
                                        }
                                        if (pattern.Kind is SyntaxKind.PatternTuple or SyntaxKind.PatternLiteral or SyntaxKind.PatternNegative
                                            || pattern.Kind == SyntaxKind.PatternName
                                            && pattern.Fact?.Symbol?.Kind == SymbolKind.Local)
                                        {
                                            Payload(output, Next);
                                            return;
                                        }
                                        IrNode tag;
                                        if (pattern.Kind == SyntaxKind.PatternTyped)
                                        {
                                            int alternative = SemanticTypes.UnionAlternativeIndex(pattern.Fact!.Type, scrutinee.Type!);
                                            tag = Add(output, IrKind.UnionIs, pattern, boolean,
                                                IrResult.Value, literal: new IrLiteral(alternative));
                                        }
                                        else
                                        {
                                            tag = Add(output, IrKind.EnumIs, pattern, boolean,
                                                IrResult.Value, symbol: pattern.Fact!.Symbol);
                                        }
                                        Input(tag, scrutinee);
                                        IrNode tagChoice = Add(output, IrKind.If, pattern, boolean, IrResult.Value);
                                        Input(tagChoice, tag);
                                        IrNode matching = Region(tagChoice, IrRole.Then, pattern);
                                        IrNode different = Region(tagChoice, IrRole.Else, pattern);
                                        IrNode mismatch = Add(different, IrKind.Constant, pattern, boolean,
                                            IrResult.Value, literal: new IrLiteral(false));
                                        End(different, IrKind.Yield, pattern, mismatch, boolean);
                                        work.Push(() => Next(tagChoice));
                                        Payload(matching,
                                            value => End(matching, IrKind.Yield, pattern, value, boolean));
                                    }
                                    void Choose(IrNode accepted)
                                    {

                                        if (armIndex == (node.ChildCount() - 1))
                                        {
                                            // Exhaustiveness proves this final arm is selected.
                                            // Selection must still run to initialize its bindings.
                                            SelectedBlock(node, destination, loop, finished,
                                                selectedBlock: body, selectedHolders: bindings);
                                            return;
                                        }
                                        IrNode choice = Add(destination, IrKind.If, node, fact.Type, IrResult.Value);
                                        Input(choice, accepted);
                                        IrNode yes = Region(choice, IrRole.Then, body);
                                        IrNode no = Region(choice, IrRole.Else, node);
                                        OwnBindings(yes);
                                        OwnBindings(no);
                                        Cleanup(no, no, arm);
                                        work.Push(() =>
                                        {
                                            if (Owned(fact.Type))
                                            {
                                                Own(destination, choice);
                                            }
                                            finished(choice);
                                        });
                                        work.Push(() => Arm(armIndex + 1, no,
                                            value => End(no, IrKind.Yield, node, value, fact.Type)));
                                        Block(body, yes, loop, IrKind.Yield, fact.Type);
                                    }
                                    Select(0, destination, matched =>
                                    {
                                        if ((node.ChildAt(armIndex).ChildCount() == 3 ? node.ChildAt(armIndex).ChildAt(1).ChildAt(0) : null) is not SyntaxNode guard)
                                        {
                                            Choose(matched);
                                            return;
                                        }
                                        IrNode decision = Add(destination, IrKind.If, guard, boolean, IrResult.Value);
                                        Input(decision, matched);
                                        IrNode yes = Region(decision, IrRole.Then, guard);
                                        IrNode no = Region(decision, IrRole.Else, guard);
                                        IrNode rejected = Add(no, IrKind.Constant, guard, boolean,
                                            IrResult.Value, literal: new IrLiteral(false));
                                        End(no, IrKind.Yield, guard, rejected, boolean);
                                        work.Push(() => Choose(decision));
                                        Expression(guard, yes, loop, value => End(yes, IrKind.Yield, guard, value, boolean));
                                    });
                                }
                                Arm(1, region, done);
                            });
                            return;
                        case SyntaxKind.If:
                            Expression(node.ChildAt(0), region, loop, condition =>
                            {
                                IrNode choice = Add(region, IrKind.If, node, fact.Type, IrResult.Value);
                                Input(choice, condition);
                                IrNode yes = Region(choice, IrRole.Then, node.ChildAt(1));
                                IrNode no = Region(choice, IrRole.Else, node);
                                work.Push(() =>
                                {
                                    if (Owned(fact.Type))
                                    {
                                        Own(region, choice);
                                    }
                                    done(choice);
                                });
                                if (node.ChildCount() == 3)
                                {
                                    SyntaxNode alternative = node.ChildAt(2);
                                    if (alternative.Kind == SyntaxKind.If)
                                    {
                                        Expression(alternative, no, loop,
                                            value => End(no, IrKind.Yield, alternative, value, fact.Type));
                                    }
                                    else
                                    {
                                        Block(alternative, no, loop, IrKind.Yield, fact.Type);
                                    }
                                }
                                else
                                {
                                    work.Push(() => End(no, IrKind.Yield, node, Unit(no, node), fact.Type));
                                }
                                Block(node.ChildAt(1), yes, loop, IrKind.Yield, fact.Type);
                            });
                            return;
                        case SyntaxKind.Binary when Text(node) is "&&" or "||":
                            Expression(node.ChildAt(0), region, loop, left =>
                            {
                                IrNode choice = Add(region, IrKind.If, node, fact.Type, IrResult.Value);
                                Input(choice, left);
                                IrNode yes = Region(choice, IrRole.Then, node);
                                IrNode no = Region(choice, IrRole.Else, node);
                                bool and = Text(node) == "&&";
                                IrNode evaluated = and ? yes : no;
                                IrNode skipped = and ? no : yes;
                                // The skipped path yields the saved left value;
                                // only the other path evaluates the right operand.
                                End(skipped, IrKind.Yield, node, left, fact.Type);
                                work.Push(() => done(choice));
                                Expression(node.ChildAt(1), evaluated, loop,
                                    right => End(evaluated, IrKind.Yield, node, right, fact.Type));
                            });
                            return;
                        case SyntaxKind.Call:
                            if (fact.Symbol?.Kind == SymbolKind.Variant)
                            {
                                IrNode[] payload = new IrNode[node.ChildCount() - 1];
                                List<SemanticSymbol> fields = new(fact.Symbol.MemberScope!.Fields());
                                work.Push(() =>
                                {
                                    // Conversions are executable definitions. Finish them
                                    // before publishing the instruction that consumes them.
                                    for (int index = 0; index < payload.Length; index += 1)
                                    {
                                        IrNode converted = Widen(region, node, payload[index], fields[index].Type!);
                                        payload[index] = Transfer(region, node, converted);
                                    }
                                    IrNode value = Add(region, IrKind.EnumValue, node, fact.Type,
                                        IrResult.Value, symbol: fact.Symbol);
                                    foreach (IrNode component in payload)
                                    {
                                        Input(value, component);
                                    }
                                    done(value);
                                });
                                for (int index = payload.Length - 1; index >= 0; index -= 1)
                                {
                                    int slot = index;
                                    Expression(node.ChildAt(slot + 1), region, loop, value => payload[slot] = value);
                                }
                                return;
                            }
                            if (fact.ClassOperation == ClassOperation.Destroy)
                            {
                                Expression(node.ChildAt(0).ChildAt(0), region, loop, receiver =>
                                {
                                    // Execute the class's explicit generated destruction body.
                                    IrNode destroy = Add(region, IrKind.DestroyObject, node,
                                        fact.Type, IrResult.Value, symbol: fact.Symbol);
                                    Input(destroy, receiver);
                                    done(destroy);
                                });
                                return;
                            }
                            if (fact.Symbol?.Scope?.Class is not null)
                            {
                                ClassCall(node, region, loop, done);
                                return;
                            }
                            if (fact.ArrayOperation != ArrayOperation.None)
                            {
                                // Capture the descriptor before argument effects.
                                // This is mutation of existing storage, not a value copy.
                                SyntaxNode receiver = node.ChildAt(0).ChildAt(0);
                                SelectStorage(receiver, region, loop, target =>
                                {
                                    Expression(node.ChildAt(1), region, loop, argument =>
                                    {
                                        IrKind kind = fact.ArrayOperation switch
                                        {
                                            ArrayOperation.Reserve => IrKind.ArrayReserve,
                                            ArrayOperation.Resize => IrKind.ArrayResize,
                                            ArrayOperation.Truncate => IrKind.ArrayTruncate,
                                            ArrayOperation.Push => IrKind.ArrayPush,
                                            _ => throw new InvalidOperationException("Unknown checked array operation."),
                                        };
                                        if (fact.ArrayOperation == ArrayOperation.Push)
                                        {
                                            SemanticType element = SemanticTypes.ElementOf(receiver.Fact!.Type);
                                            argument = Widen(region, node, argument, element);
                                            argument = Transfer(region, node, argument);
                                        }
                                        IrNode mutation = Add(region, kind, node, fact.Type, IrResult.Value);
                                        Input(mutation, target);
                                        Input(mutation, argument);
                                        done(mutation);
                                    });
                                });
                                return;
                            }
                            if (fact.Symbol?.Builtin == BuiltinKind.ToString)
                            {
                                Expression(node.ChildAt(1), region, loop, captured =>
                                {
                                    done(FormatCaptured(region, node, captured, fact.Formatter!,
                                        default(FormattingOptions), fact.Type!));
                                });
                                return;
                            }
                            if (fact.Symbol?.Builtin == BuiltinKind.Length)
                            {
                                // Read the descriptor without copying its backing storage.
                                SelectStorage(node.ChildAt(1), region, loop, value =>
                                {
                                    IrNode length = Add(region, IrKind.ArrayLength, node,
                                        fact.Type, IrResult.Value);
                                    Input(length, value);
                                    done(length);
                                }, allowComputed: true);
                                return;
                            }
                            if (fact.Symbol?.Builtin == BuiltinKind.Capacity)
                            {
                                SelectStorage(node.ChildAt(1), region, loop, descriptor =>
                                {
                                    IrNode capacity = Add(region, IrKind.ArrayCapacity, node,
                                        fact.Type, IrResult.Value);
                                    Input(capacity, descriptor);
                                    done(capacity);
                                }, allowComputed: true);
                                return;
                            }
                            if (fact.Symbol is null || fact.Symbol.Kind != SymbolKind.Function
                                || (node.ChildAt(0).Kind != SyntaxKind.Name
                                    && !(node.ChildAt(0).Kind == SyntaxKind.Generic
                                        && fact.Symbol.Specialization is not null)
                                    && fact.Symbol.Scope?.MemberOwner?.Kind != SymbolKind.Struct
                                    // Package qualification has no runtime receiver;
                                    // checking already bound this canonical function.
                                    && !(node.ChildAt(0).Kind == SyntaxKind.Member
                                        && fact.Symbol.Scope?.Package is not null)))
                            {
                                Unsupported(node);
                            }
                            break;
                        case SyntaxKind.Unary when Text(node) == "copy":
                            // Value evaluation already recursively copies aggregate
                            // storage reads and owns fresh computed results. Do not
                            // add a second copy around that owned result.
                            Expression(node.ChildAt(0), region, loop, done);
                            return;
                        case SyntaxKind.Unary when Text(node) is "ref" or "const":
                            SelectStorage(node.ChildAt(0), region, loop, selected =>
                            {
                                if (selected.Result == IrResult.Place)
                                {
                                    IrNode address = Add(region, IrKind.AddressOf, node,
                                        selected.Type, IrResult.Address);
                                    Input(address, selected);
                                    selected = address;
                                }
                                IrNode borrow = Add(region, IrKind.Borrow, node,
                                    fact.Type, IrResult.Address);
                                Input(borrow, selected);
                                done(borrow);
                            });
                            return;
                        case SyntaxKind.Record:
                        case SyntaxKind.Tuple:
                        case SyntaxKind.Array:
                        case SyntaxKind.Unary:
                        case SyntaxKind.Binary:
                        case SyntaxKind.Cast:
                            break;
                        default:
                            Unsupported(node);
                            break;
                    }
                    int first = node.Kind is SyntaxKind.Call or SyntaxKind.Record ? 1 : 0;
                    bool structReceiver = node.Kind == SyntaxKind.Call
                        && fact.Symbol?.Scope?.MemberOwner?.Kind == SymbolKind.Struct
                        && fact.Symbol.FunctionScope!.ParameterCount() > 0
                        && fact.Symbol.FunctionScope.ParameterAt(0).Name == "self";
                    int count = node.Kind == SyntaxKind.Cast ? 1 : node.ChildCount() - first;
                    if (structReceiver)
                    {
                        count += 1;
                    }
                    IrNode[] arguments = new IrNode[count];
                    List<IrNode> computedArgumentOwners = new();
                    // Push continuations in reverse so children execute left to
                    // right. Each result is a snapshot, never a deferred C read.
                    work.Push(() =>
                    {
                        IrKind kind = node.Kind switch
                        {
                            SyntaxKind.Call => IrKind.Call,
                            SyntaxKind.Array => IrKind.NewArray,
                            SyntaxKind.Tuple => IrKind.NewTuple,
                            SyntaxKind.Record => IrKind.NewStruct,
                            SyntaxKind.Cast => IrKind.Convert,
                            SyntaxKind.Unary => IrKind.Unary,
                            _ => IrKind.Binary,
                        };
                        SemanticSymbol? target = kind == IrKind.Call ? fact.Symbol : null;
                        if (target is not null)
                        {
                            for (int a = 0; a < arguments.Length; a += 1)
                            {
                                SemanticSymbol parameter = target.FunctionScope!.ParameterAt(a);
                                if (parameter.IsReference || parameter.IsForeignByteBuffer())
                                {
                                    // Checked references forward storage, never an owned value.
                                    continue;
                                }
                                arguments[a] = Widen(region, node, arguments[a], parameter.Type!);
                                // Builtins observe argument values; their temporary owners
                                // remain in this region for explicit cleanup after the call.
                                if (target.Builtin == BuiltinKind.None
                                    && !target.BorrowsParticipantParameter(parameter))
                                {
                                    arguments[a] = Transfer(region, node, arguments[a]);
                                }
                            }
                        }
                        if (kind is IrKind.NewArray or IrKind.NewTuple)
                        {
                            for (int a = 0; a < arguments.Length; a += 1)
                            {
                                SemanticType element = kind == IrKind.NewTuple
                                    ? fact.Type.ComponentAt(a) : SemanticTypes.ElementOf(fact.Type);
                                arguments[a] = Widen(region, node, arguments[a], element);
                                arguments[a] = Transfer(region, node, arguments[a]);
                            }
                        }
                        if (kind == IrKind.NewStruct)
                        {
                            // Evaluation followed written order. Only now arrange saved
                            // operands by actual field identity. Borrowed fields retain
                            // addresses; only ordinary fields transfer owned values.
                            Dictionary<SemanticSymbol, IrNode> supplied = new();
                            for (int a = 0; a < arguments.Length; a += 1)
                            {
                                supplied.Add(node.ChildAt(a + 1).Fact!.Symbol!, arguments[a]);
                            }
                            // All explicit expressions have completed. Omitted defaults
                            // now execute in declaration order; keep their owners live
                            // until every invocation has finished before transferring.
                            foreach (SemanticSymbol field in fact.Type.Declaration!.MemberScope!.Fields())
                            {
                                if (!supplied.ContainsKey(field))
                                {
                                    IrNode value = Add(region, IrKind.CallInitializer, node,
                                        field.Type, field.IsReference ? IrResult.Address : IrResult.Value,
                                        symbol: field);
                                    supplied.Add(field, value);
                                }
                            }
                            arguments = new IrNode[supplied.Count];
                            int position = 0;
                            foreach (SemanticSymbol field in fact.Type.Declaration!.MemberScope!.Fields())
                            {
                                IrNode value = supplied[field];
                                if (field.IsReference)
                                {
                                    // Copy the alias, not its referent. Widening or moving
                                    // here would turn fixed borrowed storage into a value.
                                    if (value.Result != IrResult.Address || value.Type != field.Type)
                                    {
                                        throw new InvalidOperationException(
                                            "Checked struct reference field requires an exact address.");
                                    }
                                    arguments[position] = value;
                                }
                                else
                                {
                                    IrNode widened = Widen(region, node, value, field.Type!);
                                    arguments[position] = Transfer(region, node, widened);
                                }
                                position += 1;
                            }
                        }
                        IrNode operation = Add(region, kind, node, fact.Type, IrResult.Value,
                            operation: kind is IrKind.Call or IrKind.NewArray or IrKind.NewTuple or IrKind.NewStruct
                                ? null : Text(node), symbol: target);
                        foreach (IrNode argument in arguments)
                        {
                            Input(operation, argument);
                        }
                        if (target is not null && target.Builtin == BuiltinKind.None)
                        {
                            ReleaseBorrowedArguments(region, node, target, arguments);
                        // Fresh owners are call-bounded; named storage is absent here.
                        for (int ownerIndex = computedArgumentOwners.Count - 1; ownerIndex >= 0; ownerIndex -= 1)
                        {
                            IrNode owner = computedArgumentOwners[ownerIndex];
                            if (Owned(owner.Type))
                            {
                                IrNode release = Add(region, DropKind(owner.Type!), node, owner.Type);
                                Input(release, owner);
                            }
                        }
                        }
                        done(operation);
                    });
                    for (int i = count - 1; i >= 0; i -= 1)
                    {
                        int slot = i;
                        SyntaxNode child = structReceiver
                            ? (i == 0 ? node.ChildAt(0).ChildAt(0) : node.ChildAt(i))
                            : node.ChildAt(first + i);
                        if (node.Kind == SyntaxKind.Record)
                        {
                            child = child.ChildAt(0);
                        }
                        SemanticSymbol? parameter = node.Kind == SyntaxKind.Call
                                ? node.Fact!.Symbol!.FunctionScope!.ParameterAt(slot) : null;
                            if (parameter is not null && parameter.IsReference)
                            {
                                BorrowArgument(child, region, loop, captured => arguments[slot] = captured, computedArgumentOwners);
                            }
                            else if (parameter is not null && parameter.IsForeignByteBuffer() && !parameter.IsReference)
                            {
                                // Observe storage without making an ordinary array value copy.
                                SelectStorage(child, region, loop,
                                    value => arguments[slot] = value, allowComputed: true);
                            }
                            else
                            {
                                Expression(child, region, loop, value => arguments[slot] = value);
                            }
                    }
                });
            }
            void ClassCall(SyntaxNode node, IrNode region, IrNode? loop, Action<IrNode> done)
            {
                SemanticSymbol target = node.Fact!.Symbol!;
                SemanticSymbol nominal = target.Scope!.Class!;
                // Semantic checking already resolved constructor versus instance method.
                bool constructing = target.Name == nominal.Name;
                int count = target.FunctionScope!.ParameterCount();
                IrNode[] arguments = new IrNode[count];
                    List<IrNode> computedArgumentOwners = new();
                work.Push(() =>
                {
                    for (int a = 1; a < count; a += 1)
                    {
                        SemanticSymbol parameter = target.FunctionScope.ParameterAt(a);
                        if (!parameter.IsReference)
                        {
                            arguments[a] = Widen(region, node, arguments[a], parameter.Type!);
                            if (!target.BorrowsParticipantParameter(parameter))
                            {
                                arguments[a] = Transfer(region, node, arguments[a]);
                            }
                        }
                    }
                    if (constructing)
                    {
                        // Allocation occurs after argument effects, before constructor body.
                        arguments[0] = Add(region, IrKind.NewObject, node,
                            node.Fact.Type, IrResult.Value, symbol: nominal);
                    }
                    if (!constructing
                        && !target.BorrowsParticipantParameter(target.FunctionScope.ParameterAt(0)))
                    {
                        arguments[0] = Transfer(region, node, arguments[0]);
                    }
                    IrNode call = Add(region, IrKind.Call, node, target.Type,
                        IrResult.Value, symbol: target);
                    foreach (IrNode argument in arguments)
                    {
                        Input(call, argument);
                    }
                    if (!constructing)
                    {
                        ReleaseBorrowedArguments(region, node, target, arguments);
                    }
                    // Constructor arguments have the same call-bounded lifetime as
                    // method arguments. The new receiver is not one of these owners.
                    for (int ownerIndex = computedArgumentOwners.Count - 1; ownerIndex >= 0; ownerIndex -= 1)
                    {
                        IrNode owner = computedArgumentOwners[ownerIndex];
                        if (Owned(owner.Type))
                        {
                            IrNode release = Add(region, DropKind(owner.Type!), node, owner.Type);
                            Input(release, owner);
                        }
                    }
                    done(constructing ? arguments[0] : call);
                });
                for (int a = count - 1; a >= 1; a -= 1)
                {
                    int slot = a;
                    if (target.FunctionScope.ParameterAt(a).IsReference)
                    {
                        BorrowArgument(node.ChildAt(a), region, loop, value => arguments[slot] = value, computedArgumentOwners);
                    }
                    else
                    {
                        Expression(node.ChildAt(a), region, loop, value => arguments[slot] = value);
                    }
                }
                if (!constructing)
                {
                    Expression(node.ChildAt(0).ChildAt(0), region, loop,
                        receiver => arguments[0] = receiver);
                }
            }
            IrNode TupleAddress(IrNode target, SyntaxNode origin, IrNode value, int slot)
            {
                IrNode address = Add(target, IrKind.SelectTuple, origin,
                    value.Type!.ComponentAt(slot), IrResult.Address,
                    literal: new IrLiteral(new System.Numerics.BigInteger(slot)));
                Input(address, value);
                return address;
            }
            // All copied-pattern shapes compose through one walker. Tuple
            // elements may be addresses; enum and union extraction yields values.
            void CopyPatternBinding(SyntaxNode binding, IrNode value, IrNode target,
                bool existingStorage)
            {
                if (binding.Kind == SyntaxKind.PatternTyped)
                {
                    SemanticSymbol local = binding.Fact!.Symbol!;
                    IrNode subject = value;
                    if (value.Result == IrResult.Address)
                    {
                        subject = Add(target, IrKind.Load, binding, value.Type, IrResult.Value);
                        Input(subject, value);
                    }
                    int alternative = SemanticTypes.UnionAlternativeIndex(local.Type!, subject.Type!);
                    IrNode payload = Add(target, IrKind.UnionPayload, binding,
                        local.Type, IrResult.Value, literal: new IrLiteral(alternative));
                    Input(payload, subject);
                    if (!existingStorage)
                    {
                        IrNode holder = Add(target, IrKind.Local, binding, local.Type,
                            IrResult.Address, symbol: local);
                        storage.Add(local, holder);
                    }
                    Store(storage[local], payload, binding, target);
                    return;
                }
                if (binding.Fact?.Symbol?.Kind == SymbolKind.Variant)
                {
                    IrNode subject = value;
                    if (value.Result == IrResult.Address)
                    {
                        subject = Add(target, IrKind.Load, binding, value.Type, IrResult.Value);
                        Input(subject, value);
                    }
                    BindEnumPattern(binding, subject, target, existingStorage);
                    return;
                }
                if (binding.Kind is SyntaxKind.Wildcard or SyntaxKind.PatternLiteral or SyntaxKind.PatternNegative)
                {
                    return;
                }
                if (binding.Kind == SyntaxKind.PatternTuple)
                {
                    for (int index = 0; index < binding.ChildCount(); index += 1)
                    {
                        SyntaxNode child = binding.ChildAt(index);
                        if (child.Kind is SyntaxKind.Wildcard or SyntaxKind.PatternLiteral or SyntaxKind.PatternNegative)
                        {
                            continue;
                        }
                        IrNode address = TupleAddress(target, child, value, index);
                        CopyPatternBinding(child, address, target, existingStorage);
                    }
                    return;
                }
                SemanticSymbol symbol = binding.Fact!.Symbol!;
                IrNode copy = value;
                if (value.Result == IrResult.Address || Owned(symbol.Type!))
                {
                    // Owned copies retain their copy operation; a scalar root
                    // is already a value, not an address to load.
                    copy = Add(target, ReadKind(symbol.Type!), binding,
                        symbol.Type, IrResult.Value);
                    Input(copy, value);
                }
                if (!existingStorage)
                {
                    IrNode holder = Add(target, IrKind.Local, binding, symbol.Type,
                        IrResult.Address, symbol: symbol);
                    storage.Add(symbol, holder);
                }
                Store(storage[symbol], copy, binding, target);
            }
            // A pattern binding owns a value copy, not an implicit interior alias.
            // The checked extraction runs only in the selected arm's region.
            void BindEnumPattern(SyntaxNode pattern, IrNode scrutinee, IrNode region,
                bool existingStorage = false)
            {
                if (pattern.Fact!.Symbol is not SemanticSymbol variant || pattern.ChildCount() != 2)
                {
                    return;
                }
                List<SemanticSymbol> fields = new(variant.MemberScope!.Fields());
                SyntaxNode arguments = pattern.ChildAt(1);
                for (int index = 0; index < arguments.ChildCount(); index += 1)
                {
                    SyntaxNode binding = arguments.ChildAt(index);
                    if (binding.Kind is SyntaxKind.Wildcard or SyntaxKind.PatternLiteral or SyntaxKind.PatternNegative)
                    {
                        continue;
                    }
                    IrNode value = Add(region, IrKind.EnumPayload, binding, fields[index].Type,
                        IrResult.Value, symbol: fields[index]);
                    Input(value, scrutinee);
                    CopyPatternBinding(binding, value, region, existingStorage);
                }
            }
            void SelectedBlock(SyntaxNode node, IrNode region, IrNode? loop, Action<IrNode> done,
                SyntaxNode? selectedBlock = null, SyntaxNode? pattern = null, IrNode? scrutinee = null,
                List<IrNode>? selectedHolders = null)
            {
                // Flatten an already-selected block while retaining lexical cleanup.
                // matchtype has no runtime subject; a single exhaustive match arm
                // reaches here only after its scrutinee has been evaluated.
                SemanticFact fact = node.Fact!;
                SyntaxNode block = selectedBlock ?? node.ChildAt(fact.SelectedArmIndex).ChildAt(1);
                if (!owners.TryGetValue(region, out List<IrNode>? holders))
                {
                    holders = new();
                    owners.Add(region, holders);
                }
                int firstLocal = holders.Count;
                if (selectedHolders is not null)
                {
                    foreach (IrNode holder in selectedHolders)
                    {
                        if (Owned(holder.Type!))
                        {
                            Own(region, holder);
                        }
                    }
                }
                if (pattern is not null)
                {
                    BindEnumPattern(pattern, scrutinee!, region);
                }
                IrNode? result = null;
                // The selected arm can terminate even when another match arm continues.
                // Only this block's continuation permits producing or widening a result.
                work.Push(() =>
                {
                    if (block.Fact!.CanContinue)
                    {
                        result ??= Unit(region, node);
                        result = Widen(region, node, result, fact.Type);
                        // Preserve the outgoing value itself before dropping local
                        // copies. No artificial branch, shallow copy, or second
                        // ownership policy is introduced for a compile-time arm.
                        for (int i = holders.Count - 1; i >= firstLocal; i -= 1)
                        {
                            if (holders[i] != result)
                            {
                                IrNode release = Add(region, DropKind(holders[i].Type!), node);
                                Input(release, holders[i]);
                            }
                        }
                    }
                    holders.RemoveRange(firstLocal, holders.Count - firstLocal);
                    if (block.Fact!.CanContinue)
                    {
                        if (Owned(result!.Type))
                        {
                            Own(region, result);
                        }
                        done(result);
                    }
                });
                bool valueTail = fact.Type != Analysis!.ScalarType(ScalarKind.Unit);
                for (int i = block.ChildCount() - 1; i >= 0; i -= 1)
                {
                    SyntaxNode statement = block.ChildAt(i);
                    if (valueTail && i == block.ChildCount() - 1
                        && statement.Kind == SyntaxKind.ExpressionStatement)
                    {
                        Expression(statement.ChildAt(0), region, loop, value => result = value);
                    }
                    else
                    {
                        work.Push(() => Statement(statement, region, loop, false,
                            Analysis!.ScalarType(ScalarKind.Unit)));
                    }
                }
            }
            void Membership(IrNode region, SyntaxNode origin, RelationshipOperation operation)
            {
                if (declaration.RelationshipOperationKind() != operation
                    || declaration.ContributingParticipant!.Instantiation!.Policy != RelationshipPolicy.Refs)
                {
                    return;
                }
                SemanticSymbol child = parameters.ParameterAt(1);
                if (!Counted(child.Type))
                {
                    return;
                }
                // Membership owns one count independently of ordinary caller holders.
                // The participant parameter borrows; accounting must not empty it.
                IrKind kind = operation == RelationshipOperation.Add
                    ? IrKind.MembershipRetain : IrKind.MembershipRelease;
                IrNode accounting = Add(region, kind, origin);
                Input(accounting, storage[child]);
            }
            void Block(SyntaxNode syntax, IrNode region, IrNode? loop, IrKind ending, SemanticType type)
            {
                bool tail = ending == IrKind.Yield && syntax.ChildCount() != 0
                    && syntax.ChildAt(syntax.ChildCount() - 1).Kind == SyntaxKind.ExpressionStatement;
                if (!tail && syntax.Fact!.CanContinue)
                {
                    work.Push(() =>
                    {
                        IrNode result = ending == IrKind.Return
                            ? SuccessfulReturn(region, syntax)
                            : Unit(region, syntax);
                        End(region, ending, syntax, result, type);
                    });
                    if (syntax == block)
                    {
                        // LIFO scheduling runs this after the structural statements
                        // but before End releases locals and parameter holders.
                        work.Push(() => Membership(region, syntax, RelationshipOperation.Remove));
                    }
                }
                for (int i = syntax.ChildCount() - 1; i >= 0; i -= 1)
                {
                    SyntaxNode statement = syntax.ChildAt(i);
                    bool yields = tail && i == syntax.ChildCount() - 1;
                    work.Push(() => Statement(statement, region, loop, yields, type));
                }
            }
            void Statement(SyntaxNode node, IrNode region, IrNode? loop, bool yields, SemanticType type)
            {
                switch (node.Kind)
                {
                    case SyntaxKind.Prepare:
                        // Keep preparation storage in the surrounding region;
                        // no End instruction or early cleanup belongs here.
                        SyntaxNode preparation = node.ChildAt(0);
                        // Publish membership ownership only after validation and
                        // preparation have completed, before the first link write.
                        work.Push(() => Membership(region, node, RelationshipOperation.Add));
                        for (int index = preparation.ChildCount() - 1; index >= 0; index -= 1)
                        {
                            SyntaxNode statement = preparation.ChildAt(index);
                            work.Push(() => Statement(statement, region, loop, false, type));
                        }
                        return;
                    case SyntaxKind.DiscardResult:
                        return;
                    case SyntaxKind.Binding:

                        if (node.ChildAt(0).Kind is SyntaxKind.PatternTuple or SyntaxKind.Wildcard)
                        {
                            SyntaxNode initializer = node.ChildAt(node.ChildCount() - 1);
                            Expression(initializer, region, loop, aggregate =>
                            {
                                Stack<(SyntaxNode Pattern, IrNode Value)> pending = new();
                                pending.Push((node.ChildAt(0), aggregate));
                                while (pending.Count > 0)
                                {
                                    (SyntaxNode part, IrNode value) = pending.Pop();
                                    if (part.Kind == SyntaxKind.Wildcard)
                                    {
                                        continue;
                                    }
                                    if (part.Kind == SyntaxKind.PatternTuple)
                                    {
                                        // Selection has no effects; pushing in reverse keeps
                                        // the component copies and local declarations ordered.
                                        for (int i = part.ChildCount() - 1; i >= 0; i -= 1)
                                        {
                                            IrNode selected = Add(region, IrKind.SelectTuple, part,
                                                value.Type!.ComponentAt(i), IrResult.Address,
                                                literal: new IrLiteral(new System.Numerics.BigInteger(i)));
                                            Input(selected, value);
                                            pending.Push((part.ChildAt(i), selected));
                                        }
                                        continue;
                                    }
                                    SemanticSymbol localSymbol = part.DeclaredSymbol!;
                                    IrNode copy = Add(region, ReadKind(localSymbol.Type!), part,
                                        localSymbol.Type, IrResult.Value);
                                    Input(copy, value);
                                    IrNode local = Add(region, IrKind.Local, part, localSymbol.Type,
                                        IrResult.Address, symbol: localSymbol);
                                    storage.Add(localSymbol, local);
                                    Store(local, copy, part, region);
                                }
                                // Discards are not delayed until scope exit. Named leaves
                                // now own independent copies; dropping the snapshot is safe.
                                if (Owned(aggregate.Type))
                                {
                                    IrNode release = Add(region, DropKind(aggregate.Type!), node);
                                    Input(release, aggregate);
                                }
                            });
                            return;
                        }
                        SemanticSymbol symbol = node.DeclaredSymbol!;
                        int next = 1;
                        if (next < node.ChildCount() && node.ChildAt(next).Kind == SyntaxKind.Annotation)
                        {
                            next += 1;
                        }
                        if (next == node.ChildCount())
                        {
                            storage.Add(symbol, Add(region, IrKind.Local, node, symbol.Type,
                                IrResult.Address, symbol: symbol));
                        }
                        else
                        {
                            SyntaxNode initializer = node.ChildAt(next);
                            if (symbol.IsReference
                                && !(initializer.Kind == SyntaxKind.Unary
                                    && Text(initializer) is "ref" or "const"))
                            {
                                // Default aliases select the original storage,
                                // never a temporary copied by value evaluation.
                                SelectStorage(initializer, region, loop, selected =>
                                {
                                    if (selected.Result == IrResult.Place)
                                    {
                                        IrNode address = Add(region, IrKind.AddressOf,
                                            initializer, selected.Type, IrResult.Address);
                                        Input(address, selected);
                                        selected = address;
                                    }
                                    IrNode local = Add(region, IrKind.Borrow, node,
                                        symbol.Type, IrResult.Address, symbol: symbol);
                                    storage.Add(symbol, local);
                                    Input(local, selected);
                                });
                            }
                            else
                            {
                                Expression(initializer, region, loop, value =>
                                {
                                    IrNode local = Add(region,
                                        symbol.IsReference ? IrKind.Borrow : IrKind.Local,
                                        node, symbol.Type, IrResult.Address, symbol: symbol);
                                    storage.Add(symbol, local);
                                    if (symbol.IsReference)
                                    {
                                        Input(local, value);
                                    }
                                    else
                                    {
                                        Store(local, value, node, region);
                                    }
                                });
                            }
                        }
                        return;
                    case SyntaxKind.Assignment:
                        SelectStorage(node.ChildAt(0), region, loop, destination =>
                        {
                            string assignment = Text(node);
                            IrNode? old = null;
                            if (assignment != "=")
                            {
                                old = Add(region, IrKind.Load, node.ChildAt(0), destination.Type, IrResult.Value);
                                Input(old, destination);
                            }
                            void StoreValue(IrNode value)
                            {
                                if (old is not null)
                                {
                                    IrNode combined = Add(region, IrKind.Binary, node, destination.Type,
                                        IrResult.Value, operation: assignment[..^1]);
                                    Input(combined, old);
                                    Input(combined, value);
                                    value = combined;
                                }
                                Store(destination, value, node, region);
                            }
                            SyntaxNode source = node.ChildAt(1);
                            if (source.Fact!.TransfersOwnership && Owned(source.Fact.Type))
                            {
                                // Select the original owner: an ordinary expression read
                                // would copy its backing before Store transfers the copy.
                                SelectStorage(source, region, loop, StoreValue);
                            }
                            else
                            {
                                Expression(source, region, loop, StoreValue);
                            }
                        });
                        return;
                    case SyntaxKind.ExpressionStatement:
                        Expression(node.ChildAt(0), region, loop, value =>
                        {
                            if (yields)
                            {
                                End(region, IrKind.Yield, node, value, type);
                            }
                        });
                        return;
                    case SyntaxKind.Return:
                        if (node.ExpansionOwner is GeneratorExpansion returningProducer)
                        {
                            LeaveScope(region, generatorScopes[returningProducer], node);
                            return;
                        }
                        if (node.ChildCount() == 0)
                        {
                            End(region, IrKind.Return, node, SuccessfulReturn(region, node), declaration.Type!);
                        }
                        else if (node.ChildAt(0).Fact!.TransfersOwnership
                            && Owned(node.ChildAt(0).Fact!.Type))
                        {
                            // Select the owner itself: End transfers it before cleanup.
                            SelectStorage(node.ChildAt(0), region, loop,
                                value => End(region, IrKind.Return, node, value, declaration.Type!));
                        }
                        else
                        {
                            Expression(node.ChildAt(0), region, loop,
                                value => End(region, IrKind.Return, node, value, declaration.Type!));
                        }
                        return;
                    case SyntaxKind.For:
                        if (node.Expansion is null)
                        {
                            ArrayFor(node, region, loop);
                            return;
                        }
                        GeneratorExpansion expansion = node.Expansion!;
                        IrNode generation = Add(region, IrKind.Scope, node);
                        IrNode producerRegion = Region(generation, IrRole.Body, node);
                        generatorScopes.Add(expansion, generation);
                        SyntaxNode producerSyntax = expansion.Declaration!.BodySyntax()!;
                        SyntaxNode? producerBody = null;
                        for (int index = 0; index < producerSyntax.ChildCount(); index += 1)
                        {
                            if (producerSyntax.ChildAt(index).Kind == SyntaxKind.Block)
                            {
                                producerBody = producerSyntax.ChildAt(index);
                            }
                        }
                        SyntaxNode call = node.ChildAt(1).ChildAt(0);
                        work.Push(() => Cleanup(producerRegion, producerRegion, node));
                        BlockStatements(producerBody!, producerRegion, generation);
                        // Work is LIFO: reverse scheduling preserves source argument order.
                        for (int index = call.ChildCount() - 1; index >= 1; index -= 1)
                        {
                            SyntaxNode argument = call.ChildAt(index);
                            SemanticSymbol parameter = expansion.Declaration.FunctionScope!.ParameterAt(index - 1);
                            Action<IrNode> capture = value =>
                            {
                                IrNode local = Add(producerRegion,
                                    parameter.IsReference ? IrKind.Borrow : IrKind.Local,
                                    argument, parameter.Type, IrResult.Address, symbol: parameter);
                                storage.Add(parameter, local);
                                if (parameter.IsReference)
                                {
                                    // Store the captured address, not an owned
                                    // aggregate copy. The caller keeps ownership.
                                    Input(local, value);
                                }
                                else
                                {
                                    Store(local, value, argument, producerRegion);
                                }
                            };
                            work.Push(() =>
                            {
                                if (parameter.IsReference)
                                {
                                    BorrowArgument(argument, producerRegion, loop, capture);
                                }
                                else
                                {
                                    Expression(argument, producerRegion, loop, capture);
                                }
                            });
                        }
                        return;
                    case SyntaxKind.Yield:
                        GeneratorExpansion yielding = node.ExpansionOwner!;
                        Expression(node.ChildAt(0), region, loop, value =>
                        {
                            IrNode consumer = Add(region, IrKind.Scope, node);
                            IrNode consumerRegion = Region(consumer, IrRole.Body, yielding.Site!);
                            consumerScopes.Add(consumer, generatorScopes[yielding]);
                            SemanticSymbol binding = yielding.Site!.ChildAt(0).Fact!.Symbol!;
                            IrNode local = Add(consumerRegion, IrKind.Local, yielding.Site.ChildAt(0),
                                binding.Type, IrResult.Address, symbol: binding);
                            storage.Add(binding, local);
                            Store(local, value, node, consumerRegion);
                            work.Push(() => Cleanup(consumerRegion, consumerRegion, node));
                            BlockStatements(yielding.Site.ChildAt(2), consumerRegion, consumer);
                        });
                        return;
                    case SyntaxKind.While:
                        IrNode repetition = Add(region, IrKind.While, node);
                        IrNode condition = Region(repetition, IrRole.Condition, node.ChildAt(0));
                        IrNode contents = Region(repetition, IrRole.Body, node.ChildAt(1));
                        // Normal backedges release body holders, then condition
                        // holders. A transfer bypasses this sequence and emits
                        // its own cleanup before the transfer operation.
                        work.Push(() =>
                        {
                            Cleanup(contents, contents, node);
                            Cleanup(contents, condition, node);
                        });
                        BlockStatements(node.ChildAt(1), contents, repetition);
                        Expression(node.ChildAt(0), condition, repetition, value =>
                        {
                            // False-exit cleanup belongs to the path that actually
                            // evaluated this condition. A condition break may bypass
                            // later holders entirely, so post-loop cleanup is invalid.
                            if (owners.TryGetValue(condition, out List<IrNode>? conditionOwners)
                                && conditionOwners.Count != 0)
                            {
                                IrNode choice = Add(condition, IrKind.If, node.ChildAt(0),
                                    Analysis!.ScalarType(ScalarKind.Bool), IrResult.Value);
                                Input(choice, value);
                                IrNode whenTrue = Region(choice, IrRole.Then, node.ChildAt(0));
                                IrNode whenFalse = Region(choice, IrRole.Else, node.ChildAt(0));
                                End(whenTrue, IrKind.Yield, node.ChildAt(0), value, Analysis!.ScalarType(ScalarKind.Bool));
                                Cleanup(whenFalse, condition, node);
                                End(whenFalse, IrKind.Yield, node.ChildAt(0), value, Analysis!.ScalarType(ScalarKind.Bool));
                                value = choice;
                            }
                            End(condition, IrKind.Yield, node.ChildAt(0), value, Analysis!.ScalarType(ScalarKind.Bool));
                        });
                        return;
                    case SyntaxKind.Break:
                    case SyntaxKind.Continue:
                        if (loop is not null && consumerScopes.TryGetValue(loop, out IrNode? generationExit))
                        {
                            IrNode target = node.Kind == SyntaxKind.Break ? generationExit : loop;
                            LeaveScope(region, target, node);
                            return;
                        }
                        for (IrNode? scope = region; scope != loop; scope = scope!.Parent)
                        {
                            if (scope!.Kind == IrKind.Region)
                            {
                                Cleanup(region, scope, node);
                            }
                        }
                        // The condition is a sibling of the body, not an ancestor.
                        Cleanup(region, loop!.ChildAt(0), node);
                        IrNode transfer = Add(region,
                            node.Kind == SyntaxKind.Break ? IrKind.Break : IrKind.Continue, node);
                        loop!.AddTransfer(transfer);
                        return;
                    default:
                        Unsupported(node);
                        return;
                }
            }
            // One original array selection and initial extent; only element
            // bindings are copied. The enclosing scope owns computed sources.
            void ArrayFor(SyntaxNode node, IrNode region, IrNode? outerLoop)
            {
                IrNode traversal = Add(region, IrKind.Scope, node);
                IrNode lifetime = Region(traversal, IrRole.Body, node);
                SyntaxNode source = node.ChildAt(1).ChildAt(0);
                SelectStorage(source, lifetime, outerLoop, selected =>
                {
                    // Keep a field's logical place: pinning its descriptor address
                    // would unnecessarily depend on movable class storage. Locals
                    // already supply fixed addresses; computed sources supply owned
                    // values. Metadata and indexing accept all three categories.
                    IrNode descriptor = selected;
                    SemanticType sizeType = Analysis!.ScalarType(ScalarKind.U64);
                    IrNode length = Add(lifetime, IrKind.ArrayLength, source, sizeType, IrResult.Value);
                    Input(length, descriptor);
                    IrNode index = Add(lifetime, IrKind.Local, node, sizeType, IrResult.Address);
                    IrNode zero = Add(lifetime, IrKind.Constant, node, sizeType, IrResult.Value,
                        literal: new IrLiteral(System.Numerics.BigInteger.Zero));
                    Store(index, zero, node, lifetime);
                    IrNode repetition = Add(lifetime, IrKind.While, node);
                    IrNode condition = Region(repetition, IrRole.Condition, node);
                    IrNode body = Region(repetition, IrRole.Body, node);
                    IrNode current = Add(condition, IrKind.Load, node, sizeType, IrResult.Value);
                    Input(current, index);
                    IrNode test = Add(condition, IrKind.Binary, node, Analysis.ScalarType(ScalarKind.Bool),
                        IrResult.Value, operation: "<");
                    Input(test, current);
                    Input(test, length);
                    End(condition, IrKind.Yield, node, test, Analysis.ScalarType(ScalarKind.Bool));
                    // The enclosing traversal scope owns any computed iterable.
                    // This inner scope owns the current element binding: continue
                    // cleans it and leaves here before index advancement, while
                    // break leaves the whole traversal. Return uses caller cleanup.
                    IrNode consumer = Add(body, IrKind.Scope, node);
                    IrNode contents = Region(consumer, IrRole.Body, node.ChildAt(2));
                    consumerScopes.Add(consumer, traversal);
                    SyntaxNode pattern = node.ChildAt(0);
                    SemanticSymbol binding = pattern.Fact!.Symbol!;
                    IrNode address = SelectIndex(pattern, contents, descriptor, current);
                    IrNode local = Add(contents, binding.IsReference ? IrKind.Borrow : IrKind.Local,
                        pattern, binding.Type, IrResult.Address, symbol: binding);
                    storage.Add(binding, local);
                    if (binding.IsReference)
                    {
                        Input(local, address);
                    }
                    else
                    {
                        IrNode value = Add(contents, ReadKind(binding.Type!), pattern, binding.Type, IrResult.Value);
                        Input(value, address);
                        Store(local, value, pattern, contents);
                    }
                    work.Push(() =>
                    {
                        Cleanup(contents, contents, node);
                        IrNode one = Add(body, IrKind.Constant, node, sizeType, IrResult.Value,
                            literal: new IrLiteral(System.Numerics.BigInteger.One));
                        IrNode next = Add(body, IrKind.Binary, node, sizeType, IrResult.Value, operation: "+");
                        Input(next, current);
                        Input(next, one);
                        Store(index, next, node, body);
                        Cleanup(body, body, node);
                        Cleanup(lifetime, lifetime, node);
                    });
                    BlockStatements(node.ChildAt(2), contents, consumer);
                }, allowComputed: true);
            }

            void BlockStatements(SyntaxNode syntax, IrNode region, IrNode loop)
            {
                for (int i = syntax.ChildCount() - 1; i >= 0; i -= 1)
                {
                    SyntaxNode statement = syntax.ChildAt(i);
                    work.Push(() => Statement(statement, region, loop, false, Analysis!.ScalarType(ScalarKind.Unit)));
                }
            }
            void LeaveScope(IrNode region, IrNode target, SyntaxNode origin)
            {
                // Emit cleanup before transfer; no deferred runtime unwinder exists.
                for (IrNode? current = region; current != target; current = current!.Parent)
                {
                    if (current!.Kind == IrKind.Region)
                    {
                        Cleanup(region, current, origin);
                    }
                    else if (current.Kind == IrKind.While)
                    {
                        Cleanup(region, current.ChildAt(0), origin);
                    }
                }
                target.AddTransfer(Add(region, IrKind.Leave, origin));
            }
            void Store(IrNode destination, IrNode value, SyntaxNode origin, IrNode region)
            {
                IrNode converted = Widen(region, origin, value, destination.Type!);
                // Structural links observe a handle; the membership owns the
                // reference. The value temporary still owns its normal copy.
                bool managed = destination.IsManagedHandleStorage();
                if (!managed)
                {
                    converted = Transfer(region, origin, converted);
                }
                if (!managed && Owned(destination.Type))
                {
                    IrNode release = Add(region,
                        DropKind(destination.Type!), origin);
                    Input(release, destination);
                }
                IrNode store = Add(region, IrKind.Store, origin);
                Input(store, destination);
                Input(store, converted);
            }
        }
    }
}
