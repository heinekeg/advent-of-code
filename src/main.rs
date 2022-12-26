mod year_2022;
fn main() {
    let year = std::env::args()
        .nth(1)
        .expect("No year specified.")
        .parse()
        .unwrap();

    let day = std::env::args()
        .nth(2)
        .expect("No day specified. Possible options are 01-25")
        .parse()
        .unwrap();

    match year {
        2022 => year_2022::days::run(day),
        _ => println!("No year specified. Possible options are 2022"),
    }
}
