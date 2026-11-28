# 查新记录：固定候选池的 pass@k 判分预算

检索与核对日期：2026-11-28。范围是支持本研究短文的定向查新，不是系统综述，也不是学术优先权证明。下列 21 项是纳入定位的来源，包含论文、作者发布的数据和实现；同一团队的论文与数据不算独立验证。

**结论。** `pass@k` 公式、把未知结局分别置为最坏和最好、给重复答案复用标签、整数资源分配动态规划、最密子图的困难性，都不宜作为原创点。可独立检验的主张要窄得多：**对一批已经存在的、约束已写清楚的输出，为了最小化额外判分后的最坏剩余区间，哪些标签应该买？** 正文给出上下界相等的证明，而不是从“没人用这个关键词”推断原创性。

## 1. 哪个“固定”固定了什么？

**区分目标的把握：高。** Kulal 等人用有限次程序尝试评估是否解决题目 [1]；Chen 等人给出了从 $n$ 个候选、$c$ 个通过计算 `pass@k` 的组合公式 [2]。对实际存储的 $n$ 个位置，组合式只是在数 $k$ 元子集；把它当作模型未来输出的无偏估计，则多加了一层生成实验。本文刻意只研究前一个量。试题列表、生成次数、生成出的具体答案、判分标签，四者不能只用“fixed benchmark”一笔带过。

Kazdan 等人问，生成预算很少时怎样分给不同题，从而预测远大于已观测深度的表现 [3]。Singh 与 Singh 则问，在随机题目、给定题目难度后为二项采样的模型里，整个固定深度计数分布能识别哪些总体量 [4]。这两项工作都直接涉及 `pass@k` 和预算；后一项连“固定”“识别区间”都与本文相近。但本文不补不存在的第 21 份答案，只在已有的 20 份中补标签。即便所有标签揭开，本文的区间会缩为一个点，未来模型的生成成功率仍然未知。

**最容易误认成同一工作的文献是 Sarkar 与 Baichoo [5]。** 它讨论固定试题、最小最大意义的认证成本、正确性查询和存储池回放。第 2 节定义的目标是条件于题目的期望曲线；输出的置信带需以至少 $1-\delta$ 的概率同时覆盖多个生成预算。第 7.2 节明确讨论了同题同答案只付一次判分成本，第 7.6 节还优化了标签抽样分配。因此不能说“首次提出用判分预算认证 pass@k”或“首次缓存重复答案”。本稿要覆盖的是**给定本次观测记录后每一种仍然可能的标签补全**，不是另一个带覆盖概率的曲线。一个 95% 的带子比我们的范围小，不构成反例。

## 2. 缺失标签与主动获取

**基础思想的归属：高。** 不假定未观测结局与观测结局相似，而只用结局的取值范围作界，是部分识别的经典做法 [6]。信息检索已有非常贴近的先例：Moffat 和 Zobel 的 RBP 能用未判文档的剩余权重描述评测不确定性 [7]。Carterette 等人把建评测集与选择下一批相关性判断结合起来，借可能文档判定的分布来得到有指定置信度的排序 [8]。差异不在于是否承认未判文档，而在于一条查询能消掉哪一份不确定性：线性指标上，一个位置有自己的权重；`pass@k` 的一次保证收益可能非得等一整个失败子集都被判完才出现。

另一路工作主动选择标签来估计模型风险。Kossen 等人专门讨论自适应选点引入的偏差和可达到的方差改进 [9]。Waudby-Smith 与 Ramdas 针对不放回抽样构造随时可看的置信序列 [10]；Wu、Nair 与 Candès 在有限题库上结合历史信息、主动查询和频率学置信区间 [11]。这些方法不是本文实验里应该“击败”的基线：它们被允许利用抽样分布并接受给定的不覆盖概率。反之，要求每份补全都被覆盖会付出实实在在的宽度代价。正文保留了很宽的结果，不能以“保守”二字掩盖这项代价。

## 3. 哪部分是已有优化问题？

**算法归因：高。** 各题花费共享同一个整数预算、各题收益相加时，动态规划就是标准资源分配 [12]。边际贪心的经典适用性取决于目标和约束结构，不能把凹收益下的结论搬到这里 [13]。新出现的对象是题内收益表：全失败路径上收益正比于“买后已知失败的 $k$ 元子集数”减去“买前已知失败的 $k$ 元子集数”。它甚至允许第一条查询零保证收益、第二条才有正收益。正文特意用所有题大小相同、权重全为 1、固定 `k=2` 的族，避免靠不同成本或恶意并列规则制造反例。

跨题共享时，每个未确定的 $k$ 元子集只在它涉及的所有未知组都被购买后贡献保证收益。把这些组看成顶点，就是选顶点让尽量多的超边**被完整包含** [14]，而不是常见的“只要覆盖一个端点就得分”。每题只做一条边即可嵌入最密定长子图 [15]，满边阈值对应经典的团问题 [16]。困难性来自这个已知问题；本稿贡献是指出它已经藏在一个很受限的评测协议里。没有声称提出了新的图复杂性分类或近似下界。

补充分析使用的上凹包是多选背包线性松弛的经典思路 [21]，不是新发明的松弛算法。额外保证来自这里的两个事实：在每一个整数预算的前缀至多有一个题目处于段内；一个题目的全部收益最多占宏平均的 $1/m$。相应结果是在观察主回放后加入的，已单列为探索性对照。

## 4. 实证能支持多强的结论？

**归档数据与计算的把握：高；外推把握：低。** MultiPL-E 论文给出基准背景 [17]，StarCoder 论文给出模型背景 [18]。这两篇论文本身都不能证明本次回放的标签数或区间宽度；数字来自固定修订的两个数据分片 [19]，通过规则另与实际源代码 [20] 核对，而非从论文截图抄录。用文件中的 `programs` 判定题内精确相同，不用输出、异常名、最终是否通过来聚类。这避免了让被遮住的标签悄悄替计划提供分组信息。

两份分片并不是两个独立基准，都是同一批题、同一模型。更低温度的存档中重复程序更多，这是对这两份文件的描述，不能用来估计所有解码器的温度效应。重复程序在保留部分恰好没有二元判定冲突，也不等于执行器从不会波动。若未来数据存在冲突，[协议](PROTOCOL.md)规定放弃有冲突分片的整组共享假设，不允许用完整标签挑出“能合并的好例子”。另报告同一绝对预算下每个位置单独判的敏感性结果。

## 5. 查找和反证路径

检索分两轮。第一轮从公式、已有识别结果、判分预算和可复用数据入手；第二轮故意去找最可能推翻“新方法”的非 LLM 工作：不完整相关性判断、主动测试、非凹资源分配和最密子超图。使用 arXiv 条目和正文、期刊或出版社页面、Crossref DOI 元数据、作者发布的数据卡和源码。对内容有实质影响的对比回到正文或实际实现；不把网页摘要、引用次数、排行榜成绩当作证明。

代表性查询包括 `pass@k incomplete evaluation partial labels evaluation budget`、`pass@k estimating budget adaptive allocation`、`pass@k worst-case unjudged completions auditing fixed grading budget`、`fixed-rollout pass@k evaluations identify`、`minimax label acquisition finite population active testing`、`optimistic pessimistic incomplete relevance judgments residual`、`minimal test collections retrieval evaluation`、`one grade per distinct answer`（正文小节）、`resource allocation marginal greedy concavity`、`densest k-subhypergraph contained hyperedges`、`MultiPL-E completions statuses exit_codes`。在 arXiv 摘要字段中，组合 `pass@k` 与 `missing labels / ungraded / partially labeled / incomplete grading` 返回 0 条；改用 `certifying scaling curves` 方向才定位到 [5]。这正是不能把零命中写成“首次”的原因。

核对后收窄了三个表述：把“模型的成功概率”改成“这批位置的子集比例”；把“自适应没用”改成“对规定预算下的最坏终局宽度无优势”；把“解决了判分分配”改成“精确解决题内共享、单位成本情形”。尚未排除其他领域用不同术语给出更一般的结论。对外投稿前，最值得请审稿人复核的是查询复杂性和检索评测这两条文献线，而不只是最新的 LLM 排行榜。

## 来源与定位

下列项目均为一级来源（作者论文、正式出版元数据或作者发布的数据/代码），并不表示每一项都经过同行评审。arXiv 条目按预印本使用。经典方法按其原发表年份引用；检索日期相同，不把年份当作结论强度。

| 编号 | 来源 | 此处用来核对什么 |
|---|---|---|
| [1] | Kulal 等，2019，[SPoC](https://arxiv.org/abs/1906.04908) | 多次程序尝试中是否成功的早期背景。 |
| [2] | Chen 等，2021，[Evaluating Large Language Models Trained on Code](https://arxiv.org/abs/2107.03374) | §2.1 用总候选数和通过数计算组合式；不归为本稿贡献。 |
| [3] | Kazdan 等，2025，[Efficient Prediction of pass@k Scaling](https://arxiv.org/abs/2510.05197) | 预测大采样深度、动态分配生成预算。 |
| [4] | Singh 与 Singh，2026，[What Fixed-Rollout pass@k Evaluations Can Identify](https://arxiv.org/abs/2609.09245v1) | 核对其估计对象及超出已观测深度时的识别问题。 |
| [5] | Sarkar 与 Baichoo，2026，[Cheap to Draw, Expensive to Trust](https://arxiv.org/html/2609.40190v1) | §2 的概率量词与 §7.2、§7.6 的重复判定和分配。 |
| [6] | Manski，1989，[Anatomy of the Selection Problem](https://doi.org/10.2307/145818) | 未观测结局仅受支持集约束的基础思想。 |
| [7] | Moffat 与 Zobel，2008，[Rank-Biased Precision](https://doi.org/10.1145/1416950.1416952) | 不完整相关性判断下的残余量。 |
| [8] | Carterette、Allan 与 Sitaraman，2006，[Minimal Test Collections](https://doi.org/10.1145/1148170.1148219) | 选择待判断文档并评估排序置信度。 |
| [9] | Kossen 等，2021，[Active Testing](https://proceedings.mlr.press/v139/kossen21a.html) | 选点偏差与风险估计方差，不是确定性证书。 |
| [10] | Waudby-Smith 与 Ramdas，2020，[Confidence Sequences for Sampling Without Replacement](https://arxiv.org/abs/2006.04347) | 同时覆盖依赖抽样设计，不能与逐标签全覆盖混称。 |
| [11] | Wu、Nair 与 Candès，2026，[Efficient Evaluation of LLM Performance with Statistical Guarantees](https://arxiv.org/abs/2601.20251v4) | 按核对的 v4 表述为渐近频率学覆盖。 |
| [12] | Ibaraki 与 Katoh，1988，[Resource Allocation Problems](https://mitpress.mit.edu/9780262090278/resource-allocation-problems/) | 固定总资源的离散分配、动态规划和贪心。 |
| [13] | Federgruen 与 Groenevelt，1986，[The Greedy Procedure for Resource Allocation Problems](https://doi.org/10.1287/opre.34.6.909) | 贪心最优需要结构条件；不引用为本稿反例的证明。 |
| [14] | Chlamtáč 等，2018，[The Densest k-Subhypergraph Problem](https://doi.org/10.1137/16M1096402) | 被选顶点集完整包含的超边数。 |
| [15] | Feige 等，2001，[The Dense k-Subgraph Problem](https://doi.org/10.1007/s004530010050) | 给定顶点预算最大化诱导边数。 |
| [16] | Karp，1972，[Reducibility among Combinatorial Problems](https://doi.org/10.1007/978-1-4684-2001-2_9) | 团判定问题的经典复杂性来源。 |
| [17] | Cassano 等，2023，[MultiPL-E](https://doi.org/10.1109/TSE.2023.3267446) | 基准设计与出处，不从论文推算本稿数据。 |
| [18] | Li 等，2023，[StarCoder](https://arxiv.org/abs/2305.06161) | 区分 StarCoder 与 StarCoderBase。 |
| [19] | MultiPL-E 项目，[固定版数据卡](https://huggingface.co/datasets/nuprl/MultiPL-E-completions/blob/64df476ca24ffa9e4205827bbdaaa8761df75a71/README.md) | 模型别名、温度和分片命名；文件哈希见[数据来源清单](data/provenance.json)。 |
| [20] | MultiPL-E 项目，[固定版判分代码](https://github.com/nuprl/MultiPL-E/blob/fbee4e2095d64e939c9059be007792e6ea69b72f/pass_k.py) | `status == "OK"` 与 `exit_code == 0` 是“且”，不是“或”。 |
| [21] | Sinha 与 Zoltners，1979，[The Multiple-Choice Knapsack Problem](https://doi.org/10.1287/opre.27.3.503) | 多选背包及其线性松弛；为补充顺序提供算法背景。 |
