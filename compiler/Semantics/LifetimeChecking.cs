using System;
using System.Collections.Generic;
using System.Numerics;

namespace Lyric;

// Function-local lifetime graph construction and fixed-point analysis.
internal sealed partial class Compilation
{
    // Graphs, storage paths, and interprocedural summaries are temporary
    // analysis data. An ordered obligation means that a mutation can precede
    // a use of an already selected borrow, not merely that both occur.
    private static partial bool CheckBorrows(
        SemanticAnalysis analysis,
        SemanticSymbol function,
        SyntaxNode body,
        Dictionary<SemanticSymbol, HashSet<(SemanticSymbol Root, int Depth, int Component)>> effects,
        Dictionary<SemanticSymbol, HashSet<((SemanticSymbol Root, int Depth, int Component) Changed,
            (SemanticSymbol Root, int Depth, int Component) Used)>> obligations,
        Dictionary<SemanticSymbol, HashSet<SemanticSymbol>> classEffects,
        Dictionary<SemanticSymbol, Dictionary<(SemanticSymbol Parameter, int Component),
            (HashSet<(SemanticSymbol Root, int Depth, int Component)> Targets,
             HashSet<(SemanticSymbol Root, int Depth, int Component)> Causes,
             bool Expired)>> replacements,
        HashSet<SemanticSymbol> returningFunctions,
        Dictionary<SemanticSymbol, List<
            (HashSet<(SemanticSymbol Root, int Depth, int Component)> Targets,
             HashSet<(SemanticSymbol Root, int Depth, int Component)> Causes,
             bool Expired, List<HashSet<int>> Referents, bool Repeated)>> initializerResults,
        bool diagnose,
        Func<SemanticSymbol, bool>? destructionWritesLinks)
    {
        // Storage identity is value-like analysis data, not a cleanup owner.
        // Named contracts cross function boundaries; temporary expression roots
        // remain local to this invocation's graph.
        ((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) NamedPath(
            (SemanticSymbol Root, int Depth, int Component) path)
        {
            return ((path.Root, null), path.Depth, path.Component);
        }

        (SemanticSymbol Root, int Depth, int Component) SymbolicPath(
            ((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) path)
        {
            SemanticSymbol symbol = path.Root.Symbol
                ?? throw new InvalidOperationException("A temporary storage root cannot be exported.");
            return (symbol, path.Depth, path.Component);
        }

        bool summaryChanged = false;
        // Component -1 denotes ordinary storage. Nonnegative components name
        // ordered reference occurrences inside a formal aggregate, not field
        // names: repeated nested types can designate different actual targets.
        List<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)> paths = new();
        Dictionary<SemanticSymbol, int> aliases = new();
        // Slots are ordered reference occurrences, not distinct field symbols:
        // two inline copies of the same struct still contain separate aliases.
        Dictionary<SemanticSymbol, List<int>> containedBindings = new();
        // A folded recursive location can represent multiple concrete holders.
        // Even a singleton destination set therefore requires a weak update.
        HashSet<int> summarizedStorage = new();
        // Only externally reachable storage is exported. A value parameter's
        // root is private, but storage reached through its references is not.
        Dictionary<(SemanticSymbol Parameter, int Component), int> externalFormalSlots = new();
        // Each expression records a snapshot, not a live link to a local's
        // slots. Later argument evaluation may replace that local's value.
        Dictionary<SyntaxNode, List<int>> containedValues = new();
        Dictionary<SyntaxNode, int> referenceValues = new();
        // Saved result values and their external storage destinations are
        // separate. A reference result itself occupies position zero; the
        // remaining positions follow the finite type graph's slot order.
        List<int> initializerValues = new();
        List<int> initializerDestinations = new();
        // Explicit storage-selection events publish identities of live slots,
        // not snapshots of their contents. Copies of a pointer preserve these
        // identities so later dereference can observe holder replacement.
        Dictionary<int, List<int>> attachedStorage = new();
        // Dereference reads choose live source slots during flow analysis,
        // not while the syntax graph is being constructed.
        Dictionary<int, (int Address, int Occurrence)> dereferencedStorage = new();
        // Allocate a complete result graph before installing its edges. This
        // lets cyclic/overlapping summaries refer only to this invocation's
        // slots, never to handles from the initializer's analysis.
        Dictionary<int, (SemanticSymbol Field, List<int> Slots)> importedInitializers = new();
        Dictionary<int, (int Address, int Offset, int Count)> projectedStorage = new();
        Dictionary<int, (int Address, int Occurrence, int Count, int Source)> storedReferents = new();
        // Call-entry traversal keeps saved values separate from writable slots.
        // Referents maps each formal slot to its ordered child slot numbers.
        Dictionary<int, (List<int> Roots, List<List<int>> Referents,
            List<int> Inputs, int Address, List<int> Values, List<int> Destinations)> mappedActuals = new();
        // A copy event snapshots targets and their invalidation history. It
        // must not retain a live link to a source handle that can be acquired
        // again on a later loop iteration. DepthDelta follows array selection.
        Dictionary<int, (int Source, int DepthDelta)> copiedTargets = new();
        // Operation meanings are declared together in Common/LifetimeOperation.cs.
        // Borrow is the historical payload name; some operations use holder or slot IDs.
        List<(SyntaxNode Node, LifetimeOperation Operation, int Borrow, List<int> Next)> graph = new();
        Dictionary<int, (int Changed, int Used)> callRequirements = new();
        // All sources are snapshotted before any caller slot is overwritten.
        // Multiple formals can designate one actual slot; their outputs merge.
        Dictionary<int, List<(int Address, int Occurrence, List<int> Sources,
            List<int> Causes, bool Expired)>> replacedTargets = new();
        // These are temporary graph identities, not persistent model parents.
        // Class effects are separate from array-path mutations: allocation
        // does not invalidate indexed object handles; destruction does.
        List<SemanticSymbol> objectClasses = new();
        // The generated caller retains this receiver's storage until every
        // teardown fragment returns. Other values of its class are not protected.
        HashSet<int> teardownReceivers = new();
        Dictionary<SemanticSymbol, List<int>> objectBindings = new();
        Dictionary<SyntaxNode, List<int>> objectValues = new();
        Dictionary<int, SemanticSymbol> destroyedClasses = new();
        Dictionary<int, List<int>> selectedObjects = new();
        // Inline component selection keeps array depth unchanged, but does
        // not replace the entire cleanup holder when written through an alias.
        HashSet<int> partialHolders = new();
        // Negative depths identify class-wide effects, not array nesting.
        // Growth changes field addresses; destruction also ends payload life.
        const int classGrowth = -1;
        const int classDestruction = -2;
        HashSet<int> indexedFieldDestinations = new();
        List<int> frontier = new();
        Stack<(int Header, int Exit, int CleanupDepth)> loopEdges = new();
        Dictionary<GeneratorExpansion, (int Exit, int CleanupDepth)> generatorEdges = new();
        // Temporary ownership frames follow lexical/control-transfer exits.
        List<(List<int> Holders, List<SemanticSymbol> Storage)> cleanupFrames =
            new() { (new(), new()) };
        Dictionary<int, SemanticSymbol> endedStorage = new();
        Dictionary<int, SemanticSymbol> sourceAvailability = new();
        List<SemanticType> holderTypes = new();
        Dictionary<SemanticSymbol, int> localHolders = new();
        // Aggregate expression owners follow emitted temporary transfers.
        // A move disarms only that temporary, not its receiving owner.
        Dictionary<SyntaxNode, int> aggregateTemporaries = new();
        int entry = Event(body, LifetimeOperation.Join, -1);
        SemanticScope executionScope = function.InitializerScope ?? function.FunctionScope!;
        SemanticSymbol? teardownReceiver = function.IsDestructorFragment()
            ? executionScope.ParameterAt(0) : null;
        for (int i = 0; i < executionScope.ParameterCount(); i += 1)
        {
            SemanticSymbol parameter = executionScope.ParameterAt(i);
            if (parameter.Type is SemanticType parameterType)
            {
                List<int> parameterObjects = NewObjects(parameter.Declaration!, parameterType);
                objectBindings.Add(parameter, parameterObjects);
                if (parameter == teardownReceiver)
                {
                    teardownReceivers.UnionWith(parameterObjects);
                }
                var formal = FormalStorage(parameterType, parameter.IsReference);
                List<int> allTargets = new();
                for (int component = 0; component < formal.Slots.Count; component += 1)
                {
                    int target = Acquire(parameter.Declaration!, (parameter, 0, component));
                    allTargets.Add(target);
                    int container = formal.Slots[component].Container;
                    if (container != 0 || parameter.IsReference)
                    {
                        externalFormalSlots.Add((parameter, component), target);
                    }
                    if (formal.Nodes[container].Repeated)
                    {
                        summarizedStorage.Add(target);
                    }
                }
                // Allocate the complete finite graph before publishing links:
                // a recursive edge can refer to slots allocated earlier or later.
                for (int component = 0; component < formal.Slots.Count; component += 1)
                {
                    int referent = formal.Slots[component].Referent;
                    List<int> referentTargets = new();
                    foreach (int slot in formal.Nodes[referent].Slots)
                    {
                        referentTargets.Add(allTargets[slot]);
                    }
                    if (referentTargets.Count != 0)
                    {
                        int attach = Event(parameter.Declaration!, LifetimeOperation.AttachContainedReference, allTargets[component]);
                        attachedStorage.Add(attach, referentTargets);
                    }
                }
                List<int> parameterTargets = new();
                foreach (int slot in formal.Nodes[0].Slots)
                {
                    parameterTargets.Add(allTargets[slot]);
                }
                if (parameterTargets.Count != 0)
                {
                    containedBindings.Add(parameter, parameterTargets);
                }
            }
            bool borrowedSelf = i == 0 && function.Scope!.Class is SemanticSymbol receiverClass
                && (function.Name == receiverClass.Name || function.IsFinalHook()
                    || function.IsDestructorFragment());
            if (!parameter.IsReference)
            {
                // The parameter slot is callee-local even when its value has
                // no cleanup. Reference parameters instead designate caller storage.
                cleanupFrames[0].Storage.Add(parameter);
            }
            // Maintained relationship participants borrow their handles, just as
            // lowering does in FunctionLowering. Inventing a release here would
            // export destruction effects for ordinary children of counted parents.
            if (!parameter.IsReference && !borrowedSelf
                && !function.BorrowsParticipantParameter(parameter)
                && parameter.Type is SemanticType ownedParameter)
            {
                RegisterHolder(parameter.Declaration!, ownedParameter, true);
            }
            if (parameter.IsReference)
            {
                int address = Acquire(parameter.Declaration!, (parameter, 0, -1));
                aliases.Add(parameter, address);
                if (containedBindings.TryGetValue(parameter, out var parameterSlots))
                {
                    // The reference parameter designates caller storage. Its
                    // selected address and contained occurrences must describe
                    // the same live slots, not independent value snapshots.
                    attachedStorage.Add(Event(parameter.Declaration!, LifetimeOperation.AttachContainedReference, address), parameterSlots);
                }
            }
        }
        if (function.InitializerScope is not null)
        {
            // Save aliases before cleanup, then check those same handles after
            // cleanup. A reference result is an address, never an owned value
            // to transfer; a value result may itself contain borrowed aliases.
            List<int> resultTargets;
            if (function.IsReference)
            {
                SyntaxNode reference = body;
                while (reference.Kind == SyntaxKind.Group)
                {
                    reference = reference.ChildAt(0);
                }
                int address = Select(reference.ChildAt(0));
                resultTargets = new() { address };
            }
            else
            {
                BuildExpression(body);
                MoveAggregate(body);
                resultTargets = containedValues.TryGetValue(body, out List<int>? valueTargets)
                    ? valueTargets
                    : new();
            }
            Cleanup(body, 0);
            foreach (int target in resultTargets)
            {
                Use(body, target);
            }
            UseObject(body);
            var resultGraph = FormalStorage(function.Type!, function.IsReference);
            List<int> roots = resultTargets;
            int resultAddress = -1;
            if (function.IsReference)
            {
                resultAddress = resultTargets[0];
                initializerValues.Add(resultAddress);
                initializerDestinations.Add(-1);
                roots = new();
                for (int occurrence = 0; occurrence < resultGraph.Nodes[0].Slots.Count; occurrence += 1)
                {
                    roots.Add(ReadReferentOccurrence(body, resultAddress, occurrence));
                }
            }
            if (roots.Count != resultGraph.Nodes[0].Slots.Count)
            {
                throw new InvalidOperationException("Initializer result has incomplete reference occurrences.");
            }
            List<List<int>> referents = new();
            List<int> values = new();
            List<int> destinations = new();
            foreach (var slot in resultGraph.Slots)
            {
                referents.Add(resultGraph.Nodes[slot.Referent].Slots);
                values.Add(FixedTarget((function, 0, -1)));
                destinations.Add(FixedTarget((function, 0, -1)));
            }
            if (values.Count != 0)
            {
                mappedActuals.Add(Event(body, LifetimeOperation.MapFormalStorage, -1),
                    (resultGraph.Nodes[0].Slots, referents, roots, resultAddress, values, destinations));
            }
            initializerValues.AddRange(values);
            initializerDestinations.AddRange(destinations);
            if (!initializerResults.TryGetValue(function, out var resultSummary))
            {
                resultSummary = new();
                initializerResults.Add(function, resultSummary);
                if (function.IsReference)
                {
                    resultSummary.Add((new(), new(), false,
                        EmptyEdges(resultGraph.Nodes[0].Slots.Count), false));
                }
                foreach (var slot in resultGraph.Slots)
                {
                    resultSummary.Add((new(), new(), false,
                        EmptyEdges(resultGraph.Nodes[slot.Referent].Slots.Count),
                        resultGraph.Nodes[slot.Container].Repeated));
                }
            }
        }
        else
        {
            BuildBlock(body);
            Cleanup(body, 0);
            UseConstructedReceiver(body);
        }
        // This event is reachable only on normal fallthrough. Explicit returns
        // have their own exit event; break/continue are never summary exits.
        Event(body, LifetimeOperation.FunctionExit, -1);

        // Graph construction is complete. Solve it without creating runtime
        // owners: the per-node states below exist only for this analysis pass.
        return SolveGraph();

        bool SolveGraph()
        {
            // Keep the cause, not just an invalid bit: distinct formal roots may
            // overlap only at a caller. Acquisition kills this handle's history,
            // but does not revive any other alias to the previous allocation.
            HashSet<(int Borrow, ((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) Cause)>?[] incoming =
                new HashSet<(int Borrow, ((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) Cause)>?[graph.Count];
            incoming[entry] = new();
            HashSet<int>?[] invalidObjects = new HashSet<int>?[graph.Count];
            invalidObjects[entry] = new();
            // Possible occupancy is distinct from definite source initialization.
            // Empty holders have no final effects; joins preserve any live path.
            HashSet<int>?[] occupiedHolders = new HashSet<int>?[graph.Count];
            occupiedHolders[entry] = new();
            // Storage expiry includes scalars and descriptor slots, not just owned
            // payloads. Keep it separate from exported mutation causes.
            HashSet<SemanticSymbol>?[] consumedLocals = new HashSet<SemanticSymbol>?[graph.Count];
            HashSet<int>?[] expiredStorage = new HashSet<int>?[graph.Count];
            expiredStorage[entry] = new();
            consumedLocals[entry] = new();
            // Target identities are flow state, not lexical alias substitutions.
            // Each event owns its incoming sets; outgoing changes never mutate a
            // predecessor. Union at joins preserves every possible branch target.
            Dictionary<int, HashSet<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)>>?[] targets =
                new Dictionary<int, HashSet<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)>>?[graph.Count];
            targets[entry] = new();
            Dictionary<int, List<HashSet<int>>>?[] referentSlots =
                new Dictionary<int, List<HashSet<int>>>?[graph.Count];
            referentSlots[entry] = new();
            // Summary discovery is monotone. Reverse postorder carries facts
            // forward through a loop body before revisiting its joins, avoiding
            // repeated full-state copies caused by breadth-first scheduling.
            // Validation retains FIFO order so diagnostic selection is unchanged.
            int[] rank = new int[graph.Count];
            if (!diagnose)
            {
                bool[] visited = new bool[graph.Count];
                List<int> postorder = new();
                Stack<(int Node, bool Exit)> traversal = new();
                traversal.Push((entry, false));
                while (traversal.Count != 0)
                {
                    var item = traversal.Pop();
                    if (item.Exit)
                    {
                        postorder.Add(item.Node);
                        continue;
                    }
                    if (visited[item.Node])
                    {
                        continue;
                    }
                    visited[item.Node] = true;
                    traversal.Push((item.Node, true));
                    for (int edge = graph[item.Node].Next.Count - 1; edge >= 0; edge--)
                    {
                        traversal.Push((graph[item.Node].Next[edge], false));
                    }
                }
                for (int i = 0; i < postorder.Count; i++)
                {
                    rank[postorder[i]] = postorder.Count - 1 - i;
                }
            }

            bool[] queued = new bool[graph.Count];
            int sequence = 0;
            PriorityQueue<int, int> pending = new();
            void Schedule(int node)
            {
                // State is merged before scheduling: an already-pending visit
                // reads every accumulated change. Do not coalesce validation;
                // preserve its original queue order, including repeated entries.
                if (!diagnose && queued[node])
                {
                    return;
                }
                pending.Enqueue(node, diagnose ? sequence++ : rank[node]);
                queued[node] = true;
            }
            Schedule(entry);
            while (pending.Count != 0)
            {
                int index = pending.Dequeue();
                // Clear before transfer so a back-edge can schedule us again.
                queued[index] = false;
                var step = graph[index];
                var state = new HashSet<(int Borrow, ((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) Cause)>(incoming[index]!);
                HashSet<int> objectState = new(invalidObjects[index]!);
                HashSet<int> holderState = new(occupiedHolders[index]!);
                var consumedState = new HashSet<SemanticSymbol>(consumedLocals[index]!);
                HashSet<int> expiredState = new(expiredStorage[index]!);
                if (step.Operation is LifetimeOperation.RequireAvailableSource or LifetimeOperation.ConsumeSource or LifetimeOperation.ResetSource)
                {
                    SemanticSymbol owner = sourceAvailability[index];
                    if (step.Operation == LifetimeOperation.RequireAvailableSource && consumedState.Contains(owner))
                    {
                        Fail(step.Node, "LYC307", "Aggregate owner was transferred and must be reinitialized before use.");
                    }
                    else if (step.Operation == LifetimeOperation.ConsumeSource)
                    {
                        consumedState.Add(owner);
                    }
                    else if (step.Operation == LifetimeOperation.ResetSource)
                    {
                        consumedState.Remove(owner);
                    }
                }
                var targetState = CopyTargets(targets[index]!);

                var storageState = CopyStorage(referentSlots[index]!);
                void ReplaceTargets(
                    int destination,
                    List<int> sources,
                    List<int> outputCauses,
                    bool outputExpired)
                {
                    var replacement = new HashSet<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)>();
                    var causes = new HashSet<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)>();
                    bool expired = outputExpired;
                    List<HashSet<int>> storage = new();
                    foreach (int source in sources)
                    {
                        if (targetState.TryGetValue(source, out var sourceTargets))
                        {
                            replacement.UnionWith(sourceTargets);
                        }
                        else
                        {
                            replacement.Add(paths[source]);
                        }
                        foreach (var invalidation in state)
                        {
                            if (invalidation.Borrow == source)
                            {
                                causes.Add(invalidation.Cause);
                            }
                        }
                        expired |= expiredState.Contains(source);
                        if (storageState.TryGetValue(source, out var sourceStorage))
                        {
                            MergeStorage(storage, sourceStorage);
                        }
                    }
                    foreach (int cause in outputCauses)
                    {
                        if (targetState.TryGetValue(cause, out var causeTargets))
                        {
                            causes.UnionWith(causeTargets);
                        }
                        else
                        {
                            causes.Add(paths[cause]);
                        }
                    }
                    state.RemoveWhere(item => item.Borrow == destination);
                    expiredState.Remove(destination);
                    targetState[destination] = replacement;
                    storageState[destination] = storage;
                    foreach (var cause in causes)
                    {
                        state.Add((destination, cause));
                    }
                    if (expired)
                    {
                        expiredState.Add(destination);
                    }
                }
                void ApplyClassEffect(SemanticSymbol owner)
                {
                    // Use the scheduled release event, not a declaration-type
                    // guess: preparation locals can survive into the body, while
                    // nested scopes and overwritten holders release immediately.
                    if (diagnose && destructionWritesLinks is not null
                        && destructionWritesLinks(owner))
                    {
                        for (SyntaxNode? source = step.Node; source is not null; source = source.Parent)
                        {
                            if (source.Kind == SyntaxKind.Prepare)
                            {
                                Fail(step.Node, "LYC308", "Preparation cleanup may not mutate managed relationship links.");
                            }
                        }
                    }
                    // Ordinary field ownership can cascade into counted children.
                    // This is a conservative effect closure, not a traversal of
                    // runtime objects: cycles in the class graph terminate here.
                    Stack<SemanticSymbol> pending = new();
                    HashSet<SemanticSymbol> visited = new();
                    pending.Push(owner);
                    while (pending.Count != 0)
                    {
                        SemanticSymbol current = pending.Pop();
                        if (!visited.Add(current))
                        {
                            continue;
                        }
                        summaryChanged |= classEffects[function].Add(current);
                        ApplyMutation(NamedPath((current, classDestruction, -1)));
                        // Generated destruction invokes these actual checked
                        // functions. Include their effects in the same fixed point
                        // as ordinary calls; hidden syntax grants no safety waiver.
                        foreach (SemanticSymbol hook in current.MemberScope!.Methods())
                        {
                            if (!hook.IsFinalHook() && !hook.IsDestructorFragment())
                            {
                                continue;
                            }
                            foreach (var effect in effects[hook])
                            {
                                if (effect.Depth == classGrowth || effect.Root.Kind == SymbolKind.Field)
                                {
                                    ApplyMutation(NamedPath(effect));
                                }
                            }
                            foreach (SemanticSymbol affected in classEffects[hook])
                            {
                                pending.Push(affected);
                            }
                        }
                        foreach (SemanticSymbol field in current.MemberScope!.Fields())
                        {
                            // Membership teardown, not each structural slot, owns
                            // the counted release. Its operation supplies the effect.
                            if (field.IsManagedHandle())
                            {
                                continue;
                            }
                            foreach (SemanticSymbol contained in ContainedClasses(field.Type!))
                            {
                                if (contained.IsCountedClass())
                                {
                                    pending.Push(contained);
                                }
                            }
                        }
                        for (int i = 0; i < objectClasses.Count; i += 1)
                        {
                            if (objectClasses[i] == current && !current.IsCountedClass()
                                && !teardownReceivers.Contains(i))
                            {
                                objectState.Add(i);
                            }
                        }
                    }
                }
                void ApplyMutation(((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) mutation, bool export = true)
                {
                    bool classWide = mutation.Depth < 0;
                    // Global storage keeps its canonical root across call boundaries.
                    // Export its mutations just as we export caller-visible formals.
                    if (export && (IsFormal(mutation) || mutation.Root.Symbol?.Kind == SymbolKind.Field
                        || mutation.Root.Symbol?.Kind == SymbolKind.Global
                        || mutation.Depth == classGrowth))
                    {
                        summaryChanged |= effects[function].Add(SymbolicPath(mutation));
                    }
                    for (int i = 0; i < paths.Count; i += 1)
                    {
                        if (!targetState.TryGetValue(i, out var possibleTargets))
                        {
                            continue;
                        }
                        foreach (var borrowed in possibleTargets)
                        {
                            bool affected;
                            if (classWide)
                            {
                                affected = IsFormal(borrowed)
                                    || (borrowed.Root.Symbol?.Kind == SymbolKind.Field
                                        && borrowed.Root.Symbol?.Scope!.Class == mutation.Root.Symbol
                                        && (mutation.Depth == classDestruction || borrowed.Depth == 0));
                                // A plain field store saves an index, not a pointer.
                                if (indexedFieldDestinations.Contains(i))
                                {
                                    affected = false;
                                }
                            }
                            else
                            {
                                affected = (SameTarget(borrowed, mutation) && borrowed.Depth > mutation.Depth)
                                    || (!SameTarget(borrowed, mutation)
                                        && ((IsFormal(borrowed)
                                                && (IsFormal(mutation) || mutation.Root.Symbol?.Kind is SymbolKind.Field or SymbolKind.Global))
                                            || (IsFormal(mutation) && borrowed.Root.Symbol?.Kind is SymbolKind.Field or SymbolKind.Global)));
                            }
                            if (affected)
                            {
                                state.Add((i, mutation));
                            }
                        }
                    }
                }
                if (step.Operation == LifetimeOperation.OccupyHolder)
                {
                    holderState.Add(step.Borrow);
                }
                else if (step.Operation == LifetimeOperation.MoveHolder)
                {
                    holderState.Remove(step.Borrow);
                }
                else if (step.Operation is LifetimeOperation.ReleaseHolder or LifetimeOperation.PartiallyReleaseHolder)
                {
                    // A partial shrink can release leaves while retaining others.
                    bool occupied = step.Operation == LifetimeOperation.ReleaseHolder
                        ? holderState.Remove(step.Borrow) : holderState.Contains(step.Borrow);
                    if (occupied)
                    {
                        foreach (SemanticSymbol owner in ContainedClasses(holderTypes[step.Borrow]))
                        {
                            if (!owner.IsCountedClass())
                            {
                                continue;
                            }
                            ApplyClassEffect(owner);
                            SemanticSymbol? hook = owner.FinalHook();
                            if (hook is not null)
                            {
                                foreach (SemanticSymbol affected in classEffects[hook])
                                {
                                    ApplyClassEffect(affected);
                                }
                            }
                        }
                    }
                }
                else if (step.Operation == LifetimeOperation.AcquireObject)
                {
                    objectState.Remove(step.Borrow);
                }
                else if (step.Operation == LifetimeOperation.UseObject)
                {
                    if (diagnose && objectState.Contains(step.Borrow))
                    {
                        Fail(step.Node, "LYC330", "Object reference may have been invalidated.");
                    }
                }
                else if (step.Operation == LifetimeOperation.DestroyClass)
                {
                    ApplyClassEffect(destroyedClasses[index]);
                }
                else if (step.Operation == LifetimeOperation.AcquireStorage)
                {
                    state.RemoveWhere(item => item.Borrow == step.Borrow);
                    expiredState.Remove(step.Borrow);
                    targetState[step.Borrow] = new() { paths[step.Borrow] };
                    storageState.Remove(step.Borrow);
                }
                else if (step.Operation == LifetimeOperation.CopyTargets)
                {
                    var copy = copiedTargets[index];
                    // Snapshot before replacement also makes self-copy well-defined.
                    var replacement = new HashSet<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)>();
                    if (targetState.TryGetValue(copy.Source, out var sourceTargets))
                    {
                        foreach (var source in sourceTargets)
                        {
                            replacement.Add((source.Root, source.Depth + copy.DepthDelta, source.Component));
                        }
                    }
                    var causes = new List<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)>();
                    foreach (var item in state)
                    {
                        if (item.Borrow == copy.Source)
                        {
                            causes.Add(item.Cause);
                        }
                    }
                    // Snapshot identities before replacement, including self-copy.
                    List<HashSet<int>> storage = new();
                    if (copy.DepthDelta == 0
                        && storageState.TryGetValue(copy.Source, out var sourceStorage))
                    {
                        foreach (var occurrence in sourceStorage)
                        {
                            storage.Add(new(occurrence));
                        }
                    }
                    storageState[step.Borrow] = storage;
                    bool expired = expiredState.Contains(copy.Source);
                    state.RemoveWhere(item => item.Borrow == step.Borrow);
                    expiredState.Remove(step.Borrow);
                    targetState[step.Borrow] = replacement;
                    foreach (var cause in causes)
                    {
                        state.Add((step.Borrow, cause));
                    }
                    if (expired)
                    {
                        expiredState.Add(step.Borrow);
                    }
                }
                else if (step.Operation == LifetimeOperation.StoreContainedReference)
                {
                    // Resolve every destination before writing. Different formal
                    // parameters can designate the same live caller slot.
                    Dictionary<int, (List<int> Sources, List<int> Causes, bool Expired)> outputs = new();
                    foreach (var replacement in replacedTargets[index])
                    {
                        if (!storageState.TryGetValue(replacement.Address, out var slots)
                            || replacement.Occurrence >= slots.Count)
                        {
                            throw new InvalidOperationException(
                                "Call replacement has no matching live referent slot.");
                        }
                        var destinations = slots[replacement.Occurrence];
                        foreach (int destination in destinations)
                        {
                            if (!outputs.TryGetValue(destination, out var output))
                            {
                                output = (new(), new(), false);
                            }
                            output.Sources.AddRange(replacement.Sources);
                            output.Causes.AddRange(replacement.Causes);
                            output.Expired |= replacement.Expired;
                            if (destinations.Count != 1 || summarizedStorage.Contains(destination))
                            {
                                // This caller slot may not have been selected.
                                output.Sources.Add(destination);
                            }
                            outputs[destination] = output;
                        }
                    }
                    // Sources are independent snapshots captured before this
                    // event; only a slot's own untouched alternative remains live.
                    foreach (var output in outputs)
                    {
                        ReplaceTargets(output.Key, output.Value.Sources,
                            output.Value.Causes, output.Value.Expired);
                    }
                }
                else if (step.Operation == LifetimeOperation.ImportInitializerSlots)
                {
                    var import = importedInitializers[index];
                    if (!initializerResults.TryGetValue(import.Field, out var summary)
                        || summary.Count != import.Slots.Count)
                    {
                        throw new InvalidOperationException("Returning initializer has no matching result graph.");
                    }
                    for (int position = 0; position < import.Slots.Count; position += 1)
                    {
                        int handle = import.Slots[position];
                        var result = summary[position];
                        targetState[handle] = new();
                        foreach (var target in result.Targets)
                        {
                            targetState[handle].Add(NamedPath(target));
                        }
                        state.RemoveWhere(invalidation => invalidation.Borrow == handle);
                        foreach (var cause in result.Causes)
                        {
                            state.Add((handle, NamedPath(cause)));
                        }
                        expiredState.Remove(handle);
                        if (result.Expired)
                        {
                            expiredState.Add(handle);
                        }
                        List<HashSet<int>> storage = new();
                        foreach (var edge in result.Referents)
                        {
                            HashSet<int> destinations = new();
                            foreach (int destination in edge)
                            {
                                if (destination < 0 || destination >= import.Slots.Count)
                                {
                                    throw new InvalidOperationException("Initializer result edge is outside its graph.");
                                }
                                destinations.Add(import.Slots[destination]);
                            }
                            storage.Add(destinations);
                        }
                        storageState[handle] = storage;
                        if (result.Repeated)
                        {
                            summarizedStorage.Add(handle);
                        }
                    }
                }
                else if (step.Operation == LifetimeOperation.MapFormalStorage)
                {
                    var mapping = mappedActuals[index];
                    List<HashSet<int>> sources = new();
                    List<HashSet<int>> destinations = new();
                    for (int slot = 0; slot < mapping.Values.Count; slot += 1)
                    {
                        sources.Add(new());
                        destinations.Add(new());
                    }
                    Queue<(int Formal, int Actual)> reachable = new();
                    for (int occurrence = 0; occurrence < mapping.Roots.Count; occurrence += 1)
                    {
                        int slot = mapping.Roots[occurrence];
                        reachable.Enqueue((slot, mapping.Inputs[occurrence]));
                        if (mapping.Address >= 0)
                        {
                            if (!storageState.TryGetValue(mapping.Address, out var rootSlots)
                                || rootSlots.Count != mapping.Roots.Count)
                            {
                                throw new InvalidOperationException("Call root has no matching live storage slots.");
                            }
                            destinations[slot].UnionWith(rootSlots[occurrence]);
                        }
                    }
                    // A recursive formal graph and a cyclic actual graph are both
                    // finite. Visit their product, not arbitrarily long paths.
                    HashSet<(int Formal, int Actual)> visited = new();
                    while (reachable.Count != 0)
                    {
                        var pair = reachable.Dequeue();
                        if (!visited.Add(pair))
                        {
                            continue;
                        }
                        sources[pair.Formal].Add(pair.Actual);
                        var children = mapping.Referents[pair.Formal];
                        if (children.Count == 0)
                        {
                            continue;
                        }
                        if (!storageState.TryGetValue(pair.Actual, out var actualSlots)
                            || actualSlots.Count != children.Count)
                        {
                            throw new InvalidOperationException("Nested call actual has no matching referent slots.");
                        }
                        for (int occurrence = 0; occurrence < children.Count; occurrence += 1)
                        {
                            int child = children[occurrence];
                            foreach (int actual in actualSlots[occurrence])
                            {
                                destinations[child].Add(actual);
                                reachable.Enqueue((child, actual));
                            }
                        }
                    }
                    // These destinations are new bookkeeping handles, not caller
                    // slots. Publish only after traversal; no live storage is written.
                    for (int slot = 0; slot < mapping.Values.Count; slot += 1)
                    {
                        if (sources[slot].Count == 0)
                        {
                            throw new InvalidOperationException("A formal call slot has no actual source.");
                        }
                        ReplaceTargets(mapping.Values[slot], new(sources[slot]), new(), false);
                        storageState[mapping.Destinations[slot]] = new() { new(destinations[slot]) };
                    }
                }
                else if (step.Operation == LifetimeOperation.LoadContainedReference)
                {
                    var read = dereferencedStorage[index];
                    if (!storageState.TryGetValue(read.Address, out var slots)
                        || read.Occurrence >= slots.Count)
                    {
                        throw new InvalidOperationException(
                            "Contained dereference has no live referent slot.");
                    }
                    List<int> sources = new(slots[read.Occurrence]);
                    ReplaceTargets(step.Borrow, sources, new(), false);
                }
                else if (step.Operation == LifetimeOperation.AttachContainedReference)
                {
                    List<HashSet<int>> storage = new();
                    foreach (int slot in attachedStorage[index])
                    {
                        storage.Add(new() { slot });
                    }
                    storageState[step.Borrow] = storage;
                }
                else if (step.Operation == LifetimeOperation.SelectComponentSlots)
                {
                    var projection = projectedStorage[index];
                    List<HashSet<int>> storage = new();
                    if (projection.Count != 0)
                    {
                        if (!storageState.TryGetValue(projection.Address, out var slots)
                            || projection.Offset + projection.Count > slots.Count)
                        {
                            throw new InvalidOperationException(
                                "Inline storage projection exceeds live referent slots.");
                        }
                        for (int occurrence = 0; occurrence < projection.Count; occurrence += 1)
                        {
                            storage.Add(new(slots[projection.Offset + occurrence]));
                        }
                    }
                    storageState[step.Borrow] = storage;
                }
                else if (step.Operation == LifetimeOperation.StoreThroughSlots)
                {
                    var store = storedReferents[index];
                    if (!storageState.TryGetValue(store.Address, out var slots)
                        || slots.Count != store.Count)
                    {
                        throw new InvalidOperationException(
                            "Contained assignment has no matching live referent slots.");
                    }
                    // Copy the destination set before writing any of its members.
                    // A may-select address cannot prove that every candidate was
                    // overwritten: retain each candidate's untouched alternative.
                    List<int> destinations = new(slots[store.Occurrence]);
                    foreach (int destination in destinations)
                    {
                        List<int> sources = new() { store.Source };
                        if (destinations.Count != 1 || summarizedStorage.Contains(destination))
                        {
                            sources.Add(destination);
                        }
                        ReplaceTargets(destination, sources, new(), false);
                    }
                }
                else if (step.Operation == LifetimeOperation.EndLocalStorage)
                {
                    SemanticSymbol local = endedStorage[index];
                    for (int borrow = 0; borrow < paths.Count; borrow += 1)
                    {
                        if (targetState.TryGetValue(borrow, out var possibleTargets))
                        {
                            foreach (var target in possibleTargets)
                            {
                                if (target.Root.Symbol == local && target.Component == -1)
                                {
                                    expiredState.Add(borrow);
                                }
                            }
                        }
                    }
                }
                else if (step.Operation == LifetimeOperation.UseStorage)
                {
                    if (diagnose && expiredState.Contains(step.Borrow))
                    {
                        Fail(step.Node, "LYC326", "Borrowed local storage has ended its lifetime.");
                    }
                    foreach (var item in state)
                    {
                        if (item.Borrow == step.Borrow)
                        {
                            foreach (var target in targetState[step.Borrow])
                            {
                                RequireSafe(step.Node, item.Cause, target);
                            }
                        }
                    }
                }
                else if (step.Operation == LifetimeOperation.MutateStorage)
                {
                    // A constructor's direct self store changes newly allocated
                    // storage, not an existing caller object's payload. It still
                    // invalidates local borrows acquired earlier in this body.
                    bool freshSelfStore = step.Node.Kind == SyntaxKind.Member
                        && function.Scope?.Class is SemanticSymbol constructingClass
                        && function.Name == constructingClass.Name
                        && step.Node.ChildAt(0).Fact?.Symbol == function.FunctionScope!.ParameterAt(0);
                    if (targetState.TryGetValue(step.Borrow, out var mutatedTargets))
                    {
                        foreach (var target in mutatedTargets)
                        {
                            ApplyMutation(target, !freshSelfStore);
                        }
                    }
                    else
                    {
                        // Summary effects and constructor growth are fixed effect
                        // descriptors, not acquired addresses. They still execute
                        // even though they have no flow-sensitive target holder.
                        ApplyMutation(paths[step.Borrow], !freshSelfStore);
                    }
                }
                else if (step.Operation == LifetimeOperation.CallObligation)
                {
                    var requirement = callRequirements[index];
                    var changedTargets = targetState.TryGetValue(requirement.Changed, out var changedActuals)
                        ? changedActuals
                        : new HashSet<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)> { paths[requirement.Changed] };
                    var usedTargets = targetState.TryGetValue(requirement.Used, out var usedActuals)
                        ? usedActuals
                        : new HashSet<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)> { paths[requirement.Used] };
                    foreach (var changedTarget in changedTargets)
                    {
                        foreach (var usedTarget in usedTargets)
                        {
                            RequireSafe(step.Node, changedTarget, usedTarget);
                        }
                    }
                }
                if (step.Operation == LifetimeOperation.FunctionExit)
                {
                    summaryChanged |= returningFunctions.Add(function);
                    if (function.InitializerScope is not null)
                    {
                        var resultSummary = initializerResults[function];
                        for (int position = 0; position < initializerValues.Count; position += 1)
                        {
                            int handle = initializerValues[position];
                            var result = resultSummary[position];
                            if (targetState.TryGetValue(handle, out var resultTargets))
                            {
                                foreach (var target in resultTargets)
                                {
                                    if (target.Root.Symbol is not null)
                                    {
                                        summaryChanged |= result.Targets.Add(SymbolicPath(target));
                                    }
                                    else if (!result.Expired)
                                    {
                                        // A caller cannot retain storage owned by this call.
                                        // Preserve the lost lifetime as an expired slot, not an absent dependency.
                                        result.Expired = true;
                                        summaryChanged = true;
                                    }
                                }
                            }
                            foreach (var invalidation in state)
                            {
                                if (invalidation.Borrow == handle)
                                {
                                    if (invalidation.Cause.Root.Symbol is not null)
                                    {
                                        summaryChanged |= result.Causes.Add(SymbolicPath(invalidation.Cause));
                                    }
                                    else if (!result.Expired)
                                    {
                                        // A caller cannot retain storage owned by this call.
                                        // Preserve the lost lifetime as an expired slot, not an absent dependency.
                                        result.Expired = true;
                                        summaryChanged = true;
                                    }
                                }
                            }
                            if (expiredState.Contains(handle) && !result.Expired)
                            {
                                result.Expired = true;
                                summaryChanged = true;
                            }
                            int destination = initializerDestinations[position];
                            if (destination >= 0
                                && storageState.TryGetValue(destination, out var destinationSlots)
                                && destinationSlots[0].Count > 1
                                && !result.Repeated)
                            {
                                result.Repeated = true;
                                summaryChanged = true;
                            }
                            if (result.Referents.Count != 0)
                            {
                                if (!storageState.TryGetValue(handle, out var children)
                                    || children.Count != result.Referents.Count)
                                {
                                    throw new InvalidOperationException("Initializer result lost nested storage.");
                                }
                                for (int occurrence = 0; occurrence < children.Count; occurrence += 1)
                                {
                                    foreach (int child in children[occurrence])
                                    {
                                        bool mapped = false;
                                        for (int candidate = 0; candidate < initializerDestinations.Count; candidate += 1)
                                        {
                                            int candidateHandle = initializerDestinations[candidate];
                                            if (candidateHandle >= 0
                                                && storageState.TryGetValue(candidateHandle, out var candidateSlots)
                                                && candidateSlots[0].Contains(child))
                                            {
                                                mapped = true;
                                                summaryChanged |= result.Referents[occurrence].Add(candidate);
                                            }
                                        }
                                        if (!mapped)
                                        {
                                            throw new InvalidOperationException("Initializer result edge has no summary position.");
                                        }
                                    }
                                }
                            }
                            resultSummary[position] = result;
                        }
                    }
                    // Root copies stay private; nested referents are caller-visible
                    // for both value and reference parameters. Capture after cleanup.
                    foreach (var binding in externalFormalSlots)
                    {
                        var key = binding.Key;
                        int slot = binding.Value;
                        if (!replacements[function].TryGetValue(key, out var result))
                        {
                            result = (new(), new(), false);
                            replacements[function].Add(key, result);
                            summaryChanged = true;
                        }
                        if (targetState.TryGetValue(slot, out var exitTargets))
                        {
                            foreach (var target in exitTargets)
                            {
                                if (target.Root.Symbol is not null)
                                {
                                    summaryChanged |= result.Targets.Add(SymbolicPath(target));
                                }
                                else if (!result.Expired)
                                {
                                    // A caller cannot retain storage owned by this call.
                                    // Preserve the lost lifetime as an expired slot, not an absent dependency.
                                    result.Expired = true;
                                    summaryChanged = true;
                                }
                            }
                        }
                        foreach (var invalidation in state)
                        {
                            if (invalidation.Borrow == slot)
                            {
                                if (invalidation.Cause.Root.Symbol is not null)
                                {
                                    summaryChanged |= result.Causes.Add(SymbolicPath(invalidation.Cause));
                                }
                                else if (!result.Expired)
                                {
                                    // A caller cannot retain storage owned by this call.
                                    // Preserve the lost lifetime as an expired slot, not an absent dependency.
                                    result.Expired = true;
                                    summaryChanged = true;
                                }
                            }
                        }
                        if (expiredState.Contains(slot) && !result.Expired)
                        {
                            result.Expired = true;
                            summaryChanged = true;
                        }
                        replacements[function][key] = result;
                    }
                }
                foreach (int next in step.Next)
                {
                    if (incoming[next] is null)
                    {
                        incoming[next] = new(state);
                        invalidObjects[next] = new(objectState);
                        occupiedHolders[next] = new(holderState);
                        expiredStorage[next] = new(expiredState);
                        consumedLocals[next] = new(consumedState);
                        targets[next] = CopyTargets(targetState);
                        referentSlots[next] = CopyStorage(storageState);
                        Schedule(next);
                    }
                    else
                    {
                        int consumedBefore = consumedLocals[next]!.Count;
                        consumedLocals[next]!.UnionWith(consumedState);
                        int before = incoming[next]!.Count + invalidObjects[next]!.Count
                            + occupiedHolders[next]!.Count + expiredStorage[next]!.Count;
                        incoming[next]!.UnionWith(state);
                        invalidObjects[next]!.UnionWith(objectState);
                        occupiedHolders[next]!.UnionWith(holderState);
                        expiredStorage[next]!.UnionWith(expiredState);
                        bool targetsChanged = false;
                        foreach (var pair in targetState)
                        {
                            if (!targets[next]!.TryGetValue(pair.Key, out var existingTargets))
                            {
                                targets[next]!.Add(pair.Key, new(pair.Value));
                                targetsChanged = true;
                            }
                            else
                            {
                                int targetCount = existingTargets.Count;
                                existingTargets.UnionWith(pair.Value);
                                targetsChanged |= existingTargets.Count != targetCount;
                            }
                        }
                        foreach (var pair in storageState)
                        {
                            if (!referentSlots[next]!.TryGetValue(pair.Key, out var slots))
                            {
                                slots = new();
                                referentSlots[next]!.Add(pair.Key, slots);
                                targetsChanged = true;
                            }
                            targetsChanged |= MergeStorage(slots, pair.Value);
                        }
                        if (consumedBefore != consumedLocals[next]!.Count
                            || targetsChanged || incoming[next]!.Count + invalidObjects[next]!.Count
                            + occupiedHolders[next]!.Count + expiredStorage[next]!.Count != before)
                        {
                            Schedule(next);
                        }
                    }
                }
            }
            return summaryChanged;
        }

        Dictionary<int, HashSet<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)>> CopyTargets(
            Dictionary<int, HashSet<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)>> source)
        {
            var copy = new Dictionary<int, HashSet<((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component)>>();
            foreach (var pair in source)
            {
                copy.Add(pair.Key, new(pair.Value));
            }
            return copy;
        }
        Dictionary<int, List<HashSet<int>>> CopyStorage(
            Dictionary<int, List<HashSet<int>>> source)
        {
            Dictionary<int, List<HashSet<int>>> copy = new();
            foreach (var pair in source)
            {
                List<HashSet<int>> occurrences = new();
                foreach (var occurrence in pair.Value)
                {
                    occurrences.Add(new(occurrence));
                }
                copy.Add(pair.Key, occurrences);
            }
            return copy;
        }
        bool MergeStorage(List<HashSet<int>> destination, List<HashSet<int>> source)
        {
            if (source.Count == 0)
            {
                return false;
            }
            if (destination.Count == 0)
            {
                foreach (var occurrence in source)
                {
                    destination.Add(new(occurrence));
                }
                return true;
            }
            if (destination.Count != source.Count)
            {
                throw new InvalidOperationException("Referent storage occurrence count changed at a flow join.");
            }
            bool changed = false;
            for (int i = 0; i < source.Count; i += 1)
            {
                int before = destination[i].Count;
                destination[i].UnionWith(source[i]);
                changed |= destination[i].Count != before;
            }
            return changed;
        }
        bool IsFormal(((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) path)
        {
            return path.Root.Symbol?.Kind == SymbolKind.Parameter
                && (path.Root.Symbol!.IsReference || path.Component >= 0)
                && path.Root.Symbol?.Scope == function.FunctionScope;
        }
        bool SameTarget(((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) first,
            ((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) second)
        {
            return first.Root == second.Root && first.Component == second.Component;
        }
        void RequireSafe(SyntaxNode node, ((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) mutation,
            ((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) used)
        {
            if (mutation.Depth < 0)
            {
                if (IsFormal(used))
                {
                    summaryChanged |= obligations[function].Add((SymbolicPath(mutation), SymbolicPath(used)));
                }
                else if (diagnose && used.Root.Symbol?.Kind == SymbolKind.Field
                    && used.Root.Symbol?.Scope!.Class == mutation.Root.Symbol
                    && (mutation.Depth == classDestruction || used.Depth == 0))
                {
                    Fail(node, "LYC326", "Borrowed storage may have been invalidated.");
                }
            }
            else if (SameTarget(mutation, used) && used.Depth > mutation.Depth)
            {
                if (diagnose)
                {
                    Fail(node, "LYC326", "Borrowed storage may have been invalidated.");
                }
            }
            else if (!SameTarget(mutation, used)
                && ((IsFormal(mutation)
                        && (IsFormal(used) || used.Root.Symbol?.Kind is SymbolKind.Field or SymbolKind.Global))
                    || (IsFormal(used) && mutation.Root.Symbol?.Kind is SymbolKind.Field or SymbolKind.Global)))
            {
                summaryChanged |= obligations[function].Add((SymbolicPath(mutation), SymbolicPath(used)));
            }
        }

        void UseConstructedReceiver(SyntaxNode node)
        {
            // A constructor's unit body still returns an object implicitly.
            // It must not hand its caller a receiver invalidated by the body.
            if (function.Scope?.Class is SemanticSymbol owner && function.Name == owner.Name)
            {
                SemanticSymbol receiver = function.FunctionScope!.ParameterAt(0);
                ObjectEvents(node, LifetimeOperation.UseObject, objectBindings[receiver]);
            }
        }
        int NewObject(SyntaxNode node, SemanticSymbol owner)
        {
            int handle = objectClasses.Count;
            objectClasses.Add(owner);
            // Protect a fresh direct observation of the exact receiver, not
            // every object reached through it or a saved child of equal type.
            if (teardownReceiver is not null && node.Kind == SyntaxKind.Name
                && node.Fact?.Symbol == teardownReceiver)
            {
                teardownReceivers.Add(handle);
            }
            Event(node, LifetimeOperation.AcquireObject, handle);
            return handle;
        }
        List<int> NewObjects(SyntaxNode node, SemanticType type)
        {
            List<int> handles = new();
            foreach (SemanticSymbol owner in ContainedClasses(type))
            {
                handles.Add(NewObject(node, owner));
            }
            return handles;
        }
        void ObjectEvents(SyntaxNode node, LifetimeOperation operation, List<int> handles)
        {
            foreach (int handle in handles)
            {
                Event(node, operation, handle);
            }
        }
        void UseObject(SyntaxNode node)
        {
            if (objectValues.TryGetValue(node, out List<int>? handles))
            {
                ObjectEvents(node, LifetimeOperation.UseObject, handles);
            }
        }
        IEnumerable<SemanticSymbol> ContainedClasses(SemanticType type)
        {
            // These are possible lifetime effects, not runtime destruction
            // steps. Repeated components of one class contribute one effect.
            // Follow canonical structure rather than names or flattened keys.
            Stack<SemanticType> pendingTypes = new();
            HashSet<SemanticType> visitedTypes = new();
            HashSet<SemanticSymbol> visitedClasses = new();
            pendingTypes.Push(type);
            while (pendingTypes.Count != 0)
            {
                SemanticType current = pendingTypes.Pop();
                if (!visitedTypes.Add(current))
                {
                    continue;
                }
                if (current.Kind == SemanticTypeKind.Array)
                {
                    pendingTypes.Push(SemanticTypes.ElementOf(current));
                }
                else if (current.Kind is SemanticTypeKind.Tuple or SemanticTypeKind.Union)
                {
                    for (int i = current.ComponentCount() - 1; i >= 0; i -= 1)
                    {
                        pendingTypes.Push(current.ComponentAt(i));
                    }
                }
                else if (current.Declaration?.Kind == SymbolKind.Struct)
                {
                    // Inline values preserve the lifetime obligations of all
                    // contained handles. The visited set also bounds recursion
                    // through array descriptors back to this nominal type.
                    foreach (SemanticSymbol field in current.Declaration.MemberScope!.Fields())
                    {
                        if (!field.IsReference)
                        {
                            pendingTypes.Push(field.Type!);
                        }
                    }
                }
                else if (current.Declaration?.Kind == SymbolKind.Enum)
                {
                    // Effects include every possible active payload, while
                    // runtime cleanup visits only the actual selected tag.
                    foreach (SemanticSymbol variant in current.Declaration.Variants())
                    {
                        foreach (SemanticSymbol field in variant.MemberScope!.Fields())
                        {
                            pendingTypes.Push(field.Type!);
                        }
                    }
                }
                else if (current.Class is SemanticSymbol owner && visitedClasses.Add(owner))
                {
                    yield return owner;
                }
            }
        }
        bool HasCountedContents(SemanticType type)
        {
            foreach (SemanticSymbol owner in ContainedClasses(type))
            {
                if (owner.IsCountedClass())
                {
                    return true;
                }
            }
            return false;
        }
        void Release(SyntaxNode node, SemanticType type)
        {
            // A release may reach zero. Record every contained counted
            // class's finalization without invalidating retained siblings.
            foreach (SemanticSymbol owner in ContainedClasses(type))
            {
                if (!owner.IsCountedClass())
                {
                    continue;
                }
                DestroyClass(node, owner);
                SemanticSymbol? hook = owner.FinalHook();
                if (hook is not null)
                {
                    foreach (SemanticSymbol affected in classEffects[hook])
                    {
                        DestroyClass(node, affected);
                    }
                }
            }
        }
        // Storage identity is not cleanup ownership. Reuse the existing
        // holder when this storage can contain counted references; scalar-only
        // aggregates have storage identities without counted cleanup holders.
        bool TryStorageHolder(
            (SemanticSymbol? Symbol, SyntaxNode? Temporary) root,
            out int holder)
        {
            if (root.Symbol is SemanticSymbol symbol)
            {
                return localHolders.TryGetValue(symbol, out holder);
            }
            if (root.Temporary is SyntaxNode temporary)
            {
                return aggregateTemporaries.TryGetValue(temporary, out holder);
            }
            holder = -1;
            return false;
        }
        int RegisterHolder(SyntaxNode node, SemanticType type, bool initialized)
        {
            if (!HasCountedContents(type))
            {
                return -1;
            }
            int holder = holderTypes.Count;
            holderTypes.Add(type);
            cleanupFrames[^1].Holders.Add(holder);
            // A loop executes the declaration again with fresh empty storage.
            Event(node, initialized ? LifetimeOperation.OccupyHolder : LifetimeOperation.MoveHolder, holder);
            return holder;
        }
        bool KnownEmptyArray(SyntaxNode node)
        {
            // Only literal construction proves that no counted leaf exists.
            // Unknown copies/calls remain conservative; later mutations can
            // populate a known-empty owner through its ordinary root path.
            Stack<SyntaxNode> pending = new();
            pending.Push(node);
            while (pending.Count != 0)
            {
                SyntaxNode next = pending.Pop();
                if (next.Kind == SyntaxKind.Group)
                {
                    pending.Push(next.ChildAt(0));
                }
                else if (next.Kind == SyntaxKind.Array)
                {
                    for (int i = 0; i < next.ChildCount(); i += 1)
                    {
                        pending.Push(next.ChildAt(i));
                    }
                }
                else
                {
                    return false;
                }
            }
            return true;
        }
        void SourceAvailability(SyntaxNode node, SemanticSymbol? owner, LifetimeOperation operation)
        {
            if (owner?.Kind == SymbolKind.Local && !owner.IsReference
                && AggregateStorage(owner.Type!))
            {
                sourceAvailability.Add(Event(node, operation, 0), owner);
            }
        }
        void MoveAggregate(SyntaxNode node)
        {
            if (node.Fact?.TransfersOwnership == true)
            {
                SyntaxNode source = node;
                while (source.Kind == SyntaxKind.Group)
                {
                    source = source.ChildAt(0);
                }
                SemanticSymbol owner = source.Fact!.Symbol!;
                SourceAvailability(node, owner, LifetimeOperation.ConsumeSource);
                if (localHolders.TryGetValue(owner, out int localHolder))
                {
                    // Transfer disarms cleanup without invoking finalizers.
                    Event(node, LifetimeOperation.MoveHolder, localHolder);
                }
                // Remaining cleanup must not use aliases of the consumed source.
                int end = Event(node, LifetimeOperation.EndLocalStorage, 0);
                endedStorage.Add(end, owner);
                return;
            }
            while (node.Kind == SyntaxKind.Group)
            {
                node = node.ChildAt(0);
            }
            if (aggregateTemporaries.TryGetValue(node, out int holder))
            {
                Event(node, LifetimeOperation.MoveHolder, holder);
            }
        }
        void Cleanup(SyntaxNode node, int firstFrame)
        {
            for (int frame = cleanupFrames.Count - 1; frame >= firstFrame; frame -= 1)
            {
                List<int> holders = cleanupFrames[frame].Holders;
                for (int holder = holders.Count - 1; holder >= 0; holder -= 1)
                {
                    Event(node, LifetimeOperation.ReleaseHolder, holders[holder]);
                }
                // Finalizer effects run while this frame's local storage
                // still exists; only then do its addresses cease to be valid.
                foreach (SemanticSymbol local in cleanupFrames[frame].Storage)
                {
                    int end = Event(node, LifetimeOperation.EndLocalStorage, -1);
                    endedStorage.Add(end, local);
                }
            }
        }
        void DestroyClass(SyntaxNode node, SemanticSymbol owner)
        {
            int effect = Event(node, LifetimeOperation.DestroyClass, -1);
            destroyedClasses.Add(effect, owner);
        }
        int Event(SyntaxNode node, LifetimeOperation operation, int borrow)
        {
            int index = graph.Count;
            graph.Add((node, operation, borrow, new()));
            foreach (int previous in frontier)
            {
                graph[previous].Next.Add(index);
            }
            frontier = new() { index };
            return index;
        }
        IEnumerable<SemanticSymbol> ReferenceOccurrences(SemanticType type)
        {
            // Layout validation has already excluded inline cycles. Do not
            // deduplicate canonical types: repeated inline positions are
            // distinct slots. Arrays and class handles end this traversal;
            // escape classification separately rejects borrowed array elements.
            Stack<(SemanticType Type, SemanticSymbol? Reference)> pending = new();
            pending.Push((type, null));
            while (pending.Count != 0)
            {
                var current = pending.Pop();
                if (current.Reference is SemanticSymbol reference)
                {
                    yield return reference;
                    continue;
                }
                if (current.Type.Kind == SemanticTypeKind.Tuple)
                {
                    for (int index = current.Type.ComponentCount() - 1; index >= 0; index -= 1)
                    {
                        pending.Push((current.Type.ComponentAt(index), null));
                    }
                }
                else if (current.Type.Kind == SemanticTypeKind.Nominal
                    && current.Type.Declaration?.Kind == SymbolKind.Struct)
                {
                    SemanticScope scope = current.Type.Declaration.MemberScope
                        ?? throw new InvalidOperationException("Struct member scope is incomplete.");
                    List<SemanticSymbol> fields = new(scope.Fields());
                    for (int index = fields.Count - 1; index >= 0; index -= 1)
                    {
                        SemanticSymbol field = fields[index];
                        SemanticType fieldType = field.Type
                            ?? throw new InvalidOperationException("Struct field type is incomplete.");
                        pending.Push((fieldType, field.IsReference ? field : null));
                    }
                }
            }
        }
        List<HashSet<int>> EmptyEdges(int count)
        {
            List<HashSet<int>> edges = new();
            for (int occurrence = 0; occurrence < count; occurrence += 1)
            {
                edges.Add(new());
            }
            return edges;
        }
        (List<(SemanticType Type, int Parent, List<int> Slots, bool Repeated)> Nodes,
            List<(SemanticSymbol Field, int Container, int Referent)> Slots)
            FormalStorage(SemanticType type, bool rootIsReferent)
        {
            // This is a finite symbolic storage graph, not a layout expansion.
            // Inline reference occurrences remain ordered and distinct. A type
            // reached again on the SAME ancestry path folds to that ancestor;
            // equal types in sibling branches never merge merely by identity.
            List<(SemanticType Type, int Parent, List<int> Slots, bool Repeated)> nodes = new();
            List<(SemanticSymbol Field, int Container, int Referent)> slots = new();
            AddNode(type, -1);
            for (int nodeIndex = 0; nodeIndex < nodes.Count; nodeIndex += 1)
            {
                foreach (int slotIndex in nodes[nodeIndex].Slots)
                {
                    var slot = slots[slotIndex];
                    SemanticType referentType = slot.Field.Type
                        ?? throw new InvalidOperationException("Reference field type is incomplete.");
                    int referent = nodeIndex;
                    // A value parameter's root is a private copy, never the
                    // external storage reached through one of its references.
                    // Keep it distinct even when the referent type matches.
                    while (referent >= 0
                        && (nodes[referent].Type != referentType
                            || (referent == 0 && !rootIsReferent)))
                    {
                        referent = nodes[referent].Parent;
                    }
                    if (referent < 0)
                    {
                        referent = AddNode(referentType, nodeIndex);
                    }
                    else
                    {
                        var repeated = nodes[referent];
                        repeated.Repeated = true;
                        nodes[referent] = repeated;
                    }
                    slots[slotIndex] = (slot.Field, slot.Container, referent);
                }
            }
            // Descendants of a folded node can also stand for several actual
            // locations, including branches that are not themselves cyclic.
            Queue<int> pending = new();
            for (int nodeIndex = 0; nodeIndex < nodes.Count; nodeIndex += 1)
            {
                if (nodes[nodeIndex].Repeated)
                {
                    pending.Enqueue(nodeIndex);
                }
            }
            while (pending.Count != 0)
            {
                int nodeIndex = pending.Dequeue();
                foreach (int slotIndex in nodes[nodeIndex].Slots)
                {
                    int referent = slots[slotIndex].Referent;
                    var reached = nodes[referent];
                    if (!reached.Repeated)
                    {
                        reached.Repeated = true;
                        nodes[referent] = reached;
                        pending.Enqueue(referent);
                    }
                }
            }
            return (nodes, slots);

            int AddNode(SemanticType nodeType, int parent)
            {
                int index = nodes.Count;
                List<int> occurrences = new();
                nodes.Add((nodeType, parent, occurrences, false));
                foreach (SemanticSymbol field in ReferenceOccurrences(nodeType))
                {
                    occurrences.Add(slots.Count);
                    slots.Add((field, index, -1));
                }
                return index;
            }
        }
        int ReferenceCount(SemanticType type)
        {
            int count = 0;
            foreach (SemanticSymbol field in ReferenceOccurrences(type))
            {
                count += 1;
            }
            return count;
        }
        (int Offset, int Count, bool IsReference) ContainedProjection(SyntaxNode member)
        {
            SemanticType receiverType = member.ChildAt(0).Fact!.Type;
            int offset = 0;
            if (receiverType.Kind == SemanticTypeKind.Tuple)
            {
                int index = int.Parse(Text(member), System.Globalization.CultureInfo.InvariantCulture);
                for (int preceding = 0; preceding < index; preceding += 1)
                {
                    offset += ReferenceCount(receiverType.ComponentAt(preceding));
                }
                return (offset, ReferenceCount(receiverType.ComponentAt(index)), false);
            }
            SemanticScope scope = receiverType.Declaration!.MemberScope!;
            foreach (SemanticSymbol field in scope.Fields())
            {
                int count = field.IsReference ? 1 : ReferenceCount(field.Type!);
                if (field == member.Fact!.Symbol)
                {
                    return (offset, count, field.IsReference);
                }
                offset += count;
            }
            throw new InvalidOperationException("Selected struct field is absent from its declared scope.");
        }
        int FixedTarget((SemanticSymbol Root, int Depth, int Component) path)
        {
            return FixedStorageTarget(NamedPath(path));
        }
        int FixedStorageTarget(
            ((SemanticSymbol? Symbol, SyntaxNode? Temporary) Root, int Depth, int Component) path)
        {
            // A summary descriptor is not an acquired address. Its fixed
            // identity remains meaningful without a worklist acquisition.
            int handle = paths.Count;
            paths.Add(path);
            return handle;
        }
        int Acquire(SyntaxNode node, (SemanticSymbol Root, int Depth, int Component) path)
        {
            int handle = paths.Count;
            paths.Add(((path.Root, null), path.Depth, path.Component));
            Event(node, LifetimeOperation.AcquireStorage, handle);
            return handle;
        }
        // Evaluation already owns the computed value. This checker-local
        // storage identity creates no cleanup owner and is needed even when
        // an integer array has no counted contents and thus no holder entry.
        int AcquireTemporary(SyntaxNode node)
        {
            int result = paths.Count;
            paths.Add(((null, node), 0, -1));
            Event(node, LifetimeOperation.AcquireStorage, result);

            // Seed referent slots exactly as for an initialized named local.
            // Copying these analysis occurrences does not extend a borrow.
            List<int> occurrences = new();
            foreach (SemanticSymbol field in ReferenceOccurrences(node.Fact!.Type))
            {
                occurrences.Add(FixedStorageTarget(((null, node), 0, occurrences.Count)));
            }
            if (containedValues.TryGetValue(node, out var values))
            {
                StoreContained(node, occurrences, values);
            }
            if (occurrences.Count != 0)
            {
                // Projections need the live storage-to-slot relationship too.
                attachedStorage.Add(Event(node, LifetimeOperation.AttachContainedReference, result), occurrences);
            }
            return result;
        }
        int AcquireDerived(SyntaxNode node, int parent, int depth)
        {
            int handle = paths.Count;
            paths.Add((paths[parent].Root, depth, paths[parent].Component));
            int copied = Event(node, LifetimeOperation.CopyTargets, handle);
            copiedTargets.Add(copied, (parent, depth - paths[parent].Depth));
            if (partialHolders.Contains(parent))
            {
                partialHolders.Add(handle);
            }
            if (selectedObjects.TryGetValue(parent, out List<int>? objects))
            {
                selectedObjects.Add(handle, objects);
            }
            return handle;
        }
        List<int> SnapshotContained(SyntaxNode node, List<int> sources)
        {
            List<int> snapshot = new();
            foreach (int source in sources)
            {
                snapshot.Add(AcquireDerived(node, source, paths[source].Depth));
            }
            return snapshot;
        }
        int ReadReferentOccurrence(SyntaxNode node, int address, int occurrence)
        {
            // This path is bookkeeping only: event 17 supplies the actual
            // targets and history without acquiring a fresh valid borrow.
            int handle = FixedStorageTarget(paths[address]);
            int read = Event(node, LifetimeOperation.LoadContainedReference, handle);
            dereferencedStorage.Add(read, (address, occurrence));
            return handle;
        }
        List<int> SnapshotReferent(SyntaxNode node, int address)
        {
            List<int> snapshot = new();
            int count = ReferenceCount(node.Fact!.Type);
            for (int occurrence = 0; occurrence < count; occurrence += 1)
            {
                snapshot.Add(ReadReferentOccurrence(node, address, occurrence));
            }
            return snapshot;
        }
        void StoreContained(SyntaxNode node, List<int> destinations, List<int> sources)
        {
            if (destinations.Count != sources.Count)
            {
                throw new InvalidOperationException("Contained reference occurrence count changed during assignment.");
            }
            for (int i = 0; i < destinations.Count; i += 1)
            {
                // Replace this slot on the current graph path. The worklist
                // joins alternatives; lexical traversal must not choose one.
                int copied = Event(node, LifetimeOperation.CopyTargets, destinations[i]);
                copiedTargets.Add(copied, (sources[i], 0));
            }
        }
        void Use(SyntaxNode node, int handle)
        {
            Event(node, LifetimeOperation.UseStorage, handle);
            SemanticSymbol? root = paths[handle].Root.Symbol;
            // Selecting the local descriptor for whole-value replacement
            // does not read its old object elements. Deeper selections do.
            if (paths[handle].Depth > 0
                && root?.Type is SemanticType rootType && rootType.ArrayDepth > 0
                && objectBindings.TryGetValue(root, out List<int>? arrayObjects))
            {
                ObjectEvents(node, LifetimeOperation.UseObject, arrayObjects);
            }
            if (selectedObjects.TryGetValue(handle, out List<int>? selected))
            {
                ObjectEvents(node, LifetimeOperation.UseObject, selected);
            }
        }
        // Select each containing descriptor before evaluating the next
        // index. Later index/argument effects must not invalidate it.
        int Select(SyntaxNode node, bool initializing = false)
        {
            if (node.Kind == SyntaxKind.Group)
            {
                return Select(node.ChildAt(0), initializing);
            }
            if (node.Kind == SyntaxKind.Name
                || node.Fact?.Symbol?.Kind is SymbolKind.Global or SymbolKind.Constant)
            {
                SemanticSymbol symbol = node.Fact!.Symbol!;
                if (!initializing)
                {
                    SourceAvailability(node, symbol, LifetimeOperation.RequireAvailableSource);
                }
                if (aliases.TryGetValue(symbol, out int alias))
                {
                    Use(node, alias);
                    return AcquireDerived(node, alias, paths[alias].Depth);
                }
                int storage = Acquire(node, (symbol, 0, -1));
                if (containedBindings.TryGetValue(symbol, out List<int>? storageTargets))
                {
                    attachedStorage.Add(Event(node, LifetimeOperation.AttachContainedReference, storage), storageTargets);
                }
                return storage;
            }
            if (node.Kind == SyntaxKind.Member)
            {
                if (node.ChildAt(0).Fact!.Type.Kind == SemanticTypeKind.Tuple
                    || node.ChildAt(0).Fact!.Type.Declaration?.Kind == SymbolKind.Struct)
                {
                    // Inline selection crosses no backing allocation. Keep
                    // the storage root/depth and its last-use obligations.
                    int tupleParent = Select(node.ChildAt(0));
                    return SelectInlineComponent(node, tupleParent);
                }
                // Direct field assignment currently keeps no escaping borrow.
                // A field is the root of any owned array backing, distinct
                // from the local variable holding the object's index.
                SyntaxNode receiver = node.ChildAt(0);
                BuildExpression(receiver);
                UseObject(receiver);
                RegisterComputedReceiver(receiver);
                int selected = Acquire(node, (node.Fact!.Symbol!, 0, -1));
                selectedObjects.Add(selected, objectValues[receiver]);
                return selected;
            }
            int parent = Select(node.ChildAt(0));
            BuildExpression(node.ChildAt(1));
            Use(node, parent);
            var path = paths[parent];
            return AcquireDerived(node, parent, path.Depth + 1);
        }
        int SelectInlineComponent(SyntaxNode node, int tupleParent)
        {
            Use(node, tupleParent);
            var projection = ContainedProjection(node);
            if (projection.IsReference)
            {
                // The field holds an address elsewhere. Selecting it
                // does not select the pointer slot inside this holder.
                int target = ReadReferentOccurrence(node, tupleParent, projection.Offset);
                Use(node, target);
                return target;
            }
            int selectedComponent = AcquireDerived(node, tupleParent, paths[tupleParent].Depth);
            projectedStorage.Add(Event(node, LifetimeOperation.SelectComponentSlots, selectedComponent),
                (tupleParent, projection.Offset, projection.Count));
            partialHolders.Add(selectedComponent);
            if (paths[tupleParent].Root.Symbol is SemanticSymbol arraySymbol
            && objectBindings.TryGetValue(arraySymbol, out List<int>? tupleObjects))
            {
                // Storage selection does not evaluate a copied tuple.
                // Carry its saved identities so a later effect cannot
                // revive a handle by selecting the component again.
                selectedObjects[selectedComponent] = tupleObjects;
                ObjectEvents(node, LifetimeOperation.UseObject, tupleObjects);
            }
            return selectedComponent;
        }
        // Descriptor observation borrows selected storage instead of making
        // the independent array copies used by ordinary value expressions.
        // A computed array's owned temporary has no external storage root.
        int ObserveArray(SyntaxNode node)
        {
            if (node.Kind == SyntaxKind.Group)
            {
                return ObserveArray(node.ChildAt(0));
            }
            if (node.Kind == SyntaxKind.Member
                && node.ChildAt(0).Fact is SemanticFact receiverFact
                && (receiverFact.Type.Kind == SemanticTypeKind.Tuple
                    || receiverFact.Type.Declaration?.Kind == SymbolKind.Struct))
            {
                // A package qualifier has no runtime receiver fact; it must
                // reach canonical-symbol selection below, not projection.
                // Follow inline projections without copying their receiver.
                // Computed owners retain normal cleanup and carry a private
                // temporary root so projections preserve the same identity.
                int parent = ObserveArray(node.ChildAt(0));
                return parent >= 0 ? SelectInlineComponent(node, parent) : -1;
            }
            if (node.Kind is SyntaxKind.Name or SyntaxKind.Member)
            {
                return Select(node);
            }
            if (node.Kind == SyntaxKind.Index)
            {
                int parent = ObserveArray(node.ChildAt(0));
                BuildExpression(node.ChildAt(1));
                if (parent >= 0)
                {
                    Use(node, parent);
                    var path = paths[parent];
                    return AcquireDerived(node, parent, path.Depth + 1);
                }
                return -1;
            }
            BuildExpression(node);
            return AcquireTemporary(node);
        }
        void RegisterComputedReceiver(SyntaxNode receiver)
        {
            while (receiver.Kind == SyntaxKind.Group
                || receiver.Fact?.Symbol?.Kind == SymbolKind.MemberNamespace)
            {
                receiver = receiver.ChildAt(0);
            }
            // Nullable unwrap preserves a borrowed participant handle in IR;
            // it does not retain an owning temporary. Scheduling cleanup here
            // would invent a possible finalizer during relationship prepare.
            // Keep this tied to the same semantic predicate used by lowering:
            // arbitrary computed receivers (including calls) still own cleanup.
            SyntaxNode source = receiver;
            while (source.Kind == SyntaxKind.Group
                || (source.Kind == SyntaxKind.Postfix && Text(source) == "!"))
            {
                source = source.ChildAt(0);
            }
            if (source.Kind == SyntaxKind.Name
                && source.Fact?.Symbol is SemanticSymbol parameter
                && function.BorrowsParticipantParameter(parameter))
            {
                return;
            }
            // Both field reads and field destinations borrow named storage.
            // Other computed receivers own a temporary through the scope.
            if (receiver.Kind != SyntaxKind.Name
                && receiver.Fact!.Type.Class is SemanticSymbol owner
                && owner.IsCountedClass())
            {
                RegisterHolder(receiver, receiver.Fact.Type, true);
            }
        }
        void BuildExpression(SyntaxNode expression)
        {
            // Ordinary expression chains can be long. Use work items for
            // their traversal; only structurally bounded control-flow and
            // storage selections recurse into the graph builder.
            Stack<Action> work = new();
            work.Push(() => Visit(expression));
            while (work.Count != 0)
            {
                work.Pop()();
            }
            void Visit(SyntaxNode node)
            {
                if (node.Kind == SyntaxKind.Name)
                {
                    SourceAvailability(node, node.Fact?.Symbol, LifetimeOperation.RequireAvailableSource);
                }
                // A bare enum variant has no evaluated receiver or arguments.
                // Its qualifier is a type name, not an object access.
                if (node.Kind is SyntaxKind.Name or SyntaxKind.Member
                    && node.Fact?.Symbol?.Kind == SymbolKind.Variant)
                {
                    return;
                }
                // Type-query facts describe types, not runtime values or
                // temporaries. Never import operand effects into this graph.
                if (node.Kind == SyntaxKind.TypeOf)
                {
                    return;
                }
                if (node.Kind == SyntaxKind.MatchType)
                {
                    SemanticFact selection = node.Fact!;
                    List<int> resultObjects = NewObjects(node, selection.Type);
                    List<int> resultTargets = new();
                    objectValues[node] = resultObjects;
                    containedValues[node] = resultTargets;
                    SyntaxNode selected = node.ChildAt(selection.SelectedArmIndex).ChildAt(1);
                    BuildBlock(selected, selection.Type != analysis.ScalarType(ScalarKind.Unit),
                        resultObjects, resultTargets);
                    if (HasCountedContents(selection.Type)
                        && (selection.Type.Kind is SemanticTypeKind.Array or SemanticTypeKind.Tuple
                            || selection.Type.Declaration?.Kind is SymbolKind.Struct or SymbolKind.Enum))
                    {
                        aggregateTemporaries[node] = RegisterHolder(node, selection.Type, true);
                    }
                    return;
                }
                if (node.Fact?.Symbol?.Kind == SymbolKind.MemberNamespace)
                {
                    // Labels preserve the receiver's saved identity and lifetime;
                    // they neither acquire a second owner nor revive a stale handle.
                    SyntaxNode receiver = node.ChildAt(0);
                    work.Push(() =>
                    {
                        objectValues[node] = objectValues[receiver];
                    });
                    work.Push(() => Visit(receiver));
                    return;
                }
                List<int> callBorrowedStorage = new();
                work.Push(() =>
                {
                    // Result registration precedes argument finalizer effects.
                    HashSet<int> released = new();
                    for (int index = callBorrowedStorage.Count - 1; index >= 0; index -= 1)
                    {
                        var root = paths[callBorrowedStorage[index]].Root;
                        if (root.Temporary is not null
                            && TryStorageHolder(root, out int holder)
                            && released.Add(holder))
                        {
                            Event(node, LifetimeOperation.ReleaseHolder, holder);
                        }
                    }
                });
                // Completion runs after children. Each saved class-valued
                // expression has its own identity across later effects.
                if (node.Fact is SemanticFact fact && node.Kind is not (SyntaxKind.If or SyntaxKind.Match))
                {
                    work.Push(() =>
                    {
                        objectValues[node] = NewObjects(node, fact.Type);
                    });
                }
                if (node.Fact is SemanticFact aggregateFact
                    && (aggregateFact.Type.Kind is SemanticTypeKind.Array or SemanticTypeKind.Tuple
                        || aggregateFact.Type.Declaration?.Kind is SymbolKind.Struct or SymbolKind.Enum)
                    && HasCountedContents(aggregateFact.Type) && node.Kind != SyntaxKind.Group)
                {
                    work.Push(() =>
                    {
                        aggregateTemporaries[node] = RegisterHolder(
                            node, aggregateFact.Type, !KnownEmptyArray(node));
                    });
                }
                if (node.Kind == SyntaxKind.Name)
                {
                    if (node.Fact?.Symbol is SemanticSymbol symbol)
                    {
                        if (aliases.TryGetValue(symbol, out int alias))
                        {
                            Use(node, alias);
                            // A reference observes the current contents of its
                            // captured storage, including branch-selected storage.
                            // Reading a value snapshots those aliases now, not
                            // when the reference binding was declared.
                            containedValues[node] = SnapshotReferent(node, alias);
                        }
                        else if (containedBindings.TryGetValue(symbol, out List<int>? bindingTargets))
                        {
                            containedValues[node] = SnapshotContained(node, bindingTargets);
                        }
                        if (objectBindings.TryGetValue(symbol, out List<int>? objectHandles))
                        {
                            ObjectEvents(node, LifetimeOperation.UseObject, objectHandles);
                        }
                    }
                    return;
                }
                if (node.Kind == SyntaxKind.If)
                {
                    BuildIf(node);
                    return;
                }
                if (node.Kind == SyntaxKind.Match)
                {
                    BuildMatch(node);
                    return;
                }
                if (node.Kind == SyntaxKind.Member
                    && node.Fact is { } memberFact
                    && memberFact.Type.Kind == SemanticTypeKind.Scalar
                    && memberFact.Type.ArrayDepth == 0
                    && node.ChildAt(0).Fact is { } receiverFact
                    && (receiverFact.Type.Kind == SemanticTypeKind.Tuple
                        || receiverFact.Type.Declaration?.Kind == SymbolKind.Struct))
                {
                    // Observe the selected field, not only its containing record.
                    // A reference-valued field must use its referent dependency.
                    int observed = ObserveArray(node);
                    if (observed >= 0)
                    {
                        Use(node, observed);
                    }
                    return;
                }
                if (node.Kind == SyntaxKind.Index
                    && node.Fact!.Type.Kind == SemanticTypeKind.Scalar
                    && node.Fact.Type.ArrayDepth == 0
                    && node.ChildAt(0).Fact!.Type.Kind != SemanticTypeKind.NativePointer)
                {
                    // Observe the original descriptor before index effects,
                    // then verify that its storage still exists before use.
                    int observed = ObserveArray(node.ChildAt(0));
                    BuildExpression(node.ChildAt(1));
                    if (observed >= 0)
                    {
                        Use(node, observed);
                    }
                    return;
                }
                if (node.Kind is SyntaxKind.Call or SyntaxKind.Symbol)
                {
                    // Symbol has only its byte argument; an ordinary call also
                    // has a leading callee expression.
                    int firstArgument = node.Kind == SyntaxKind.Symbol ? 0 : 1;
                    if (node.Fact!.Symbol?.Builtin is BuiltinKind.Capacity or BuiltinKind.Length)
                    {
                        int observed = ObserveArray(node.ChildAt(1));
                        if (observed >= 0)
                        {
                            Use(node, observed);
                        }
                        return;
                    }
                    if (node.Fact.ArrayOperation != ArrayOperation.None)
                    {
                        int receiver = Select(node.ChildAt(0).ChildAt(0));
                        BuildExpression(node.ChildAt(1));
                        Use(node, receiver);
                        Event(node, LifetimeOperation.MutateStorage, receiver);
                        if (node.Fact.ArrayOperation == ArrayOperation.Push)
                        {
                            UseObject(node.ChildAt(1));
                            MoveAggregate(node.ChildAt(1));
                            if (!KnownEmptyArray(node.ChildAt(1))
                                && TryStorageHolder(paths[receiver].Root, out int filledHolder))
                            {
                                Event(node, LifetimeOperation.OccupyHolder, filledHolder);
                            }
                        }
                        else if (node.Fact.ArrayOperation is ArrayOperation.Resize or ArrayOperation.Truncate)
                        {
                            // Shrink can release any removed counted leaf,
                            // including leaves inside nested arrays.
                            if (!partialHolders.Contains(receiver)
                                && paths[receiver].Root.Symbol is SemanticSymbol ownerSymbol
                                && localHolders.TryGetValue(ownerSymbol, out int arrayHolder))
                            {
                                Event(node, LifetimeOperation.PartiallyReleaseHolder, arrayHolder);
                                if (paths[receiver].Depth == 0
                                    && node.ChildAt(1).Fact!.IntegerConstant == BigInteger.Zero)
                                {
                                    Event(node, LifetimeOperation.MoveHolder, arrayHolder);
                                }
                            }
                            else
                            {
                                Release(node, node.ChildAt(0).ChildAt(0).Fact!.Type);
                            }
                        }
                        return;
                    }
                    if (node.Fact.ClassOperation == ClassOperation.Destroy)
                    {
                        SyntaxNode receiver = node.ChildAt(0).ChildAt(0);
                        SyntaxNode identity = receiver;
                        while (identity.Kind == SyntaxKind.Group
                            || identity.Fact?.Symbol?.Kind == SymbolKind.MemberNamespace)
                        {
                            identity = identity.ChildAt(0);
                        }
                        if (teardownReceiver is not null && identity.Fact?.Symbol == teardownReceiver)
                        {
                            Fail(node, "LYC334", "A destructor fragment cannot destroy its active receiver.");
                        }
                        BuildExpression(receiver);
                        UseObject(receiver);
                        SemanticSymbol destroyedOwner = node.Fact.Symbol!;
                        SemanticSymbol? hook = destroyedOwner.FinalHook();
                        if (hook is not null)
                        {
                            foreach (SemanticSymbol affected in classEffects[hook])
                            {
                                DestroyClass(node, affected);
                            }
                        }
                        DestroyClass(node, destroyedOwner);
                        return;
                    }
                    SemanticSymbol target = node.Fact.Symbol!;
                    if (target.Kind == SymbolKind.Variant)
                    {
                        // A constructor has ordered value operands, not a
                        // runtime receiver or a callable body/effect summary.
                        for (int argumentIndex = 1; argumentIndex < node.ChildCount(); argumentIndex += 1)
                        {
                            BuildExpression(node.ChildAt(argumentIndex));
                        }
                        return;
                    }
                    List<(SyntaxNode Node, int Handle)> arguments = new();
                    // A buffer lends backing storage, not merely its descriptor.
                    // Keep these leases separate from positional reference arguments.
                    List<(SyntaxNode Node, int Handle)> nativeBuffers = new();
                    bool structReceiver = (target.Scope?.MemberOwner?.Kind == SymbolKind.Struct ||
                        target.Scope?.TypeOwner is not null)
                        && target.FunctionScope!.ParameterCount() > 0
                        && target.FunctionScope.ParameterAt(0).Name == "self";
                    int parameterOffset = target.Scope?.Class is not null || structReceiver ? 1 : 0;
                    bool hasReceiver = node.Kind == SyntaxKind.Call
                        && node.ChildAt(0).Kind == SyntaxKind.Member
                        && parameterOffset == 1;
                    if (hasReceiver)
                    {
                        SyntaxNode receiver = node.ChildAt(0).ChildAt(0);
                        if (structReceiver && target.FunctionScope!.ParameterAt(0).IsReference)
                        {
                            SyntaxNode reference = receiver;
                            while (reference.Kind == SyntaxKind.Group)
                            {
                                reference = reference.ChildAt(0);
                            }
                            bool explicitReceiver = reference.Kind == SyntaxKind.Unary
                                && Text(reference) is "ref" or "const";
                            int selected = explicitReceiver
                                ? Select(reference.ChildAt(0)) : ObserveArray(receiver);
                            arguments.Add((receiver, selected));
                            if (!target.IsForeignFunction() && selected >= 0)
                            {
                                callBorrowedStorage.Add(selected);
                            }
                        }
                        else
                        {
                            BuildExpression(receiver);
                        }
                    }
                    for (int i = firstArgument; i < node.ChildCount(); i += 1)
                    {
                        SyntaxNode argument = node.ChildAt(i);
                        SemanticSymbol parameter = target.FunctionScope!.ParameterAt(i - firstArgument + parameterOffset);
                        if (parameter.IsReference)
                        {
                            SyntaxNode acquisition = argument;
                            while (acquisition.Kind == SyntaxKind.Group)
                            {
                                acquisition = acquisition.ChildAt(0);
                            }
                            bool explicitReference = acquisition.Kind == SyntaxKind.Unary
                                && (Text(acquisition) == "ref" || Text(acquisition) == "const");
                            int selected = explicitReference
                                ? Select(acquisition.ChildAt(0)) : ObserveArray(argument);
                            arguments.Add((argument, selected));
                            if (!target.IsForeignFunction() && selected >= 0)
                            {
                                callBorrowedStorage.Add(selected);
                            }
                            if (parameter.IsForeignByteBuffer() && selected >= 0)
                            {
                                int backing = AcquireDerived(argument, selected, paths[selected].Depth + 1);
                                nativeBuffers.Add((argument, backing));
                            }
                        }
                        else if (parameter.IsForeignByteBuffer())
                        {
                            int selected = ObserveArray(argument);
                            if (selected >= 0)
                            {
                                int backing = AcquireDerived(argument, selected, paths[selected].Depth + 1);
                                nativeBuffers.Add((argument, backing));
                            }
                        }
                        else
                        {
                            BuildExpression(argument);
                        }
                    }
                    Dictionary<(SemanticSymbol Parameter, int Component), int> actuals = new();
                    Dictionary<(SemanticSymbol Parameter, int Component), int> writableActuals = new();
                    int referenceIndex = 0;
                    for (int i = 0; i < target.FunctionScope!.ParameterCount(); i += 1)
                    {
                        SemanticSymbol parameter = target.FunctionScope.ParameterAt(i);
                        List<int>? argumentTargets = null;
                        if (parameter.IsReference)
                        {
                            int selected = arguments[referenceIndex].Handle;
                            actuals.Add((parameter, -1), selected);
                            // Capture current contents after all arguments ran.
                            // Output destinations retain the address separately.
                            argumentTargets = new();
                            int count = ReferenceCount(parameter.Type!);
                            for (int component = 0; component < count; component += 1)
                            {
                                argumentTargets.Add(ReadReferentOccurrence(node, selected, component));
                            }
                            referenceIndex += 1;
                        }
                        else
                        {
                            SyntaxNode? valueArgument = null;
                            if (i < parameterOffset)
                            {
                                if (hasReceiver)
                                {
                                    valueArgument = node.ChildAt(0).ChildAt(0);
                                }
                            }
                            else
                            {
                                valueArgument = node.ChildAt(i - parameterOffset + firstArgument);
                            }
                            if (valueArgument is not null)
                            {
                                containedValues.TryGetValue(valueArgument, out argumentTargets);
                            }
                        }
                        // Builtin placeholder parameters need not carry a concrete
                        // type. They have no user-function formal storage summary.
                        if (parameter.Type is not SemanticType formalType)
                        {
                            continue;
                        }
                        var formal = FormalStorage(formalType, parameter.IsReference);
                        if (formal.Slots.Count != 0)
                        {
                            if (argumentTargets is null || argumentTargets.Count != formal.Nodes[0].Slots.Count)
                            {
                                throw new InvalidOperationException("Call actual has no matching root occurrences.");
                            }
                            List<List<int>> referents = new();
                            List<int> values = new();
                            List<int> destinations = new();
                            for (int component = 0; component < formal.Slots.Count; component += 1)
                            {
                                int referent = formal.Slots[component].Referent;
                                referents.Add(formal.Nodes[referent].Slots);
                                // Event 20 supplies real targets; these paths are
                                // bookkeeping only, never a fallback callee identity.
                                int value = FixedStorageTarget(paths[argumentTargets[0]]);
                                int destination = FixedStorageTarget(paths[argumentTargets[0]]);
                                values.Add(value);
                                destinations.Add(destination);
                                actuals.Add((parameter, component), value);
                                if (parameter.IsReference || formal.Slots[component].Container != 0)
                                {
                                    writableActuals.Add((parameter, component), destination);
                                }
                            }
                            int rootAddress = parameter.IsReference ? actuals[(parameter, -1)] : -1;
                            int map = Event(node, LifetimeOperation.MapFormalStorage, -1);
                            mappedActuals.Add(map, (formal.Nodes[0].Slots, referents,
                                argumentTargets, rootAddress, values, destinations));
                        }
                    }
                    foreach (var buffer in nativeBuffers)
                    {
                        Use(buffer.Node, buffer.Handle);
                    }
                    foreach (var argument in arguments)
                    {
                        Use(argument.Node, argument.Handle);
                    }
                    foreach (var actual in actuals)
                    {
                        if (actual.Key.Component >= 0)
                        {
                            // A later argument may invalidate an earlier saved
                            // value. Check entry validity before callee effects;
                            // internal ordering is checked by its obligations.
                            Use(node, actual.Value);
                        }
                    }
                    if (hasReceiver)
                    {
                        UseObject(node.ChildAt(0).ChildAt(0));
                    }
                    for (int i = firstArgument; i < node.ChildCount(); i += 1)
                    {
                        UseObject(node.ChildAt(i));
                    }
                    if (target.Scope?.Class is SemanticSymbol constructedClass
                        && target.Name == constructedClass.Name)
                    {
                        // Arguments are evaluated before constructor allocation.
                        int growth = paths.Count;
                        paths.Add(NamedPath((constructedClass, classGrowth, -1)));
                        Event(node, LifetimeOperation.MutateStorage, growth);
                        // Selected reference arguments must survive the
                        // allocation before the constructor body can use them.
                        foreach (var argument in arguments)
                        {
                            Use(argument.Node, argument.Handle);
                        }
                        foreach (var actual in actuals)
                        {
                            if (actual.Key.Component >= 0)
                            {
                                // Allocation can invalidate field-backed
                                // aliases inside value arguments as well.
                                Use(node, actual.Value);
                            }
                        }
                    }
                    if (classEffects.TryGetValue(target, out var destroyed))
                    {
                        foreach (SemanticSymbol owner in destroyed)
                        {
                            DestroyClass(node, owner);
                        }
                    }
                    if (effects.ContainsKey(target))
                    {
                        int Substitute((SemanticSymbol Root, int Depth, int Component) formal)
                        {
                            if (!actuals.TryGetValue((formal.Root, formal.Component), out int actual))
                            {
                                if (formal.Root.Kind == SymbolKind.Parameter && formal.Component >= 0)
                                {
                                    throw new InvalidOperationException("A contained formal target has no caller mapping.");
                                }
                                // Class-wide effects retain nominal identity.
                                return FixedTarget(formal);
                            }
                            // Snapshot at this call, after every argument has
                            // run. Branch-dependent actuals remain alternatives
                            // in the worklist rather than becoming static paths.
                            return AcquireDerived(node, actual, paths[actual].Depth + formal.Depth);
                        }
                        // Requirements describe internal order. Do not turn
                        // all argument uses into post-mutation uses: that
                        // would reject a valid write-before-grow helper.
                        foreach (var requirement in obligations[target])
                        {
                            int changedTarget = Substitute(requirement.Changed);
                            int usedTarget = Substitute(requirement.Used);
                            int check = Event(node, LifetimeOperation.CallObligation, -1);
                            callRequirements.Add(check, (changedTarget, usedTarget));
                        }
                        foreach (var effect in effects[target])
                        {
                            int handle = Substitute(effect);
                            var actualEffect = paths[handle];
                            Event(node, LifetimeOperation.MutateStorage, handle);
                            // A mutating helper can populate an empty actual.
                            // Its path summary deliberately does not promise
                            // exact length or count after the call.
                            if (actualEffect.Depth >= 0
                                && TryStorageHolder(actualEffect.Root, out int changedHolder))
                            {
                                Event(node, LifetimeOperation.OccupyHolder, changedHolder);
                            }
                        }
                        List<(int Address, int Occurrence, List<int> Sources,
                            List<int> Causes, bool Expired)> outputs = new();
                        foreach (var replacement in replacements[target])
                        {
                            if (!writableActuals.TryGetValue(replacement.Key, out int address))
                            {
                                throw new InvalidOperationException("A caller replacement requires its actual address.");
                            }
                            List<int> sources = new();
                            List<int> causes = new();
                            foreach (var source in replacement.Value.Targets)
                            {
                                sources.Add(Substitute(source));
                            }
                            foreach (var cause in replacement.Value.Causes)
                            {
                                causes.Add(Substitute(cause));
                            }
                            outputs.Add((address, 0, sources,
                                causes, replacement.Value.Expired));
                        }
                        // Capture every source before the single batched write:
                        // a swap must not read an already-replaced caller slot.
                        if (outputs.Count != 0)
                        {
                            int replacementEvent = Event(node, LifetimeOperation.StoreContainedReference, -1);
                            replacedTargets.Add(replacementEvent, outputs);
                        }
                    }
                    // Ordinary callees consume value arguments. Inline
                    // builtins such as len instead leave their evaluated
                    // array temporary owned by the caller's cleanup scope.
                    if (target.Builtin == BuiltinKind.None)
                    {
                        if (structReceiver && !target.FunctionScope!.ParameterAt(0).IsReference)
                        {
                            MoveAggregate(node.ChildAt(0).ChildAt(0));
                        }
                        for (int i = 1; i < node.ChildCount(); i += 1)
                        {
                            if (!target.FunctionScope!.ParameterAt(i - 1 + parameterOffset).IsReference)
                            {
                                MoveAggregate(node.ChildAt(i));
                            }
                        }
                    }
                    if (effects.ContainsKey(target) && !returningFunctions.Contains(target))
                    {
                        // Rebuild this graph on the next fixed-point pass.
                        // Following an unknown return now would incorrectly
                        // preserve old caller slots as a possible call result.
                        frontier = new();
                    }
                    return;
                }
                if (node.Kind == SyntaxKind.Record)
                {
                    // Explicit values precede default invocations. Each default
                    // uses its field summary, never a caller evaluation of its AST.
                    work.Push(() =>
                    {
                        Dictionary<SemanticSymbol, SyntaxNode> supplied = new();
                        for (int i = 1; i < node.ChildCount(); i += 1)
                        {
                            SyntaxNode fieldValue = node.ChildAt(i);
                            supplied.Add(fieldValue.Fact!.Symbol!, fieldValue.ChildAt(0));
                        }
                        List<int> defaultObjects = new();
                        Dictionary<SemanticSymbol, List<int>> omittedTargets = new();
                        foreach (SemanticSymbol field in node.Fact!.Type.Declaration!.MemberScope!.Fields())
                        {
                            if (supplied.ContainsKey(field))
                            {
                                continue;
                            }
                            foreach (SemanticSymbol owner in classEffects[field])
                            {
                                DestroyClass(node, owner);
                            }
                            foreach (var requirement in obligations[field])
                            {
                                int check = Event(node, LifetimeOperation.CallObligation, -1);
                                callRequirements.Add(check,
                                    (FixedTarget(requirement.Changed), FixedTarget(requirement.Used)));
                            }
                            foreach (var effect in effects[field])
                            {
                                int handle = paths.Count;
                                paths.Add(NamedPath(effect));
                                Event(node, LifetimeOperation.MutateStorage, handle);
                            }
                            defaultObjects.AddRange(NewObjects(node, field.Type!));
                            if (!returningFunctions.Contains(field))
                            {
                                // A default is a generated call, not inline AST
                                // evaluation. Unknown return is bottom just as
                                // for an ordinary call: later fixed-point passes
                                // reconnect this continuation once an exit exists.
                                frontier = new();
                            }
                            var resultGraph = FormalStorage(field.Type!, field.IsReference);
                            int rootOffset = field.IsReference ? 1 : 0;
                            List<int> importedSlots = new();
                            for (int position = 0; position < resultGraph.Slots.Count + rootOffset; position += 1)
                            {
                                // Event 21 replaces these bookkeeping identities
                                // with saved targets; there is no acquisition.
                                importedSlots.Add(FixedTarget((field, 0, -1)));
                            }
                            importedInitializers.Add(Event(node, LifetimeOperation.ImportInitializerSlots, -1), (field, importedSlots));
                            List<int> resultRoots = new();
                            if (field.IsReference)
                            {
                                resultRoots.Add(importedSlots[0]);
                            }
                            else
                            {
                                foreach (int root in resultGraph.Nodes[0].Slots)
                                {
                                    resultRoots.Add(importedSlots[root]);
                                }
                            }
                            omittedTargets.Add(field, resultRoots);
                        }
                        ObjectEvents(node, LifetimeOperation.UseObject, defaultObjects);
                        List<int> recordTargets = new();
                        foreach (SemanticSymbol field in node.Fact!.Type.Declaration!.MemberScope!.Fields())
                        {
                            if (!supplied.TryGetValue(field, out SyntaxNode? value))
                            {
                                foreach (int target in omittedTargets[field])
                                {
                                    // Later defaults can invalidate an earlier
                                    // result. Preserve its saved history through
                                    // the final construction boundary.
                                    Use(node, target);
                                }
                                recordTargets.AddRange(SnapshotContained(node, omittedTargets[field]));
                                continue;
                            }
                            if (field.IsReference)
                            {
                                int selected = referenceValues[value];
                                Use(value, selected);
                                recordTargets.Add(AcquireDerived(node, selected, paths[selected].Depth));
                            }
                            else if (containedValues.TryGetValue(value, out List<int>? fieldTargets))
                            {
                                recordTargets.AddRange(SnapshotContained(node, fieldTargets));
                            }
                        }
                        if (recordTargets.Count != 0)
                        {
                            containedValues[node] = recordTargets;
                        }
                        for (int i = 1; i < node.ChildCount(); i += 1)
                        {
                            UseObject(node.ChildAt(i).ChildAt(0));
                        }
                        for (int i = 1; i < node.ChildCount(); i += 1)
                        {
                            MoveAggregate(node.ChildAt(i).ChildAt(0));
                        }
                    });
                    for (int i = node.ChildCount() - 1; i >= 1; i -= 1)
                    {
                        SyntaxNode fieldValue = node.ChildAt(i);
                        SyntaxNode initializer = fieldValue.ChildAt(0);
                        if (fieldValue.Fact!.Symbol!.IsReference)
                        {
                            work.Push(() =>
                            {
                                SyntaxNode reference = initializer;
                                while (reference.Kind == SyntaxKind.Group)
                                {
                                    reference = reference.ChildAt(0);
                                }
                                // Reference construction captures storage, not
                                // a value copy of the referent expression.
                                referenceValues[initializer] = Select(reference.ChildAt(0));
                            });
                        }
                        else
                        {
                            work.Push(() => Visit(initializer));
                        }
                    }
                    return;
                }
                if (node.Kind == SyntaxKind.Postfix && Text(node) == "?")
                {
                    BuildExpression(node.ChildAt(0));
                    UseObject(node.ChildAt(0));
                    List<int> success = new(frontier);

                    // Failure returns a copied Status, not the operand holder.
                    // Retain the holder in cleanup: dropping its value and
                    // enclosing locals can invoke final hooks. These effects
                    // belong to the failure exit, never the success path.
                    Cleanup(node, 0);
                    Event(node, LifetimeOperation.FunctionExit, -1);
                    frontier = success;
                    return;
                }
                if (node.Kind == SyntaxKind.Binary && Text(node) is "&&" or "||")
                {
                    BuildExpression(node.ChildAt(0));
                    List<int> skipped = new(frontier);
                    // The emitted right operand has its own conditional C
                    // scope. Finalize its temporaries before merging paths;
                    // the skipped path never acquired these holders.
                    int rightCleanup = cleanupFrames.Count;
                    cleanupFrames.Add((new(), new()));
                    BuildExpression(node.ChildAt(1));
                    Cleanup(node, rightCleanup);
                    cleanupFrames.RemoveAt(cleanupFrames.Count - 1);
                    frontier.AddRange(skipped);
                    return;
                }
                work.Push(() =>
                {
                    for (int i = 0; i < node.ChildCount(); i += 1)
                    {
                        UseObject(node.ChildAt(i));
                    }
                    if ((node.Kind == SyntaxKind.Group ||
                         node.Kind == SyntaxKind.Unary && Text(node) == "copy")
                        && containedValues.TryGetValue(node.ChildAt(0), out List<int>? groupedTargets))
                    {
                        // Independent aggregate storage still contains references
                        // to the original referents. Copy their dependency facts
                        // as well, rather than losing invalidation across copy.
                        containedValues[node] = SnapshotContained(node, groupedTargets);
                    }
                    if (node.Kind == SyntaxKind.Tuple)
                    {
                        List<int> tupleTargets = new();
                        for (int i = 0; i < node.ChildCount(); i += 1)
                        {
                            if (containedValues.TryGetValue(node.ChildAt(i), out List<int>? componentTargets))
                            {
                                tupleTargets.AddRange(SnapshotContained(node, componentTargets));
                            }
                        }
                        if (tupleTargets.Count != 0)
                        {
                            containedValues[node] = tupleTargets;
                        }
                    }
                    if (node.Kind is SyntaxKind.Array or SyntaxKind.Tuple)
                    {
                        for (int i = 0; i < node.ChildCount(); i += 1)
                        {
                            MoveAggregate(node.ChildAt(i));
                        }
                    }
                    if (node.Kind == SyntaxKind.Member)
                    {
                        SyntaxNode receiver = node.ChildAt(0);
                        if (containedValues.TryGetValue(receiver, out List<int>? receiverTargets))
                        {
                            var projection = ContainedProjection(node);
                            if (projection.Offset + projection.Count > receiverTargets.Count)
                            {
                                throw new InvalidOperationException("Contained projection exceeds the receiver's target snapshot.");
                            }
                            if (projection.IsReference)
                            {
                                // Reading a reference field uses its stored
                                // alias, not the address of the field slot.
                                int address = receiverTargets[projection.Offset];
                                Use(node, address);
                                containedValues[node] = SnapshotReferent(node, address);
                            }
                            else if (projection.Count != 0)
                            {
                                // Each repeated inline occurrence keeps its
                                // own range, even when canonical types match.
                                List<int> selectedTargets = receiverTargets.GetRange(
                                    projection.Offset, projection.Count);
                                containedValues[node] = SnapshotContained(node, selectedTargets);
                            }
                        }
                        RegisterComputedReceiver(receiver);
                    }
                });
                for (int i = node.ChildCount() - 1; i >= 0; i -= 1)
                {
                    SyntaxNode child = node.ChildAt(i);
                    if (child.Fact is not null)
                    {
                        work.Push(() => Visit(child));
                    }
                }
            }
        }
        // Both syntax forms share the same branch/cleanup construction.
        // The view borrows syntax; the graph remains the sole lifetime authority.
        void BuildMatch(SyntaxNode node, List<int>? resultObjects = null, List<int>? resultTargets = null)
        {
            resultObjects ??= NewObjects(node, node.Fact!.Type);
            objectValues[node] = resultObjects;
            resultTargets ??= new();
            containedValues[node] = resultTargets;
            BuildExpression(node.ChildAt(0));

            List<int> start = new(frontier);
            List<int> exits = new();
            for (int armIndex = 1; armIndex <= (node.ChildCount() - 1); armIndex += 1)
            {
                frontier = new(start);
                List<int> rejected = new();
                SyntaxNode arm = node.ChildAt(armIndex);
                SyntaxNode body = arm.ChildAt(arm.ChildCount() - 1);
                SyntaxNode pattern = arm.ChildAt(0).ChildAt(0);
                SyntaxNode? guard = arm.ChildCount() == 3
                    ? arm.ChildAt(1).ChildAt(0) : null;
                BuildBlock(body,
                    node.Fact!.Type != analysis.ScalarType(ScalarKind.Unit),
                    resultObjects, resultTargets,
                    entryPattern: pattern, entryGuard: guard,
                    guardFailures: rejected, entrySubject: node.ChildAt(0));
                exits.AddRange(frontier);
                // Structural mismatch has no binding effects; a false guard
                // additionally carries the cleanup of its copied bindings.
                start.AddRange(rejected);
            }
            frontier = exits;
        }

        void BuildIf(SyntaxNode node, List<int>? resultObjects = null, List<int>? resultTargets = null)
        {

            // Preserve every contained class identity across branch cleanup.
            // Completion must not revive a result invalidated by finalization.
            resultObjects ??= NewObjects(node, node.Fact!.Type);
            objectValues[node] = resultObjects;
            // All continuing arms write the same result slots. Their target
            // states merge at the join, rather than choosing an arm lexically.
            resultTargets ??= new();
            containedValues[node] = resultTargets;
            BuildExpression(node.ChildAt(0));
            List<int> start = new(frontier);
            BuildBlock(node.ChildAt(1), node.Fact!.Type != analysis.ScalarType(ScalarKind.Unit), resultObjects, resultTargets);
            List<int> thenExit = new(frontier);
            frontier = start;
            if (node.ChildCount() > 2)
            {
                SyntaxNode alternative = node.ChildAt(2);
                if (alternative.Kind == SyntaxKind.If)
                {
                    // Else-if condition temporaries belong to the emitted
                    // else scope, not to the surrounding source block.
                    int alternativeCleanup = cleanupFrames.Count;
                    cleanupFrames.Add((new(), new()));
                    BuildIf(alternative, resultObjects, resultTargets);
                    Cleanup(alternative, alternativeCleanup);
                    ObjectEvents(alternative, LifetimeOperation.UseObject, resultObjects);
                    foreach (int target in resultTargets)
                    {
                        Use(alternative, target);
                    }
                    cleanupFrames.RemoveAt(cleanupFrames.Count - 1);
                }
                else
                {
                    BuildBlock(alternative, node.Fact!.Type != analysis.ScalarType(ScalarKind.Unit), resultObjects, resultTargets);
                }
            }
            frontier.AddRange(thenExit);
        }
        void RegisterPatternCopies(SyntaxNode? entryPattern, SyntaxNode? entrySubject)
        {
            List<int> patternTargets = new();
            int patternTargetOffset = 0;
            if (entryPattern?.Kind == SyntaxKind.PatternTuple
                || entryPattern?.Kind == SyntaxKind.PatternName
                && entryPattern.Fact?.Symbol?.Kind == SymbolKind.Local)
            {
                containedValues.TryGetValue(entrySubject!, out List<int>? sourceTargets);
                patternTargets = sourceTargets ?? new();
                if (patternTargets.Count != ReferenceCount(entrySubject!.Fact!.Type))
                {
                    throw new InvalidOperationException("Match subject is missing contained reference targets.");
                }
            }
            void RegisterPatternBinding(SyntaxNode binding, SemanticType type)
            {
                if (binding.Fact?.Symbol?.Kind == SymbolKind.Variant)
                {
                    List<SemanticSymbol> fields = new(binding.Fact.Symbol.MemberScope!.Fields());
                    for (int index = 0; index < fields.Count; index += 1)
                    {
                        RegisterPatternBinding(binding.ChildAt(1).ChildAt(index), fields[index].Type!);
                    }
                    return;
                }
                if (binding.Kind is SyntaxKind.Wildcard or SyntaxKind.PatternLiteral or SyntaxKind.PatternNegative)
                {
                    patternTargetOffset += ReferenceCount(type);
                    return;
                }
                if (binding.Kind == SyntaxKind.PatternTuple)
                {
                    for (int index = 0; index < binding.ChildCount(); index += 1)
                    {
                        RegisterPatternBinding(binding.ChildAt(index), type.ComponentAt(index));
                    }
                    return;
                }
                SemanticSymbol local = binding.Fact!.Symbol!;
                SemanticType bindingType = local.Type!;
                cleanupFrames[^1].Storage.Add(local);
                int holder = RegisterHolder(binding, bindingType, true);
                if (holder >= 0)
                {
                    localHolders.Add(local, holder);
                }
                objectBindings.Add(local, NewObjects(binding, bindingType));
                int targetCount = ReferenceCount(bindingType);
                if (targetCount != 0)
                {
                    List<int> localTargets = new();
                    for (int occurrence = 0; occurrence < targetCount; occurrence += 1)
                    {
                        localTargets.Add(FixedTarget((local, 0, occurrence)));
                    }
                    containedBindings.Add(local, localTargets);
                    // A copied reference retains its target identity, not a new lifetime.
                    StoreContained(binding, localTargets,
                        patternTargets.GetRange(patternTargetOffset, targetCount));
                }
                patternTargetOffset += targetCount;
            }
            if (entryPattern?.Kind == SyntaxKind.PatternTuple
                || entryPattern?.Kind == SyntaxKind.PatternName
                && entryPattern.Fact?.Symbol?.Kind == SymbolKind.Local)
            {
                RegisterPatternBinding(entryPattern, entrySubject!.Fact!.Type);
                if (patternTargetOffset != patternTargets.Count)
                {
                    throw new InvalidOperationException("Match pattern did not consume every contained reference occurrence.");
                }
            }
            else if (entryPattern?.Fact?.Symbol?.Kind == SymbolKind.Variant
                && entryPattern.ChildCount() == 2)
            {
                SyntaxNode arguments = entryPattern.ChildAt(1);
                List<SemanticSymbol> fields = new(entryPattern.Fact!.Symbol!.MemberScope!.Fields());
                for (int index = 0; index < arguments.ChildCount(); index += 1)
                {
                    RegisterPatternBinding(arguments.ChildAt(index), fields[index].Type!);
                }
            }
        }

        void BuildBlock(SyntaxNode block, bool transfersTail = false, List<int>? resultObjects = null,
            List<int>? resultTargets = null, bool sharesCleanup = false,
            SyntaxNode? entryPattern = null, SyntaxNode? entryGuard = null,
            List<int>? guardFailures = null, SyntaxNode? entrySubject = null,
            GeneratorExpansion? entryExpansion = null,
            SyntaxNode? arrayPattern = null, int arrayTarget = -1)
        {
            // Preparation is a phase of the surrounding body, not a local
            // lifetime boundary. Its holders join that body's cleanup frame.
            if (!sharesCleanup)
            {
                cleanupFrames.Add((new(), new()));
            }
            if (entryExpansion is not null)
            {
                // Expanded parameters are local captures, not additional caller
                // formals. Owned captures join this cleanup frame; reference
                // captures keep the caller's path without owning its storage.
                SemanticScope parameters = entryExpansion.Declaration!.FunctionScope!;
                SyntaxNode call = entryExpansion.Site!.ChildAt(1).ChildAt(0);
                for (int index = 0; index < parameters.ParameterCount(); index += 1)
                {
                    SemanticSymbol parameter = parameters.ParameterAt(index);
                    SyntaxNode argument = call.ChildAt(index + 1);
                    if (parameter.IsReference)
                    {
                        // Expanded reference parameters share the caller's
                        // storage path across yields. They own no cleanup.
                        SyntaxNode acquisition = argument;
                        while (acquisition.Kind == SyntaxKind.Group)
                        {
                            acquisition = acquisition.ChildAt(0);
                        }
                        bool explicitReference = acquisition.Kind == SyntaxKind.Unary
                            && (Text(acquisition) == "ref" || Text(acquisition) == "const");
                        int selected = explicitReference
                            ? Select(acquisition.ChildAt(0)) : ObserveArray(argument);
                        aliases.Add(parameter, selected);
                        Use(argument, selected);
                        continue;
                    }
                    BuildExpression(argument);
                    UseObject(argument);
                    MoveAggregate(argument);
                    cleanupFrames[^1].Storage.Add(parameter);
                    int holder = RegisterHolder(argument, parameter.Type!, true);
                    if (holder >= 0)
                    {
                        localHolders.Add(parameter, holder);
                    }
                    objectBindings.Add(parameter, NewObjects(argument, parameter.Type!));
                }
            }
            // Pattern copies are ordinary locals owned by this arm's frame.
            // Register them before the body so every exit releases holders
            // before ending their storage, just as for local declarations.
            if (arrayPattern is not null)
            {
                SemanticSymbol element = arrayPattern.Fact!.Symbol!;
                cleanupFrames[^1].Storage.Add(element);
                if (element.IsReference)
                {
                    // The alias denotes this backing slot, not the root
                    // descriptor. Preserve depth even if a break removes
                    // the traversal's later backedge use.
                    int elementTarget = arrayTarget < 0
                        ? -1
                        : AcquireDerived(arrayPattern, arrayTarget, paths[arrayTarget].Depth);
                    aliases.Add(element, elementTarget);
                }
                else
                {
                    int holder = RegisterHolder(arrayPattern, element.Type!, true);
                    if (holder >= 0)
                    {
                        localHolders.Add(element, holder);
                    }
                    objectBindings.Add(element, NewObjects(arrayPattern, element.Type!));
                }
            }
            RegisterPatternCopies(entryPattern, entrySubject);
            if (entryGuard is not null)
            {
                BuildExpression(entryGuard);
                List<int> accepted = new(frontier);
                // Cleanup is an event on the rejected path, not a removal
                // from the static frame: the accepted body still owns it.
                Cleanup(entryGuard, cleanupFrames.Count - 1);
                guardFailures!.AddRange(frontier);
                frontier = accepted;
            }
            for (int i = 0; i < block.ChildCount(); i += 1)
            {
                SyntaxNode statement = block.ChildAt(i);
                switch (statement.Kind)
                {
                    case SyntaxKind.Prepare:
                        BuildBlock(statement.ChildAt(0), sharesCleanup: true);
                        break;
                    case SyntaxKind.Binding:

                        if (statement.ChildAt(0).Kind is SyntaxKind.PatternTuple or SyntaxKind.Wildcard)
                        {
                            SyntaxNode aggregate = statement.ChildAt(statement.ChildCount() - 1);
                            BuildExpression(aggregate);
                            UseObject(aggregate);
                            MoveAggregate(aggregate);
                            containedValues.TryGetValue(aggregate, out List<int>? aggregateTargets);
                            int aggregateTargetCount = ReferenceCount(aggregate.Fact!.Type);
                            if ((aggregateTargets?.Count ?? 0) != aggregateTargetCount)
                            {
                                throw new InvalidOperationException("Destructuring initializer is missing contained reference targets.");
                            }
                            aggregateTargets ??= new();
                            int targetOffset = 0;
                            Stack<(SyntaxNode Pattern, SemanticType Type)> pendingBindings = new();
                            List<(SyntaxNode Pattern, SemanticType Type)> discarded = new();
                            pendingBindings.Push((statement.ChildAt(0), aggregate.Fact!.Type));
                            while (pendingBindings.Count > 0)
                            {
                                (SyntaxNode part, SemanticType partType) = pendingBindings.Pop();
                                if (part.Kind == SyntaxKind.PatternTuple)
                                {
                                    for (int j = part.ChildCount() - 1; j >= 0; j -= 1)
                                    {
                                        pendingBindings.Push((part.ChildAt(j), partType.ComponentAt(j)));
                                    }
                                }
                                else if (part.Kind == SyntaxKind.Wildcard)
                                {
                                    discarded.Add((part, partType));
                                    targetOffset += ReferenceCount(partType);
                                }
                                else
                                {
                                    SemanticSymbol local = part.DeclaredSymbol!;
                                    cleanupFrames[^1].Storage.Add(local);
                                    int holder = RegisterHolder(part, partType, true);
                                    if (holder >= 0)
                                    {
                                        localHolders.Add(local, holder);
                                    }
                                    objectBindings.Add(local, NewObjects(part, partType));
                                    int targetCount = ReferenceCount(partType);
                                    if (targetCount != 0)
                                    {
                                        List<int> localTargets = new();
                                        for (int occurrence = 0; occurrence < targetCount; occurrence += 1)
                                        {
                                            localTargets.Add(FixedTarget((local, 0, occurrence)));
                                        }
                                        containedBindings.Add(local, localTargets);
                                        // Establish all named aliases before discarded owners
                                        // are released; their effects must reach these copies.
                                        StoreContained(part, localTargets,
                                            aggregateTargets.GetRange(targetOffset, targetCount));
                                    }
                                    targetOffset += targetCount;
                                }
                            }
                            if (targetOffset != aggregateTargets.Count)
                            {
                                throw new InvalidOperationException("Destructuring did not consume every contained reference occurrence.");
                            }
                            // Copies retain named counted contents. Only discarded
                            // contents can finalize when the initializer is released.
                            foreach ((SyntaxNode part, SemanticType partType) in discarded)
                            {
                                Release(part, partType);
                            }
                            break;
                        }
                        SemanticSymbol symbol = statement.DeclaredSymbol!;
                        SyntaxNode initializer = statement.ChildAt(statement.ChildCount() - 1);
                        if (symbol.IsReference)
                        {
                            SyntaxNode borrowTarget = initializer;
                            if (borrowTarget.Kind == SyntaxKind.Unary && Text(borrowTarget) is "ref" or "const")
                            {
                                borrowTarget = borrowTarget.ChildAt(0);
                            }
                            int selected = Select(borrowTarget);
                            aliases.Add(symbol, selected);
                        }
                        else if (initializer.Fact is not null)
                        {
                            BuildExpression(initializer);
                            UseObject(initializer);
                            MoveAggregate(initializer);
                        }
                        SourceAvailability(statement, symbol, LifetimeOperation.ResetSource);
                        if (!symbol.IsReference && symbol.Type is SemanticType ownedLocal)
                        {
                            cleanupFrames[^1].Storage.Add(symbol);
                            int localHolder = RegisterHolder(statement, ownedLocal,
                                initializer.Fact is not null && !KnownEmptyArray(initializer));
                            if (localHolder >= 0)
                            {
                                localHolders.Add(symbol, localHolder);
                            }
                        }
                        // Definite assignment independently prevents reads of
                        // an uninitialized local. Its lifetime identity exists
                        // even when the first value arrives in a later store.
                        if (symbol.Type is SemanticType bindingType)
                        {
                            objectBindings.Add(symbol, NewObjects(statement, bindingType));
                            if (!symbol.IsReference)
                            {
                                List<int> localTargets = new();
                                foreach (SemanticSymbol field in ReferenceOccurrences(bindingType))
                                {
                                    // A slot exists before definite assignment,
                                    // but has no acquired target until a store.
                                    localTargets.Add(FixedTarget((symbol, 0, localTargets.Count)));
                                }
                                if (localTargets.Count != 0)
                                {
                                    containedBindings.Add(symbol, localTargets);
                                    if (containedValues.TryGetValue(initializer, out List<int>? initialTargets))
                                    {
                                        StoreContained(statement, localTargets, initialTargets);
                                    }
                                }
                            }
                        }
                        break;
                    case SyntaxKind.Assignment:
                        SyntaxNode target = statement.ChildAt(0);
                        SyntaxNode? nativeIndex = NativeStorageIndex(target);
                        if (nativeIndex is not null)
                        {
                            // Native plain-data storage has no managed owner to
                            // acquire. Still account for all expression effects
                            // in the same order as address capture and the store.
                            BuildExpression(nativeIndex.ChildAt(0));
                            BuildExpression(nativeIndex.ChildAt(1));
                            BuildExpression(statement.ChildAt(1));
                            break;
                        }
                        int destination = Select(target, target.Kind == SyntaxKind.Name);
                        if (target.Kind == SyntaxKind.Member
                            && target.Fact?.Symbol?.Kind != SymbolKind.Global
                            && target.ChildAt(0).Fact!.Type.Class is not null)
                        {
                            indexedFieldDestinations.Add(destination);
                        }
                        BuildExpression(statement.ChildAt(1));
                        Use(target, destination);
                        UseObject(statement.ChildAt(1));
                        MoveAggregate(statement.ChildAt(1));
                        if (containedValues.TryGetValue(statement.ChildAt(1), out List<int>? assignedTargets))
                        {
                            for (int occurrence = 0; occurrence < assignedTargets.Count; occurrence += 1)
                            {
                                int store = Event(statement, LifetimeOperation.StoreThroughSlots, destination);
                                storedReferents.Add(store,
                                    (destination, occurrence, assignedTargets.Count, assignedTargets[occurrence]));
                            }
                        }
                        // Participant links borrow their handles. Structural stores
                        // must not invent releases; ordinary payloads still own values.
                        if (target.Fact!.Symbol?.IsManagedHandle() != true)
                        {
                            // Depth counts backing allocations, not inline fields.
                            // A component alias must never disarm sibling cleanup.
                            if (paths[destination].Depth == 0
                                && !partialHolders.Contains(destination)
                                && TryStorageHolder(paths[destination].Root, out int replacedHolder))
                            {
                                Event(target, LifetimeOperation.ReleaseHolder, replacedHolder);
                                Event(target, KnownEmptyArray(statement.ChildAt(1)) ? LifetimeOperation.MoveHolder : LifetimeOperation.OccupyHolder, replacedHolder);
                            }
                            else
                            {
                                Release(target, target.Fact!.Type);
                            }
                        }
                        if ((paths[destination].Depth > 0 || partialHolders.Contains(destination))
                            && !KnownEmptyArray(statement.ChildAt(1))
                            && TryStorageHolder(paths[destination].Root, out int containingHolder))
                        {
                            Event(target, LifetimeOperation.OccupyHolder, containingHolder);
                        }
                        if (target.Kind == SyntaxKind.Name
                            && objectBindings.TryGetValue(target.Fact!.Symbol!, out List<int>? assignedObjects))
                        {
                            ObjectEvents(target, LifetimeOperation.AcquireObject, assignedObjects);
                        }
                        if (target.Fact!.Type.ArrayDepth > 0)
                        {
                            Event(target, LifetimeOperation.MutateStorage, destination);
                        }
                        if (target.Kind == SyntaxKind.Name)
                        {
                            SourceAvailability(target, target.Fact.Symbol, LifetimeOperation.ResetSource);
                        }
                        break;
                    case SyntaxKind.ExpressionStatement:
                        BuildExpression(statement.ChildAt(0));
                        // A value tail transfers its result out of this block.
                        // A trailing discard marker prevents this condition.
                        if (!transfersTail || i != block.ChildCount() - 1)
                        {
                            if (!KnownEmptyArray(statement.ChildAt(0)))
                            {
                                Release(statement, statement.ChildAt(0).Fact!.Type);
                            }
                        }
                        if (transfersTail && i == block.ChildCount() - 1 && resultObjects is not null)
                        {
                            UseObject(statement.ChildAt(0));
                            ObjectEvents(statement.ChildAt(0), LifetimeOperation.AcquireObject, resultObjects);
                            if (resultTargets is not null)
                            {
                                SyntaxNode tail = statement.ChildAt(0);
                                containedValues.TryGetValue(tail, out List<int>? tailTargets);
                                int expectedTargets = ReferenceCount(tail.Fact!.Type);
                                if ((tailTargets?.Count ?? 0) != expectedTargets)
                                {
                                    throw new InvalidOperationException("Conditional tail is missing contained reference targets.");
                                }
                                tailTargets ??= new();
                                // Copy before cleanup so scope expiry and finalizer
                                // effects also invalidate the preserved result.
                                if (resultTargets.Count == 0)
                                {
                                    resultTargets.AddRange(SnapshotContained(statement, tailTargets));
                                }
                                else
                                {
                                    StoreContained(statement, resultTargets, tailTargets);
                                }
                            }
                        }
                        MoveAggregate(statement.ChildAt(0));
                        break;
                    case SyntaxKind.For:
                        if (statement.Expansion is null)
                        {
                            // The outer frame owns a computed iterable. One
                            // backing acquisition survives every backedge;
                            // reacquisition would erase invalidation history.
                            int arrayCleanup = cleanupFrames.Count;
                            cleanupFrames.Add((new(), new()));
                            SyntaxNode source = statement.ChildAt(1).ChildAt(0);
                            int descriptor = ObserveArray(source);
                            int backing = descriptor < 0
                                ? -1
                                : AcquireDerived(source, descriptor, paths[descriptor].Depth + 1);
                            int arrayHeader = Event(statement, LifetimeOperation.Join, -1);
                            if (backing >= 0)
                            {
                                Use(statement, backing);
                            }
                            List<int> branch = new(frontier);
                            frontier = new();
                            int arrayExit = Event(statement, LifetimeOperation.Join, -1);
                            foreach (int edge in branch)
                            {
                                graph[edge].Next.Add(arrayExit);
                            }
                            frontier = branch;
                            loopEdges.Push((arrayHeader, arrayExit, cleanupFrames.Count));
                            BuildBlock(statement.ChildAt(2), arrayPattern: statement.ChildAt(0), arrayTarget: backing);
                            foreach (int back in frontier)
                            {
                                graph[back].Next.Add(arrayHeader);
                            }
                            loopEdges.Pop();
                            frontier = new() { arrayExit };
                            Cleanup(statement, arrayCleanup);
                            cleanupFrames.RemoveAt(cleanupFrames.Count - 1);
                            break;
                        }

                        GeneratorExpansion expansion = statement.Expansion!;
                        List<int> generatorEntry = frontier;
                        frontier = new();
                        int generatorExit = Event(statement, LifetimeOperation.Join, -1);
                        frontier = generatorEntry;
                        generatorEdges.Add(expansion, (generatorExit, cleanupFrames.Count));
                        BuildBlock(GeneratorBody(expansion.Declaration!), entryExpansion: expansion);
                        foreach (int end in frontier)
                        {
                            graph[end].Next.Add(generatorExit);
                        }
                        generatorEdges.Remove(expansion);
                        frontier = new() { generatorExit };
                        break;
                    case SyntaxKind.Yield:
                        GeneratorExpansion yielding = statement.ExpansionOwner!;
                        var boundary = generatorEdges[yielding];
                        BuildExpression(statement.ChildAt(0));
                        MoveAggregate(statement.ChildAt(0));
                        List<int> consumerEntry = frontier;
                        frontier = new();
                        int resume = Event(statement, LifetimeOperation.Join, -1);
                        frontier = consumerEntry;
                        loopEdges.Push((resume, boundary.Exit, cleanupFrames.Count));
                        BuildBlock(yielding.Site!.ChildAt(2), entryPattern: yielding.Site.ChildAt(0),
                            entrySubject: statement.ChildAt(0));
                        loopEdges.Pop();
                        foreach (int end in frontier)
                        {
                            graph[end].Next.Add(resume);
                        }
                        frontier = new() { resume };
                        break;
                    case SyntaxKind.While:
                        int header = Event(statement, LifetimeOperation.Join, -1);
                        List<int> before = frontier;
                        frontier = new();
                        int exit = Event(statement, LifetimeOperation.Join, -1);
                        frontier = before;
                        int conditionCleanup = cleanupFrames.Count;
                        loopEdges.Push((header, exit, conditionCleanup));
                        cleanupFrames.Add((new(), new()));
                        BuildExpression(statement.ChildAt(0));
                        List<int> conditionFrontier = new(frontier);
                        // The false path leaves the condition scope without
                        // entering the body. Keep its cleanup effects off the
                        // true path, whose temporaries survive through the body.
                        Cleanup(statement, conditionCleanup);
                        foreach (int condition in frontier)
                        {
                            graph[condition].Next.Add(exit);
                        }
                        frontier = conditionFrontier;
                        BuildBlock(statement.ChildAt(1));
                        Cleanup(statement, conditionCleanup);
                        foreach (int back in frontier)
                        {
                            graph[back].Next.Add(header);
                        }
                        cleanupFrames.RemoveAt(cleanupFrames.Count - 1);
                        loopEdges.Pop();
                        frontier = new() { exit };
                        break;
                    case SyntaxKind.Break:
                    case SyntaxKind.Continue:
                        var loop = loopEdges.Peek();
                        int transferDepth = loop.CleanupDepth;
                        if (statement.Kind == SyntaxKind.Break)
                        {
                            foreach (var generatorEdge in generatorEdges.Values)
                            {
                                if (loop.Exit == generatorEdge.Exit)
                                {
                                    transferDepth = generatorEdge.CleanupDepth;
                                    break;
                                }
                            }
                        }
                        Cleanup(statement, transferDepth);
                        int transfer = statement.Kind == SyntaxKind.Break ? loop.Exit : loop.Header;
                        foreach (int previous in frontier)
                        {
                            graph[previous].Next.Add(transfer);
                        }
                        frontier = new();
                        break;
                    case SyntaxKind.Return:
                        if (statement.ExpansionOwner is GeneratorExpansion returningProducer)
                        {
                            var producerExit = generatorEdges[returningProducer];
                            Cleanup(statement, producerExit.CleanupDepth);
                            foreach (int end in frontier)
                            {
                                graph[end].Next.Add(producerExit.Exit);
                            }
                            frontier = new();
                            break;
                        }
                        if (statement.ChildCount() != 0)
                        {
                            BuildExpression(statement.ChildAt(0));
                            MoveAggregate(statement.ChildAt(0));
                        }
                        Cleanup(statement, 0);
                        // The preserved result leaves only after cleanup.
                        // A final hook may invalidate an ordinary result even
                        // though evaluating it before cleanup was safe.
                        if (statement.ChildCount() != 0)
                        {
                            UseObject(statement.ChildAt(0));
                        }
                        UseConstructedReceiver(statement);
                        Event(statement, LifetimeOperation.FunctionExit, -1);
                        frontier = new();
                        break;
                }
            }
            if (!sharesCleanup)
            {
                Cleanup(block, cleanupFrames.Count - 1);
            }
            if (resultObjects is not null)
            {
                // As with return, the preserved result must remain valid
                // after all branch-local finalization effects have run.
                ObjectEvents(block, LifetimeOperation.UseObject, resultObjects);
            }
            if (resultTargets is not null)
            {
                foreach (int target in resultTargets)
                {
                    Use(block, target);
                }
            }
            if (!sharesCleanup)
            {
                cleanupFrames.RemoveAt(cleanupFrames.Count - 1);
            }
        }
    }
}
