use std::{collections::HashMap, error::Error};

#[path = "../../input_reader.rs"]
mod input_reader;

use core::result::Result::{Err, Ok};

fn populate_freq(input: &str, freq: &mut HashMap<char, u8>) {
    for char in input.chars() {
        freq.entry(char).or_insert(0);
        freq.insert(char, 1 + freq[&char]);
    }
}

fn part1(input: &str) {
    let result = input
        .split("\n")
        .map(|line| {
            let mut freq1 = HashMap::new();
            // let mut freq2 = HashMap::new();
            let (a, b) = line.split_at((line.len() - 1) / 2);
            populate_freq(a, &mut freq1);
            println!("{:?}", freq1);
        })
        .collect::<()>();
    println!("{:?}", result);
}

fn part2(input: &str) {}

pub fn run() {
    let input = input_reader::read_input_file(2022, 3);
    part1(&input);
    part2(&input);
}
