"""Replay the frozen judgments. Default: recompute and compare, without writing."""

import argparse
import csv
import io
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from math import comb, lcm
from pathlib import Path

from audit import Task, anytime_plans, baseline_plans, bounds, optimal_plans, score


ROOT = Path(__file__).resolve().parent
GRID = (0, 10, 25, 50, 75, 100)
METHODS = ("optimal", "greedy", "round_robin")


@dataclass(frozen=True)
class Record:
    name: str
    ids: tuple[int, ...]
    bits: tuple[int, ...]

    def groups(self, shared):
        groups = defaultdict(list)
        for i, g in enumerate(self.ids if shared else range(len(self.ids))):
            groups[g].append(i)
        return list(groups.values())


def load_records():
    records = defaultdict(list)
    with (ROOT / "data" / "pools.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            ids = tuple(map(int, row["first_equal_slots"].split()))
            bits = tuple(map(int, row["verdict_bits"]))
            if not (10 <= len(ids) == len(bits) <= 20 and set(bits) <= {0, 1}):
                raise ValueError(f"Invalid slots: {row['task']}")
            if any(not (0 <= g <= i and ids[g] == g) for i, g in enumerate(ids)):
                raise ValueError(f"Invalid group IDs: {row['task']}")
            records[row["temperature"]].append(Record(row["task"], ids, bits))
    for rows in records.values():
        rows.sort(key=lambda r: r.name)
        if len(set(r.name for r in rows)) != len(rows):
            raise ValueError("Duplicate task")
    return records


def mask(rows, shared):
    tasks, held_out = [], []
    total_groups = pilot_groups = 0
    for row in rows:
        groups = row.groups(shared)
        pilot = [g for g in groups if g[0] < 2]
        rest = sorted((g for g in groups if g[0] >= 2), key=lambda g: (-len(g), g[0]))
        c = sum(len(g) * row.bits[g[0]] for g in pilot)
        f = sum(map(len, pilot)) - c
        tasks.append(Task(c, f, tuple(map(len, rest))))
        # Only the scorer receives this array; the planners accept Task objects alone.
        held_out.append(tuple(row.bits[g[0]] for g in rest))
        total_groups += len(groups)
        pilot_groups += len(pilot)
    info = {
        "total_groups": total_groups, "pilot_groups": pilot_groups,
        "pilot_slots": sum(t.passes + t.failures for t in tasks),
        "unknown_groups": total_groups - pilot_groups,
    }
    return tasks, held_out, info


def replay(rows, tasks, answers, temp, mode, k, grid):
    budgets = sorted(set(grid.values()))
    plans = {"optimal": optimal_plans(tasks, k, budgets)}
    for method in METHODS[1:]:
        plans[method] = baseline_plans(tasks, k, budgets, method)
    truth = sum(score(len(r.bits), sum(r.bits), k) for r in rows) / len(rows)
    denominator = len(rows) * lcm(*(comb(t.n, k) for t in tasks))
    output = []
    for pct, b in grid.items():
        for method in METHODS:
            plan = plans[method][b]
            if sum(plan) != b:
                raise ValueError("Planner did not spend the stated budget")
            verdicts = [bits[:q] for q, bits in zip(plan, answers, strict=True)]
            lo, hi = bounds(tasks, k, plan, verdicts)
            lo0, hi0 = bounds(tasks, k, plan)
            guaranteed = hi0 - lo0
            if not (lo <= truth <= hi and hi - lo <= guaranteed):
                raise ValueError("Frozen truth or all-fail guarantee violated")
            if method == "optimal":
                optimum = guaranteed
            elif guaranteed < optimum:
                raise ValueError("Baseline beat the claimed optimum")
            result = dict(temp=temp, mode=mode, k=k, budget_pct=pct, budget=b, method=method)
            result["tasks_finished"] = sum(q > 0 and q == len(t.weights) for q, t in zip(plan, tasks))
            result["tasks_partial"] = sum(0 < q < len(t.weights) for q, t in zip(plan, tasks))
            result["den"] = denominator
            for key, val in (("truth", truth), ("lower", lo), ("upper", hi),
                             ("width", hi - lo), ("worst", guaranteed)):
                numerator = val * denominator
                if numerator.denominator != 1:
                    raise ArithmeticError("Denominator does not represent a reported endpoint")
                result[key + "_num"] = numerator.numerator
                result[key] = f"{float(val):.6f}"
            output.append(result)
    return output


def compare_anytime(tasks, k, grid, primary_rows):
    plans = anytime_plans(tasks, k, grid.values())
    for r in primary_rows:
        if r["method"] != "optimal":
            continue
        b = r["budget"]
        plan, certificate = plans[b]
        lo, hi = bounds(tasks, k, plan)
        opt = Fraction(r["worst_num"], r["den"])
        loss = hi - lo - opt
        if not 0 <= loss <= certificate <= Fraction(1, len(tasks)):
            raise ValueError("Envelope certificate violated")
        yield dict(temp=r["temp"], k=k, budget_pct=r["budget_pct"], budget=b,
                   worst_exact=str(hi - lo), optimum_exact=str(opt), loss_exact=str(loss),
                   loss_bound_exact=str(certificate), loss_pp=f"{float(100*loss):.6f}",
                   loss_bound_pp=f"{float(100*certificate):.6f}")


def chart(rows):
    colors = {"optimal": "#116b59", "greedy": "#ab4919", "round_robin": "#525e73"}
    dash = {"optimal": "", "greedy": "8 3", "round_robin": "2 4"}
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 270" role="img">',
        '<title>Worst-case remaining pass@5 interval width by additional audit budget</title>',
        '<desc>Separate StarCoderBase temperature panels; lower is better. Points are '
        'independently planned horizons, not stages of a single optimal order.</desc>',
        '<rect width="820" height="270" fill="white"/>',
        '<g font-family="Libertinus Serif, Georgia, serif" font-size="13" fill="#20272b">',
    ]
    for index, (temp, subset) in enumerate(sorted({
        temp: [r for r in rows if r["temp"] == temp and r["mode"] != "singleton_sensitivity" and r["k"] == 5]
        for temp in {r["temp"] for r in rows}
    }.items())):
        x0, y0, w, h = 40 + 405 * index, 193, 340, 150
        svg.append(f'<text x="{x0}" y="22" font-size="16" font-weight="bold">Temperature {temp}</text>')
        for i in range(5):
            y = y0 - h * i / 4
            svg.extend([
                f'<path d="M{x0},{y}h{w}" stroke="#dce1e2"/>',
                f'<text text-anchor="end" x="{x0-5}" y="{y+4}">{i/4:.2f}</text>',
            ])
        for p in (0, 25, 50, 75, 100):
            svg.append(f'<text text-anchor="middle" x="{x0 + w*p/100}" y="{y0+18}">{p}%</text>')
        for method in reversed(METHODS):
            pts = [(x0 + w*r["budget_pct"]/100, y0 - h*r["worst_num"]/r["den"])
                   for r in subset if r["method"] == method]
            coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
            style = f' stroke-dasharray="{dash[method]}"' if dash[method] else ""
            svg.append(f'<polyline points="{coords}" fill="none" stroke="{colors[method]}" stroke-width="2.5"{style}/>')
            svg.extend(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.5" fill="{colors[method]}"/>' for x, y in pts)
    svg.append('<text text-anchor="middle" x="410" y="233">Additional budget (% of unjudged groups)</text>')
    for x, (method, label) in zip((145, 320, 500), zip(METHODS, ("Minimax", "One-step greedy", "Round robin"))):
        style = f' stroke-dasharray="{dash[method]}"' if dash[method] else ""
        svg.extend([f'<path d="M{x},255h35" stroke="{colors[method]}" stroke-width="3"{style}/>',
                    f'<text x="{x+42}" y="259">{label}</text>'])
    return "\n".join(svg + ["</g></svg>", ""])


def as_csv(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def artifacts():
    results, supplement, metadata = [], [], {}
    for temp, rows in sorted(load_records().items()):
        conflicts = sum(len({r.bits[i] for i in g}) > 1 for r in rows for g in r.groups(True))
        tasks, answers, info = mask(rows, shared=not conflicts)
        mode = "grouped" if not conflicts else "singleton"
        metadata[temp] = dict(tasks=len(rows), slots=sum(len(r.bits) for r in rows),
                              conflicting_groups=conflicts, primary_mode=mode, **info)
        grid = {p: info["unknown_groups"] * p // 100 for p in GRID}
        for k in (1, 5, 10):
            main_rows = replay(rows, tasks, answers, temp, mode, k, grid)
            results.extend(main_rows)
            supplement.extend(compare_anytime(tasks, k, grid, main_rows))
        if not conflicts:
            tasks, answers, _ = mask(rows, shared=False)
            results.extend(replay(rows, tasks, answers, temp, "singleton_sensitivity", 5, {25: grid[25]}))
    return {"replay.csv": as_csv(results), "anytime.csv": as_csv(supplement),
            "cohorts.json": json.dumps(metadata, indent=2) + "\n", "frontier.svg": chart(results)}, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the generated result files")
    args = parser.parse_args()
    files, rows = artifacts()
    for name, text in files.items():
        path = ROOT / "results" / name
        data = text.encode("utf-8")
        if args.write:
            path.write_bytes(data)
        elif path.read_bytes() != data:
            sys.exit(f"Result differs: {name}")
    print("T    mode                   B    policy       worst width   realized interval")
    for r in rows:
        if r["k"] == 5 and r["budget_pct"] == 25:
            print(f"{r['temp']}  {r['mode']:21s} {r['budget']:4}  {r['method']:11s}  "
                  f"{r['worst']}     [{r['lower']}, {r['upper']}]")
    print(f"{'Wrote' if args.write else 'Verified'} {len(rows)} replay rows and {len(files)} files.")


if __name__ == "__main__":
    main()
