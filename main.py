import random


def badQuickSort(Array, log):
    lengthOfArray = len(Array)
        #base case
    if lengthOfArray < 2:
        if lengthOfArray == 1:
            log.append({"type": "single", "item": Array[0]})
        return Array
    #now the program chooses a point to be the "pivot", and 2 buckets called left and right, Array will then be sorted between these two smaller buckets, depending on if it is larger or smaller than the pivot
    pivot = random.randint(0,lengthOfArray-1)
    left = []
    right = []
    pivotStore = Array[pivot]
    log.append({"type": "pivot", "items": Array[:], "pivot": pivotStore, "index": pivot})
    Array.pop(pivot)
    lengthOfArray -= 1
    #this function chooses which bucket each element of array will go into.
    for i in range(lengthOfArray):
        if Array[i] < pivotStore:
            left.append(Array[i])
            log.append({"type": "compare", "item": Array[i], "side": "left"})
        else:
            right.append(Array[i])
            log.append({"type": "compare", "item": Array[i], "side": "right"})
    log.append({"type": "split", "left": left[:], "pivot": pivotStore, "right": right[:]})
    #recursion with both buckets
    left = badQuickSort(left, log)
    right = badQuickSort(right, log)
    #after both recursions are done, everything in Array is sorted, so it just needs to be recombined
    return(left + [pivotStore] + right)