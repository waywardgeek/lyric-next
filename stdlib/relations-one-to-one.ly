// A single intrusive membership, with storage at both endpoints.
package std.relations

pub interface OneToOne<parent P, child C> {
    class P {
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
