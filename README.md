# BikeLedger

A small, local maintenance log for bicycles. BikeLedger keeps each bicycle's odometer reading and service history in SQLite, then reports work that has reached its distance or calendar interval.

![Maintenance workflow](assets/flow.svg)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white) ![SQLite](https://img.shields.io/badge/Storage-SQLite-003B57?logo=sqlite&logoColor=white) ![License](https://img.shields.io/badge/License-MIT-green)

## Features
- Register multiple bicycles and keep a separate odometer for each.
- Record completed maintenance and its next distance and/or day interval.
- Reject negative readings, unknown bicycle IDs and backwards odometer updates.
- Report due work in readable text or JSON.
- Keep data in a local SQLite file; no account, network or third-party package is required.

Intervals are user-configured reminders, not a replacement for the bicycle or component manufacturer's maintenance guidance.

## Requirements
Python 3.10 or newer. The application uses only the standard library.

## Quick start
```bash
git clone https://github.com/ERROR404DTIR/bikeledger.git
cd bikeledger
python3 main.py add-bike "Commuter" --odometer 1200
python3 main.py record 1 "Chain service" --km 1200 --every-km 500 --every-days 90
python3 main.py set-odometer 1 1680
python3 main.py due
python3 main.py due --json
```

The default database is `bikeledger.db` in the current directory. Place `--db /path/to/file.db` before the subcommand to use another database.

## Commands
| Command | Purpose |
|---|---|
| `add-bike NAME --odometer KM` | Register a bicycle |
| `set-odometer ID KM` | Update its distance reading |
| `record ID SERVICE --km KM --every-km N --every-days N` | Log service and the next interval |
| `list` | List bicycles |
| `due [--today YYYY-MM-DD] [--json]` | Report due maintenance |

At least one of `--every-km` or `--every-days` is required for a service record. The `--today` override makes date calculations reproducible.

## Data
BikeLedger does not connect to a bicycle or upload records. Back up the SQLite file like any other local data. The odometer cannot be decreased accidentally; use a separate record if a reading device has been replaced.

## Tests
```bash
python3 -m unittest discover -s tests -v
```

The tests cover registration, distance and calendar intervals, and invalid input.

## Layout
```text
main.py
tests/test_main.py
assets/flow.svg
.github/workflows/test.yml
```

## Contributing
Open an issue with a reproducible example. Run the tests before submitting a pull request.

## License
MIT. See [LICENSE](LICENSE).
