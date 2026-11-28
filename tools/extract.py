"""Project two pinned Parquet shards onto verdict bits and within-task equality IDs."""

import argparse
import csv
import hashlib
import io
import json
import sys
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

import pyarrow.parquet as pq


ROOT = Path(__file__).resolve().parents[1]
REVISION = "64df476ca24ffa9e4205827bbdaaa8761df75a71"
BASE = f"https://huggingface.co/datasets/nuprl/MultiPL-E-completions/resolve/{REVISION}"
DIGESTS = {
    "0.2": "f1151b19460e360fa9bdd4a5a5572b4e3326f5c9d9539ce7a20d5c0256087178",
    "0.8": "c0ba7fa8921147564e6bfb1a87a1be992d5efe619a350868b3db77094dda1925",
}


def project(temp):
    shard = f"humaneval.py.bigcode_15b_1000m.{temp}.reworded/test-00000-of-00001.parquet"
    with urlopen(f"{BASE}/{shard}", timeout=90) as response:
        raw = response.read()
    if hashlib.sha256(raw).hexdigest() != DIGESTS[temp]:
        raise ValueError(f"Unexpected SHA-256 for {shard}")
    table = pq.read_table(io.BytesIO(raw), columns=["problem", "programs", "statuses", "exit_codes"])
    rows, conflicts, too_short = [], 0, []
    counts = Counter()
    seen = set()
    for row in sorted(table.to_pylist(), key=lambda r: r["problem"]):
        task = row["problem"]
        if not isinstance(task, str) or task in seen:
            raise ValueError(f"Invalid or repeated task in {shard}: {task!r}")
        seen.add(task)
        programs, statuses, exits = (row[k] for k in ("programs", "statuses", "exit_codes"))
        if not len(programs) == len(statuses) == len(exits):
            raise ValueError(f"Misaligned arrays: {task}")
        counts[len(programs)] += 1
        if len(programs) < 10:
            too_short.append(task)
            continue
        first, ids, labels, by_id = {}, [], [], {}
        for i, (code, status, exit_code) in enumerate(zip(programs[:20], statuses, exits)):
            if not isinstance(code, str) or not isinstance(status, str) or type(exit_code) is not int:
                raise ValueError(f"Unexpected recorded execution fields: {task}, slot {i}")
            group = first.setdefault(code, i)
            bit = int(status == "OK" and exit_code == 0)
            ids.append(str(group))
            labels.append(str(bit))
            by_id.setdefault(group, set()).add(bit)
        conflicts += sum(len(bits) > 1 for bits in by_id.values())
        rows.append((temp, task, " ".join(ids), "".join(labels)))
    if not rows:
        raise ValueError(f"No eligible tasks in {shard}")
    return rows, {
        "source_path": shard, "sha256": DIGESTS[temp], "source_tasks_by_slot_count": dict(counts),
        "excluded_fewer_than_ten": too_short, "included_tasks": len(rows),
        "conflicting_groups_in_retained_slots": conflicts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="write instead of checking the projection")
    args = parser.parse_args()
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["temperature", "task", "first_equal_slots", "verdict_bits"])
    manifest = {"revision": REVISION, "splits": {}}
    for temp in DIGESTS:
        rows, metadata = project(temp)
        writer.writerows(rows)
        manifest["splits"][temp] = metadata
    files = {"pools.csv": buf.getvalue(), "provenance.json": json.dumps(manifest, indent=2) + "\n"}
    for name, text in files.items():
        path = ROOT / "data" / name
        if args.write:
            path.write_bytes(text.encode("utf-8"))
        elif path.read_bytes() != text.encode("utf-8"):
            sys.exit(f"Projection differs: {name}")
    print("Wrote" if args.write else "Verified", "projection of both SHA-256-pinned shards.")


if __name__ == "__main__":
    main()
