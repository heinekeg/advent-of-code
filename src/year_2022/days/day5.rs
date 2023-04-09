use std::collections::VecDeque;

#[derive(Clone)]
struct Command {
    crates: u8,
    from: usize,
    to: usize,
}

#[path = "../../input_reader.rs"]
mod input_reader;

fn part1(stacks: &mut Vec<VecDeque<char>>, commands: Vec<Command>) {
    for command in commands.iter() {
        for _ in 0..command.crates {
            let c = stacks[command.from].pop_back().unwrap();
            stacks[command.to].push_back(c);
        }
    }
    let mut solution = "".to_owned();
    for stack in stacks {
        solution.push(*stack.back().unwrap());
    }
    println!("Part 1: {}", solution);
}

fn part2(stacks: &mut Vec<VecDeque<char>>, commands: Vec<Command>) {
    for command in commands.iter() {
        let mut temp = Vec::<char>::new();
        for _ in 0..command.crates {
            let c = stacks[command.from].pop_back().unwrap();
            temp.push(c);
        }
        temp.reverse();
        for c in temp {
            stacks[command.to].push_back(c)
        }
    }
    let mut solution = "".to_owned();
    for stack in stacks {
        solution.push(*stack.back().unwrap());
    }
    println!("Part 2: {}", solution);
}

pub fn run() {
    let input = input_reader::read_input_file(2022, 5);
    let number_of_stacks = (input.lines().nth(0).unwrap().len() + 1) / 4;
    let mut stacks: Vec<VecDeque<char>> = Vec::with_capacity(number_of_stacks);
    for _ in 0..number_of_stacks {
        stacks.push(VecDeque::new());
    }
    let setup_iter = input
        .lines()
        .take_while(|line| (*line).contains("["))
        .map(|line| line.as_bytes())
        .map(|line| {
            let mut x: Vec<Option<char>> = Vec::new();
            for i in 0..number_of_stacks {
                let c = line[(i) * 4 + 1];
                let inter = match c {
                    b'A'..=b'Z' => Some(c as char),
                    _ => None,
                };
                x.push(inter);
            }
            return x;
        });
    for line in setup_iter {
        for (stack, stack_crate) in line.iter().enumerate() {
            match stack_crate {
                Some(x) => stacks[stack].push_front(*x),
                None => {},
            }
        }
    }
    let commands: Vec<_> = input
        .lines()
        .skip_while(|line| (*line).contains("[") || !(*line).starts_with("m"))
        .map(|line| {
            let split_command: Vec<&str> = line.split_whitespace().collect();
            let crates = split_command[1].parse().unwrap();
            let from = split_command[3].parse::<usize>().unwrap() - 1;
            let to = split_command[5].parse::<usize>().unwrap() - 1;
            return Command { crates, from, to };
        })
        .collect();
    part1(&mut stacks.clone(), commands.clone());
    part2(&mut stacks, commands);
}
