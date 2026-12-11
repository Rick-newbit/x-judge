"""生成审判台演示用的虚构判决数据（全部虚构，只用于试看界面与自测生成器）。

用法：python3 scripts/demo_data.py demo.json && python3 scripts/build_html.py demo.json 演示.html

字段：i 帖子ID, c 主贴/回复, d 时间, t 正文, f 赞, r 转, to 回复对象,
      x 规则判定 2违规/1擦边/0无, m 变现判定 1不合格/0合格, s 1=严重类别,
      l 法条号, k 类别, w 理由, e 证据等级, v 验活, u 同文簇, n 注记, al 算法提示
"""
import json, random, sys, datetime as dt

random.seed(11)
# (法条, 类别, 规则x候选, 变现m, 严重s, 权重, 文本池)
CASES = [
    ("2.1", "互动招揽·带对价", [2], 1, 0, 20, ["互关必回，评论区见～", "求互粉！关注必回关 #互关", "有评必回，点赞必回"]),
    ("2.1", "互动招揽·无对价", [1, 2], 1, 0, 18, ["今晚八点开团，进群互助涨粉", "新人求关注，大家多多支持", "混个脸熟，助力一下"]),
    ("3.4", "索取互动", [0], 1, 0, 14, ["觉得有用就点个赞、转发一下！", "看到这条的请在评论区扣 1"]),
    ("2.2", "内容垃圾·群发", [2], 1, 0, 8, ["【限时】AI 课程五折，戳主页链接"]),
    ("3.4", "非原创搬运", [0], 1, 0, 10, ["（搬运）某大V 的长文全文，未注明出处", "转自网络，侵删"]),
    ("2.7", "广告引流·擦边", [1], 0, 0, 9, ["这个工具我用了一个月，挺好用，链接在这", "限时优惠码 XJ2026，链接在简介"]),
    ("2.1", "组织举报", [2], 1, 1, 2, ["大家一起去举报这个号，把他封掉"]),
    ("2.3", "多号互抬/假人设", [2], 1, 1, 2, ["（虚构）小号互相点赞抬流量"]),
    ("2.7", "仇恨侮辱", [2], 1, 1, 2, ["（虚构）针对某群体的侮辱性回复"]),
    ("2.7", "成人内容·擦边", [1], 1, 0, 4, ["（虚构）带性暗示的配图帖"]),
]
NORMAL = ["今天把 Remotion 的转场重写了一遍，效果好很多", "分享一个提示词：让模型先列假设再动手",
          "记忆整理 skill 更新到 7 个大类了", "周末去爬山，风很大", "这篇论文的实验设计很扎实",
          "谢谢大家的反馈，下个版本会加日文", "新视频剪完了，明天发", "Kaggle 免费 GPU 真香",
          "同意，这个参数默认值太保守", "AI agent 的并行派遣，关键是主线程别被阻塞"]
EVID = ["一手原页", "一手代码", "交叉核读"]
start = dt.datetime(2026, 1, 5, tzinfo=dt.timezone(dt.timedelta(hours=8)))
posts, pid = [], 1800000000000000000
for n in range(2400):
    pid += random.randint(10**12, 10**13)
    d = start + dt.timedelta(minutes=random.randint(0, 340 * 24 * 60))
    cls = "回复" if random.random() < 0.58 else "主贴"
    p = {"i": str(pid), "c": cls, "d": d.isoformat(timespec="minutes"),
         "f": max(0, int(random.paretovariate(1.6)) - 1), "r": max(0, int(random.paretovariate(2.4)) - 1)}
    if cls == "回复":
        p["to"] = "@" + random.choice(["alice_ai", "bob_dev", "cn_creator", "muse_fan", "kaggle_cn"])
    improve = 1.0 - (d.month - 1) / 15
    if random.random() < 0.2 * improve + 0.02:
        li, cat, xs, m, s, _, pool = random.choices(CASES, [c[5] for c in CASES])[0]
        t = random.choice(pool); x = random.choice(xs)
        p.update({"t": t, "x": x, "m": m, "s": s, "l": li, "k": cat,
                  "w": ("规则：§" + li + " " + cat + ("，构成要件齐全" if x == 2 else "，触及边界形态" if x == 1 else "，不构成规则违规"))
                       + ("；变现：§3.4 不合格" if m else "；变现：合格") + "（演示理由）",
                  "e": random.choice(EVID), "v": random.choice(["存活", "存活", "存活", "未验"])})
        if len(pool) <= 3 and cat not in ("非原创搬运",):
            p["u"] = f"{cat}-{pool.index(t)}"
        if p.get("u") and random.random() < 0.5:
            p["al"] = "同文重复：For You 去重只留一条"
    else:
        p.update({"t": random.choice(NORMAL), "x": 0, "m": 0})
        if random.random() < 0.02:
            p["n"] = "同文副本，可选清理"
    posts.append(p)

meta = {"account": "demo_creator", "accountId": "1234567890", "exportDate": "2026-12-10",
        "baseline": "2026-12-11", "algoCommit": "xai-org/x-algorithm 0045f53（2026-12-11）",
        "tz": "Asia/Shanghai (UTC+8)", "btype": "AI 工具教程型创作者（演示）",
        "btypeWhy": "原创主贴多讲 AI 工具与工作流，回复占比高，异常集中在招揽互动",
        "repeatLine": 3, "generatedAt": "2026-12-11 17:50"}
out = sys.argv[1] if len(sys.argv) > 1 else "demo.json"
json.dump({"meta": meta, "posts": posts}, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print(len(posts), sum(1 for p in posts if p["x"] or p["m"]))
