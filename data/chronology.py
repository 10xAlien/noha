"""Optional ds007176 timing audit. Return aggregate checks only, never individual dates."""

import csv
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from itertools import combinations
from pathlib import PurePosixPath

from data import holdout, longterm


def scan_date(path: str) -> date | None:
    """Require both conditions to have acquisition times on a common calendar date."""
    rows = csv.DictReader(longterm.fetch(path).decode().splitlines(), delimiter="\t")
    dates = set()
    conditions = set()
    for row in rows:
        if not row.get("acq_time") or row["acq_time"] == "n/a":
            continue
        for condition in longterm.CONDITIONS:
            if f"_task-{condition}_" in row["filename"]:
                conditions.add(condition)
                dates.add(datetime.fromisoformat(row["acq_time"]).date())
    return dates.pop() if len(dates) == 1 and len(conditions) == 2 else None


def summary(visits: list[list[date | None]]) -> dict:
    result = {}
    for first, last in combinations(range(4), 2):
        gaps = [
            (row[last] - row[first]).days
            for row in visits
            if row[first] is not None and row[last] is not None
        ]
        result[f"{first + 1}_to_{last + 1}"] = {
            "available": len(gaps),
            "positive": sum(days > 0 for days in gaps),
            "minimum_days": min(gaps, default=None),
            "maximum_days": max(gaps, default=None),
        }
    complete = [row for row in visits if all(row)]
    return {
        "people": len(visits),
        "dated_visits": sum(day is not None for row in visits for day in row),
        "complete": len(complete),
        "strictly_ordered_and_complete": sum(
            len(set(row)) == 4 and row == sorted(row) for row in complete
        ),
        "ordinal_pairs": result,
    }


def audit(people: tuple[str, ...]) -> dict:
    paths = []
    for person in people:
        cohort = longterm if person in longterm.PEOPLE else holdout
        for ordinal in (1, 2, 3, 4):
            stem = PurePosixPath(cohort.path_for(person, ordinal, "OE")).parents[1]
            paths.append(str(stem / f"sub-{person}_{stem.name}_scans.tsv"))
    with ThreadPoolExecutor(max_workers=5) as pool:
        dates = list(pool.map(scan_date, paths))
    return summary([dates[i : i + 4] for i in range(0, len(dates), 4)])


if __name__ == "__main__":
    print(
        json.dumps(
            {"first": audit(longterm.PEOPLE), "reserved": audit(holdout.PEOPLE)}, indent=2
        )
    )
