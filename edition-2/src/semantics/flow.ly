// Conditional assignment state lives on the symbols whose facts it describes.
// Index traversal changes payload only; branch-local scopes are never included.
package compiler;
import "common";

func assignment_step(scope: SemanticScope, step: AssignmentStep,
                     then_continues: bool, else_continues: bool) {
    // Exclude globals: unrelated function/type declarations cannot carry local
    // assignment state and must not add scanning work to every branch stage.
    let global = scope.analysis.get_parent()!.global_scope.get_child()!;
    var current: SemanticScope? = scope;
    while current != null && current != global {
        let owner = current!;
        var entry: SemanticSymbol? = owner.symbols.get_first();
        while entry != null {
            let symbol = entry!;
            // Parameters are immutable and assigned on entry in Chapter 4.
            // Select by stable kind, never by mutable assignment flags, so all
            // stages visit exactly the locals whose frames were pushed.
            if symbol.kind is SymbolKind.Local {
                match step {
                    Begin => {
                        symbol.assignment_frames.push(AssignmentFrame {
                            incoming_definite: symbol.definitely_assigned,
                            incoming_possible: symbol.possibly_assigned,
                            then_definite: false,
                            then_possible: false
                        });
                    }
                    Else => {
                        let index = len(symbol.assignment_frames) - 1;
                        symbol.assignment_frames[index].then_definite = symbol.definitely_assigned;
                        symbol.assignment_frames[index].then_possible = symbol.possibly_assigned;
                        symbol.definitely_assigned = symbol.assignment_frames[index].incoming_definite;
                        symbol.possibly_assigned = symbol.assignment_frames[index].incoming_possible;
                    }
                    Finish => {
                        let index = len(symbol.assignment_frames) - 1;
                        // Copy plain values before truncating their storage.
                        let frame = copy symbol.assignment_frames[index];
                        if then_continues && else_continues {
                            symbol.definitely_assigned = (frame.then_definite && symbol.definitely_assigned);
                            symbol.possibly_assigned = (frame.then_possible || symbol.possibly_assigned);
                        } else if then_continues {
                            symbol.definitely_assigned = frame.then_definite;
                            symbol.possibly_assigned = frame.then_possible;
                        } else if !else_continues {
                            // Also used on errors: restore incoming facts before
                            // propagating failure, regardless of the active arm.
                            symbol.definitely_assigned = frame.incoming_definite;
                            symbol.possibly_assigned = frame.incoming_possible;
                        }
                        symbol.assignment_frames.truncate(index);
                    }
                }
            }
            entry = symbol.scope.get_next();
        }
        current = owner.lexical_parent.get_parent();
    }
}
