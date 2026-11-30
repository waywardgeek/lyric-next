func max<T>(a: T, b: T) -> T {
  if a > b {
    return a
  }
  return b
}

func main() {
  let a = 123u32
  let b = 124u32
  assert(max(a, b) == 123u32)
}
