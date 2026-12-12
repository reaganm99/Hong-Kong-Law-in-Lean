# 香港本地法例的 Lean 形式化研究与首轮核查

查新日为 2026 年 12 月 12 日，法例目录取 2026 年 12 月 7 日香港律政司快照。下载后打开[离线中英目录](output/香港法例全库索引.html)或查阅[逐章表](data/catalogue.csv)。范围只取香港，研究对象为本地成文法。官方文书包中的《基本法》保留在原始数据里，未计入本地条例及附属法例统计。

## 有人做过什么

**已发现大规模收集与对齐、全库版本整理、具体法例的 Lean 模型以及双语勘误。** 此次尚未核实任何公开项目已将香港全部本地成文法逐款翻译成可执行语义并做跨法例验证。公开信息不能排除未公开工作，也不能支持“全球首创”的主张。

| 先行项目 | 证据和可复用范围 |
|---|---|
| [Kit、Liu、Sin、Webster，2005](https://aclanthology.org/I05-4010/) | 香港法律双语语料的提取与细粒度对齐有长期研究基础。 |
| [Lexifina 的英文历史库](https://github.com/lexifina/hong-kong-law/tree/229d0dd0665358ee3dbd95d014765155e143dcb0) | 复点[原始目录](https://github.com/lexifina/hong-kong-law/blob/229d0dd0665358ee3dbd95d014765155e143dcb0/caps.csv)得到 2,912 章、14,318 个版本。该版截至 2026 年 8 月初，按有历史版本的英文法例选取。[本地对照](source/lexifina_numbers.tsv)仅保留章号和版本数。 |
| [香港薪俸税 Lean 4](https://github.com/lexifina/lean-tax-models/blob/f74a18be9db5b81abcbe1519f0cce904063b4043/global/asiapac/cn-hk/lean/CnhkGlobal/Salaries.lean) | 包含 assess 等函数和税率表良构定理。已有将香港本地法例写成 Lean 的先例。 |
| [HK e-Legislation errata](https://github.com/stupidzhg/hkel-errata-2026-11/tree/d90de456fc29fbafb23e6db033519b5364bb785b) | 2026 年 11 月公布 15 项文本勘误线索和 1 项另列的草拟差异。本项目复现作者的 P1-01，归功原报告，未查证律政司采纳情况。 |
| [Legal Math Modeling](https://github.com/laubeing-droid/legal-math-modeling/tree/ca4f52a5425d1fbedc8deac8df9e1e92967ad1c3) | 自述跨法域对齐涉及港方 208 条，不能据此推算有 208 部法律完成可执行化。 |
| [HK legislation parsing](https://github.com/Xiang-CH/hk-legislation-parsing)、[检索工具](https://github.com/66666-design/hk-legislation-query)、[HKLaw MCP](https://github.com/keatko/HKLaw-mcp) | 已有解析、目录检索、原文定位工具。 |

检索覆盖公开网页、论文索引、GitHub 仓库名、说明、部分提交及实际源文件，包括香港法例、香港法律、HKeL、Hong Kong legislation、laws of Hong Kong、Lean 4、theorem prover、formal verification、subsidiary legislation、rules as code 等组合。没有穷尽所有论文库。没有重新编译第三方项目。

## 实际核对的范围

[官方当前版目录](https://data.gov.hk/en-data/dataset/hk-doj-hkel-list-of-legislation-current)、[批量 XML](https://data.gov.hk/en-data/dataset/hk-doj-hkel-legislation-current)和[字段字典第 5 页](https://www.elegislation.gov.hk/datagovhk/hkel_list_json-dictionary_en.pdf#page=5)配套使用。目录的“当前版本”表示各章最新编订记录，包含失效章。

| 目录分类 | 代码 1 生效 | 代码 5 暂停 | 未生效 | 不再生效 | 合计 |
|---|---:|---:|---:|---:|---:|
| 条例 O | 723 | 0 | 2 | 115 | 840 |
| 附属法例 S | 1,574 | 4 | 22 | 672 | 2,272 |
| O 和 S | 2,297 | 4 | 24 | 787 | 3,112 |

- 大类 InEffect 中有四项细码为暂停，分别为 372A、372B、372D、372E。另列的 [62 份 I 类文书](data/instruments.csv)含《国歌条例》A405 等本地法例、议事规则、全国性文件等。全部纳入双语索引，尚须逐件甄别适用范围。近期未编章法例、修订及实施公告还须对照[政府宪报](https://www.gld.gov.hk/egazette/)。普通法和全部判例不属于这个目录。故 2,297 不能称为香港全部有效法律的总数。
- 两语共 8 个 ZIP，均按官方文件大小及 SHA-256 核对。3,174 × 2 = 6,348 份 XML 全部按目录对应入库。I 类文件在包内的两级名称省略目录中的 cap_ 前缀，已单独处理。[校验清单](data/checksums.json)和[正文统计](data/xml_stats.json)保留口径。标准化文本便于检索，表格、图像、公式及核证版内容须回查原件。
- [历史库差集](data/history_gap.csv)有 200 个 O/S 章号，其中 27 个是细码 1。比较只使用章号，两个来源的时间与口径不同。不能将差异一概视为漏收。
- 代码 1 范围内，两语正文分别有 58,031 个英文、57,891 个繁中 section 节点，已排除附表与嵌入引文。章级状态不自动传给条文。发现 [48 章两语 section 总数有差别](data/structure_review.csv)、[37 份 XML 内部编号与目录不符](data/xml_number_review.csv)，后一统计包括两语和所有状态。结构差异可能源于排版或元数据问题，尚未认定任何法律冲突。

## Lean 证明的边界

1. [Audit.lean](HKLaw/Audit.lean) 在两语投影文件上核验章号、母法、分类、状态大类及细码、版本字段、铅笔标记和当前版标志。代码 1 的每项附属法例均找到代码 1 的条例母法。仅看母法状态会错误纳入[430 项已失效附属法例](data/former_with_live_parent.csv)。这不证明授权充分，也不证明所有内容合法。
2. [LegCo.lean](HKLaw/LegCo.lean) 针对[第 542 章第 7 条](https://www.elegislation.gov.hk/hk/cap542!zh-Hant-HK)的单一选举日情形，区分指定、刊宪及选举日期，分别处理缺证、确认无公告、日期不符。三个月的截止日由外部提供。
3. [Time.lean](HKLaw/Time.lean) 处理[筛查结果](data/threshold_review.csv)。对 2,297 章运行有限词表，匹配同章、同节点类型且 temporalId 各自唯一、两语各有一个匹配、单位数值和方向一致的期限表达。只取首个子节点之前的文字。命中 608 章共 2,075 对；其余章不可据此判断一致性。正规式可能误认上下文、否定和生效范围。针对该批表达，程序验证唯一的严格与非严格界点差异是第 155L 章第 205(1) 条。具体见[英文](https://www.elegislation.gov.hk/hk/cap155L!en)和[繁中](https://www.elegislation.gov.hk/hk/cap155L!zh-Hant-HK)。英文的局部期限条件包括恰好一年，中文排除。其余必要条件用参数表示，第 (2) 款的排除情形另计。此结果不能独立判定一笔应收项目能否获得认可。按[律政司双语法律说明](https://www.doj.gov.hk/tc/our_legal_system/law_in_the_hksar.html)，香港本地法例两语同等真确，不能自动把某种语言设为优先。

本项目使用 Lean 4.24.0 自带 Std。大规模有限运算使用 native_decide，依赖 Lean 本机编译链。Python 负责下载、校验、XML 解析和候选匹配，这些步骤以及自然语言到数学谓词的选择未在 Lean 内证明正确。适用条件、权利义务、例外和跨条款效力还须逐项建模。

## 复查和使用

仓库包含两份官方目录、全部 Lean 输入、源码、审查表和离线索引。原始 ZIP（约 1.8 GiB）和衍生 SQLite 数据库（约 323 MiB）不随仓库发布。官网文件会更新，缺少原始 ZIP 时如哈希不同，程序会中止，避免混用版本。

```sh
# 在仓库根目录运行。安装 Lean 4.24.0 后可离线核对目录并编译。
python3 -B build_catalog.py --index-only
lake build
python3 -B make_reader.py

# 以下两条需要八个官方压缩包。--fetch 仅在缺失或不匹配时请求官方地址。
python3 -B build_catalog.py --fetch
python3 -B parse_text.py

# 有数据库即可离线查询、重跑候选筛查并重新构建。
python3 -B lookup.py 542 s7
python3 -B lookup.py 155L s205_1
python3 -B screen.py
lake build
```

数据来源为香港特别行政区政府律政司 Hong Kong e-Legislation，经 DATA.GOV.HK 提供。原始数据及其副本的知识产权属于香港特别行政区政府及相关机构。适用[数据使用条款](https://data.gov.hk/en/terms-and-conditions)。本项目为独立研究，未获政府背书。不得将索引视作核证法律文本。
