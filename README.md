# ObsidianMentor

用 **Obsidian 笔记** 当训练数据，教一个本地小模型讲三件事：**编程与命令行、算数、二进制**。
纯 Python 标准库，零第三方依赖；模型走本机 Ollama，数据不出本机。

介绍视频：<https://www.youtube.com/watch?v=eiROWgsHk-Q>（英文，0:50）
更新视频（电子书喂进模型，会编程命令 / 算数 / 二进制）：<https://youtu.be/gbqMkjNgZb0>（英文，0:59）

## 它怎么工作

```
免费电子书 / 百科  ──fetch──►  Obsidian 笔记（vault/，带 frontmatter、标签、双链）
                                      │
                              index ──┴──► BM25 检索（中文二元字组 + 英文词）
                                      │
                         teach ───────┴──► 大模型出题写解答 → data/sft.jsonl（对话式训练样本）
                                      │
                               model ─┴──► ollama create obsidian-mentor（本地导师）
                                      │
                                ask / eval ──► 检索 + 作答 + 给出处
```

- **笔记就是唯一数据源。** 你自己的 Obsidian 库直接指过来：`--vault "D:\我的库"`。`.md` 的 frontmatter、`[[双链]]`、`#标签`、`## 小节` 都会读进去，按小节切段。
- **蒸馏不训练权重。** `teach` 让教师模型（默认 `qwen2.5:7b`）只依据笔记原文出题、写 80–220 字解答，产出 SFT 样本；`model` 再用 `ollama create` 把这套知识与风格固化成 `obsidian-mentor`。要真正 LoRA 微调，`data/sft.jsonl` 就是现成的 messages 格式数据集。
- **回答带出处。** `ask` 先检索再回答，末尾固定写 `依据：<笔记> § <小节>`。

## 语料（都是公共领域或自由许可）

| 来源 | 主题 | 许可 |
|---|---|---|
| Elements of Arithmetic（Gutenberg #68662） | 算数、四则、分数小数 | Public domain |
| 孫子算經（Gutenberg #24038） | 中国古代算题 | Public domain |
| The Number Concept（Gutenberg #16449） | 数制起源、二进制 | Public domain |
| The Puzzle King: Amusing Arithmetic（Gutenberg #52052） | 口算、趣味算术题 | Public domain |
| The Jargon File 2.9.10（Gutenberg #38） | 黑客术语、shell 与命令文化 | Public domain |
| 维基百科（命令）：命令行界面、Unix shell、Bash、ls、grep、管道、sed、AWK、chmod、tar、ssh、正则表达式、Make、环境变量 | 编程命令 | CC BY-SA 4.0 |
| 维基百科（数制）：二进制、位运算、十六进制、二补数、IEEE 754 | 二进制 | CC BY-SA 4.0 |
| 维基百科（算数）：算术、加法、进位 | 算数 | CC BY-SA 4.0 |

抓取后落在 `vault/books/` 与 `vault/wiki/`，每篇笔记的 frontmatter 里都写了 `source` 和 `license`。

## 用法

```bash
python mentor.py fetch            # 抓语料，写成 Obsidian 笔记
python mentor.py stats            # 27 篇 / 3123 段 / 约 264 万字
python mentor.py index            # 建 BM25 索引
python mentor.py teach --limit 120 # 蒸馏训练样本 → data/sft.jsonl
python mentor.py model            # ollama create obsidian-mentor（同名覆盖旧模型）
python mentor.py ask "十进制的 25 换成二进制是多少，怎么算"
python mentor.py eval --limit 6   # 用蒸馏出的题自测
python mentor.py doctor           # 环境自检
```

自己的库：

```bash
python mentor.py --vault "D:\Notes" index
python mentor.py --vault "D:\Notes" teach --limit 200
```

## 当前结果（本机实测）

模型现在能答三类题，并且都能把出处指回具体书页：

| 科目 | 能力 | 出处落在 |
|---|---|---|
| 编程 / 计算机命令 | shell 命令、grep、管道、位运算 | `vault/wiki/`（CC BY-SA） |
| 算数 | 四则、分数比大小、竖式推导 | `vault/books/gutenberg-68662.md`、`gutenberg-24038.md` |
| 二进制 / 数制 | 十进制↔二进制换算、位权解释 | `vault/books/gutenberg-16449.md`、`vault/wiki/` |

- 库：27 篇笔记、3123 段、2,638,169 字（5 本公共领域电子书 + 22 篇 CC BY-SA 百科）
- 训练样本：104 条（`data/sft.jsonl`，messages 格式，可直投 SFT）；`teach` 按「电子书 / 百科各一半」采样
- 模型：`obsidian-mentor`（FROM `qwen2.5:7b`，temperature 0.2，num_ctx 8192）
- 自测 6 题：4 题关键词重合度 ≥ 0.25（粗评，不作质量结论）

新加的语料会把旧模型顶掉：`python mentor.py model` 用同名 tag 重建，`ollama list` 里 `obsidian-mentor` 的 digest 变了就是新模型在跑，`ask` / `eval` 默认就用它，不需要改任何调用方。

电子书怎么「喂」进去：

1. `mentor.py teach` 的采样对电子书按 1:1 配额，英文关键词（arithmetic / fraction / multiply / binary…）也计入相关度；
2. 电子书原文是英文，中文提问要靠 `mentor/index.py` 里的 `CN_EN` 词表扩写查询（乘→multiply、分数→fraction…）才检索得到，`ask` 于是能引到 `books/` 而不是只引百科；
3. 蒸馏出的问答是中文，所以模型学到的是「用中文讲书里的算法」，出处仍指回原书。

样例：

```
Q  今有物不知其数，三三数之剩二，五五数之剩三，七七数之剩二，问物几何？
A  结论：物数为23。做法：“三、三數之，賸二”，置一百四十…
   依据：books/gutenberg-24038.md § 孫子算經
```

```
Q  1/30 和 14/31 哪个大？怎么比？
A  结论：1/30 比 14/31 小。做法：通分到 930…
   依据：books/gutenberg-68662.md § Elements of Arithmetic
```

## 目录

```
mentor.py            CLI 入口
mentor/vault.py      Obsidian 库读取：frontmatter / 标签 / 双链 / 按小节切段
mentor/corpus.py     语料抓取与清洗（Gutenberg 头尾、维基模板与重定向）
mentor/index.py      BM25 检索（中文二元字组 + 数字 + 中英同义扩写）
mentor/teach.py      蒸馏：出题、写解答、写 JSONL
mentor/ask.py        检索 + 回答 + 自测
mentor/model.py      Modelfile 生成与 ollama create
tests/test_core.py   11 个单测（不联网、不调模型）
vault/               Obsidian 库（books/ 电子书、wiki/ 百科）
data/                sft.jsonl / index.json / sources.json
Modelfile            由 mentor.py model 生成
```

## 边界

- 不是从零预训练，也不改权重：知识靠检索、风格靠蒸馏样本与系统提示。想要真微调，拿 `sft.jsonl` 去跑 LoRA。
- 只取授权范围内的数据：公共领域电子书 + CC BY-SA 百科；不抓整本受版权保护的书籍。
- 模型仍会胡说：`ask` 强制带出处，读答案先看出处；`eval` 只是关键词重合度的粗评。

## 许可

代码 MIT。语料各自沿用原许可（见上表与每篇笔记 frontmatter）。
