func main() {
    let bytes:[u8] = [65u8, 0u8, 255u8]
    match std.io.write_once(1, ref bytes) {
        Ok(count) => { assert(count == 3) }
        Err(error) => { assert(false) }
    }
    let empty:[u8] = []
    match std.io.write_once(-1, ref empty) {
        Ok(count) => { assert(false) }
        Err(error) => { match (const ref error).code() {
            InvalidArgument => { }
            _ => { assert(false) }
        } }
    }
}
