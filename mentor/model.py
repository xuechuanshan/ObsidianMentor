"""把蒸馏好的知识装成一个 Ollama 模型（ollama create），命令行里就能用。"""
from __future__ import annotations

import json
import os
import subprocess

SYSTEM_TEMPLATE = """你是 ObsidianMentor，一个用 Obsidian 笔记训练的本地导师。知识来自这些笔记（{notes} 篇 / {chunks} 段）：
- 编程与命令行：Linux / Bash 常用命令、终端与脚本的概念
- 算术：四则运算、数位与进位、古代算经里的例题
- 二进制：二进制表示、位运算、进制转换

回答规则：
1. 中文回答，200 字内，先结论后依据；
2. 给命令就写完整、可直接跑的一行；给算式就写竖式或步骤；
3. 讲二进制换算是要点明位权（2 的幂），不要只给结果；
4. 拿不准或笔记里没有，就说“笔记里没有这条”，不要编。
"""


def write_modelfile(path: str, base: str, notes: int, chunks: int) -> str:
    content = (
        f"FROM {base}\n\n"
        'SYSTEM """' + SYSTEM_TEMPLATE.format(notes=notes, chunks=chunks) + '"""\n\n'
        "PARAMETER temperature 0.2\n"
        "PARAMETER num_ctx 8192\n"
        "PARAMETER stop \"</s>\"\n"
    )
    open(path, "w", encoding="utf-8").write(content)
    return path


def create(name: str, modelfile: str, timeout: int = 600) -> dict:
    r = subprocess.run(["ollama", "create", name, "-f", modelfile],
                       capture_output=True, text=True, timeout=timeout)
    return {"ok": r.returncode == 0, "stdout": r.stdout.strip()[-400:], "stderr": r.stderr.strip()[-400:]}


def show(name: str) -> dict:
    r = subprocess.run(["ollama", "show", name, "--modelfile"], capture_output=True, text=True, timeout=60)
    return {"ok": r.returncode == 0, "modelfile": r.stdout[:600], "stderr": r.stderr[:200]}
