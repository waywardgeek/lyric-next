func numbers() -> gen u32 {
    var index = 0u32
    while index < 3u32 {
        yield index
        index += 1u32
    }
}
func main() {
    var total = 0u32
    for number in numbers() { total += number }
    if total != 3u32 { print("bad total"); return }
    var words = ["ab", "cd"]
    for word in words {
        var copy = word
        copy[0u64] = 88u8
    }
    for ref word in words { word[0u64] = 90u8 }
    for word in words { print(word) }
}
