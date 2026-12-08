#!/usr/bin/env python3
"""Retained Chapter 33 create-only execution/refusal checks.

Usage: python3 graders/ch33/create_only.py DOTNET LYRIC_DLL
Uses the public Chapter 10 runner: native O0/O2, exact stdout, empty stderr;
refusals require exit 1, empty stdout and the specified located diagnostic.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ch10'))
from tuples import main

CASES = [
    ('create-only-stored-handle', '''
create_only class Name {
    code:i32
    func Name(self, code:i32) { self.code=code }
}
class Holder {
    name:Name
    func Holder(self, name:Name) { self.name=name }
}
func main() {
    let name=Name(7)
    let holder=Holder(name)
    assert(holder.name==name)
    holder.destroy()
    assert(name.code==7)
    print("ok")
}
''', b'ok'),
    ('create-only-counted-field', '''
value class Item {
    func Item(self) {}
    final func finish(self) { print("drop") }
}
create_only class Root {
    item:Item
    func Root(self, item:Item) { self.item=item }
}
func main() {
    let root=Root(Item())
    root.item=Item()
    print("done")
}
''', b'dropdone'),
]
NEGATIVE = [
    ('create-only-destroy', '''create_only class Name { func Name(self) {} }
func main() { let name=Name(); name.destroy() }
''', 'LYC304'),
    ('create-only-finalizer', '''create_only class Name {
func Name(self) {}
final func finish(self) {}
}
func main() {}
''', 'LYC304'),
    ('create-only-ordinary-field', '''class Item { func Item(self) {} }
create_only class Root {
item:Item
func Root(self, item:Item) { self.item=item }
}
func main() {}
''', 'LYC304'),
]


CASES.extend([
    ('create-only-generic-aggregate-storage', """
create_only class Name<T> {
    code:T
    func Name(self, code:T) { self.code=copy code }
}
class Holder {
    names:[Name<i32>]
    func Holder(self, names:[Name<i32>]) { self.names=copy names }
}
func main() {
    let name=Name<i32>(7)
    let holder=Holder([name])
    assert(holder.names[0]==name)
    holder.destroy()
    assert(name.code==7)
    print("ok")
}
""", b'ok'),
    ('create-only-refs-parent-detaches', """
alias std.relations as relations
class Table { func Table(self) {} }
create_only class Name {
    code:i32
    func Name(self, table:Table, code:i32) {
        self.code=code
        table.item.insert(self)
    }
}
relation relations.OneToOne<Table:item, Name:table> refs
func main() {
    let table=Table()
    let name=Name(table,7)
    table.destroy()
    assert(name.table.get_parent()==null)
    assert(name.code==7)
    print("ok")
}
""", b'ok'),
    ('create-only-parent-ordinary-child-detaches', """
alias std.relations as relations
create_only class Table { func Table(self) {} }
class Item {
    func Item(self, table:Table) { table.item.insert(self) }
    final func finish(self) { print("drop") }
}
relation relations.OneToOne<Table:item, Item:table> owns
func main() {
    let table=Table()
    let item=Item(table)
    item.destroy()
    assert(table.item.get_child()==null)
    print("done")
}
""", b'dropdone'),
])
NEGATIVE.extend([
    ('create-only-owning-child', """
alias std.relations as relations
class Table { func Table(self) {} }
create_only class Name { func Name(self) {} }
relation relations.OneToOne<Table:item, Name:table> owns
func main() {}
""", 'LYC304'),
    ('create-only-mixed-policy', 'value create_only class Name {}\nfunc main() {}', 'LYC201'),
    ('create-only-contribution-policy', 'create_only class Name {}\nclass Name {}\nfunc main() {}', 'LYC302'),
    ('create-only-generic-destroy', """
create_only class Name<T> { value:T; func Name(self,value:T) { self.value=copy value } }
func main() { let name=Name<i32>(7); name.destroy() }
""", 'LYC304'),
    # Permanent identity does not stabilize movable SoA field backing.
    ('create-only-interior-borrow-growth', """
create_only class Name { code:i32; func Name(self,code:i32) { self.code=code } }
func main() {
    let name=Name(7)
    let code=ref name.code
    let next=Name(8)
    print(f"{code}")
}
""", 'LYC326'),
])

if __name__ == '__main__':
    raise SystemExit(main(CASES, NEGATIVE))
