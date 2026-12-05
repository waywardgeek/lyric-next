using System;
using System.Collections.Generic;

namespace Lyric;

// Validate graph ownership and execution-tree shape before typed opcode checks.
// This pass only observes the existing IR; it owns no parallel model or state.
internal sealed partial class IrProgram
{
    internal partial void ValidateStructure()
    {
        // Editing can leave detached drafts. Publication cannot: every arena node
        // must occur exactly once in the executable tree. Iterate to preserve the
        // lowerer's ability to handle deep expressions without host recursion.
        Require(!Destroyed && Analysis is not null, "retired program");
        for (int f = 0; f < FunctionCount(); f += 1)
        {
            IrFunction function = FunctionAt(f);
            Require(!function.Destroyed && function.Program == this, "function membership");
            if (function.Kind == IrFunctionKind.FieldInitializer)
            {
                SemanticSymbol? field = function.Declaration;
                Require(field is not null && !field.Destroyed && field.Kind == SymbolKind.Field
                    && field.IrBody == function && field.Scope is not null
                    && field.Scope.Analysis == Analysis
                    && field.Scope.MemberOwner?.Kind == SymbolKind.Struct
                    && field.InitializerScope is not null && !field.InitializerScope.Destroyed
                    && field.InitializerScope.InitializerField == field
                    && function.DestructionClass is null, "field initializer owner");
            }
            IrNode? body = function.Body;
            Require(body is not null && body.BodyOwner == function
                && body.Parent is null && body.Kind == IrKind.Region
                && body.Role == IrRole.Body, "function body");
            HashSet<IrNode> arena = new();
            for (int i = 0; i < function.NodeCount(); i += 1)
            {
                IrNode node = function.NodeAt(i);
                Require(arena.Add(node) && !node.Destroyed && node.Function == function,
                    "node membership");
            }
            HashSet<IrNode> visited = new();
            Stack<IrNode> pending = new();
            pending.Push(body!);
            while (pending.Count != 0)
            {
                IrNode node = pending.Pop();
                Require(arena.Contains(node) && visited.Add(node), "tree membership");
                for (int i = 0; i < node.OperandCount(); i += 1)
                {
                    IrOperand operand = node.OperandAt(i);
                    Require(!operand.Destroyed && operand.Consumer == node
                        && operand.Definition is not null && arena.Contains(operand.Definition),
                        "operand definition");
                }
                if (node.Kind == IrKind.If)
                {
                    Regions(node, IrRole.Then, IrRole.Else);
                }
                else if (node.Kind == IrKind.While)
                {
                    Regions(node, IrRole.Condition, IrRole.Body);
                }
                else if (node.Kind == IrKind.Scope)
                {
                    Require(node.ChildCount() == 1
                        && node.ChildAt(0).Kind == IrKind.Region
                        && node.ChildAt(0).Role == IrRole.Body,
                        "scope requires one body region");
                }
                else if (node.Kind == IrKind.For)
                {
                    Require(false, "For has no implemented lowering contract");
                }
                else if (node.Kind != IrKind.Region)
                {
                    Require(node.ChildCount() == 0, "children on an operation");
                }
                if (node.Kind is IrKind.Break or IrKind.Continue or IrKind.Leave)
                {
                    IrNode? ancestor = node.Parent;
                    while (ancestor is not null && ancestor != node.Target)
                    {
                        ancestor = ancestor.Parent;
                    }
                    IrKind required = node.Kind == IrKind.Leave ? IrKind.Scope : IrKind.While;
                    Require(ancestor is not null && ancestor.Kind == required,
                        "transfer must target an enclosing compatible boundary");
                }
                else
                {
                    Require(node.Target is null, "target on a non-transfer");
                }
                for (int i = 0; i < node.ChildCount(); i += 1)
                {
                    IrNode child = node.ChildAt(i);
                    Require(child.Parent == node && child.BodyOwner is null,
                        "child backlink");
                    if (node.Kind == IrKind.Region)
                    {
                        Require(child.Kind != IrKind.Region && child.Role == IrRole.None,
                            "region operation role");
                    }
                    pending.Push(child);
                }
            }
            Require(visited.Count == arena.Count, "detached executable node");
        }

        static void Regions(IrNode node, IrRole first, IrRole second)
        {
            Require(node.ChildCount() == 2, "structured region count");
            Require(node.ChildAt(0).Kind == IrKind.Region && node.ChildAt(0).Role == first
                && node.ChildAt(1).Kind == IrKind.Region && node.ChildAt(1).Role == second,
                "structured region roles");
        }
        static void Require(bool valid, string reason)
        {
            if (!valid)
            {
                throw new InvalidOperationException("Invalid IR structure: " + reason + ".");
            }
        }
    }
}
