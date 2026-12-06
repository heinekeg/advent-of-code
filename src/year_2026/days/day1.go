package days

import (
	"fmt"
	"math"
	"strings"
)

type Pair struct {
	Value int
	Count int
}

func implaceValue(arr *[]Pair, val Pair, comp func(a Pair, b Pair) bool) {
	for i, value := range *arr {
		if comp(val, value) == true {
			(*arr)[i] = val
			implaceValue(arr, value, comp)
			return
		}
	}
}

// Replace the TODO bodies. Delete helpers you do not need.
func day1Part1(input string) int {
	reader := strings.NewReader(input)
	freq := make(map[int]int)

	for {
		var value int
		if _, err := fmt.Fscanf(reader, "%d\n", &value); err != nil {
			break
		}
		count, ok := freq[value]
		if !ok {
			count = 0
		}
		freq[value] = count + 1
	}

	arr := make([]Pair, 3, 3)

	for value, count := range freq {
		implaceValue(&arr, Pair{Value: value, Count: count}, func(a Pair, b Pair) bool {
			if a.Count > b.Count {
				return true
			}
			return false
		})
	}

	mul := 1
	for _, val := range arr {
		mul *= val.Value
	}

	return mul
}

func day1Part2(input string) int {
	reader := strings.NewReader(input)
	freq := make(map[int]int)

	for {
		var value int
		if _, err := fmt.Fscanf(reader, "%d\n", &value); err != nil {
			break
		}
		count, ok := freq[value]
		if !ok {
			count = 0
		}
		freq[value] = count + 1
	}

	arr := make([]Pair, 3, 3)
	for i := range arr {
		arr[i] = Pair{Value: 1, Count: int(math.Inf(1))}
	}

	for value, count := range freq {
		implaceValue(&arr, Pair{Value: value, Count: count}, func(a Pair, b Pair) bool {
			if a.Count < b.Count {
				return true
			}
			return false
		})
	}

	mul := 1
	for _, val := range arr {
		mul *= val.Value
	}

	return mul
}

func Day1() {
	input := ReadInputFile(1)
	fmt.Println("Part 1:", day1Part1(input))
	fmt.Println("Part 2:", day1Part2(input))
}
