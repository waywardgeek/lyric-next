# Chapter 9 — diagram relationships

Heavy solid arrows: strong ownership; deleting the parent destroys its children. Thin dashed arrows: non-owning links; deleting the holder does not destroy the target. Gray dotted arrows: stored value data. Purple dashed arrows: dependencies retired when their declaration is destroyed. Open arrowhead: one slot, possibly absent; filled arrowhead: potentially many. Back-references are maintained but not drawn twice.

## IR ownership and ordered structure

- `SemanticAnalysis.Ir` → `IrProgram`: strong, one slot; reverse `IrProgram.Analysis`.
- `IrProgram.Functions` → `IrFunction`: strong, many; reverse `IrFunction.Program`.
- `IrFunction.Nodes` → `IrNode`: strong, many; reverse `IrNode.Function`.
- `IrFunction.Body` → `IrNode`: weak, one slot; reverse `IrNode.BodyOwner`.
- `IrNode.Children` → `IrNode`: weak, many; reverse `IrNode.Parent`.
- `IrNode.Target` → `IrNode`: weak, one slot; reverse `IrNode.Transfers`.
- `IrNode.Operands` → `IrOperand`: strong, many; reverse `IrOperand.Consumer`.
- `IrNode.Uses` → `IrOperand`: weak, many; reverse `IrOperand.Definition`.

## IR retains checked meaning

- `SemanticSymbol.IrBody` strongly owns the dependent `IrFunction`; reverse `IrFunction.Declaration`.
- `SemanticSymbol.IrDestruction` strongly owns the dependent `IrFunction`; reverse `IrFunction.DestructionClass`.
- `IrNode.Origin` → `SyntaxNode`: weak, one slot; reverse `SyntaxNode.IrOrigins`.
- `SemanticSymbol.IrSymbols` strongly owns dependent `IrNode` objects; reverse `IrNode.Symbol`.
- `IrNode.Literal` → `IrLiteral`: data, one slot.

- `SemanticType.IrNodes` strongly owns dependent typed `IrNode` objects; reverse `IrNode.Type`, alongside function arena ownership.
  Destroying a required canonical type removes its dependent nodes through generated relationship teardown. Explicitly destroying the IR also detaches these memberships; no caller-maintained retirement order substitutes for the dependency.
