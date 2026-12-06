package std.relations

// Dense membership buffer. Append preserves order; removal swaps in the last
// child, so indices are bookkeeping, not stable identities. Sorting is deferred.
pub interface ArrayList<parent P, child C> {
    class P {
        children:[C?]

        pub func get_length(self) -> u64 {
            return len(self.children)
        }
        pub func get_at(self, index:u64) -> C {
            return self.children[index]!
        }

        pub add func append(self, child:C) {
            prepare {
                assert(child.parent == null)
            }
            let index = len(self.children)
            self.children.resize(index + 1u64)
            self.children[index] = child
            child.parent = self
            child.index = index
        }

        pub remove func remove(self, child:C) {
            prepare {
                assert(child.parent == self)
                assert(child.index < len(self.children))
                assert(self.children[child.index] == child)
            }
            let index = child.index
            let last = len(self.children) - 1u64
            if index != last {
                let moved:C = self.children[last]!
                self.children[index] = moved
                moved.index = index
            }
            // Clear before shrinking: the relocated child remains a member and
            // must not be released as ordinary array-owned content.
            self.children[last] = null
            self.children.resize(last)
            child.parent = null
            child.index = 0u64
        }

        partial owns destroy(self) {
            while len(self.children) != 0u64 {
                // Finalizers see membership. Re-read after child destruction.
                self.children[len(self.children) - 1u64]!.destroy()
            }
        }
        partial refs destroy(self) {
            while len(self.children) != 0u64 {
                self.remove(self.children[len(self.children) - 1u64]!)
            }
        }
    }
    class C {
        parent:P?
        index:u64
        pub func get_parent(self) -> P? {
            return self.parent
        }
        // Zero when detached; parent, not index, determines attachment.
        pub func get_index(self) -> u64 {
            return self.index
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
