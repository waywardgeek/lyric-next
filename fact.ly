func fact<T>(n: T) -> T {
  if n == 0 {
    return 1
  }
  return n * fact(n - 1)
}

func main() {
  assert(fact(5u32) == 120u32)
  assert(fact(20u64) == 2432902008176640000u64)
}
