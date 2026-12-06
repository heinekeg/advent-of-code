mod days;

// The package is the year, so the only argument is the day.
fn main() {
    let day: u8 = std::env::args()
        .nth(1)
        .unwrap_or_else(|| {
            eprintln!("Usage: aoc-2022 <day>  (1-25)");
            std::process::exit(2);
        })
        .parse()
        .unwrap_or_else(|_| {
            eprintln!("Invalid day: expected 1-25");
            std::process::exit(2);
        });

    days::run(day);
}
