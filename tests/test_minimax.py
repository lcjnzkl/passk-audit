"""An oracle that enumerates k-subsets, label worlds, and adaptive query trees."""

import unittest
from collections import defaultdict
from fractions import Fraction
from functools import cache
from itertools import combinations, combinations_with_replacement, product
from math import comb

from audit import Task, anytime_plans, baseline_plans, bounds, optimal_plans


def partitions(total, max_part):
    if not total:
        yield ()
    for w in range(min(total, max_part), 0, -1):
        for rest in partitions(total - w, w):
            yield (w, *rest)


def world_scores(tasks, k):
    groups = sum(len(t.weights) for t in tasks)
    result = {}
    for world in product((0, 1), repeat=groups):
        offset = 0
        scores = []
        for t in tasks:
            slots = [1] * t.passes + [0] * t.failures
            for w in t.weights:
                slots.extend([world[offset]] * w)
                offset += 1
            subsets = list(combinations(slots, k))
            scores.append(Fraction(sum(map(any, subsets)), len(subsets)))
        result[world] = sum(scores) / len(scores)
    return result


def adaptive_oracle(scores):
    # Bit j denotes the j-th possible world, sorted by score so extrema are cheap.
    worlds = sorted(scores, key=scores.get)
    yes = [sum(1 << j for j, w in enumerate(worlds) if w[i]) for i in range(len(worlds[0]))]
    full = (1 << len(worlds)) - 1

    @cache
    def value(remaining, b):
        if b == 0:
            first = (remaining & -remaining).bit_length() - 1
            last = remaining.bit_length() - 1
            return scores[worlds[last]] - scores[worlds[first]]
        branches = [remaining & mask for mask in yes if 0 < (remaining & mask) < remaining]
        return min((max(value(s, b - 1), value(remaining ^ s, b - 1)) for s in branches),
                   default=Fraction())

    return lambda b: value(full, b)


class Certification(unittest.TestCase):
    def test_all_small_games(self):
        types = [Task(c, f, ws) for n in range(1, 4) for c in range(n + 1)
                 for f in range(n - c + 1) for ws in partitions(n - c - f, n)]
        cases = [(t,) for t in types] + list(combinations_with_replacement(types, 2))
        cases.append((Task(1, 2, (4, 2, 1)), Task(3, 2, (3, 2, 1))))
        checked = 0
        for tasks in cases:
            size = sum(len(t.weights) for t in tasks)
            for k in range(1, 1 + min(t.n for t in tasks)):
                scores = world_scores(tasks, k)
                oracle = adaptive_oracle(scores)
                anytime = anytime_plans(tasks, k, range(size + 1))
                for b, plan in optimal_plans(tasks, k, range(size + 1)).items():
                    with self.subTest(tasks=tasks, k=k, budget=b):
                        self.assertEqual(sum(plan), b)
                        outcomes = defaultdict(list)
                        for world, score in scores.items():
                            pos, observed = 0, []
                            for t, q in zip(tasks, plan):
                                observed.append(world[pos:pos+q])
                                pos += len(t.weights)
                            outcomes[tuple(observed)].append(score)
                        for observed, vals in outcomes.items():
                            self.assertEqual(bounds(tasks, k, plan, observed), (min(vals), max(vals)))
                        worst = max(max(v) - min(v) for v in outcomes.values())
                        lo, hi = bounds(tasks, k, plan)
                        self.assertEqual(hi - lo, worst)
                        self.assertEqual(worst, oracle(b))
                        prefix, cert = anytime[b]
                        self.assertEqual(sum(prefix), b)
                        if b:
                            self.assertTrue(all(x <= y for x, y in zip(anytime[b-1][0], prefix)))
                        low, high = bounds(tasks, k, prefix)
                        self.assertTrue(0 <= high - low - worst <= cert <= Fraction(1, len(tasks)))
                    checked += 1
        print(f"Checked {checked} (pool, k, budget) games against the adaptive oracle.")

    def test_greedy_trap_and_incompatible_horizons(self):
        for n in (4, 11, 32):
            tasks = [Task(0, 0, (1,) * n)] + [Task(n - 2, 1, (1,))] * n
            plans = optimal_plans(tasks, 2, [1, n])
            self.assertEqual(plans[1][0], 0)
            self.assertEqual(plans[n][0], n)
            greedy = baseline_plans(tasks, 2, [n], "greedy")[n]
            self.assertEqual(greedy[0], 0)
            widths = [hi - lo for lo, hi in
                      (bounds(tasks, 2, p) for p in ((0,) * len(tasks), greedy, plans[n]))]
            self.assertEqual((widths[0] - widths[1]) / (widths[0] - widths[2]), Fraction(2, n-1))

    def test_shared_group_reduction(self):
        vertices = range(4)
        edges = list(combinations(vertices, 2))
        for n, k in ((2, 2), (4, 3)):
            for flags in product((0, 1), repeat=len(edges)):
                graph = [e for e, include in zip(edges, flags) if include]
                if not graph:
                    continue
                scores = {}
                for world in product((0, 1), repeat=4):
                    hits = 0
                    for u, v in graph:
                        slots = (world[u], world[v]) + (1,) * (n - k) + (0,) * (k - 2)
                        hits += sum(map(any, combinations(slots, k)))
                    scores[world] = Fraction(hits, len(graph) * comb(n, k))
                before = max(scores.values()) - min(scores.values())
                oracle = adaptive_oracle(scores)
                for b in range(5):
                    opt_edges = max(sum(set(edge) <= set(s) for edge in graph) for s in combinations(vertices, b))
                    self.assertEqual(before - oracle(b), Fraction(opt_edges, len(graph) * comb(n, k)))


if __name__ == "__main__":
    unittest.main()
