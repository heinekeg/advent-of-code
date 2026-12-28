package days

import "fmt"

// Run dispatches to one day. Each day is a DayN func in dayN.go.
// Adding a day means one case here (see: aoc.py new prints the line).
func Run(day int) {
	switch day {
	case 1:
		Day1()
	case 2:
		Day2()
	case 3:
		Day3()
	default:
		fmt.Println("no solver for day", day)
	}
}
