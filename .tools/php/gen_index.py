# -*- coding: utf-8 -*-
"""Regenerate data/index.json as the full 4-kingdom x 12-level roadmap.
Open levels (have content): math 1 (reviewed=true), english 1 (reviewed=false).
All other 46 levels: locked=true, reviewed=false, title='即将开放'.
Each kingdom gets a desc. Formatting matches PHP json_encode (4-space indent,
ensure_ascii=False, no slash escaping)."""
import json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "app", "static", "data", "index.json")

KINGDOMS = [
    {
        "subject": "chinese", "kingdom": "语文森林", "emoji": "🌲",
        "desc": "穿越古老森林，探寻汉字与诗词的奥秘",
        "file": "chinese.json",
        "open": [],  # no built levels yet
    },
    {
        "subject": "math", "kingdom": "数学火山", "emoji": "🌋",
        "desc": "攀登滚烫火山，破解数字与逻辑谜题",
        "file": "math_volcano.json",
        "open": [{"level": 1, "title": "火山脚下的数字巨人", "reviewed": True}],
    },
    {
        "subject": "english", "kingdom": "英文海洋", "emoji": "🌊",
        "desc": "潜入蔚蓝深海，畅游英语听说读写",
        "file": "english.json",
        "open": [{"level": 1, "title": "Fun at school", "reviewed": False}],
    },
    {
        "subject": "common", "kingdom": "常识天空", "emoji": "☁️",
        "desc": "翱翔云端之上，俯瞰科学与大千世界",
        "file": "common_sense.json",
        "open": [],
    },
]

CHARACTERS = [
    {"id": "warrior", "name": "小勇士", "emoji": "⚔️", "desc": "勇敢冲锋，擅长挑战"},
    {"id": "scholar", "name": "小学者", "emoji": "📚", "desc": "博闻强记，精通知识"},
    {"id": "explorer", "name": "小探险家", "emoji": "🧭", "desc": "机敏灵活，善于探索"},
]

kingdoms_out = []
for kd in KINGDOMS:
    open_map = {o["level"]: o for o in kd["open"]}
    levels = []
    for n in range(1, 13):
        if n in open_map:
            o = open_map[n]
            levels.append({"level": n, "title": o["title"], "reviewed": o["reviewed"], "locked": False})
        else:
            levels.append({"level": n, "title": "即将开放", "reviewed": False, "locked": True})
    kingdoms_out.append({
        "subject": kd["subject"],
        "kingdom": kd["kingdom"],
        "emoji": kd["emoji"],
        "desc": kd["desc"],
        "file": kd["file"],
        "levels": levels,
    })

doc = {"characters": CHARACTERS, "kingdoms": kingdoms_out}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=4)
    f.write("\n")

# verify
d = json.load(open(OUT, encoding="utf-8"))
total = sum(len(k["levels"]) for k in d["kingdoms"])
locked = sum(1 for k in d["kingdoms"] for lv in k["levels"] if lv["locked"])
open_n = total - locked
print("kingdoms:", len(d["kingdoms"]), "| levels:", total, "| open:", open_n, "| locked:", locked)
for k in d["kingdoms"]:
    op = [lv["level"] for lv in k["levels"] if not lv["locked"]]
    print(f"  {k['emoji']} {k['kingdom']}: open levels {op}")
