# Which Outputs Should We Grade?
**Minimax Audits for Frozen-Pool pass@k** · Luke6B · 研究预印本 v0.1 · 2026-11-28 · 未经同行评审

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24625358.svg)](https://doi.org/10.5281/zenodo.24625358)

[英文论文（PDF）](paper.pdf) · [中文论文导读与证明](PAPER.zh-CN.md) · [查新记录](DEEP_RESEARCH_prior-art.md) · [逐项结果](results/replay.csv)

模型已经为每道题生成了一批答案。现在钱只够给一部分补判：该判哪些，才能让这批答案的 `pass@k` 分数尽可能确定？

关键是数**还有多少组由 k 个答案组成的集合，可能过、也可能不过**。对于同一批补判对象，只要其中一个从“不通过”改为“通过”，就可能排除一些悬而未决的集合，却不会产生新的。因此，最坏情况只需算一条路径：新判的全部不通过。利用这条路径可以证明，预先排好的计划就能达到任何自适应策略的最坏情况最优值。题内可共用判定时有精确算法；允许跨题共用时，即使 `k=2`，求最优计划也已是 NP-hard。

### 回放结果

来源是 [MultiPL-E 公开判分档案](https://huggingface.co/datasets/nuprl/MultiPL-E-completions/tree/64df476ca24ffa9e4205827bbdaaa8761df75a71)中的 StarCoderBase。同样的 161 道 Python HumanEval 题，每个温度每题取前 20 次，共 6,440 个输出。先看每题前两个位置的判定，再花剩余未判组数四分之一的预算。下表是 `pass@5`；**宽度越小，保证越强**。

| 温度 | 额外判几组 | 轮询：最坏宽度 | 单步贪心：最坏宽度 | 最优：最坏宽度 | 最优计划实际得到的区间 |
|---|---:|---:|---:|---:|---:|
| 0.2 | 273 | 0.5383 | 0.3711 | **0.3541** | [0.3354, 0.6888] |
| 0.8 | 664 | 0.8433 | 0.6190 | **0.5893** | [0.2459, 0.8353] |

揭开全部存档标签，真实的**批内分数**分别是 0.4152 和 0.4729。只判四分之一时，连最优计划的区间都还重叠，不能据此给两个温度排先后。这不是模型准确率提升，也不是 95% 置信区间。

如果预算可能中途被砍，还可以只排一次顺序。对固定的 `k` 和 `m` 道等权题，这个顺序在**任意停止预算**下，比为该预算量身定做的最优计划最多多留 `1/m` 的宽度。161 题时是 0.622 个百分点以内；[补充回放](results/anytime.csv)的 36 个设置中，最大实际差额为 0.3490 个百分点。

![两个温度下，不同补判预算所能保证的剩余区间宽度](results/frontier.svg)

### 离线复现

在仓库根目录运行；Python 3.10+，核心复现只用标准库，不需要 GPU、密钥或网络。

```sh
python -m unittest discover -s tests -v
python reproduce.py
```

第一条独立枚举候选子集、标签和自适应查询树；第二条重算 114 行主回放、36 行补充对照和图表，逐字节比对随仓库提供的文件，不会覆写。`python reproduce.py --write` 用于主动重新生成这些文件。

### 用自己的任务试算

```python
from audit import Task, bounds, optimal_plans

# Each tuple lists the sizes of still-ungraded groups, largest first.
tasks = [Task(passes=1, failures=1, weights=(2, 1, 1)),
         Task(passes=0, failures=3, weights=(3,))]
plan = optimal_plans(tasks, k=2, budgets=[2])[2]
lo, hi = bounds(tasks, 2, plan)  # interval on the worst (all-fail) path
print(plan, hi - lo)             # (1, 1) 7/30
```

`plan[i]` 是第 `i` 题要判的组数，从该题权重最大的组起取。拿到判定后，传 `verdicts=`（每题按所选组顺序排列的 0/1 序列）即可算实际区间。若同一文本的判定不保证一致，用全 1 的权重，不要合并。这个求解器只接收题内互不跨题的组。

### 数据与排版

[回放协议](PROTOCOL.md)记录截断、初始揭晓、并列处理、预算和基线；[数据说明](data/README.md)记录来源、字段和 SHA-256。仓库不含题面或模型程序，不执行模型输出。[Typst 稿源](paper.typ)直接读取结果表绘制论文中的两张表，并嵌入同一张矢量图。

如需从上游重新提取数据或重编 PDF，在独立虚拟环境中运行：

```sh
python -m pip install -r tools/requirements.txt
python tools/extract.py       # downloads two pinned shards and verifies the local projection
python tools/build_pdf.py     # builds paper.pdf with bundled fonts
```

### 发布与许可说明

当前版本由 **Luke6B** 在 AI 辅助下完成，尚无独立人工复核；论文与查新记录均不主张全球首创或机构背书。归档 DOI：[10.5281/zenodo.24625358](https://doi.org/10.5281/zenodo.24625358)（跨版本总 DOI：[10.5281/zenodo.24625357](https://doi.org/10.5281/zenodo.24625357)）。

本仓库采用双许可协议：
- **代码**（`audit.py`、`reproduce.py`、`tests/`、`tools/`、`.github/`）：基于 [MIT License](LICENSE) 开源；
- **论文文稿、文档与生成结果**（`paper.typ`、`paper.pdf`、`PAPER.zh-CN.md`、`README.md`、`PROTOCOL.md`、`DEEP_RESEARCH_prior-art.md`、`data/README.md`、`references.bib`、`results/*`）：基于 [CC BY 4.0](LICENSE-CONTENT) 授权。

上游数据投影的来源与原有条款说明见 [data/README.md](data/README.md)。
