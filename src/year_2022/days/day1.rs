#[path = "../../input_reader.rs"]
mod input_reader;

fn part1(input: &String) {
    let elf: i32 = input
        .split("\n\n")
        .map(|x| {
            x.split("\n")
                .map(|x| x.parse::<i32>().unwrap())
                .sum::<i32>()
        })
        .max()
        .unwrap();

    println!("Part 1: {:?}", elf);
}

fn part2(input: &String) {
    let mut elfs: Vec<i32> = input
        .split("\n\n")
        .map(|x| {
            x.split("\n")
                .map(|x| x.parse::<i32>().unwrap())
                .sum::<i32>()
        })
        .collect();

    elfs.sort();

    let top_elfs: i32 = elfs.into_iter().rev().take(3).sum();

    println!("Part 2: {:?}", top_elfs);
}

pub fn run() {
    let input = input_reader::read_input_file(2022, 1);
    part1(&input);
    part2(&input);
}
