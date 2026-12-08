#!/usr/bin/env python3
"""Retained generic relationship discovery checks; same public O0/O2 contract."""
from relationship_parameters import CONTRACT, GENERIC_ENDPOINT_PROGRAM, main

TEMPLATE = GENERIC_ENDPOINT_PROGRAM.replace(
    "relation KeyedSlot<Graph<i32>:slot, Node<i32>:owner, i32> owns",
    "relation<T> KeyedSlot<Graph<T>:slot, Node<T>:owner, T> owns",
)
TWO_PARAMETERS = (
    TEMPLATE.replace("Graph<T>", "Graph<T, U>")
    .replace("Node<T>", "Node<T, U>")
    .replace("relation<T>", "relation<T, U>")
    .replace("Graph<i32>", "Graph<i32, bool>")
    .replace("Node<i32>", "Node<i32, bool>")
)
# A signature forces child specialization before main asks for its parent.
CHILD_FIRST = TEMPLATE.replace(
    "func main()", "func visit(node: Node<i32>) {}\nfunc main()"
)
MULTIPLE = TEMPLATE.replace(
    "    graph.destroy()",
    """    graph.destroy()
    var other_graph = Graph<bool>()
    var other_node = Node<bool>(other_graph)
    println(f"{other_graph.slot.echo(true)} {other_node.owner.get_parent() == other_graph}")
    other_graph.destroy()""",
)
FINALIZER = TEMPLATE.replace(
    "class Node<T> {",
    'class Node<T> {\n    final func report(self) { println("destroyed") }',
)

CASES = [
    ("generic-impl-one-parameter", CONTRACT + TEMPLATE, b"7 true\n"),
    ("generic-impl-two-parameters", CONTRACT + TWO_PARAMETERS, b"7 true\n"),
    ("generic-impl-child-first", CONTRACT + CHILD_FIRST, b"7 true\n"),
    ("generic-impl-separate-specializations", CONTRACT + MULTIPLE, b"7 true\ntrue true\n"),
    ("generic-impl-owning-teardown", CONTRACT + FINALIZER, b"7 true\ndestroyed\n"),
]

NEGATIVE_CASES = [
    (
        "generic-impl-underdetermined-parent",
        CONTRACT + TWO_PARAMETERS.replace(
            "Graph<T, U>:slot", "Graph<T, bool>:slot"
        ),
        "LYC303",
    ),
    (
        "generic-impl-underdetermined-child-unused",
        CONTRACT + TWO_PARAMETERS[:TWO_PARAMETERS.index("func main()")].replace(
            "Node<T, U>:owner", "Node<T, bool>:owner"
        ) + "func main() {}\n",
        "LYC303",
    ),
    (
        "generic-impl-duplicate-source",
        CONTRACT + TEMPLATE.replace(
            "relation<T> KeyedSlot<Graph<T>:slot, Node<T>:owner, T> owns",
            "relation<T> KeyedSlot<Graph<T>:slot, Node<T>:owner, T> owns\n"
            "relation<T> KeyedSlot<Graph<T>:slot, Node<T>:owner, T> owns",
        ),
        "LYC302",
    ),
    (
        "generic-impl-ordinary-argument-label",
        CONTRACT + TEMPLATE.replace("Node<T>:owner, T>", "Node<T>:owner, T:key>"),
        "LYC303",
    ),
]

# Hashable includes equality; validate concrete obligations before binding.
HASHED = TEMPLATE.replace("relation<T>", "relation<T: Hashable>")
CASES += [
    ("generic-impl-hashable-integer", CONTRACT + HASHED, b"7 true\n"),
    (
        "generic-impl-hashable-bytes",
        CONTRACT.replace("return value", "return copy value")
        + HASHED.replace("<i32>", "<[u8]>").replace("echo(7)", 'echo("key")'),
        b"key true\n",
    ),
]
NEGATIVE_CASES += [
    ("generic-impl-float-not-hashable", CONTRACT + HASHED.replace("<i32>", "<f64>").replace("echo(7)", "echo(7.0)"), "LYC303"),
    ("generic-impl-unknown-capability", CONTRACT + TEMPLATE.replace("relation<T>", "relation<T: MissingCapability>"), "LYC303"),
]

# A relationship calls ordinary child methods that read private key storage.
# The constructor initializes the owned key before publishing membership.
KEY_ACCESS_PROGRAM = r"""
// A single intrusive membership, with storage at both endpoints.

interface KeyedSlot<parent P, child C, K> {
    class P {
        pub func matches(self, child: C, key: K) -> bool {
            return child.key_equals(key)
        }
        pub func key_hash(self, child: C) -> u64 {
            return child.get_hash()
        }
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

class Graph<T> {
    func Graph(self) {}
}
class Node<T> {
    key: T
    pub func key_equals(self, other: T) -> bool {
        return self.key.equals(other)
    }
    pub func get_hash(self) -> u64 {
        return self.key.get_hash()
    }
    func Node(self, graph: Graph<T>, key: T) {
        self.key = copy key
        graph.slot.insert(self)
    }
}
relation<T: Hashable> KeyedSlot<Graph<T>:slot, Node<T>:owner, T> owns
func main() {
    var graph = Graph<i32>()
    var node = Node<i32>(graph, 7)
    println(f"{graph.slot.echo(7)} {node.owner.get_parent() == graph}")
    println(f"{graph.slot.matches(node, 7)} {graph.slot.matches(node, 8)} {graph.slot.key_hash(node)}")
    graph.destroy()
}
"""
CASES.append((
    "relationship-child-key-operations",
    KEY_ACCESS_PROGRAM,
    b"7 true\ntrue false 7\n",
))

CASES.append((
    "generic-impl-same-ordinary-argument-name",
    CONTRACT + TEMPLATE.replace("<T>", "<K>").replace(", T>", ", K>"),
    b"7 true\n",
))

if __name__ == "__main__":
    raise SystemExit(main(CASES, NEGATIVE_CASES))
