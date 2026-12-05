package main

import (
	"os"
	"strconv"

	"advent-of-code-2026/days"
)

// The module is the year, so the only argument is the day.
func main() {
	if len(os.Args) < 2 {
		panic("no day specified, possible options are 1-25")
	}
	day, err := strconv.Atoi(os.Args[1])
	if err != nil {
		panic(err)
	}
	days.Run(day)
}
