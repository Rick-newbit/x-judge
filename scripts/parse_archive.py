#!/usr/bin/env python3
"""X审判者 · 解析 X 官方数据包，出逻辑帖工作表（只用 Python 标准库）

用法：
  python3 scripts/parse_archive.py <数据包.zip 或解压后的文件夹> posts.json [--tz Asia/Shanghai]

做什么（口径见 references/数据包解析手册.md）：
  1. 只读 account.js、tweets.js（及其 part 分片）、manifest.js；zip 不整包解压，私信、广告等文件一概不碰。
  2. 按 edit_info 建编辑链，同一条帖的多个版本合并成一条逻辑帖（以链尾最新版为准）。
  3. 分类：转帖 / 回复 / 自回复 / 引用 / 主贴；展示只分「主贴」「回复」两类。
  4. 同文聚类：归一化正文完全相同、出现 ≥2 次的逻辑帖记同一个簇号 u。
  5. 打印对账四项（条目总数、编辑链条数、旧版本条目数、逻辑帖总数）与分类计数，对不上就停。

输出 posts.json：{"meta": {...}, "posts": [{i, c, raw, d, t, f, r, to, u}]}。
这只是工作表：判决字段（x, m, s, l, k, w, e, v, al, n）由执行者审完后用 scripts/merge_verdicts.py 合并进来。
"""
import argparse, datetime as dt, json, os, re, sys, zipfile
from collections import Counter, defaultdict

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python < 3.9
    ZoneInfo = None

ASSIGN = re.compile(r"^\s*window\.(?:YTD\.)?([\w.]+?)\s*=\s*", re.S)
PART = re.compile(r"^(tweets?|account|manifest)(?:-part(\d+))?\.js$")
STATUS = re.compile(r"(?:x|twitter)\.com/([A-Za-z0-9_]+)/status/(\d+)", re.I)


class Source:
    """统一读 zip 与文件夹，只按完整文件名精确匹配。"""

    def __init__(self, path):
        self.zip = zipfile.ZipFile(path) if zipfile.is_zipfile(path) else None
        self.root = None if self.zip else path
        if self.zip:
            names = self.zip.namelist()
        else:
            names = []
            for base, _, files in os.walk(path):
                for f in files:
                    names.append(os.path.relpath(os.path.join(base, f), path).replace(os.sep, "/"))
        self.names = names

    def find(self, stem):
        """返回 stem 本体及其 -partN 分片，按序号排序；只认 data/ 目录或根目录。"""
        hits = []
        for n in self.names:
            d, b = os.path.split(n)
            if d.rstrip("/").split("/")[-1] not in ("data", "") and d != "":
                continue
            m = PART.match(b)
            if m and m.group(1) == stem:
                hits.append((int(m.group(2) or 0), n))
        return [n for _, n in sorted(hits)]

    def read(self, name):
        if self.zip:
            return self.zip.read(name).decode("utf-8-sig")
        return open(os.path.join(self.root, name), encoding="utf-8-sig").read()


def load_js(src, name):
    text = src.read(name)
    m = ASSIGN.match(text)
    if not m:
        sys.exit(f"{name} 不是 window.YTD.<名>.partN = [...] 格式，先停下核对数据包")
    return m.group(1), json.loads(text[m.end():].strip().rstrip(";"))


def parse_time(s, tz):
    t = dt.datetime.strptime(s, "%a %b %d %H:%M:%S %z %Y")
    return t.astimezone(tz).isoformat(timespec="minutes")


def norm(text):
    t = re.sub(r"https?://\S+", "", text or "")
    t = re.sub(r"\s+", "", t).lower()
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archive")
    ap.add_argument("out")
    ap.add_argument("--tz", default="", help="使用者时区，如 Asia/Shanghai；不给就按 UTC 并在 meta 里注明")
    a = ap.parse_args()

    if a.tz and ZoneInfo:
        tz, tzname = ZoneInfo(a.tz), a.tz
    elif a.tz:
        print("提示：Python 低于 3.9，无法按时区换算，日期按 UTC", file=sys.stderr)
        tz, tzname = dt.timezone.utc, "UTC（Python 版本过低，日期按 UTC）"
    else:
        tz, tzname = dt.timezone.utc, "UTC（时区未知，日期按 UTC）"

    src = Source(a.archive)
    acc_files = src.find("account")
    tw_files = src.find("tweets") or src.find("tweet")
    if not acc_files or not tw_files:
        sys.exit("包里没找到 data/account.js 或 data/tweets.js：确认给的是 X 数据存档（或其 data/ 小包）")

    _, acc = load_js(src, acc_files[0])
    acc = acc[0]["account"]
    me_id, me_name = str(acc.get("accountId", "")), acc.get("username", "")

    export_date = ""
    for mf in src.find("manifest"):
        try:
            txt = src.read(mf)
            g = re.search(r'"generationDate"\s*:\s*"([^"]+)"', txt)
            if g:
                export_date = g.group(1)[:10]
        except Exception:
            pass

    rows = []
    for f in tw_files:
        name, arr = load_js(src, f)
        if not name.startswith("tweet"):
            sys.exit(f"{f} 的赋值名是 {name}，不是 tweets 分片，不收")
        rows += [x.get("tweet", x) for x in arr]
    n_entries = len(rows)

    # 编辑链：同一份 editTweetIds 列表里的 ID 归为一条链，链尾为准
    by_id = {str(r["id_str"]): r for r in rows}
    chain_of, has_edit_info = {}, False
    for r in rows:
        ei = r.get("edit_info") or {}
        if ei:
            has_edit_info = True
        ids = (ei.get("edit", {}).get("editControlInitial", {}).get("editTweetIds")
               or ei.get("initial", {}).get("editTweetIds") or [r["id_str"]])
        ids = [str(i) for i in ids]
        tail = ids[-1]
        for i in ids:
            chain_of[i] = tail
    chains = defaultdict(list)
    for r in rows:
        chains[chain_of.get(str(r["id_str"]), str(r["id_str"]))].append(r)

    logical = []
    for tail, members in chains.items():
        r = by_id.get(tail) or max(members, key=lambda z: int(z["id_str"]))
        logical.append((r, len(members)))
    n_edited = sum(1 for _, k in logical if k > 1)
    n_old = sum(k - 1 for _, k in logical)

    posts, raw_count = [], Counter()
    for r, k in logical:
        text = r.get("full_text") or r.get("text") or ""
        rid = str(r.get("in_reply_to_status_id_str") or "")
        ruid = str(r.get("in_reply_to_user_id_str") or "")
        if text.startswith("RT @"):
            raw = "转帖"
        elif rid:
            raw = "自回复" if ruid and ruid == me_id else "回复"
        elif any((m := STATUS.search(u.get("expanded_url") or "")) and m.group(1).lower() != me_name.lower()
                 for u in (r.get("entities") or {}).get("urls", [])):
            raw = "引用"
        else:
            raw = "主贴"
        raw_count[raw] += 1
        p = {"i": str(r["id_str"]), "c": "回复" if raw in ("回复", "自回复") else "主贴", "raw": raw,
             "d": parse_time(r["created_at"], tz), "t": text,
             "f": int(r.get("favorite_count") or 0), "r": int(r.get("retweet_count") or 0)}
        if raw in ("回复", "自回复") and r.get("in_reply_to_screen_name"):
            p["to"] = "@" + r["in_reply_to_screen_name"]
        if rid:
            p["pid"] = chain_of.get(rid, rid)
        if k > 1:
            p["chain"] = k
        posts.append(p)

    # 同文聚类（归一化后完全相同、≥2 条）
    groups = defaultdict(list)
    for p in posts:
        key = norm(p["t"])
        if len(key) >= 2:
            groups[key].append(p)
    cid = 0
    for key, ps in groups.items():
        if len(ps) >= 2:
            cid += 1
            for p in ps:
                p["u"] = f"c{cid}"

    posts.sort(key=lambda p: p["d"], reverse=True)
    meta = {"account": me_name, "accountId": me_id, "createdAt": acc.get("createdAt", ""),
            "exportDate": export_date, "tz": tzname,
            "reconcile": {"entries": n_entries, "editChains": n_edited, "oldVersions": n_old,
                          "logical": len(posts), "editInfo": "有" if has_edit_info else "编辑链不可考"}}
    json.dump({"meta": meta, "posts": posts}, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)

    ok = n_entries - n_old == len(posts) and sum(raw_count.values()) == len(posts)
    dates = sorted(p["d"] for p in posts)
    print(f"账号 @{me_name}（ID {me_id}），导出 {export_date or '日期不详'}，时区 {tzname}")
    print(f"条目总数 {n_entries} ｜ 编辑链 {n_edited} ｜ 旧版本 {n_old} ｜ 逻辑帖 {len(posts)}"
          + ("" if has_edit_info else "（包内无 edit_info：编辑链不可考）"))
    print("分类：" + "、".join(f"{k} {v}" for k, v in raw_count.most_common())
          + f" ｜ 同文簇 {cid} 个 ｜ 时间 {dates[0] if dates else '-'} ~ {dates[-1] if dates else '-'}")
    if not ok:
        sys.exit("对账不平：停下核对，不许继续审判")
    print(f"对账通过，工作表已写入 {a.out}")


if __name__ == "__main__":
    main()
