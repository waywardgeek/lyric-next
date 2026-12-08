// A small ordinary-ownership example: the fleet owns ships through a list.
// There is no manual destructor and no reference-counted class.
alias std.relations as relations

class Fleet {
    rescued: u32

    func Fleet(self) {
        self.rescued = 0u32
    }
}

class Ship {
    name: [u8]
    fuel: u32
    completed: u32

    func Ship(self, fleet: Fleet, name: [u8], fuel: u32) {
        // Store independent bytes, not a borrow of the constructor argument.
        self.name = copy name
        self.fuel = fuel
        self.completed = 0u32
        fleet.ships.append(self)
    }

    func rescue(self, distance: u32, people: u32) -> bool {
        // Refusal must leave both the ship and fleet unchanged.
        let cost = distance * 2u32
        if self.fuel < cost {
            return false
        }

        let fleet = self.fleet.get_parent()!
        self.fuel = self.fuel - cost
        self.completed = self.completed + 1u32
        fleet.rescued = fleet.rescued + people
        println(f"{self.name}: rescued {people}; fuel={self.fuel}")
        return true
    }
}

relation relations.DoublyLinkedList<Fleet:ships, Ship:fleet> owns

func main() {
    let fleet = Fleet()
    let aurora = Ship(fleet, "Aurora", 20u32)
    let kepler = Ship(fleet, "Kepler", 12u32)

    let first_rescue = aurora.rescue(4u32, 8u32)
    assert(first_rescue)
    let distant_rescue = kepler.rescue(7u32, 99u32)
    assert(!distant_rescue)
    assert(kepler.fuel == 12u32)
    assert(kepler.completed == 0u32)
    assert(fleet.rescued == 8u32)
    println("Kepler: distant mission refused; state unchanged")
    let second_rescue = kepler.rescue(3u32, 5u32)
    assert(second_rescue)
    assert(fleet.rescued == 13u32)
    assert(aurora.completed == 1u32)
    assert(kepler.completed == 1u32)
    println(f"Fleet: {fleet.rescued} people safe")

    // Generated ownership teardown destroys ships and their name buffers.
    // Do not inspect aurora or kepler after this point.
    fleet.destroy()
}
