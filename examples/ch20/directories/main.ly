package main

func main() {
    let root: [u8] = "tree"
    let status = walk_directory(ref root, 32)
    if !(const ref status).is_ok() {
        println((const ref status).message())
    }
}
