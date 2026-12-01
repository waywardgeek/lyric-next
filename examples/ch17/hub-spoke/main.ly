import "common"
alias example.counter as counter

// The caller depends on the contract, not the module implementing it.
func main() {
    let total = counter.Counter();
    total.add(3i32);
    total.add(4i32);
    if total.read() == 7i32 {
        print("seven\n");
    }
    total.destroy();
}
