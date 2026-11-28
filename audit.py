"""Exact, unit-cost minimax audits of a macro-averaged, frozen-pool pass@k."""

from array import array
from dataclasses import dataclass
from fractions import Fraction
from heapq import heappop, heappush
from itertools import accumulate
from math import comb, lcm


@dataclass(frozen=True)
class Task:
    passes: int
    failures: int
    weights: tuple[int, ...]  # Unknown group sizes in decreasing order.

    def __post_init__(self):
        if any(type(x) is not int for x in (self.passes, self.failures, *self.weights)):
            raise ValueError("Counts and group sizes must be integers")
        if min(self.passes, self.failures) < 0 or any(w <= 0 for w in self.weights):
            raise ValueError("Invalid counts or group sizes")
        if self.n < 1 or self.weights != tuple(sorted(self.weights, reverse=True)):
            raise ValueError("Need a nonempty pool and largest-first group sizes")

    @property
    def n(self):
        return self.passes + self.failures + sum(self.weights)


def score(n, c, k):
    if not (0 <= c <= n and 1 <= k <= n):
        raise ValueError("Need 0 <= c <= n and 1 <= k <= n")
    return 1 - Fraction(comb(n - c, k), comb(n, k))


def bounds(tasks, k, plan, verdicts=None):
    """Tight endpoints given the 0/1 verdicts for each queried prefix (default: all 0)."""
    if not tasks:
        raise ValueError("No tasks")
    plan = tuple(plan)
    if verdicts is None:
        verdicts = ((0,) * q for q in plan)
    lo = hi = Fraction()
    for t, b, bits in zip(tasks, plan, verdicts, strict=True):
        if not 0 <= b <= len(t.weights):
            raise ValueError("Infeasible prefix")
        if len(bits) != b or any(bit not in (0, 1) for bit in bits):
            raise ValueError("Supply exactly one binary verdict per queried group")
        ws = t.weights[:b]
        mass, a = sum(ws), sum(w * bit for w, bit in zip(ws, bits))
        lo += score(t.n, t.passes + a, k)
        hi += score(t.n, t.n - t.failures - (mass - a), k)
    return lo / len(tasks), hi / len(tasks)


def _curves(tasks, k, budgets):
    if not tasks or not all(1 <= k <= t.n for t in tasks):
        raise ValueError("Need tasks with at least k slots")
    total = sum(len(t.weights) for t in tasks)
    if not budgets or any(type(b) is not int or not 0 <= b <= total for b in budgets):
        raise ValueError("Budgets must be between zero and the number of unknown groups")
    den = lcm(*(comb(t.n, k) for t in tasks))
    curves = []
    for t in tasks:
        factor = den // comb(t.n, k)
        base = comb(t.failures, k)
        curves.append(tuple(
            factor * (comb(t.failures + s, k) - base)
            for s in accumulate(t.weights, initial=0)
        ))
    return curves, den * len(tasks)


def optimal_plans(tasks, k, budgets):
    """Map each requested horizon to one optimal prefix length per task."""
    budgets = tuple(budgets)
    curves, _ = _curves(tasks, k, budgets)
    limit = max(budgets)
    prev, decisions = [0], []
    for curve in curves:
        last = min(limit, len(prev) + len(curve) - 2)
        best, take = [-1] * (last + 1), array("I", [0]) * (last + 1)
        for q, gain in enumerate(curve[:last + 1]):
            for old in range(min(len(prev), last + 1 - q)):
                b = old + q
                value = prev[old] + gain
                if value > best[b]:
                    best[b], take[b] = value, q
        prev = best
        decisions.append(take)
    plans = {}
    for budget in budgets:
        b, plan = budget, []
        for take in reversed(decisions):
            q = take[b]
            plan.append(q)
            b -= q
        plans[budget] = tuple(reversed(plan))
    return plans


def anytime_plans(tasks, k, budgets):
    """Nested plans and certified additive losses vs. the optimal worst width."""
    wanted = set(budgets)
    curves, scale = _curves(tasks, k, wanted)
    segments = []
    for i, curve in enumerate(curves):
        vertices = []
        for x, y in enumerate(curve):
            while len(vertices) >= 2:
                a, b = vertices[-2:]
                if (curve[b] - curve[a]) * (x - b) > (y - curve[b]) * (b - a):
                    break
                vertices.pop()
            vertices.append(x)
        for a, b in zip(vertices, vertices[1:]):
            slope = Fraction(curve[b] - curve[a], b - a)
            segments.append((-slope, i, a, b))
    counts = [0] * len(tasks)
    plans = {0: (tuple(counts), Fraction())} if 0 in wanted else {}
    spent, limit = 0, max(wanted)
    for neg_slope, i, a, b in sorted(segments):
        if spent == limit:
            break
        curve = curves[i]
        for q in range(a + 1, min(b, a + limit - spent) + 1):
            spent += 1
            counts[i] = q
            if spent in wanted:
                # All other tasks are at envelope vertices, with zero relaxation gap.
                loss_bound = (curve[a] - neg_slope * (q - a) - curve[q]) / scale
                plans[spent] = (tuple(counts), loss_bound)
    return plans


def baseline_plans(tasks, k, budgets, method):
    """Static label-blind orders; greedy uses one-step all-fail path gains."""
    if method not in {"greedy", "round_robin"}:
        raise ValueError(f"Unknown baseline: {method}")
    wanted = set(budgets)
    curves, _ = _curves(tasks, k, wanted)
    counts, heap = [0] * len(tasks), []

    def offer(i):
        b, curve = counts[i], curves[i]
        if b + 1 >= len(curve):
            return
        certified = curve[-1] == curve[b]
        if method == "greedy":
            key = (certified, curve[b] - curve[b + 1], -tasks[i].weights[b])
        else:
            key = (certified, b, 0)
        heappush(heap, (*key, i))

    for i in range(len(tasks)):
        offer(i)
    plans = {0: tuple(counts)} if 0 in wanted else {}
    for b in range(1, max(wanted) + 1):
        i = heappop(heap)[-1]
        counts[i] += 1
        offer(i)
        if b in wanted:
            plans[b] = tuple(counts)
    return plans
