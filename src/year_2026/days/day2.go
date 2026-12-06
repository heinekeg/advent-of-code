package days

import (
	"fmt"
	"strings"
)

var pattern = "roygbv" //roygbvroygvb

// Replace the TODO bodies. Delete helpers you do not need.
func day2Part1(input string) int {
	total := 0
	lastPosition := 0
	for i := 0; i < len(input); i++ {
		s := input[i]
		if s == '\n' {
			break
		}
		index := strings.Index(pattern, string(s))
		if index <= lastPosition {
			total += len(pattern) + (index - lastPosition)
		} else {
			total += index - lastPosition
		}
		lastPosition = index
	}
	return total
}

func day2Part2(input string) int {
	freq := make(map[byte]int)

	for i := 0; i < len(input); i++ {
		s := input[i]
		if s == '\n' {
			break
		}
		freq[s]++
	}
	total := 0
	conditionToCheck := 0
	for i := 0; i >= conditionToCheck; i-- {
		val, ok := freq[pattern[i]]
		if !ok {
			continue
		}
		if i != 0 {
			val -= 1
		}
		total += (val) * len(pattern)
		delete(freq, pattern[i])
		for j := i - 1; j != i; j-- {
			if j < 0 {
				j = len(pattern)
				continue
			}
			_, ok := freq[pattern[j]]
			if ok {
				if j < i {
					total += len(pattern) + (j - i)
				} else {
					total += j - i
				}
				break
			}
		}
		if i == 0 {
			conditionToCheck = 1
			i = len(pattern)
		}
	}

	return total
}

// roygbvroygbv
func Day2() {
	input := ReadInputFile(2)
	fmt.Println("Part 1:", day2Part1(input))
	fmt.Println("Part 2:", day2Part2(input))
}
