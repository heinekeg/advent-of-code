#[path = "../../input_reader.rs"]
mod input_reader;

#[derive(PartialEq, Eq, Clone)]
enum Choice {
    Rock = 1,
    Paper = 2,
    Scissors = 3,
}

enum FightResult {
    Win = 6,
    Loss = 0,
    Draw = 3,
}

impl Choice {
    fn wins(&self, other: &Self) -> FightResult {
        if self == other {
            return FightResult::Draw;
        }
        match &self {
            Choice::Rock => {
                if matches!(other, Choice::Scissors) {
                    FightResult::Win
                } else {
                    FightResult::Loss
                }
            }
            Choice::Paper => {
                if matches!(other, Choice::Rock) {
                    FightResult::Win
                } else {
                    FightResult::Loss
                }
            }
            Choice::Scissors => {
                if matches!(other, Choice::Paper) {
                    FightResult::Win
                } else {
                    FightResult::Loss
                }
            }
        }
    }

    pub fn find(other: &Self, result: &FightResult) -> Choice {
        match &result {
            FightResult::Win => {
                if matches!(other, Choice::Paper) {
                    Choice::Scissors
                } else if matches!(other, Choice::Rock) {
                    Choice::Paper
                } else {
                    Choice::Rock
                }
            }
            FightResult::Loss => {
                if matches!(other, Choice::Paper) {
                    Choice::Rock
                } else if matches!(other, Choice::Rock) {
                    Choice::Scissors
                } else {
                    Choice::Paper
                }
            }
            _ => (&other).to_owned().clone(),
        }
    }
}

fn part1(input: &str) {
    let fights = input.split("\n").map(|line| {
        let choices: Vec<&str> = line.split(" ").collect();
        let a = choices[0];
        let b = choices[1];
        let a = match a {
            "A" => Some(Choice::Rock),
            "B" => Some(Choice::Paper),
            "C" => Some(Choice::Scissors),
            _ => None,
        }
        .unwrap();
        let b = match b {
            "X" => Some(Choice::Rock),
            "Y" => Some(Choice::Paper),
            "Z" => Some(Choice::Scissors),
            _ => None,
        }
        .unwrap();
        return (b.wins(&a), b);
    });
    let results = fights.map(|fight| -> i32 { return fight.0 as i32 + fight.1 as i32 });
    let total = results.sum::<i32>();
    println!("Part 1: {}", total);
}

fn part2(input: &str) {
    let total: i32 = input
        .split("\n")
        .map(|line| {
            let choices: Vec<&str> = line.split(" ").collect();
            let a = choices[0];
            let b = choices[1];
            let a = match a {
                "A" => Some(Choice::Rock),
                "B" => Some(Choice::Paper),
                "C" => Some(Choice::Scissors),
                _ => None,
            }
            .unwrap();
            let b = match b {
                "X" => FightResult::Loss,
                "Y" => FightResult::Draw,
                _ => FightResult::Win,
            };
            return (Choice::find(&a, &b), b);
        })
        .map(|fight| -> i32 { return fight.0 as i32 + fight.1 as i32 })
        .sum();
    println!("Part 2: {}", total);
}

pub fn run() {
    let input: String = input_reader::read_input_file(2022, 2);
    part1(&input);
    part2(&input);
}
