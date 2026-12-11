#!/usr/bin/env python3
"""X审判者 · 生成审判台网页（单文件 HTML，只用 Python 标准库）

用法：
  python3 scripts/build_html.py 判决.json 输出.html [--law references/法条-公开版.md] [--template templates/审判台.html] [--open]

判决.json 结构：{"meta": {...}, "posts": [ {...}, ... ]}，字段见 references/网页规格.md「数据模型」。
数据用 gzip 压缩后以 base64 嵌进网页：一万五千条判决通常只有 1～2 MB，手机、平板、电脑的浏览器都能直接打开，不联网、不读数据包。
"""
import argparse, base64, gzip, json, os, sys, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REQUIRED = ("i", "c", "d", "t", "x", "m")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("verdicts")
    ap.add_argument("out")
    ap.add_argument("--law", default=os.path.join(ROOT, "references", "法条-公开版.md"))
    ap.add_argument("--template", default=os.path.join(ROOT, "templates", "审判台.html"))
    ap.add_argument("--open", action="store_true", help="生成后用默认浏览器打开（本地 agent 用）")
    a = ap.parse_args()

    data = json.load(open(a.verdicts, encoding="utf-8"))
    posts = data.get("posts") or []
    bad = [p for p in posts if any(k not in p for k in REQUIRED)]
    if bad:
        sys.exit(f"有 {len(bad)} 条缺必填字段 {REQUIRED}，例：{bad[0]}")
    ids = [str(p["i"]) for p in posts]
    if len(ids) != len(set(ids)):
        sys.exit("帖子 ID 有重复：先按编辑链合并成逻辑帖再生成")
    for p in posts:
        p["i"] = str(p["i"])
        if int(p["x"]) not in (0, 1, 2) or int(p["m"]) not in (0, 1):
            sys.exit(f"判定越界：{p['i']} x={p['x']} m={p['m']}（x：0无 1擦边 2违规；m：0合格 1不合格）")
        if int(p.get("s") or 0) not in (0, 1):
            sys.exit(f"重大标记 s 只能是 0 或 1：{p['i']}")
        if (int(p["x"]) or int(p["m"])) and not p.get("w"):
            sys.exit(f"异常帖缺判决理由 w：{p['i']}")
        if (int(p["x"]) or int(p["m"])) and not p.get("l"):
            sys.exit(f"异常帖缺法条号 l：{p['i']}（每条判决都要挂法条）")

    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    b64 = base64.b64encode(gzip.compress(raw, 9)).decode("ascii")
    law = open(a.law, encoding="utf-8").read() if a.law and os.path.exists(a.law) else ""
    law = law.replace("</", "<\\/")  # 防止法条正文提前闭合 script 标签

    tpl = open(a.template, encoding="utf-8").read()
    for ph in ("__XJ_DATA__", "__XJ_LAW__"):
        if tpl.count(ph) != 1:
            sys.exit(f"模板里占位符 {ph} 应恰好出现 1 次")
    html = tpl.replace("__XJ_DATA__", b64).replace("__XJ_LAW__", law)
    open(a.out, "w", encoding="utf-8").write(html)

    n_bad = sum(1 for p in posts if int(p["x"]) or int(p["m"]))
    print(f"已生成 {a.out}：全部 {len(posts)} 条，异常 {n_bad}，正常 {len(posts) - n_bad}；"
          f"文件 {os.path.getsize(a.out) / 1024 / 1024:.2f} MB（数据压缩前 {len(raw) / 1024 / 1024:.2f} MB）")
    if a.open:
        webbrowser.open("file://" + os.path.abspath(a.out))


if __name__ == "__main__":
    main()
