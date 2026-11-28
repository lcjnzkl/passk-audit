#let title = "Which Outputs Should We Grade?"
#let subtitle = "Minimax Audits for Frozen-Pool pass@k"
#let byline = "Luke6B"
#let ink = rgb("#18272b")
#let teal = rgb("#145e50")
#let muted = rgb("#536469")
#let rule = rgb("#b9c9c6")
#let label(body) = text(font: "DejaVu Sans Mono", size: 8pt, weight: "bold", tracking: 0.45pt, fill: teal, body)
#let pk = [pass\@$k$]
#let repo = "https://huggingface.co/datasets/nuprl/MultiPL-E-completions/tree/64df476ca24ffa9e4205827bbdaaa8761df75a71"
#let judge = "https://github.com/nuprl/MultiPL-E/blob/fbee4e2095d64e939c9059be007792e6ea69b72f/pass_k.py"
#let results = csv("results/replay.csv", row-type: dictionary)
#let primary = results.filter(r => r.mode == "grouped" and r.k == "5" and r.budget_pct == "25")
#let cohorts = json("results/cohorts.json")
#let method(s) = ("optimal": "Minimax", "greedy": "One-step greedy", "round_robin": "Round robin").at(s)
#let stat(r, key) = {
  let d = int(r.den)
  let v = calc.quo(20000 * int(r.at(key + "_num")) + d, 2 * d)
  str(calc.quo(v, 10000)) + "." + str(10000 + calc.rem(v, 10000)).slice(1)
}
#let endpoint(r) = "[" + stat(r, "lower") + ", " + stat(r, "upper") + "]"
#set document(title: title + " " + subtitle, author: if byline == none { () } else { byline },
  date: datetime(year: 2026, month: 11, day: 28))
#set page(paper: "a4", margin: (x: 24mm, top: 21mm, bottom: 21mm),
  header: context { if counter(page).get().first() > 1 {
    text(font: "DejaVu Sans Mono", size: 7.3pt, fill: muted)[FROZEN-POOL AUDITS #h(1fr) Research note / v0.1]
  } },
  footer: context [
    #line(length: 100%, stroke: 0.45pt + rule)
    #text(font: "DejaVu Sans Mono", size: 7.3pt, fill: muted)[Preprint · 28 November 2026 #h(1fr) #counter(page).display("1")]
  ])
#set text(font: "Libertinus Serif", size: 12pt, lang: "en", fill: ink)
#set par(justify: false, leading: 0.68em, spacing: 0.85em)
#set heading(numbering: "1.")
#show heading.where(level: 1): set text(size: 18pt, fill: ink)
#show heading.where(level: 2): set text(size: 13pt, fill: teal)
#show link: set text(fill: teal)
#set table(inset: (x: 5pt, y: 4pt), stroke: none)
#let note(body) = block(width: 100%, inset: 10pt, fill: rgb("#f0f5f3"), stroke: (left: 2pt + teal), body)

#label[RESEARCH NOTE  /  MODEL EVALUATION]
#v(4pt)
#text(weight: "bold", size: 26pt)[#title]
#linebreak()
#text(size: 18pt, fill: teal)[#subtitle]
#if byline != none [#parbreak()#byline]
#v(6pt)
#text(size: 9pt, fill: muted)[Version 0.1 · 28 November 2026 · Not peer reviewed · DOI: #link("https://doi.org/10.5281/zenodo.24625358")[10.5281/zenodo.24625358]]

#label[ABSTRACT]

A batch of model outputs has already been generated. Some verdicts are missing, and a grader can resolve only $B$ more. Which judgments will give the narrowest guaranteed interval for the batch's #pk? We count the $k$-subsets whose success is still undecided. For any fixed audit, the largest residual width occurs when every newly graded group fails. This single assignment gives a matching lower bound against adaptive policies. With groups local to tasks, a separable allocation gives an exact plan; one fixed order stays within $1/m$ of optimal width at every budget on $m$ equally weighted tasks. One-step greedy has no constant guarantee on width reduction even at $k=2$; sharing judgments across tasks makes exact planning NP-hard. A masked replay of 6,440 archived StarCoderBase outputs compares guarantees with realized intervals. At one-quarter of the remaining groups, even the optimum leaves worst-case pass\@5 widths of 0.3541 and 0.5893 on the two pools. These are limits on what can be certified, not estimates of model error.

= A missing verdict is not a failed attempt

Suppose a task has four stored answers. One passed, one failed, and two have not been judged. At $k=2$, exactly three of the six pairs contain the known pass. The other three pairs might or might not contain a pass. The tight score interval is $[1/2,1]$. Dropping the unjudged answers instead reports 1: the only pair of *judged* answers contains a pass. That calculation answers a different question.

We fix the original slots, judge, task weights and draw rule before opening any further verdicts. A score is the fraction of $k$-subsets of the original pool containing a pass, averaged across tasks. It is the numerical functional used by Chen et al. @chen; here it is the *target itself*. Nothing is inferred about new outputs, new tasks, or what would happen at $k$ larger than the pool.

#note[*Reading the guarantee.* A width of 0.35 means that two assignments of the still-missing verdicts can leave scores 35 percentage points apart. It says nothing about which assignment is likely.]

#pagebreak()
= The all-fail certificate

There are $m$ tasks. Task $i$ has $n_i$ fixed slots, $c_i$ known passing slots and $f_i$ known failures, with $1 <= k <= min_i n_i$. Initially an unjudged slot belongs to exactly one *group*. One unit-cost audit reveals that group's fixed binary label for every slot it covers. All assignments to distinct unjudged groups are admissible; this describes the feasible labels, not a probability model. Known group labels have already been propagated. Singletons need no duplicate-label assumption.

Write $D_i = binom(n_i,k)$ and $h_i (x) = 1 - binom(n_i-x,k)/D_i$; a binomial coefficient is zero when its upper argument is smaller than $k$. If the completed pass count is $x_i$, the target is $sum_i (h_i (x_i))/m$. The tight enclosing interval is

$ L = 1/m sum_i h_i (c_i), quad U = 1/m sum_i h_i (n_i-f_i). $

*Why tight?* Making all unknown groups fail or all pass attains the two endpoints, including when a label is shared. The possible scores in between are discrete. In the four-slot example they are $1/2,5/6,1$; the interval is their hull, not a claim that every interior value occurs.

*Lemma (undecided subsets).* At any observation history the width $W=U-L$ is the task-average fraction of $k$-subsets with no known pass and at least one unknown slot. All other subsets either already contain a pass or consist entirely of known failures.

*Theorem 1 (no worst-case adaptivity advantage).* For a fixed budget $B$, let $W(S,0)$ be the width after querying a set $S$ and observing only failures. The smallest possible worst-case terminal width, even among policies that choose each query after seeing previous answers, is

$ W^*(B) = min_(S: abs(S) <= B) W(S,0). $

*Proof.* Fix $S$. Which slots remain unknown is now independent of the answers. Changing any queried label from fail to pass can only *remove* subsets counted by the lemma: it cannot introduce an unknown slot. Thus $W(S,0)$ is the worst width of this fixed plan. Conversely, run any adaptive policy on the feasible assignment that all initially unknown groups fail. It takes some path $S_0$ of at most $B$ queries and incurs $W(S_0,0)$, at least the displayed minimum. An optimizing fixed set attains the lower bound for all assignments. For a randomized policy the same all-fail assignment works for every coin outcome, so even its worst-assignment *expected* width cannot improve the value. #h(1fr) $square$

A positive answer can still close an interval early. The theorem compares worst terminal widths at a specified horizon; it is not a statement about average width, average cost to stop, or the best course after a lucky sequence of passes.

#pagebreak()
= Computing the plan when groups stay within tasks

Assume each unjudged group occurs in one task only. Let $g_i$ be the number of such groups on task $i$. List their slot counts $w_(i,1) >= dots >= w_(i,g_i)$ and write $s_i (q)=sum_(j=1)^q w_(i,j)$, with $s_i (0)=0$. Let $W_0$ be the width before buying any additional labels.

*Theorem 2 (prefix allocation).* If $q$ queries are assigned to task $i$, its $q$ largest groups are optimal. Their guaranteed reduction in *task* width is

$ R_i (q) = (binom(f_i+s_i (q),k) - binom(f_i,k)) / D_i. $

Consequently $W^*(B) = W_0 - 1/m max_(sum_i q_i = B) sum_i R_i (q_i)$, where $0 <= q_i <= g_i$ and $0 <= B <= sum_i g_i$.

*Proof.* On the all-fail path the known pass count does not move. If queried groups cover $s$ slots, the number of surely failing $k$-subsets goes from $binom(f_i,k)$ to $binom(f_i+s,k)$. The latter is nondecreasing in $s$, which is maximized by the $q$ largest groups. Task contributions add and no query can help two different tasks. Theorem 1 completes the reduction. Extra queries cannot increase width, so using exactly $B$ entails no loss. #h(1fr) $square$

*Algorithm.* For the first $i$ tasks let $H_i (b)$ be the maximum sum of guaranteed task reductions with exactly $b$ queries. Set $H_0 (0)=0$ and infeasible entries to $-infinity$. The last task gives the standard integer resource-allocation recurrence @allocation:

$ H_i (b) = max_(0 <= q <= min(b,g_i)) (H_(i-1)(b-q) + R_i (q)). $

Backtrack the maximizing $q$ values to obtain the groups to grade. After sorting and tabulating the $R_i$, the recurrence takes $O((B+1)sum_i (g_i+1))$ arithmetic operations, $O(B+1)$ rolling value storage and $O(m(B+1))$ backpointers. This is polynomial for explicitly listed slots, not a bit-complexity claim for binary-encoded multiplicities. We scale by the least common multiple of the $D_i$ to compare exact integers; the replay tasks share a denominator at each $k$.

*Two checks.* At $k=1$, a group's contribution is just $w/n_i$ before macro-averaging, so a global sort is exact. To guarantee width *zero* at any $k$, every remaining group must be audited on each task with $c_i <= n_i-k$: leaving one unknown there leaves an undecided $k$-subset on the all-fail path. Tasks with $c_i > n_i-k$ already score 1.

*Practical use.* Compute the curve before commissioning a batch of judgments. If even its optimum exceeds the tolerated width, no policy under the same assumptions can offer that guarantee. A smaller *realized* width is still possible.

#pagebreak()
= Two boundaries of the result

*Proposition 3 (greedy can recover arbitrarily little).* Give the one-step rule every advantage within a task: let it select whichever query guarantees the greatest immediate reduction. Even for singleton groups, equal task sizes and $k=2$, it has no positive constant approximation ratio for *guaranteed width reduction*.

*Construction.* For any integer $n>=4$, make one target task with $n$ unknown singleton slots and $n$ decoy tasks with $n$ slots each. Each decoy has $n-2$ known passes, one known failure and one unknown. Write $D=binom(n,2)$ and use budget $B=n$. The first target query guarantees zero reduction: one newly known failure cannot certify any failed pair. Every untouched decoy guarantees $1/D$. Greedy therefore buys all the decoys, regardless of ties between them.

In sums of task gains (the macro factor cancels), spending $j$ queries on decoys gives $(j + binom(n-j,2))/D$. This is convex in $j$, so a maximum is at an endpoint. For $n>=4$, the unique optimal allocation puts all $n$ queries on the target and gains 1. Greedy's ratio is $n/D = 2/(n-1)$, tending to zero. This is *not* a ratio of interval widths. Moreover, at $B=1$ only a decoy is optimal, so no single ordering, even along the all-fail path of an adaptive policy, is minimax for both horizons.

*Theorem 4 (cross-task reuse changes complexity).* Allow one global group label to occur in more than one task. An optimal audit at $k=1$ still just sorts groups by the sum of their normalized slot weights. For every fixed $n>=k>=2$, exact planning is NP-hard even with equal task sizes $n$. The all-fail theorem still holds.

*Proof.* Take a simple graph with a nonempty edge set $E$. Give each vertex a binary label purchasable for one query, and each edge $u v$ its own task. That task has two unknown slots carrying the endpoint labels, $k-2$ known failures and $n-k$ known passes. Exactly one $k$-subset contains no known pass: both endpoints together with the $k-2$ failures. On the all-fail path this subset becomes decided if and only if both endpoints were bought. Buying vertices $S$ therefore guarantees reduction

$ (abs(E(S))) / (abs(E) binom(n,k)), $

where $E(S)$ is the edge set induced by $S$. Maximizing this with budget $B$ is precisely densest $B$-vertex subgraph @dense. The threshold $binom(B,2)/(abs(E)binom(n,k))$ is reached if and only if a $B$-clique exists @clique. Isolated vertices may be dropped for $B>=2$; instances too small after this are trivial. At $k=1$ every audited slot reduces task width by $1/n$ irrespective of its label, proving the sorting claim. #h(1fr) $square$

Here “shared” means the *grading contract* makes the label identical across tasks. Similar-looking programs on different problems do not meet that condition. It is the loss of separability, not a failure of the certificate, that makes planning hard.

#pagebreak()
= Replay on archived model outputs

*Data and mask.* We used two #link(repo)[pinned MultiPL-E completion shards] @multiple for StarCoderBase @starcoder: Python HumanEval, `reworded`, temperatures 0.2 and 0.8. Each shard has 161 tasks; upstream stores 200 and 50 slots per task, respectively. We took the first 20 in stored order for every task; none were dropped. A slot passes exactly when the #link(judge)[upstream rule] finds status `OK` and exit code zero. No code was generated or executed in the replay.

Within a task and temperature, identical executed program strings form a group. Group construction uses no verdicts. We checked the retained historical labels for conflicts rather than presuming that every execution environment is deterministic. All groups were consistent in both splits. Only the labels of groups touching slots 0 or 1 were initially visible. Ties between equal-sized groups go to the earlier slot.

#figure(
  table(columns: (auto, 1fr, 1fr, 1fr, 1fr), align: (left, right, right, right, right),
    table.hline(stroke: 0.7pt + rule),
    [Temp.], [All groups], [Pilot groups], [Slots revealed], [Groups left],
    table.hline(stroke: 0.4pt + rule),
    ..("0.2", "0.8").map(t => {
      let a = cohorts.at(t)
      (t, str(a.total_groups), str(a.pilot_groups), str(a.pilot_slots), str(a.unknown_groups))
    }).flatten(), table.hline(stroke: 0.7pt + rule)),
  caption: [Same 3,220 slots per split; a pilot verdict covers more copies in the lower-temperature archive.], kind: table)

*Comparison.* The primary budget is one-quarter of the remaining groups, rounded down, at $k=5$. Round robin cycles through tasks; greedy maximizes immediate guaranteed gain on the all-fail path. Both defer already certified tasks and use the same largest-first order as the optimizer. These are fixed plans; hidden labels are opened only to score them. We compare guarantees, not estimator variance.

#figure(
  table(columns: (auto, auto, 1fr, auto, auto), align: (left, right, left, right, right),
    table.hline(stroke: 0.7pt + rule),
    [Temp.], [$B$], [Plan], [Worst width], [Realized interval],
    table.hline(stroke: 0.4pt + rule),
    ..primary.map(r => (r.temp, r.budget, method(r.method), stat(r, "worst"), endpoint(r))).flatten(),
    table.hline(stroke: 0.7pt + rule)),
  caption: [Primary comparison, score units (0–1), rounded for display. Worst width is computed before revealing the purchased labels.], kind: table)

The full-label scores are 0.4152 and 0.4729. Both lie in every corresponding interval. Relative to round robin, minimax removes an additional 18.42 and 25.40 percentage points of worst-case width; relative to the stronger greedy baseline the gains are 1.70 and 2.96 points. Even the optimal intervals overlap substantially: these audits alone do not establish a ranking.

#pagebreak()
= What the intervals leave unresolved

#figure(image("results/frontier.svg", width: 100%), caption: [Worst-case residual width at pass\@5. Points are separate budget decisions. Connecting segments guide the eye; the optimal sets need not be nested.])

At temperature 0.8 the primary minimax plan completed all previously unjudged groups on 43 tasks and left no other task partly audited. Its actual width must equal its guaranteed width: the answers move the contribution of a completed task but cannot change its remaining uncertainty, which is zero. Round robin instead partly audited 160 tasks and finished none. Its width fell from a guaranteed 0.8433 to a realized 0.7049 after seeing labels. At temperature 0.2 the minimax plan finished 55 tasks and left two partly audited. These are properties of the returned plans, not a theorem that an optimum always concentrates.

*No duplicate-label assumption.* Treating every slot as its own group also disables pilot propagation. At the same additional budgets of 273 and 664 queries, the optimum worst widths rise from 0.3541 to 0.7717 and from 0.5893 to 0.6606. This is the combined effect of pilot sharing and subsequent sharing. The slot-level target does not change. In particular, a repeated program is not removed from the denominator.

*Implementation check.* An independent oracle expands slots, enumerates all $k$-subsets and binary label assignments, then recurses over both answers to every legal next query. Across 2,011 (pool, $k$, budget) cases it matches the dynamic program's worst width exactly and verifies both realized endpoints. The grid covers all one- and unordered two-task types of up to three slots per task, plus a heterogeneous higher-$k$ case. A separate check verifies the graph reduction on all 63 nonempty labeled edge sets on four vertices at $(n,k)=(2,2),(4,3)$. Enumeration checks the implementation, not the general proof.

*Limits.* We masked archived verdicts deliberately. This is neither an estimate of outage prevalence nor a test of flaky graders. One historical model, two temperatures, a fixed pilot and a 20-slot prefix do not characterize modern leaderboards. The theorem gives each query unit cost; elapsed time, noisy judges, expected utility and correlated constraints on labels are different optimization problems.

#pagebreak()
= If the audit might stop early

Proposition 3 rules out a single order that is exactly optimal at every stopping budget. But a benchmark with many equally weighted tasks only gives one task a small share of the total score. Can one buy judgments in an order that loses at most that share, *regardless of when the budget stops*? Return to task-local groups and fix the target $k$.

*Proposition 5 (a budget-independent order).* There is one ordering with worst width at every integer budget $B$ at most $W^*(B)+1/m$. Often a smaller, computable upper bound on its loss is available without running the dynamic program.

*Construction.* Plot the points $(q,R_i (q))$ for each task. Take their upper concave envelope $hat(R)_i$, connecting successive upper hull vertices. Each segment is a block of consecutive largest-first queries on that task. Sort the blocks for all tasks by decreasing slope, breaking ties deterministically, then issue the queries within each block in order. Merge collinear pieces within a task first; its successive slopes then strictly decrease. Thus no task is asked for its later queries before its earlier ones.

*Proof.* The continuous relaxation replaces $R_i$ by $hat(R)_i$. This is the upper-hull view of the linear relaxation of multiple-choice knapsack @mckp. Each unit on a segment earns its slope. Taking segments in decreasing slope order maximizes total relaxed gain at *every* budget: if a larger slope were still available, exchanging mass from a smaller slope could only help. Per-task prefix constraints do not block that order.

At an integer budget the resulting per-task counts are integers; at most one task $j$ is in the interior of one of its segments. For all other tasks, true gain equals relaxed gain. The relaxed gain upper-bounds the exact optimum. Therefore the achieved excess in normalized worst width is bounded by

$ 0 <= W_"order" (B) - W^*(B) <= (hat(R)_j (q_j) - R_j (q_j))/m <= 1/m. $

At a block boundary the middle bound is zero. The final inequality uses $0<=R_i<=1$, and the same bounds on its linear interpolants. Constructing all upper hulls takes linear time in their tabulated points via a stack; sorting at most $G=sum_i g_i$ segments costs $O(G log(G+1))$ comparisons. This certifies *additive score units*, not a ratio of width reduction. #h(1fr) $square$

*Exploratory replay.* We checked this order after observing that minimax completed whole tasks. The primary comparisons in Section 5 were not selected using this check. At 273 and 664 queries its worst width exceeded the exact optimum by 0.0751 and 0.2788 percentage points at pass\@5. Among the 16 interior-budget settings with $k>1$ it matched the exact optimum in two; its largest loss was 0.3490 points. The general bound for 161 tasks is about 0.6211 points. One can use the returned per-budget interpolation gap if a particular decision requires a tighter guarantee.

#pagebreak()
= Relation to earlier work

The combinatorial score is not new @chen. Bounds obtained by allowing all missing outcomes are a standard idea in partial identification @manski. Information retrieval likewise measures residual uncertainty from unjudged documents @rbp. In rank-biased precision the residual is additive in missing document weights. With #pk, a query may complete the evidence for a *set* of failures that none of its members certified separately. That distinction powers the greedy counterexample.

Active testing reduces the variance of estimates by choosing which labels to acquire @active. Recent finite-bank methods target statistical confidence intervals for model accuracy @faq. Our interval must contain every possible completion *for this observed transcript*, with no allowed noncoverage event. A confidence interval under a sampling design can be much narrower without contradicting the lower bound.

Sarkar and Baichoo explicitly reuse one grade per distinct answer (@bands, sec. 7.2). Their audits certify simultaneous confidence bands for an expected scaling curve under repeated draws. Caching is not our contribution: we optimize *which* cached verdicts to purchase in a fixed archive when every admissible completion must be covered. Kazdan et al. allocate new samples to predict large-$k$ behavior @predict. Singh and Singh study what a fixed rollout-count law identifies beyond the observed depth @fixed. Our $k$ never exceeds the stored $n_i$; some labels, not slots, are missing.

Combinatorially, each initially undecided $k$-subset defines a hyperedge on its unknown groups, with weight $1/(m D_i)$. On the all-fail path its weight is earned exactly when *all* its vertices are queried. This is a weighted induced-hyperedge objective, not ordinary maximum coverage @hyper. The task-local formula compresses these hyperedges into binomial counts. Our claim is this specialization and its boundaries, not a new #pk estimator or a new general graph hardness result.

== Reproducibility and disclosure

The accompanying repository contains the frozen masking protocol, a compact projection of the two public source shards, exact integer numerators and denominators for every replay, the independent oracle, and the editable manuscript. Run `python reproduce.py` from its root to recompute the tables and figure without a network connection. The optional extractor verifies both upstream SHA-256 digests. No benchmark prompts or generated program text are redistributed.

This is an AI-assisted research draft: problem formulation, derivations, code and prose were developed with an AI coding assistant. The checks reported here were run locally. No independent human review, institutional affiliation, or venue acceptance is claimed.

#pagebreak()
#set text(size: 11pt)
#bibliography("references.bib", title: [References], style: "ieee")
