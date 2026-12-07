func show_file()->Status {
    let path = "sample.dat"
    let file = std.io.open_file(ref path)?
    var bytes:[u8] = [0u8, 0u8, 0u8, 0u8, 0u8, 0u8]
    let count = file.read(ref bytes)?
    // This walkthrough creates exactly six bytes. General callers handle short reads.
    assert(count == 6)
    print(bytes)
    return file.close()
}

func main() {
    let status = show_file()
    assert((const ref status).is_ok())
}
