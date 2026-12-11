#!/usr/bin/env python3
"""Retained Chapter 32 relationship type-argument binding regressions.

The public Chapter 10 runner requires exit zero and exact stdout at O0/O2.
Refusals require exit one, empty stdout and the specified located diagnostic.
These fixtures are frozen here, not read from the implementation under test.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ch10"))
from tuples import main

CONTRACT = r"""
// A single intrusive membership, with storage at both endpoints.

interface KeyedSlot<parent P, child C, K> {
    class P {
        pub func echo(self, value: K) -> K {
            return value
        }

        child: C?

        pub func get_child(self) -> C? {
            return self.child
        }

        // Neither occupied endpoint may be overwritten: refusal leaves both
        // existing memberships intact. The operation publishes both links.
        pub add func insert(self, child: C) {
            prepare {
                assert(self.child == null)
                assert(child.parent == null)
            }
            self.child = child
            child.parent = self
        }

        pub remove func remove(self, child: C) {
            prepare {
                assert(self.child == child)
                assert(child.parent == self)
            }
            self.child = null
            child.parent = null
        }

        // Keep membership visible to the child's finalizer. Its destruction
        // fragment performs the complete detach before the next iteration.
        partial owns destroy(self) {
            // A finalizer can change membership; inspect the live slot again.
            while self.child != null {
                self.child!.destroy()
            }
        }
        partial refs destroy(self) {
            if self.child != null {
                self.remove(self.child!)
            }
        }
    }

    class C {
        parent: P?

        pub func get_parent(self) -> P? {
            return self.parent
        }

        partial owns destroy(self) {
            if self.parent != null {
                self.parent!.remove(self)
            }
        }

        partial refs destroy(self) {
            if self.parent != null {
                self.parent!.remove(self)
            }
        }
    }
}
"""

PROGRAM = r"""
class Graph {
    func Graph(self) {}
}
class Node {
    func Node(self, graph: Graph) { graph.slot.insert(self) }
}
relation KeyedSlot<Graph:slot, Node:owner, i32> owns
func main() {
    var graph = Graph()
    var node = Node(graph)
    println(f"{graph.slot.echo(7)} {node.owner.get_parent() == graph}")
    graph.destroy()
}
"""

# Concrete generic endpoints isolate nominal specialization from generic relation
# templates. Constructors still establish both relationship ends.
GENERIC_ENDPOINT_PROGRAM = (
    PROGRAM.replace("class Graph {", "class Graph<T> {")
    .replace("class Node {", "class Node<T> {")
    .replace("graph: Graph)", "graph: Graph<T>)")
    .replace(
        "KeyedSlot<Graph:slot, Node:owner, i32>",
        "KeyedSlot<Graph<i32>:slot, Node<i32>:owner, i32>",
    )
    .replace("var graph = Graph()", "var graph = Graph<i32>()")
    .replace("var node = Node(graph)", "var node = Node<i32>(graph)")
)

# All variants use the same real add/remove/destruction implementation.
CASES = [
    ("relationship-concrete-generic-endpoints", CONTRACT + GENERIC_ENDPOINT_PROGRAM, b"7 true\n"),
    ("relationship-ordinary-key-type", CONTRACT + PROGRAM, b"7 true\n"),
    (
        "relationship-ordinary-boolean-type",
        CONTRACT + PROGRAM.replace(
            "Node:owner, i32", "Node:owner, bool"
        ).replace("echo(7)", "echo(true)"),
        b"true true\n",
    ),
    (
        "relationship-ordinary-argument-first",
        CONTRACT.replace("parent P, child C, K", "K, parent P, child C")
        + PROGRAM.replace(
            "Graph:slot, Node:owner, i32", "i32, Graph:slot, Node:owner"
        ),
        b"7 true\n",
    ),
    (
        "relationship-ordinary-argument-between-roles",
        CONTRACT.replace("parent P, child C, K", "parent P, K, child C")
        + PROGRAM.replace(
            "Graph:slot, Node:owner, i32", "Graph:slot, i32, Node:owner"
        ),
        b"7 true\n",
    ),

]

NEGATIVE_CASES = [
    (
        "relationship-duplicate-implementation-still-rejected",
        CONTRACT + PROGRAM.replace(
            "relation KeyedSlot<Graph:slot, Node:owner, i32> owns",
            "relation KeyedSlot<Graph:slot, Node:owner, i32> owns\n"
            "relation KeyedSlot<Graph:slot, Node:owner, i32> owns",
        ),
        "LYC302",
    ),
    (
        "relationship-ordinary-argument-cannot-have-label",
        CONTRACT + PROGRAM.replace("Node:owner, i32", "Node:owner, i32:key"),
        "LYC303",
    ),
    (
        "relationship-ordinary-parameter-cannot-contribute-class",
        CONTRACT.replace("    class P {", "    class K {}\n    class P {")
        + PROGRAM,
        "LYC301",
    ),
    (
        "relationship-still-exactly-two-role-participants",
        CONTRACT.replace("child C, K", "child C, parent K") + PROGRAM,
        "LYC303",
    ),
    (
        "relationship-missing-ordinary-argument",
        CONTRACT + PROGRAM.replace("Node:owner, i32", "Node:owner"),
        "LYC303",
    ),
]

# Ordinary contributed arrays start empty but remain normal value arrays.
ARRAY_DEFAULT_CONTRACT = CONTRACT.replace(
    "    class P {",
    """    class P {
        controls: [u8]
        pub func check_array_default(self) -> u8 {
            assert(len(self.controls) == 0u64)
            self.controls = [7u8]
            var independent = copy self.controls
            independent[0u64] = 9u8
            return self.controls[0u64]
        }
""",
)
CASES.append((
    "relationship-ordinary-array-empty-value-default",
    ARRAY_DEFAULT_CONTRACT + PROGRAM.replace(
        "    graph.destroy()",
        '    println(f"{graph.slot.check_array_default()}")\n    graph.destroy()',
    ),
    b"7 true\n7\n",
))
NEGATIVE_CASES.append((
    "ordinary-class-array-still-requires-initialization",
    """
class Ordinary {
    values: [u8]
    func Ordinary(self) {}
}
func main() {
    var value = Ordinary()
    value.destroy()
}
""",
    "LYC328",
))

# A counted parent is borrowed while its ordinary dependent is constructed.
# Structural participant slots must not invent counted releases. Destroying the
# other owner must still detach the dependent from the surviving counted parent.
CASES.append((
    "counted-parent-borrowed-two-owner-binding",
    """
alias std.relations as relations
value class Node {
    func Node(self) {}
}
class Symbol {
    func Symbol(self) {}
}
class Binding {
    func Binding(self, node: const ref Node, symbol: Symbol) {
        node.binding.insert(self)
        symbol.uses.prepend(self)
    }
}
relation relations.OneToOne<Node:binding, Binding:node> owns
relation relations.LinkedList<Symbol:uses, Binding:symbol> owns
func main() {
    let node = Node()
    let symbol = Symbol()
    let binding = Binding(const ref node, symbol)
    assert(node.binding.get_child() != null)
    symbol.destroy()
    assert(node.binding.get_child() == null)
}
""",
    b"",
))

if __name__ == "__main__":
    raise SystemExit(main(CASES, NEGATIVE_CASES, "Chapter 32 relationship type parameters"))
