# What is in the projection?

`pools.csv` contains one row per archived **(temperature, task)**. It is a derived table of equality IDs and verdict bits, not a file of model generations. SHA-256: `fe276ba840238d45d576020243605e4f8cddeefcc360a57e37be5b144cadad38`.

| Column | Meaning |
|---|---|
| `temperature` | `0.2` or `0.8`, from the upstream split name. Keep the two cohorts separate. |
| `task` | Released MultiPL-E problem name. Rows are sorted lexicographically within each split. |
| `first_equal_slots` | Space-separated integers, one per retained slot. Value `j` means this slot's executed `programs` string first occurred at zero-based position `j` **within this row**. No normalization. |
| `verdict_bits` | One `0`/`1` per slot, aligned with the IDs. A `1` means archived status `OK` **and** exit code `0`; not an independent claim of semantic correctness. |

Source: [MultiPL-E-completions, pinned revision](https://huggingface.co/datasets/nuprl/MultiPL-E-completions/tree/64df476ca24ffa9e4205827bbdaaa8761df75a71), described by the [dataset authors](https://huggingface.co/datasets/nuprl/MultiPL-E-completions/blob/64df476ca24ffa9e4205827bbdaaa8761df75a71/README.md). The dataset card maps `bigcode_15b_1000m` to StarCoderBase. See also the upstream [projection from execution records](https://github.com/nuprl/MultiPL-E/blob/036f7d5fc64693cc2c28981caf26a15a524a5b51/upload_completions.py) and [pass criterion](https://github.com/nuprl/MultiPL-E/blob/fbee4e2095d64e939c9059be007792e6ea69b72f/pass_k.py).

[provenance.json](provenance.json) records both exact Parquet paths, SHA-256 values, source pool sizes, exclusions and conflicts. The [extractor](../tools/extract.py) fetches only those shards, validates the hashes and array alignment, takes up to 20 stored slots per eligible task, and compares its output byte for byte by default. It never executes any sampled code. No prompt, tests, program, or stdout/stderr is included here. Upstream materials remain subject to their own terms; no upstream license is asserted on their behalf.

The full bits are included so readers can score a chosen plan. The planners do not receive these bits: `mask` separates the two pilot positions' propagated verdicts and public group sizes from a private vector used only to replay judgments. “Private” here denotes the experimental mask, not access control.

In the [result CSV](../results/replay.csv), `den` is a common denominator. `truth_num`, `lower_num`, `upper_num`, `width_num`, and `worst_num` divided by it give the **exact** full score, realized endpoints, realized width, and worst width. Adjacent six-decimal fields are for display and should not be used as outward-rounded bounds. `tasks_finished` counts newly completed tasks; `tasks_partial` counts tasks on which some but not all previously unjudged groups were purchased. For `singleton_sensitivity`, `budget_pct=25` describes the **primary grouped** budget from which the absolute number of queries was copied.

[anytime.csv](../results/anytime.csv) is the exploratory envelope-order comparison. Columns ending in `_exact` are rational numbers in score units; `_pp` columns are rounded percentage points. `loss_exact` compares the returned order with the dynamic program at that horizon; `loss_bound_exact` is computable from the one interrupted envelope segment without the dynamic program.
