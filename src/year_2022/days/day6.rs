use itertools::Itertools;

#[path = "../../input_reader.rs"]
mod input_reader;

fn part1(input: &str) {
    let result: Vec<&str> = input.lines().collect();
    println!("Part1: {:?}", result);
}

fn part2(input: &str) {
    // let result = ;
    // println!("Part2: {}", result);
}

pub fn run() {
    let input = input_reader::read_input_file(2022, 6);
    part1(&input);
    part2(&input);
}
