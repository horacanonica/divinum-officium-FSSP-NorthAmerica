"""Compare the live Ordo of today's fork with a proposed sync."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / "fssp" / "migration-snapshot"
spec = importlib.util.spec_from_file_location("capture", SNAPSHOT / "capture.py")
capture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(capture)


def compare(case):
    version, year = case
    params = {"version": version, "kyear": year, "kmonth": 14, "compare": 0}
    before, after = [
        capture.parse_ordo(capture.fetch(port, "/cgi-bin/horas/kalendar.pl", params))
        for port in (8080, 8081)
    ]
    days = (dt.date(year + 1, 1, 1) - dt.date(year, 1, 1)).days
    if len(before) != days or len(after) != days:
        raise ValueError(f"{version}, {year}: expected {days} days, got {len(before)} and {len(after)}")
    if [r["date"] for r in before] != [r["date"] for r in after]:
        raise ValueError(f"{version}, {year}: mismatched date sequences")
    return [(a, b) for a, b in zip(before, after) if a != b]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shard", type=int, choices=range(4), required=True)
    args = parser.parse_args()
    year = dt.datetime.now(dt.timezone.utc).year
    versions = json.loads((SNAPSHOT / "manifest.json").read_text(encoding="utf-8"))["versions"]
    cases = [(v, y) for v in versions[args.shard::4] for y in (year, year + 1)]
    differences = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for (version, y), changes in zip(cases, pool.map(compare, cases)):
            if changes:
                print(version, y, len(changes), "changed days", flush=True)
            for before, after in changes:
                print(json.dumps({"version": version, "year": y, "before": before, "after": after}, ensure_ascii=False))
            differences += len(changes)
    print(f"Compared {len(cases)} calendar-years. Changed Ordo rows: {differences}.")
    sys.exit(bool(differences))


if __name__ == "__main__":
    main()
