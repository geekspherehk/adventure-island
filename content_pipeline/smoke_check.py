# -*- coding: utf-8 -*-
"""离线冒烟：校验生成的题库与路线图，并模拟免费模式变体。"""
import os, json, random

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "app", "static", "data"))

problems = []
warn = []

def check(cond, msg):
    if not cond:
        problems.append(msg)

# 1) 路线图
idx = json.load(open(os.path.join(DATA, "index.json"), encoding="utf-8"))
total_lv = 0
for kg in idx["kingdoms"]:
    for lv in kg["levels"]:
        total_lv += 1
        check(lv["locked"] is False, f"[{kg['subject']} L{lv['level']}] 仍 locked")
        check(lv["reviewed"] is True, f"[{kg['subject']} L{lv['level']}] 未 reviewed")
        check(lv["title"] != "即将开放", f"[{kg['subject']} L{lv['level']}] title 未更新")
check(total_lv == 48, f"路线图关卡数={total_lv}，应为 48")

# 2) 逐科目校验内容
SUBJ_FILE = {"math": "math_volcano.json", "english": "english.json",
             "chinese": "chinese.json", "common": "common_sense.json"}
for subj, fn in SUBJ_FILE.items():
    kb = json.load(open(os.path.join(DATA, fn), encoding="utf-8"))
    levels = kb["levels"]
    check(len(levels) == 12, f"{fn} 关卡数={len(levels)}，应为 12")
    seen = set()
    for lv in levels:
        n = lv["level"]
        check(n not in seen, f"{fn} 关卡 {n} 重复")
        seen.add(n)
        check("knowledge" in lv and lv["knowledge"].get("fragment"), f"{subj} L{n} 缺知识碎片")
        check("trial" in lv, f"{subj} L{n} 缺试炼")
        check(lv.get("guardian", {}).get("rubric"), f"{subj} L{n} 缺守护兽评分")
        check(lv.get("reward", {}).get("title"), f"{subj} L{n} 缺奖励")
        # 每题答案∈选项 + 模拟免费变体
        for tier in ("A", "B", "C"):
            qs = lv["trial"].get(tier, [])
            check(len(qs) >= 1, f"{subj} L{n} {tier} 级无题")
            for q in qs:
                check(q["answer"] in q["options"], f"{subj} L{n} {tier} 答案不在选项: {q['q']}")
                # 模拟 demo_variant 打乱
                opts = list(q["options"]); random.shuffle(opts)
                check(q["answer"] in opts, f"{subj} L{n} 打乱后答案丢失")
                # 类型一致（前端 === 比较）
                check(all(isinstance(o, str) for o in opts), f"{subj} L{n} 选项非字符串")
                check(isinstance(q["answer"], str), f"{subj} L{n} 答案非字符串")
        # 数学解析包含答案抽查
        if subj == "math":
            for tier in ("A", "B", "C"):
                for q in lv["trial"].get(tier, []):
                    if "=" in q["q"]:
                        if q["answer"] not in q["explain"]:
                            warn.append(f"math L{n} {tier} 解析未含答案 '{q['answer']}': {q['q']}")

print(f"关卡总数: {total_lv}")
print(f"问题数: {len(problems)}")
for p in problems:
    print("  ✗", p)
print(f"警告数: {len(warn)}")
for w in warn[:30]:
    print("  ⚠", w)
print("RESULT:", "PASS ✅" if not problems else "FAIL ❌")
