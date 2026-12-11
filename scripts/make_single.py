#!/usr/bin/env python3
"""把仓库合并成单文件技能：python3 scripts/make_single.py（在仓库根目录跑，覆盖 X审判者-单文件技能.md）"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = [
    ("SKILL.md", "主技能"),
    ("references/法条-公开版.md", "法条"),
    ("references/判定手册.md", "判定手册"),
    ("references/校准自测.md", "校准自测"),
    ("references/数据包解析手册.md", "数据包解析手册"),
    ("references/网页规格.md", "网页规格"),
    ("references/空间规格.md", "空间规格"),
]
FILES = [
    ("scripts/parse_archive.py", "python"),
    ("scripts/merge_verdicts.py", "python"),
    ("scripts/build_html.py", "python"),
    ("scripts/demo_data.py", "python"),
    ("templates/审判台.html", "html"),
]


def read(p):
    return open(os.path.join(ROOT, p), encoding="utf-8").read().rstrip() + "\n"


def main():
    out = ["# X审判者（公开版·单文件技能）\n",
           "这是仓库 Rick-newbit/x-judge 的全部内容合并成的一个文件，给只能收一个文件的 AI 用。\n",
           "**先把附录里的每个文件按标注的路径原样写到磁盘**（`scripts/…`、`templates/…`，保持目录结构，内容一字不改），"
           "文中提到的 `references/…` 都在本文件对应的章节里。然后从「主技能」的第零步开始照做。\n",
           "## 目录\n"]
    for p, t in DOCS:
        out.append(f"- {t}（`{p}`）")
    for p, _ in FILES:
        out.append(f"- 附录：`{p}`")
    out.append("")
    for p, t in DOCS:
        out += ["\n---\n", f"<!-- 文件：{p} -->", f"# 【{t}】`{p}`\n", read(p)]
    for p, lang in FILES:
        out += ["\n---\n", f"# 【附录】`{p}`\n", f"写到磁盘的路径：`{p}`\n", f"````{lang}", read(p).rstrip("\n"), "````"]
    path = os.path.join(ROOT, "X审判者-单文件技能.md")
    open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"已写入 {path}，{os.path.getsize(path) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
