using System;
using System.Collections.Generic;

namespace Lyric;

internal sealed partial class IrProgram
{
    internal partial void ValidateExecution()
    {
        // Sets describe executed definitions, not initialized storage or live owners.
        // Branch-local definitions never escape; their explicit If result does.
        // Use a work stack rather than recursive descent for deep source trees.
        for (int f = 0; f < FunctionCount(); f += 1)
        {
            Stack<Action> work = new();
            Dictionary<IrNode, List<HashSet<IrNode>>> boundaryExits = new();
            Dictionary<IrNode, HashSet<IrNode>> boundaryTransfers = new();
            Visit(FunctionAt(f).Body!, new HashSet<IrNode>(), new HashSet<IrNode>(), _ => { });
            while (work.Count != 0)
            {
                work.Pop()();
            }

            void Visit(IrNode region, HashSet<IrNode> available,
                HashSet<IrNode> pending, Action<bool> finished)
            {
                // Pending Move results are obligations, not owning storage slots.
                HashSet<IrNode> inherited = new(pending);
                int index = 0;
                work.Push(Next);
                void Next()
                {
                    if (index == region.ChildCount())
                    {
                        // Loop bodies reach their backedge; one-shot scopes reach their end.
                        Require(region.Parent?.Kind is IrKind.While or IrKind.Scope
                            && region.Role == IrRole.Body,
                            "reachable region exit lacks Return or Yield");
                        Require(pending.SetEquals(boundaryTransfers[region.Parent!]),
                            "body completion changes pending transfers");
                        work.Push(() => finished(true));
                        return;
                    }
                    IrNode node = region.ChildAt(index);
                    index += 1;
                    for (int i = 0; i < node.OperandCount(); i += 1)
                    {
                        Require(available.Contains(node.OperandAt(i).Definition!),
                            "operand definition has not executed");
                        if (node.OperandAt(i).Definition!.Kind == IrKind.Move)
                        {
                            Require(pending.Remove(node.OperandAt(i).Definition!),
                                "transfer has not executed or was already consumed");
                        }
                    }
                    if (node.Kind == IrKind.If)
                    {
                        bool firstContinues = false;
                        HashSet<IrNode> firstPending = new(pending);
                        HashSet<IrNode> secondPending = new(pending);
                        Visit(node.ChildAt(0), new HashSet<IrNode>(available), firstPending, first =>
                        {
                            firstContinues = first;
                            Visit(node.ChildAt(1), new HashSet<IrNode>(available), secondPending, second =>
                            {
                                if (firstContinues || second)
                                {
                                    pending.Clear();
                                    if (firstContinues)
                                    {
                                        pending.UnionWith(firstPending);
                                    }
                                    if (second)
                                    {
                                        pending.UnionWith(secondPending);
                                    }
                                    available.Add(node);
                                    work.Push(Next);
                                }
                                else
                                {
                                    work.Push(() => finished(false));
                                }
                            });
                        });
                        return;
                    }
                    if (node.Kind == IrKind.Scope)
                    {
                        // A scope is entered once, not a synthetic loop. Every
                        // exit preserves the caller's pending ownership transfers;
                        // private definitions never become available outside it.
                        List<HashSet<IrNode>> exits = new();
                        boundaryExits.Add(node, exits);
                        boundaryTransfers.Add(node, new HashSet<IrNode>(pending));
                        HashSet<IrNode> bodyPending = new(pending);
                        Visit(node.ChildAt(0), new HashSet<IrNode>(available),
                            bodyPending, continues =>
                        {
                            if (continues)
                            {
                                Require(bodyPending.SetEquals(boundaryTransfers[node]),
                                    "scope completion changes pending outer transfers");
                            }
                            bool reachesEnd = continues || exits.Count != 0;
                            boundaryExits.Remove(node);
                            boundaryTransfers.Remove(node);
                            if (reachesEnd)
                            {
                                work.Push(Next);
                            }
                            else
                            {
                                work.Push(() => finished(false));
                            }
                        });
                        return;
                    }
                    if (node.Kind == IrKind.While)
                    {
                        // A condition executes first, but a break inside it can skip
                        // later definitions. Intersect every exit, never just ancestry.
                        HashSet<IrNode> condition = new(available);
                        List<HashSet<IrNode>> exits = new();
                        boundaryExits.Add(node, exits);
                        boundaryTransfers.Add(node, new HashSet<IrNode>(pending));
                        HashSet<IrNode> conditionPending = new(pending);
                        Visit(node.ChildAt(0), condition, conditionPending, continues =>
                        {
                            if (continues)
                            {
                                // A repeated condition cannot consume an outer transfer
                                // once and then consume it again on another iteration.
                                Require(conditionPending.SetEquals(boundaryTransfers[node]),
                                    "loop condition changes pending outer transfers");
                                exits.Add(new HashSet<IrNode>(condition));
                                Visit(node.ChildAt(1), new HashSet<IrNode>(condition),
                                    new HashSet<IrNode>(conditionPending), _ => CompleteLoop());
                            }
                            else
                            {
                                CompleteLoop();
                            }
                        });
                        return;

                        void CompleteLoop()
                        {
                            boundaryExits.Remove(node);
                            boundaryTransfers.Remove(node);
                            if (exits.Count == 0)
                            {
                                work.Push(() => finished(false));
                                return;
                            }
                            // Body-private definitions must not escape even if one
                            // break happens to execute them. Condition definitions may.
                            foreach (HashSet<IrNode> exit in exits)
                            {
                                condition.IntersectWith(exit);
                            }
                            available.UnionWith(condition);
                            work.Push(Next);
                        }
                    }
                    if (node.Kind is IrKind.Break or IrKind.Continue or IrKind.Leave)
                    {
                        Require(pending.SetEquals(boundaryTransfers[node.Target!]),
                            "boundary transfer abandons or consumes pending transfers");
                        if (node.Kind is IrKind.Break or IrKind.Leave)
                        {
                            boundaryExits[node.Target!].Add(new HashSet<IrNode>(available));
                        }
                        work.Push(() => finished(false));
                        return;
                    }
                    if (node.Kind is IrKind.Return or IrKind.Yield)
                    {
                        // Generated cleanup may follow a transfer syntactically. It is
                        // unreachable and must not make definitions available elsewhere.
                        Require(node.Kind == IrKind.Return ? pending.Count == 0 : pending.IsSubsetOf(inherited),
                            "region exit abandons an unconsumed transfer");
                        work.Push(() => finished(node.Kind == IrKind.Yield));
                        return;
                    }
                    if (node.Kind == IrKind.Move)
                    {
                        Require(pending.Add(node), "execution overwrites a pending transfer");
                    }
                    if (node.Result != IrResult.None)
                    {
                        available.Add(node);
                    }
                    work.Push(Next);
                }
            }
        }

        static void Require(bool valid, string reason)
        {
            if (!valid)
            {
                throw new InvalidOperationException("Invalid IR execution: " + reason + ".");
            }
        }
    }
}
