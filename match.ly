func testAonnTaggedUnioins(a: u32 | string) {
  match a {
    number: u32 => { println("Got a u32") }
    text: string => { println(text) }
  }
}

func testTuppleMatching<T>(a: T) {
  matchtype<U> a {
    (U, U, U) => { println("Matched tupple") }
    [U] => { println("Matched array") }
    _ => { println("Default match") }
  }
}

func main() {
  testAonnTaggedUnioins(123u32)
  testAonnTaggedUnioins("Hello, World!")
  testTuppleMatching((1u32, 2u32, 3u32))
  testTuppleMatching([1u32, 2u32, 3u32])
  testTuppleMatching(123u32)
}
