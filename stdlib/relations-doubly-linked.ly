// Intrusive relationship library: links belong to the participating objects.
// Endpoint labels give each instantiation independent storage and membership.
package std.relations

// Append/remove maintain both endpoints. The owns binding destroys members;
// refs detaches them. Child destruction always removes its own membership.
// Preparation validates before the relationship operation changes any links.
pub interface DoublyLinkedList<parent P, child C> {
    class P {
        first: C?
        last: C?

        // Observe navigation without granting callers direct link writes.
        pub func get_first(self) -> C? {
            return self.first
        }

        // Lookup and counting scan links; neither exposes writable storage.
        pub func get_count(self) -> u32 {
            var count:u32 = 0
            var child = self.first
            while child != null {
                count += 1
                child = child!.next
            }
            return count
        }

        pub func get_at(self, index:u32) -> C {
            var child = self.first
            var position:u32 = 0
            while position < index {
                assert(child != null)
                child = child!.next
                position += 1
            }
            assert(child != null)
            return child!
        }
        pub func get_last(self) -> C? {
            return self.last
        }

        pub add func append(self, child: C) {
            prepare {
                assert(child.parent == null)
            }
            child.parent = self
            child.previous = self.last
            child.next = null
            if self.last != null {
                self.last!.next = child
            } else {
                self.first = child
            }
            self.last = child
        }

        // Null positions select the corresponding end, without an adapter object.
        pub add func prepend(self, child:C) {
            prepare {
                assert(child.parent == null)
            }
            child.parent = self
            child.previous = null
            child.next = self.first
            if self.first != null {
                self.first!.previous = child
            }
            else {
                self.last = child
            }
            self.first = child
        }
        pub add func insert_after(self, child:C, previous:C?) {
            prepare {
                assert(child.parent == null)
                if previous != null {
                    assert(previous!.parent == self)
                }
            }
            var next:C? = self.first
            if previous != null {
                next = previous!.next
            }
            child.parent = self
            child.previous = previous
            child.next = next
            if previous != null {
                previous!.next = child
            }
            else {
                self.first = child
            }
            if next != null {
                next!.previous = child
            }
            else {
                self.last = child
            }
        }
        pub add func insert_before(self, child:C, next:C?) {
            prepare {
                assert(child.parent == null)
                if next != null {
                    assert(next!.parent == self)
                }
            }
            var previous:C? = self.last
            if next != null {
                previous = next!.previous
            }
            child.parent = self
            child.previous = previous
            child.next = next
            if previous != null {
                previous!.next = child
            }
            else {
                self.first = child
            }
            if next != null {
                next!.previous = child
            }
            else {
                self.last = child
            }
        }
        pub remove func remove(self, child: C) {
            prepare {
                assert(child.parent == self)
            }
            if child.previous != null {
                child.previous!.next = child.next
            } else {
                self.first = child.next
            }
            if child.next != null {
                child.next!.previous = child.previous
            } else {
                self.last = child.previous
            }
            child.parent = null
            child.previous = null
            child.next = null
        }

        partial owns destroy(self) {
            while self.first != null {
                self.first!.destroy()
            }
        }

        partial refs destroy(self) {
            while self.first != null {
                self.remove(self.first!)
            }
        }
    }
    class C {
        parent: P?
        previous: C?
        next: C?

        pub func get_parent(self) -> P? {
            return self.parent
        }
        pub func get_previous(self) -> C? {
            return self.previous
        }
        pub func get_next(self) -> C? {
            return self.next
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
