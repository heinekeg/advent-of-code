package days

import (
	"fmt"
	"strings"
)

func day3Part1(input string) int {
	/*
	* read all the # in a matrix and starting from top-left look for directions in which to form a square.
	* first extend a side to the right, then check if bottom-left vertex is present, then the bottom-right.
	* do this for all lines top to bottom, left to right.
	* we don't need to check upwards since we already covered that area
	 */
	lines := strings.Split(strings.TrimSpace(input), "\n")
	rows := len(lines)
	columns := len(lines[0])
	count := 0
	for row := range rows - 1 {
		line := lines[row]

		for column := range columns - 1 {
			if line[column] != '#' {
				continue
			}

			maxSide := rows - 1 - row
			if right := columns - 1 - column; right < maxSide {
				maxSide = right
			}

			for side := 1; side <= maxSide; side++ {
				bottomRow := row + side
				rightColumn := column + side
				if lines[bottomRow][column] == '#' && line[rightColumn] == '#' && lines[bottomRow][rightColumn] == '#' {
					count += 1
				}
			}
		}
	}

	return count
}

func day3Part2(input string) int {
	lines := strings.Split(strings.TrimSpace(input), "\n")
	rows := len(lines)
	columns := len(lines[0])
	count := 0

	for row := range rows {
		maxDown := rows - 1 - row
		for column := range columns {
			if lines[row][column] != '#' {
				continue
			}
			maxRight := columns - 1 - column

			for down := 0; down <= column && down <= maxDown; down++ {
				for right := 1; right <= maxRight && down+right <= maxDown; right++ {
					rightRow := row + down
					rightColumn := column + right
					leftRow := row + right
					leftColumn := column - down
					bottomRow := row + down + right
					bottomColumn := column + right - down

					if lines[rightRow][rightColumn] == '#' && lines[leftRow][leftColumn] == '#' && lines[bottomRow][bottomColumn] == '#' {
						count++
					}
				}
			}
		}
	}

	return count
}

func Day3() {
	input := ReadInputFile(3)
	fmt.Println("Part 1:", day3Part1(input))
	fmt.Println("Part 2:", day3Part2(input))
}
