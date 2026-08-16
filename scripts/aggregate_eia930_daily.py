"""Aggregate the EIA-930 hourly bulk file down to daily totals.

Streams EBA.txt out of EBA.zip one series (JSON line) at a time and sums its
hourly values into daily totals, writing to disk in small batches. Memory use
stays bounded no matter how large the source file is, since the raw hourly
data for a line is discarded as soon as it's been folded into daily totals.

Run from a plain terminal (not the VS Code/Jupyter process), so a memory
spike here can't take the editor down with it:

    python3 scripts/aggregate_eia930_daily.py
"""
import csv
import json
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "data", "eia930", "EBA.zip")
DEST = os.path.join(ROOT, "data", "eia930", "EBA_daily.csv")
FLUSH_EVERY = 200_000  # (series_id, date, value) rows buffered before writing


def series_to_daily(series_id, freq, data):
    if freq != "H":  # skip "HL" rows; they're the same data in local time
        return
    daily = {}
    for ts, val in data:
        if val is None:
            continue
        date = ts[:8]  # "YYYYMMDDTHH" -> "YYYYMMDD"
        daily[date] = daily.get(date, 0.0) + float(val)
    for date, total in daily.items():
        yield series_id, date, total


def main():
    os.makedirs(os.path.dirname(DEST), exist_ok=True)
    with open(DEST, "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["series_id", "date", "value"])

        with zipfile.ZipFile(SOURCE) as z, z.open("EBA.txt") as f:
            buffer = []
            for i, line in enumerate(f):
                obj = json.loads(line)
                buffer.extend(series_to_daily(obj["series_id"], obj["f"], obj["data"]))
                if len(buffer) >= FLUSH_EVERY:
                    writer.writerows(buffer)
                    buffer = []
                if i % 500 == 0:
                    print(f"\r{i} series processed", end="", flush=True)
            if buffer:
                writer.writerows(buffer)

    print(f"\ndone -> {DEST}")


if __name__ == "__main__":
    main()