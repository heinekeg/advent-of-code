package days

import (
	"fmt"
	"os"
)

// The harness runs the module with cwd = this year's dir, so the data
// files live at days/dayN.data relative to the current directory.
func ReadInputFile(day int) string {
	b, err := os.ReadFile(fmt.Sprintf("days/day%d.data", day))
	if err != nil {
		panic(err)
	}
	return string(b)
}

func ReadPuzzle(day int) string {
	b, err := os.ReadFile(fmt.Sprintf("days/day%d.puzzle", day))
	if err != nil {
		panic(err)
	}
	return string(b)
}
