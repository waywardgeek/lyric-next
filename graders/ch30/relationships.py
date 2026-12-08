#!/usr/bin/env python3
"""Retained Chapter 30 standard-library relationship checks.

Use the public tuple harness: exact stdout, empty stderr and zero exit,
with generated C executed at O0 and O2. Candidate library supplies algorithms.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ch10"))
from tuples import main

PREFIX = """alias std.relations as relations
class Graph { func Graph(self) {} }
class Node {
    value:i32
    func Node(self, value:i32) { self.value = value }
    final func finish(self) { print(f"{self.value}") }
}
"""

CASES = [
    ("library-array-empty-single-reuse", PREFIX + """
relation relations.ArrayList<Graph:nodes, Node:graph> refs
func main() {
    let graph = Graph()
    let child = Node(7)
    print(f"{graph.nodes.get_length()};")
    graph.nodes.append(child)
    graph.nodes.remove(child)
    print(f"{graph.nodes.get_length()};{child.graph.get_index()};")
    graph.nodes.append(child)
    graph.destroy()
    if child.graph.get_parent() == null { print("detached;") }
    child.destroy()
}
""", b"0;0;0;detached;7"),
    ("library-array-finalizer-membership", """
package main
alias std.relations as relations
class Graph { pub func Graph(self) {} }
class Node {
    pub func Node(self) {}
    final func finish(self) {
        if self.graph.get_parent() != null { print("attached;") }
    }
}
relation relations.ArrayList<Graph:nodes, Node:graph> owns
func main() {
    let graph = Graph()
    let child = Node()
    graph.nodes.append(child)
    graph.destroy()
}
""", b"attached;"),
    ("library-array-swap-removal", PREFIX + """
relation relations.ArrayList<Graph:nodes, Node:graph> owns
func main() {
    let graph = Graph()
    let a = Node(1)
    let b = Node(2)
    let c = Node(3)
    print(f"{a.graph.get_index()};")
    graph.nodes.append(a)
    graph.nodes.append(b)
    graph.nodes.append(c)
    graph.nodes.remove(a)
    print(f"{graph.nodes.get_length()};{c.graph.get_index()};{graph.nodes.get_at(0u64).value};{a.graph.get_index()};")
    if a.graph.get_parent() == null { print("detached;") }
    graph.nodes.remove(b)
    graph.nodes.append(a)
    graph.nodes.append(b)
    print(f"{graph.nodes.get_length()};")
    graph.destroy()
}
""", b"0;2;0;3;0;detached;3;213"),
    ("library-array-counted-cleanup", """
package main
alias std.relations as relations
class Graph { pub func Graph(self) {} }
value class Node {
    value:i32
    pub func Node(self, value:i32) { self.value = value }
    final func finish(self) { print(f"{self.value}") }
}
relation relations.ArrayList<Graph:nodes, Node:graph> refs
func fill(graph:Graph) {
    let a = Node(1)
    let b = Node(2)
    graph.nodes.append(a)
    graph.nodes.append(b)
}
func remove_first(graph:Graph) {
    let child = graph.nodes.get_at(0u64)
    graph.nodes.remove(child)
}
func main() {
    let graph = Graph()
    fill(graph)
    print("held;")
    remove_first(graph)
    print(f"removed;{graph.nodes.get_length()};{graph.nodes.get_at(0u64).graph.get_index()};")
    graph.destroy()
}
""", b"held;1removed;1;0;2"),
    ("library-double-positional", PREFIX + """
relation relations.DoublyLinkedList<Graph:nodes, Node:graph> owns
func main() {
    let graph = Graph()
    let a = Node(1)
    let b = Node(2)
    let c = Node(3)
    let d = Node(4)
    graph.nodes.insert_after(c, null)
    graph.nodes.insert_before(d, null)
    graph.nodes.prepend(a)
    graph.nodes.insert_before(b, c)
    print(f"{graph.nodes.get_count()};{graph.nodes.get_at(0).value}{graph.nodes.get_at(1).value}{graph.nodes.get_at(2).value}{graph.nodes.get_at(3).value};")
    var forward = graph.nodes.get_first()
    while forward != null {
        print(f"{forward!.value}")
        forward = forward!.graph.get_next()
    }
    print(";")
    var backward = graph.nodes.get_last()
    while backward != null {
        print(f"{backward!.value}")
        backward = backward!.graph.get_previous()
    }
    print(";")
    print(f"{d.graph.get_previous()!.value}{c.graph.get_previous()!.value}{b.graph.get_previous()!.value};")
    graph.nodes.remove(b)
    graph.nodes.insert_after(b, c)
    graph.destroy()
}
""", b"4;1234;1234;4321;321;1324"),
    ("library-trailing-counted-child", PREFIX.replace("class Node", "value class Node") + """
relation relations.TailLinked<Graph:nodes, Node:graph> refs
func fill(graph:Graph) {
    let first = Node(1)
    let second = Node(2)
    graph.nodes.append(first)
    graph.nodes.insert_after(second, first)
}
func remove_last(graph:Graph) {
    let child = graph.nodes.get_last()!
    graph.nodes.remove(child)
}
func main() {
    let graph = Graph()
    fill(graph)
    print("held;")
    remove_last(graph)
    print("removed;")
    graph.destroy()
}
""", b"held;2removed;1"),
    ("library-finalizer-sees-membership", PREFIX.replace(
        'print(f"{self.value}")',
        'if self.graph.get_parent() != null { print("attached;") }'
    ) + """
relation relations.LinkedList<Graph:nodes, Node:graph> owns
func main() {
    let graph = Graph()
    graph.nodes.prepend(Node(1))
    graph.destroy()
}
""", b"attached;"),
    ("library-tail-linked-edits", PREFIX + """
relation relations.TailLinked<Graph:nodes, Node:graph> owns
func main() {
    let graph = Graph()
    let first = Node(1)
    let middle = Node(2)
    let last = Node(3)
    graph.nodes.append(first)
    graph.nodes.insert_after(last, first)
    graph.nodes.insert_after(middle, first)
    print(f"{graph.nodes.get_first()!.value}{first.graph.get_next()!.value}{graph.nodes.get_last()!.value};")
    graph.nodes.remove(last)
    print(f"{graph.nodes.get_last()!.value};")
    graph.nodes.remove(first)
    graph.nodes.remove(middle)
    if graph.nodes.get_first() == null { print("empty;") }
    if graph.nodes.get_last() == null { print("empty;") }
    graph.nodes.prepend(last)
    print(f"{graph.nodes.get_last()!.value};")
    graph.nodes.append(first)
    graph.nodes.append(middle)
    graph.destroy()
}
""", b"123;2;empty;empty;3;312"),
    ("library-linked-list-edits", PREFIX + """
relation relations.LinkedList<Graph:nodes, Node:graph> owns
func main() {
    let graph = Graph()
    let first = Node(1)
    let middle = Node(2)
    let last = Node(3)
    graph.nodes.insert_after(last, null)
    graph.nodes.prepend(first)
    graph.nodes.insert_after(middle, first)
    print(f"{graph.nodes.get_first()!.value}{first.graph.get_next()!.value}{middle.graph.get_next()!.value};")
    graph.nodes.remove(middle)
    if middle.graph.get_parent() == null { print("detached;") }
    graph.nodes.remove(last)
    if first.graph.get_next() == null { print("tail;") }
    graph.nodes.prepend(last)
    graph.nodes.prepend(middle)
    graph.destroy()
}
""", b"123;detached;tail;231"),
    ("library-one-to-one-owning", PREFIX + """
relation relations.OneToOne<Graph:member, Node:owner> owns
func main() {
    let graph = Graph()
    let node = Node(5)
    graph.member.insert(node)
    print(f"{graph.member.get_child()!.value};")
    graph.destroy()
}
""", b"5;5"),
    ("library-one-to-one-child-detach", PREFIX + """
relation relations.OneToOne<Graph:member, Node:owner> refs
func main() {
    let graph = Graph()
    let first = Node(6)
    graph.member.insert(first)
    first.destroy()
    if graph.member.get_child() == null { print("empty;") }
    let second = Node(7)
    graph.member.insert(second)
    graph.destroy()
    if second.owner.get_parent() == null { print("detached;") }
    second.destroy()
}
""", b"6empty;detached;7"),
    ("library-list-owning", PREFIX + """
relation relations.DoublyLinkedList<Graph:nodes, Node:graph> owns
func main() {
    let graph = Graph()
    let first = Node(1)
    let second = Node(2)
    graph.nodes.append(first)
    graph.nodes.append(second)
    print(f"{graph.nodes.get_first()!.value}{graph.nodes.get_last()!.value};")
    graph.destroy()
}
""", b"12;12"),
    ("library-list-nonowning", PREFIX + """
relation relations.DoublyLinkedList<Graph:nodes, Node:graph> refs
func main() {
    let graph = Graph()
    let node = Node(3)
    graph.nodes.append(node)
    graph.destroy()
    if node.graph.get_parent() == null { print("detached;") }
    node.destroy()
}
""", b"detached;3"),
    ("library-list-independent-labels", PREFIX + """
relation relations.DoublyLinkedList<Graph:nodes, Node:graph> refs
relation relations.DoublyLinkedList<Graph:selected, Node:selection> refs
func main() {
    let graph = Graph()
    let node = Node(4)
    graph.nodes.append(node)
    graph.selected.append(node)
    graph.nodes.remove(node)
    if node.graph.get_parent() == null { print("removed;") }
    if node.selection.get_parent() != null { print("selected;") }
    node.destroy()
    if graph.selected.get_first() == null { print("empty;") }
    graph.destroy()
}
""", b"removed;selected;4empty;"),
]

NEGATIVE_CASES = [
    ("relationship-array-replacement", """
class Graph { pub func Graph(self) {} }
class Node { pub func Node(self) {} }
interface Links<parent P, child C> {
    class P {
        slots:[C?]
        func replace(self) { self.slots = [] }
    }
    class C { parent:P? }
}
relation Links<Graph, Node> refs
func main() {}
""", "LYC308"),
    ("relationship-array-unrelated-handle", """
value class Other { pub func Other(self) {} }
class Graph {}
class Node {}
interface Links<parent P, child C> {
    class P { slots:[Other?] }
    class C { parent:P? }
}
relation Links<Graph, Node> refs
func main() {}
""", "LYC306"),
    ("relationship-array-nested-handle", """
class Graph {}
class Node {}
interface Links<parent P, child C> {
    class P { slots:[[C?]] }
    class C { parent:P? }
}
relation Links<Graph, Node> refs
func main() {}
""", "LYC306"),
    ("relationship-child-must-be-second", """
class Graph {}
class Node {}
interface Invalid<parent P, child C> {
    class P {
        add func insert(self, index:u32, child:C) { prepare {} }
    }
}
relation Invalid<Graph, Node> owns
func main() {}
""", "LYC304"),
]

# Managed buffers must never enter ordinary array alias/value contracts.
# The first case reproduces a formerly admitted whole-buffer replacement.
for name, statement in [
    ("implicit-alias", "let alias = self.slots; alias = []"),
    ("explicit-reference", "let alias = ref self.slots"),
    ("copy", "let snapshot = copy self.slots"),
    ("argument", "self.consume(self.slots)"),
    ("grouped-alias", "let alias = (self.slots)"),
]:
    source = """class Graph { pub func Graph(self) {} }
value class Node { pub func Node(self) {} }
interface Links<parent P, child C> {
    class P {
        slots:[C?]
        func consume(self, values:[C?]) {}
        func misuse(self) { STATEMENT }
    }
    class C { parent:P? }
}
relation Links<Graph, Node> refs
func main() {}
""".replace("STATEMENT", statement)
    NEGATIVE_CASES.append(("relationship-buffer-" + name, source, "LYC308"))

if __name__ == "__main__":
    sys.exit(main(CASES, NEGATIVE_CASES, "library relationships"))
