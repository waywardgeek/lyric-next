func main() {
    let a = [1];
    let choose_a = true;

    let b = if choose_a { a } else { [2] };

    b[0] = 9;
    println(f"{a[0]}")
}
