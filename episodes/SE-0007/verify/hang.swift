var n = 0
var i = 0
while i < 6 {
    n += 1
    if n > 100000 { print("stuck: i =", i, "after", n, "iterations"); break }
    if i % 2 == 0 { continue }
    print(i)
    i += 1
}
