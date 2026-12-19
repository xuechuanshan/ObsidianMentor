"""检索：中文按二元字组切、英文按词切，BM25 排序。纯标准库。"""
from __future__ import annotations

import json
import math
import re
from collections import Counter

WORD_RE = re.compile(r"[a-zA-Z_][a-zA-Z0-9_\-\.]*")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def tokenize(text: str) -> list[str]:
    text = text.lower()
    tokens = [w for w in WORD_RE.findall(text) if len(w) > 1]
    cjk = "".join(CJK_RE.findall(text))
    tokens += [cjk[i:i + 2] for i in range(len(cjk) - 1)]
    if len(cjk) == 1:
        tokens.append(cjk)
    return tokens


class Index:
    def __init__(self, chunks: list[dict], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        self.docs = [tokenize(c["text"] + " " + c.get("heading", "") + " " + c.get("title", "")) for c in chunks]
        self.lens = [len(d) for d in self.docs]
        self.avg = (sum(self.lens) / len(self.lens)) if self.lens else 0.0
        self.tf = [Counter(d) for d in self.docs]
        df: Counter = Counter()
        for tf in self.tf:
            df.update(tf.keys())
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - v + 0.5) / (v + 0.5)) for t, v in df.items()}

    def search(self, query: str, k: int = 5) -> list[dict]:
        q = tokenize(query)
        scores = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            for t in q:
                if t not in tf:
                    continue
                f = tf[t]
                denom = f + self.k1 * (1 - self.b + self.b * self.lens[i] / (self.avg or 1))
                s += self.idf.get(t, 0.0) * f * (self.k1 + 1) / denom
            if s > 0:
                scores.append((s, i))
        scores.sort(reverse=True)
        out = []
        for s, i in scores[:k]:
            item = dict(self.chunks[i])
            item["score"] = round(s, 3)
            out.append(item)
        return out

    def save(self, path: str) -> None:
        json.dump({"chunks": self.chunks}, open(path, "w", encoding="utf-8"), ensure_ascii=False)

    @classmethod
    def load(cls, path: str) -> "Index":
        return cls(json.load(open(path, encoding="utf-8"))["chunks"])


def build(chunks: list[dict], path: str) -> Index:
    idx = Index(chunks)
    idx.save(path)
    return idx
