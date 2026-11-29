for var i = 0; i < 3; i++ {
    print(i)
}
print("--")
for var i = 0; i < 6; i++ {
    if i % 2 == 0 { continue }
    print(i)
}
print("--")
for var i = 10, j = 20; i > 0 && j > 0; i -= 1, j -= 2 {
    if i % 2 == 0 { continue }
    print(i, j)
}
