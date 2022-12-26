use itertools::Itertools;
use std::ops::RangeInclusive;
#[path = "../../input_reader.rs"]
mod input_reader;

fn solver(input: &str, cond: fn(RangeInclusive<u32>, RangeInclusive<u32>) -> bool) -> u32 {
    input
        .lines()
        .filter_map(|line| {
            let (a, b) = line
                .split(",")
                .map(|interval| {
                    let (a, b) = interval.split("-").collect_tuple().unwrap();
                    RangeInclusive::new(a.parse().unwrap(), b.parse::<u32>().unwrap())
                })
                .collect_tuple()
                .unwrap();
            if cond(a, b) {
                return Some(1);
            }
            return None;
        })
        .sum()
}

fn part1(input: &str) {
    let result: u32 = solver(
        input,
        |mut a: RangeInclusive<u32>, mut b: RangeInclusive<u32>| {
            b.all(|x| a.contains(&x)) || a.all(|x| b.contains(&x))
        },
    );
    println!("Part1: {:?}", result);
}

fn part2(input: &str) {
    let result: u32 = solver(
        input,
        |mut a: RangeInclusive<u32>, mut b: RangeInclusive<u32>| {
            b.any(|x| a.contains(&x)) || a.any(|x| b.contains(&x))
        },
    );
    println!("Part2: {:?}", result);
}

pub fn run() {
    let input = input_reader::read_input_file(2022, 4);
    part1(&input);
    part2(&input);
}
