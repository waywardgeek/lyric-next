func main() {
  let a = 1u64 << 100
  if a == 0 {
    println("a == 0")
  } else {
    println("a != 0")
  }
}
