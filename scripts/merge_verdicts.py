#!/usr/bin/env python3
"""X审判者 · 把判决合并进工作表，出整包判决文件（只用 Python 标准库）

用法：
  python3 scripts/merge_verdicts.py posts.json 判决.csv 判决.json [--meta 附加信息.json]

判决.csv（或 .jsonl，每行一个对象）只需列出审过、有结论的帖子，列名：
  i 帖子ID ｜ x 规则轴（0 无 / 1 擦边 / 2 违规）｜ m 变现轴（0 合格 / 1 不合格）｜ s 重大类别（0/1）
  l 法条号（如 2.1）｜ k 类别（如 互动招揽·带对价）｜ w 一句话理由 ｜ e 证据等级 ｜ v 验活
  al 算法提示（可空）｜ n 注记（可空，如「同文副本，可选清理」）
没列出的帖子一律按 x=0、m=0（可留）。附加信息.json 可带 baseline、algoCommit、btype、btypeWhy、repeatLine、generatedAt。
合并后自检：ID 都在工作表里、无重复、异常帖必有理由与法条号；打印两轴与处置计数，供交付报告对账。
"""
import argparse, csv, datetime as dt, json, sys
from collections import Counter

FIELDS = ("x", "m", "s", "l", "k", "w", "e", "v", "al", "n")


def read_verdicts(path):
    if path.endswith(".jsonl"):
        return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("posts")
    ap.add_argument("verdicts")
    ap.add_argument("out")
    ap.add_argument("--meta", default="")
    a = ap.parse_args()

    data = json.load(open(a.posts, encoding="utf-8"))
    idx = {p["i"]: p for p in data["posts"]}
    for p in data["posts"]:
        p.setdefault("x", 0)
        p.setdefault("m", 0)

    seen = set()
    for row in read_verdicts(a.verdicts):
        i = str(row.get("i", "")).strip()
        if i not in idx:
            sys.exit(f"判决里的帖子 {i} 不在工作表里（是不是用了编辑旧版本的 ID？一律用链尾 ID）")
        if i in seen:
            sys.exit(f"帖子 {i} 判了两次")
        seen.add(i)
        p = idx[i]
        for k in FIELDS:
            v = row.get(k)
            if v is None or v == "":
                continue
            p[k] = int(v) if k in ("x", "m", "s") else str(v)
        if p["x"] not in (0, 1, 2) or p["m"] not in (0, 1):
            sys.exit(f"{i} 的 x/m 越界")
        if (p["x"] or p["m"]) and (not p.get("w") or not p.get("l")):
            sys.exit(f"{i} 是异常帖，理由 w 和法条号 l 都必须写")

    if a.meta:
        data["meta"].update(json.load(open(a.meta, encoding="utf-8")))
    data["meta"].setdefault("repeatLine", 3)
    data["meta"].setdefault("generatedAt", dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
    json.dump(data, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)

    ps = data["posts"]
    disp = Counter("必删" if (p["x"] == 2 or p["m"] == 1) else "建议删" if p["x"] == 1 else "可留" for p in ps)
    print(f"合并 {len(seen)} 条判决，共 {len(ps)} 条帖子")
    print(f"规则轴：违规 {sum(p['x'] == 2 for p in ps)}，擦边 {sum(p['x'] == 1 for p in ps)} ｜ "
          f"变现不合格 {sum(p['m'] == 1 for p in ps)} ｜ 重大类别 {sum(int(p.get('s') or 0) for p in ps)}")
    print(f"处置：必删 {disp['必删']}，建议删 {disp['建议删']}，可留 {disp['可留']}")


if __name__ == "__main__":
    main()
