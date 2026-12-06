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
		fmt.Println(string(s))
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
	return 0
}

func Day2() {
	input := ReadInputFile(2)
	fmt.Println("Part 1:", day2Part1(input))
	fmt.Println("Part 2:", day2Part2(input))
}
