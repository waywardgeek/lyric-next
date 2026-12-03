package main

func main() {
    let root: [u8] = "tree"
    let status = walk_directory(ref root, 32)
    if !status.is_ok() {
        println(status.message())
    }
}
