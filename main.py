import random

def badQuickSort(Array):
    #base case
    lengthOfArray = len(Array)
    if lengthOfArray < 2:
        return Array
    pivot = random.randint(0,lengthOfArray-1)
    left = []
    right = []
    pivotStore = Array[pivot]
    Array.pop(pivot)
    lengthOfArray -= 1
    for i in range(lengthOfArray):
        if Array[i] < pivotStore:
            left.append(Array[i])
        else:
            right.append(Array[i])
    left = badQuickSort(left)
    right = badQuickSort(right)
    return(left + [pivotStore] + right)