package std.relations

// Unordered grouped hash index of actual child identities. K must satisfy
// Hashable at the implementation site. C supplies public get_hash() -> u64
// and key_equals(key: K) -> bool, consistent with K's hash and equality.
// Keys remain stable while attached; there is no rename operation.
// Membership owns lifetime. Slot buffers only hold borrowed child links.
// Eight-slot triangular probing covers each power-of-two group count.
pub interface HashIndex<parent P, child C, K> {
    class P {
        slots: [C?]
        scratch: [C?]
        controls: [u8]
        length: u64

        func mix(self, hash: u64) -> u64 {
            let rotated = (hash << 27u64) | (hash >> 37u64)
            let product = (hash ^ rotated) !* 11400714819323198485u64
            return product ^ (product >> 33u64)
        }
        pub func get_length(self) -> u64 {
            return self.length
        }

        // Enumeration is unordered and scans capacity, not just live length.
        // Do not change membership, keys, or object lifetimes during a traversal.
        // Non-key child payloads may change; traversal allocates no snapshot.
        pub func get_first(self) -> C? {
            return self.find_from(0u64)
        }
        func find_from(self, index: u64) -> C? {
            var cursor = index
            while cursor < len(self.controls) {
                if self.controls[cursor] >= 128u8 {
                    return self.slots[cursor]
                }
                cursor = cursor + 1u64
            }
            return null
        }

        // Fingerprints are only a filter: equal hashes never establish identity.
        // Control bytes: zero is empty, one is deleted, high-bit tags occupied.
        func place(self, child: C) {
            let hash = self.mix(child.get_hash())
            let slot_count = len(self.controls)
            let group_count = slot_count / 8
            var group = (hash % slot_count) / 8
            var step: u64 = 0
            var visited: u64 = 0
            while visited < group_count {
                var offset: u64 = 0
                while offset < 8 {
                    let index = group * 8 + offset
                    if self.controls[index] < 128 {
                        self.slots[index] = child
                        self.controls[index] = ((hash >> 57) as u8) | 128
                        child.slot = index
                        return
                    }
                    offset = offset + 1
                }
                step = step + 1
                group = (group + step) % group_count
                visited = visited + 1
            }
            assert(false)
        }
        // Scratch holds borrowed handles, never additional memberships.
        // Clear every slot before shrinking; rehash preserves child identity.
        func grow(self) {
            let old_length = len(self.controls)
            self.scratch.resize(old_length)
            var index: u64 = 0
            while index < old_length {
                self.scratch[index] = self.slots[index]
                self.slots[index] = null
                index = index + 1
            }
            var new_length: u64 = 8
            if old_length != 0 {
                new_length = old_length * 2
            }
            self.slots.resize(new_length)
            self.controls.resize(new_length)
            index = 0
            while index < new_length {
                self.controls[index] = 0
                index = index + 1
            }
            index = 0
            while index < old_length {
                if self.scratch[index] != null {
                    let child = self.scratch[index]!
                    self.place(child)
                    self.scratch[index] = null
                }
                index = index + 1
            }
            self.scratch.resize(0)
        }
        pub func get(self, key: K) -> C? {
            let slot_count = len(self.controls)
            if slot_count == 0 {
                return null
            }
            let hash = self.mix(key.get_hash())
            let tag = ((hash >> 57) as u8) | 128
            let group_count = slot_count / 8
            var group = (hash % slot_count) / 8
            var step: u64 = 0
            var visited: u64 = 0
            while visited < group_count {
                var found_empty = false
                var offset: u64 = 0
                while offset < 8 {
                    let index = group * 8 + offset
                    let control = self.controls[index]
                    if control == 0 {
                        found_empty = true
                    }
                    if control == tag {
                        let child = self.slots[index]!
                        if child.key_equals(key) {
                            return child
                        }
                    }
                    offset = offset + 1
                }
                // Finish the group before stopping. Deleted slots do not
                // terminate lookup, and fingerprints never replace equality.
                if found_empty {
                    return null
                }
                step = step + 1
                group = (group + step) % group_count
                visited = visited + 1
            }
            return null
        }
        // The supplied key must equal the child's stable key. Duplicate
        // refusal changes neither endpoint; successful attachment changes both.
        pub func try_insert(self, child: C, key: K) -> bool {
            assert(child.parent == null)
            assert(child.key_equals(key))
            if self.get(key) != null {
                return false
            }
            if (self.length + 1u64) * 8u64 > len(self.slots) * 7u64 {
                self.grow()
            }
            self.attach(child)
            return true
        }
        add func attach(self, child: C) {
            prepare {
                assert(child.parent == null)
            }
            self.place(child)
            child.parent = self
            self.length = self.length + 1u64
        }
        pub remove func remove(self, child: C) {
            prepare {
                assert(child.parent == self)
                assert(self.slots[child.slot] == child)
            }
            let index = child.slot
            self.slots[index] = null
            self.controls[index] = 1u8
            child.parent = null
            child.slot = 0u64
            self.length = self.length - 1u64
        }
        partial owns destroy(self) {
            var index = 0u64
            while index < len(self.slots) {
                if self.controls[index] >= 128u8 {
                    self.slots[index]!.destroy()
                }
                index = index + 1u64
            }
        }
        partial refs destroy(self) {
            var index = 0u64
            while index < len(self.slots) {
                if self.controls[index] >= 128u8 {
                    self.remove(self.slots[index]!)
                }
                index = index + 1u64
            }
        }
    }
    class C {
        parent: P?
        slot: u64
        pub func get_parent(self) -> P? {
            return self.parent
        }
        // A detached child has no successor. While attached, resume after its
        // recorded slot; get_first/get_next together scan each slot at most once.
        // Any membership mutation invalidates an in-progress enumeration.
        pub func get_next(self) -> C? {
            if self.parent == null {
                return null
            }
            return self.parent!.find_from(self.slot + 1u64)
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
