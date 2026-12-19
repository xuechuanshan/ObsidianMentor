"""核心逻辑的单测（不联网、不调模型）。"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mentor import corpus, index, vault  # noqa: E402


class TestVault(unittest.TestCase):
    def test_frontmatter_and_tags(self):
        text = ("---\ntitle: 二进制入门\ntags: 二进制 编程\nsource: x\n---\n# 二进制入门\n\n## 位权\n\n"
                "每一位是 2 的幂，从右往左依次是 1、2、4、8、16，所以 1011 等于 8+0+2+1=11。#笔记\n")
        meta, body = vault.parse_frontmatter(text)
        self.assertEqual(meta["title"], "二进制入门")
        self.assertIn("位权", body)
        note = vault.Note(path="a.md", title="二进制入门", body=body, tags=["二进制", "编程"])
        chunks = vault.chunk_note(note, size=200)
        self.assertTrue(chunks)
        self.assertTrue(all(c["heading"] == "位权" for c in chunks))

    def test_links_are_kept_as_titles(self):
        note = vault.Note(path="b.md", title="shell", body="## 命令\n\n用 [[ls 命令|ls]] 看目录。\n" + "内容" * 40)
        chunks = vault.chunk_note(note)
        self.assertIn("ls", chunks[0]["text"])
        self.assertNotIn("[[", chunks[0]["text"])

    def test_chunk_min_length(self):
        note = vault.Note(path="c.md", title="t", body="## 小节\n短")
        self.assertEqual(vault.chunk_note(note), [])


class TestCorpus(unittest.TestCase):
    def test_strip_gutenberg(self):
        raw = "前言\n*** START OF THE PROJECT GUTENBERG EBOOK X ***\n正文内容\n*** END OF THE PROJECT GUTENBERG EBOOK X ***\n许可"
        out = corpus.strip_gutenberg(raw)
        self.assertIn("正文内容", out)
        self.assertNotIn("GUTENBERG", out)

    def test_clean_wikitext(self):
        raw = "'''算术'''是[[数学]]的分支。{{cite web|url=x}}\n== 四则运算 ==\n* 加法\n* 减法\n[[Category:数学]]"
        out = corpus.clean_wikitext(raw)
        self.assertIn("算术是数学的分支", out)
        self.assertIn("## 四则运算", out)
        self.assertNotIn("{{", out)
        self.assertNotIn("Category", out)


class TestIndex(unittest.TestCase):
    def setUp(self):
        self.chunks = [
            {"id": "1", "path": "wiki/binary.md", "title": "二进制", "heading": "位权",
             "text": "二进制每一位是 2 的幂，例如 1011 等于 11。", "tags": [], "source": "", "license": ""},
            {"id": "2", "path": "wiki/shell.md", "title": "命令行", "heading": "ls",
             "text": "ls 用来列出目录内容，ls -l 显示详细信息。", "tags": [], "source": "", "license": ""},
            {"id": "3", "path": "books/arith.md", "title": "算术", "heading": "加法",
             "text": "加法把两个数合成一个数，进位从低位开始。", "tags": [], "source": "", "license": ""},
        ]
        self.idx = index.Index(self.chunks)

    def test_binary_query(self):
        hits = self.idx.search("二进制 1011 是多少", k=2)
        self.assertEqual(hits[0]["path"], "wiki/binary.md")

    def test_command_query(self):
        hits = self.idx.search("怎么列出目录 ls -l", k=1)
        self.assertEqual(hits[0]["path"], "wiki/shell.md")

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "idx.json")
            index.build(self.chunks, p)
            idx2 = index.Index.load(p)
            self.assertEqual(len(idx2.chunks), 3)

    def test_empty_query(self):
        self.assertEqual(self.idx.search("zzz 不存在", k=3), [])

    def test_expand_cn_to_en(self):
        self.assertIn("multiply", index.expand("89 乘以 200 是多少"))
        self.assertIn("fraction", index.expand("1/30 和 14/31 哪个大"))

    def test_numbers_become_tokens(self):
        self.assertIn("89.4208", index.tokenize("89.4208 乘以 200"))
        hits = self.idx.search("1011 是多少", k=1)
        self.assertEqual(hits[0]["path"], "wiki/binary.md")


if __name__ == "__main__":
    unittest.main()
