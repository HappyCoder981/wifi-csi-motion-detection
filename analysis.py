"""Reproduce the walk/stop experiment with Python 3.9+ and the standard library."""
from collections import defaultdict
import csv
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parent / "data" / "frame_changes.csv"
DURATION = 85
START = 25


def read_runs(path=DATA):
    """Read one row per frame. A blank change means that no pair was used."""
    runs = defaultdict(list)
    with path.open(encoding="ascii", newline="") as stream:
        for row in csv.DictReader(stream):
            run = runs[row["run"]]
            t = float(row["elapsed_s"])
            value = float(row["change"]) if row["change"] else None
            if not 0 <= t < DURATION or (run and t < run[-1][0]):
                raise ValueError(f"Invalid or out-of-order time {t}")
            if value is not None and (not isfinite(value) or value < 0):
                raise ValueError(f"Invalid distance at {t}")
            run.append((t, value))
    return dict(runs)


def score_seconds(frames):
    """Use the later frame's time to assign a pair to a one-second bin."""
    counts = [0] * DURATION
    values = [[] for _ in counts]
    for time, change in frames:
        i = int(time)
        counts[i] += 1
        if change is not None:
            values[i].append(change)
    return [
        round(median(group), 4) if n >= 3 and len(group) >= 2 else None
        for n, group in zip(counts, values)
    ]


def calibrate(scores):
    baseline = [s for s in scores[5:START] if s is not None]
    if len(baseline) < 16:
        raise ValueError("Too few calibration scores")
    center = median(baseline)
    mad = median(abs(x - center) for x in baseline)
    if mad <= 0:
        raise ValueError("No dispersion in calibration scores")
    return center, mad, round(center + 3 * 1.4826 * mad, 4)


@dataclass(frozen=True)
class Event:
    first_high: int
    trigger: int
    high_end: int


def events(scores, threshold):
    """Return the first high bin, decision time and exclusive end of each run."""
    first = None
    # A final empty bin closes a run that reaches the end of the recording.
    for i in range(START, len(scores) + 1):
        value = scores[i] if i < len(scores) else None
        if value is not None and value > threshold:
            if first is None:
                first = i
        elif first is not None:
            if i - first >= 3:
                yield Event(first, first + 3, i)
            first = None


def counts(scores, threshold, skip=0):
    """Count high and valid seconds, first for walk cues, then for stop cues."""
    if not 0 <= skip < 10:
        raise ValueError("skip must be between 0 and 9")
    result = []
    for offset in (0, 10):
        valid = [
            v
            for start in range(START + offset, DURATION, 20)
            for v in scores[start + skip:start + 10]
            if v is not None
        ]
        result.append((sum(v > threshold for v in valid), len(valid)))
    return tuple(result)


def main():
    runs = read_runs()
    scores = {name: score_seconds(rows) for name, rows in runs.items()}
    limits = {}
    print("Run   Frames   Pairs    Median       MAD     Threshold")
    for name, frames in sorted(runs.items()):
        center, mad, limits[name] = calibrate(scores[name])
        pairs = sum(value is not None for _, value in frames)
        print(f"{name:3} {len(frames):8} {pairs:7} {center:9.4f} "
              f"{mad:9.4f} {limits[name]:13.4f}")
    print("\nSeconds above threshold / valid seconds")
    print("Run  Threshold from   Walk   Stop    Walk*  Stop*    Trigger times (s)")
    for name, source in [("A", "A"), ("B", "B"), ("B", "A")]:
        trace, limit = scores[name], limits[source]
        ratios = [f"{n}/{d}" for skip in (0, 2)
                  for n, d in counts(trace, limit, skip)]
        times = [e.trigger for e in events(trace, limit)]
        print(f"{name:3} {source:^14} " + " ".join(f"{r:6}" for r in ratios)
              + f"     {times}")
    print("* First two seconds of each cue omitted from the counts only.")
    print("Only B with threshold B had live alerts. Other times are replays.")


if __name__ == "__main__":
    main()
