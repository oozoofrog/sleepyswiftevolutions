// The 2015 gist quoted in SE-0007, with println (Swift 1.x) changed to print (Swift 2).
var array = [10,20,30,40,50]
for(var i=0 ; i < array.count ;i++){
    print("array[i] \(array[i])")
}
print("--")
for value in array {
    print("array[i] \(value)")
}
