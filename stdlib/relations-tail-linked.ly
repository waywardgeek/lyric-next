// A singly linked maintained relationship with constant-time append. Callers navigate
// through getters and change membership only through the designated operations.
package std.relations

pub interface TailLinked<parent P, child C> {
    class P {
        first:C?
        last:C?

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

        pub add func prepend(self, child:C) {
            prepare {
                assert(child.parent == null)
            }
            child.parent = self
            child.next = self.first
            self.first = child
            if self.last == null {
                self.last = child
            }
        }

        pub add func append(self, child:C) {
            prepare {
                assert(child.parent == null)
            }
            child.parent = self
            child.next = null
            if self.last == null {
                self.first = child
            } else {
                self.last!.next = child
            }
            self.last = child
        }

        // A null predecessor means insertion at the head, as in Rune.
        pub add func insert_after(self, child:C, previous:C?) {
            prepare {
                assert(child.parent == null)
                if previous != null {
                    assert(previous!.parent == self)
                }
            }
            child.parent = self
            if previous == null {
                child.next = self.first
                self.first = child
                if self.last == null {
                    self.last = child
                }
            } else {
                child.next = previous!.next
                previous!.next = child
                if self.last == previous {
                    self.last = child
                }
            }
        }

        pub remove func remove(self, child:C) {
            prepare {
                assert(child.parent == self)
            }
            // Membership guarantees that this scan reaches child. Unlike a
            // doubly linked list, predecessor discovery is linear.
            if self.first == child {
                self.first = child.next
                if self.last == child {
                    self.last = null
                }
            } else {
                var previous = self.first
                while previous!.next != child {
                    previous = previous!.next
                }
                previous!.next = child.next
                if self.last == child {
                    self.last = previous
                }
            }
            child.parent = null
            child.next = null
        }

        partial owns destroy(self) {
            // Keep membership visible to the child's finalizer; its teardown
            // detaches it. Re-read the head after user cleanup has run.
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
        parent:P?
        next:C?

        pub func get_parent(self) -> P? {
            return self.parent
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
