// Run with the owned-file API; see ../files/README.md for disposable setup.
func save_file()->Status {
    let path = "written.dat"
    let file = std.io.create_file(ref path)?
    let bytes:[u8] = [65u8, 0u8, 255u8, 66u8, 67u8]
    let progress = file.write_all(ref bytes)
    // WriteProgress is an ordinary value, not a compiler-enforced Result.
    // Check its status before treating the reported prefix as complete.
    if !(const ref progress.status).is_ok() {
        // A recovery-oriented caller would retain progress.written as well.
        return progress.status
    }
    assert(progress.written == len(bytes))
    return file.close()
}

func main() {
    let status = save_file()
    assert((const ref status).is_ok())
    println("wrote binary file")
}
