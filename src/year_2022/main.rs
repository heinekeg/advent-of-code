mod days;

// The package is the year, so the only argument is the day.
fn main() {
    let day = std::env::args()
        .nth(1)
        .expect("No day specified. Possible options are 1-25")
        .parse()
        .unwrap();

    days::run(day);
}
