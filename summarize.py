"""Print validated per-series metrics without ranking providers."""
import argparse
import csv
import sys
from pathlib import Path
from statistics import median
from check_csv import read_csv, validate_rows


def metrics(row):
    successes = row["windows"].count("S")
    valid = successes + row["windows"].count("F")
    return (valid, valid >= 35, successes / valid if valid else None,
            median(row["times_ms"]) if successes else None,
            row["drops"] / successes if successes else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    try:
        rows = validate_rows(read_csv(parser.parse_args().file))
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
    out = csv.writer(sys.stdout, lineterminator="\n")
    keys = ("service", "network", "os", "start")
    out.writerow((*keys, "valid", "coverage_met", "success_ratio", "median_ms", "drop_ratio"))
    for row in rows:
        out.writerow((*(row[key] for key in keys), *metrics(row)))
