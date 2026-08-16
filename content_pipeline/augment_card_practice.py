import json, copy, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, "app", "static", "data", "english.json")
d = json.load(open(p, encoding="utf-8"))

# 1) card -> kpId mapping (L1 index 1, L2 index 2)
card_kp = {
    1: {  # L1 Fun at school
        1: "kp-vocab-activities", 2: "kp-can-ability", 3: "kp-play-the",
        4: "kp-connectives", 5: "kp-reading-net", 6: "kp-phonics-all"},
    2: {  # L2 My school calendar
        1: "kp-date", 2: "kp-preposition", 3: "kp-ordinal",
        4: "kp-months", 5: "kp-school-events"},
}

# 2) author missing exercises (Traditional Chinese) for the two cards lacking items
new_items = {
    1: [  # L1 vocab -> kp-vocab-activities
        {"id": "eng-L1-A7", "q": "下列哪項是球類運動？",
         "options": ["badminton", "guitar", "violin", "piano"],
         "answer": "badminton", "explain": "羽球（badminton）屬球類；guitar/piano/violin 是樂器。",
         "hint": "樂器前要加 the。", "distractorType": "surface", "bloom": "remember",
         "zpd": 1, "kpId": "kp-vocab-activities"},
        {"id": "eng-L1-A8", "q": "「小提琴」的英語是？",
         "options": ["piano", "violin", "recorder", "guitar"],
         "answer": "violin", "explain": "violin = 小提琴，屬樂器。",
         "hint": "樂器前加 the。", "distractorType": "surface", "bloom": "remember",
         "zpd": 1, "kpId": "kp-vocab-activities"},
        {"id": "eng-L1-B5", "q": "下列哪項是棋類？",
         "options": ["basketball", "football", "Chinese chess", "table tennis"],
         "answer": "Chinese chess", "explain": "Chinese chess = 象棋，屬棋類；其餘都是球類。",
         "hint": "棋類前不加 the。", "distractorType": "surface", "bloom": "remember",
         "zpd": 1, "kpId": "kp-vocab-activities"},
    ],
    2: [  # L2 months -> kp-months
        {"id": "eng-L2-A7", "q": "「九月」的英語是？",
         "options": ["September", "October", "November", "December"],
         "answer": "September", "explain": "九月 = September。",
         "hint": "月份前用 in。", "distractorType": "surface", "bloom": "remember",
         "zpd": 1, "kpId": "kp-months"},
        {"id": "eng-L2-A8", "q": "Which month comes after March?",
         "options": ["April", "May", "February", "June"],
         "answer": "April", "explain": "三月之後是四月（April）。",
         "hint": "月份順序：Mar to Apr。", "distractorType": "surface", "bloom": "remember",
         "zpd": 1, "kpId": "kp-months"},
    ],
}

for li in (1, 2):
    lv = d["levels"][li - 1]
    grp = "A"
    for it in new_items[li]:
        lv["items"][grp].append(it)

# 3) re-tag L2 reading items -> school-events (card5)
for it in d["levels"][1]["items"]["B"] + d["levels"][1]["items"]["C"]:
    if it.get("kpId") == "kp-reading-calendar":
        it["kpId"] = "kp-school-events"

# 4) assign card.kpId + build card.practice (kpId-matched copies)
for li in (1, 2):
    lv = d["levels"][li - 1]
    all_items = lv["items"]["A"] + lv["items"]["B"] + lv["items"]["C"]
    by_kp = {}
    for it in all_items:
        by_kp.setdefault(it.get("kpId"), []).append(it)
    for ci, card in enumerate(lv["knowledge"]["cards"], 1):
        kp = card_kp[li][ci]
        card["kpId"] = kp
        card["practice"] = copy.deepcopy(by_kp.get(kp, []))

for li in (1, 2):
    lv = d["levels"][li - 1]
    print("== L%d (%s) ==" % (li, lv["title"]))
    for c in lv["knowledge"]["cards"]:
        print("  %s  kp=%s  practice=%d" % (c["title"], c["kpId"], len(c.get("practice", []))))

json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("saved", p)
