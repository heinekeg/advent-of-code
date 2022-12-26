use itertools::Itertools;

#[path = "../../input_reader.rs"]
mod input_reader;

fn part1(input: &str) {
    let result = input
        .lines()
        .map(|line| line.as_bytes())
        .filter_map(|line| {
            let (a, b) = line.split_at(line.len() / 2);
            b.iter().find(|c| a.contains(*c)).map(|num| match num {
                b'a'..=b'z' => (num - b'a') as u16 + 1,
                _ => (num - b'A') as u16 + 1 + 26,
            })
        })
        .sum::<u16>();

    println!("Part1: {}", result);
}

fn part2(input: &str) {
    let result = input
        .lines()
        .map(|line| line.as_bytes())
        .tuples()
        .filter_map(|(sack1, sack2, sack3)| {
            sack1
                .iter()
                .find(|num| sack2.contains(num) && sack3.contains(num))
                .map(|common| match common {
                    b'a'..=b'z' => (common - b'a') as u16 + 1,
                    _ => (common - b'A') as u16 + 1 + 26,
                })
        })
        .sum::<u16>();

    println!("Part2: {}", result);
}

pub fn run() {
    let input = input_reader::read_input_file(2022, 3);
    part1(&input);
    part2(&input);
}
