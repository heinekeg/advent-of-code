use std::collections::VecDeque;

#[path = "../../input_reader.rs"]
mod input_reader;

fn part1(input: &str) {
    let mut group = VecDeque::new();
    let line: &str = input.lines().take(1).collect::<Vec<_>>().first().unwrap();
    let mut result = 0;
    let mut chars = line.chars();
    loop {
        let c = chars.next().unwrap();
        if result > 3 {
            group.pop_front();
        }
        group.push_back(c);
        result += 1;
        if group
            .iter()
            .fold(Vec::new(), |mut acc: Vec<_>, c| {
                if acc.iter().find(|&&x| x == c).is_some() {
                    acc
                } else {
                    acc.push(c);
                    acc
                }
            })
            .iter()
            .count()
            == 4
        {
            break;
        }
    }
    println!("Part 1: {:?}", result);
}

fn part2(input: &str) {
    let mut group = VecDeque::new();
    let line: &str = input.lines().take(1).collect::<Vec<_>>().first().unwrap();
    let mut result = 0;
    let mut chars = line.chars();
    loop {
        let c = chars.next().unwrap();
        if result > 13 {
            group.pop_front();
        }
        group.push_back(c);
        result += 1;
        if group
            .iter()
            .fold(Vec::new(), |mut acc: Vec<_>, c| {
                if acc.iter().find(|&&x| x == c).is_some() {
                    acc
                } else {
                    acc.push(c);
                    acc
                }
            })
            .iter()
            .count()
            == 14
        {
            break;
        }
    }
    println!("Part 2: {:?}", result);
}

pub fn run() {
    let input = input_reader::read_input_file(2022, 6);
    part1(&input);
    part2(&input);
}
