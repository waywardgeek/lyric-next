package example.counter
import "common"

// The body module uses the declaration's package and imports its module.
func Counter.Counter(self) {
    self.value = 0i32;
}

func Counter.add(self, amount:i32) {
    self.value = self.value + amount;
}

func Counter.read(self) -> i32 {
    return self.value;
}
