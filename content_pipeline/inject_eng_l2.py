# -*- coding: utf-8 -*-
"""把 Longman English Leap 3A Unit 2 (My school calendar) 注入
app/static/data/english.json 的 L2，替换旧的通用主题 "Colours around us"。
保持 L1 与 L3-L12 不变。注入后同时提供 items( v2 ) 与 trial( 兼容 ) 两种结构。
视频路径先占位，由 make_eng_videos 实际生成后才会存在。"""
import json, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "app", "static", "data", "english.json")

# (tier, q, options, answer, explain, distractorType, bloom, zpd, kpId)
QS = [
    ("A", "Look at the calendar. National Day is 1st October. How do you say it?",
     ["It's on the first of October.", "It's in the first of October.",
      "It's from the first of October.", "It's at the first of October."],
     "It's on the first of October.",
     "We use 'on' for a specific date, e.g. 'on the first of October'. We use 'in' only for a month.",
     "conceptual", "remember", 1, "kp-preposition"),
    ("A", "Book Week is from 27th February to 3rd March. Which sentence is correct?",
     ["It's in 27th February to 3rd March.", "It's from 27th February to 3rd March.",
      "It's on 27th February to 3rd March.", "It's at 27th February."],
     "It's from 27th February to 3rd March.",
     "To talk about a period from one date to another, we use 'from ... to ...'.",
     "conceptual", "remember", 1, "kp-preposition"),
    ("A", "What's the date? The picture shows January 1st. How do you answer?",
     ["It's the first of January.", "It's one of January.",
      "It's January one.", "It's on first January."],
     "It's the first of January.",
     "The standard way to say a date is 'It's the + ordinal + of + month', so 'It's the first of January'.",
     "surface", "remember", 1, "kp-date"),
    ("A", "The school picnic is _____ 13th October.",
     ["on", "in", "from", "at"], "on",
     "We use 'on' before a specific date.", "surface", "remember", 1, "kp-preposition"),
    ("A", "My birthday is _____ May.",
     ["in", "on", "from", "at"], "in",
     "We use 'in' before a month.", "surface", "remember", 1, "kp-preposition"),
    ("A", "The holiday is _____ 1st July _____ 7th July.",
     ["from ... to", "on ... on", "in ... in", "at ... to"], "from ... to",
     "We use 'from ... to' for a period of time between two dates.",
     "conceptual", "understand", 1, "kp-preposition"),

    ("B", "According to Emma's webpage, when is Book Week?",
     ["on 27th February", "from 27th February to 3rd March", "in March", "on 3rd March"],
     "from 27th February to 3rd March",
     "Emma says 'This year it is from 27th February to 3rd March.', so it lasts for a period.",
     "near-miss", "understand", 2, "kp-reading-calendar"),
    ("B", "Look at the yearly calendar on page 21. When is Sports Day?",
     ["on the twenty-third of February", "in February", "from 1st to 23rd February", "at February"],
     "on the twenty-third of February",
     "On the calendar, Sports Day is circled on 23rd February. For a specific date we use 'on', and 23rd is read 'twenty-third'.",
     "near-miss", "understand", 2, "kp-reading-calendar"),
    ("B", "Open Day is _____ 15th September.",
     ["on", "in", "from", "at"], "on",
     "A specific date uses 'on'.", "surface", "apply", 2, "kp-preposition"),
    ("B", "Test Week is _____ 10th November _____ 14th November.",
     ["from ... to", "on ... to", "in ... to", "at ... at"], "from ... to",
     "A period of days uses 'from ... to'.", "conceptual", "apply", 2, "kp-preposition"),

    ("C", "According to the Skill Practice model text, why do we celebrate Teachers' Day?",
     ["Because students want to thank their teachers.", "Because students want to play games.",
      "Because students want to win books.", "Because students want to have races."],
     "Because students want to thank their teachers.",
     "The model text says 'We have this event because we want to thank our teachers.'",
     "conceptual", "analyze", 3, "kp-reading-calendar"),
    ("C", "Which event is a day for parents to visit the school?",
     ["Parents' Day", "Sports Day", "Exam Week", "Book Week"], "Parents' Day",
     "Parents' Day is the event when parents come to visit the school.",
     "surface", "analyze", 3, "kp-school-events"),
    ("C", "What is the ordinal word for the number 3?",
     ["third", "three", "threeth", "thirds"], "third",
     "The number 3 is written '3rd' and said 'third'.",
     "surface", "remember", 3, "kp-ordinal"),
]

def build(tier):
    qs = [q for q in QS if q[0] == tier]
    items, trial = [], []
    for i, (_, q, opts, ans, exp, dt, bloom, zpd, kp) in enumerate(qs, 1):
        items.append({
            "id": f"eng-L2-{tier}{i}",
            "q": q, "options": opts, "answer": ans, "explain": exp,
            "distractorType": dt, "bloom": bloom, "zpd": zpd, "kpId": kp,
        })
        trial.append({"q": q, "options": opts, "answer": ans, "explain": exp})
    return items, trial

itemsA, trialA = build("A")
itemsB, trialB = build("B")
itemsC, trialC = build("C")

L2 = {
    "level": 2,
    "title": "My school calendar",
    "reviewed": True,
    "id": "english-L2",
    "kpId": "kp-eng-school-calendar",
    "subject": "english",
    "phaseConfig": {
        "learn": {"mode": "listen-then-repeat", "cpa": ["concrete", "pictorial", "abstract"],
                  "priorCheck": True, "microQuiz": True},
        "practice": {"interleave": True, "zpd": True,
                     "scaffold": ["hint", "eliminate", "reveal", "example"]},
        "test": {"type": "far-transfer", "bloom": ["apply", "create"]},
        "remediate": {"attribution": True, "variantMatrix": True},
        "transfer": {"expedition": "hk-school-calendar"},
    },
    "knowledge": {
        "emoji": "📅",
        "fragment": "欢迎来到香港小三英文第二课！这一课叫“My school calendar”（我的校园日历）。我们要学会问日期：“What's the date?” 和问活动时间：“When's the school picnic?”，还要用正确的介词回答：具体日期用 on（on the first of October），月份用 in（in October），一段时间用 from...to（from 17th October to 21st October）。另外要认识 1st–31st 的序数词，以及学校里常见的活动：Sports Day、Open Day、Parents' Day、Test Week、Exam Week、the school picnic、English Camp。",
        "metaphor": "校园日历就像一张藏宝图，每个活动都是一个时间关卡；“on”是精准定位某一天，“in”是进入某个月份大门，“from...to”则是从起点走到终点的路线。",
        "points": [
            "What's the date? 回答：It's the first of October.",
            "When's the school picnic? 回答：It's on the thirteenth of October.",
            "具体日期用 on，月份用 in，一段时间用 from...to",
            "序数词：1st=first, 2nd=second, 3rd=third, 21st=twenty-first, 31st=thirty-first",
            "学校活动词汇：Sports Day, Open Day, Parents' Day, Test Week, Exam Week, the school picnic, English Camp",
        ],
        "cards": [
            {"title": "① 问日期 What's the date?",
             "body": "用 “What's the date?” 问今天几号，回答用 THE + 序数词 + OF + 月份，例如 It's the first of October.",
             "tip": "日期的公式是 the + 序数 + of + 月份。",
             "example": "— What's the date?\n— It's the first of October.",
             "video": "videos/eng_L2_card1_yue.mp4"},
            {"title": "② 时间介词 on / in / from...to",
             "body": "具体的一天用 on（on the first of October）；月份或年份用 in（in October / in 2026）；一段时间用 from...to（from 17th October to 21st October）。",
             "tip": "记口诀：日 on、月 in、段 from...to。",
             "example": "on the 1st of May / in May / from 1st May to 7th May",
             "video": "videos/eng_L2_card2_yue.mp4"},
            {"title": "③ 序数词 Ordinal numbers",
             "body": "1st=first, 2nd=second, 3rd=third, 4th=fourth … 21st=twenty-first, 31st=thirty-first。日期里要用序数词，不是基数词。",
             "tip": "日期里 1 不说 one 要说 first；21 说 twenty-first（有连字符）。",
             "example": "1st → first, 3rd → third, 23rd → twenty-third",
             "video": "videos/eng_L2_card3_yue.mp4"},
            {"title": "④ 月份 Months of the year",
             "body": "一年 12 个月：January, February, March, April, May, June, July, August, September, October, November, December。讲月份用 in。",
             "tip": "月份开头大写；讲月份用 in，例如 in September。",
             "example": "The school year starts in September.",
             "video": "videos/eng_L2_card4_yue.mp4"},
            {"title": "⑤ 学校活动 School events",
             "body": "学校里常见的特别日子：Sports Day, Open Day, Parents' Day, Test Week, Exam Week, the school picnic, English Camp。讲活动日期用 on。",
             "tip": "这些活动名称常大写；活动在具体的某天，用 on。",
             "example": "Sports Day is on the 14th of November.",
             "video": "videos/eng_L2_card5_yue.mp4"},
        ],
        "videos": {
            "yue": "videos/eng_L2_main_yue.mp4",
            "cmn": "videos/eng_L2_main_cmn.mp4",
            "en": "videos/eng_L2_main_en.mp4",
        },
    },
    "items": {"A": itemsA, "B": itemsB, "C": itemsC},
    "trial": {"A": trialA, "B": trialB, "C": trialC},
    "guardian": {
        "type": "far-transfer",
        "prompt": "Write about your favourite school event. Use at least 4 of the 5W1H questions (What, Where, When, Who, Why, How). Use the simple present tense, correct prepositions (in / on / from ... to), and linking words (and, because, too). Write at least 50 words.",
        "rubric": [
            "Answered at least 4 of What/Where/When/Who/Why/How",
            "Used on / in / from...to correctly at least once each",
            "Used and or because to link sentences",
            "At least 50 words with correct spelling and grammar",
        ],
        "bloom": "create",
        "submission": {"type": "audio-upload", "required": True, "maxSeconds": 120},
        "answerModel": "示例：My favourite school event is Sports Day. It is on the 14th of November. We go to the playground and play games. I like running and jumping because they are fun. My friends come too. We are happy.",
    },
    "remediation": {
        "attributionTypes": ["介词混淆", "序数词错误", "月份大小写", "活动词汇混淆", "阅读定位失败", "粗心"],
        "variantSeed": {"kpId": "kp-eng-school-calendar", "surfaceVariants": 3},
        "templates": [
            {"attribution": "介词混淆", "pattern": "把 on/in/from...to 用反，如 in the first of October",
             "remedy": "用口诀『日 on、月 in、段 from...to』配合日历图练习。", "variant": "v-eng-L2-A1-1"},
            {"attribution": "序数词错误", "pattern": "日期里用基数词，如 1st 说成 one",
             "remedy": "列出 1st–31st 序数词表，跟读并配对日期。", "variant": "v-eng-L2-A3-1"},
            {"attribution": "月份大小写", "pattern": "月份开头没大写，如 in september",
             "remedy": "提醒月份是专有名词，首字母必大写。", "variant": "v-eng-L2-A5-1"},
            {"attribution": "活动词汇混淆", "pattern": "把 Sports Day 和 Parents' Day 搞混",
             "remedy": "用学校年历图把活动与日期连线。", "variant": "v-eng-L2-B2-1"},
            {"attribution": "阅读定位失败", "pattern": "读题后凭记忆选，不回网页/日历找依据",
             "remedy": "教学生圈出活动名与日期，再回原文定位。", "variant": "v-eng-L2-B1-1"},
            {"attribution": "粗心", "pattern": "看错 on/in 或漏看 from...to",
             "remedy": "做题前先把介词圈出来，培养标记习惯。", "variant": "v-eng-L2-A6-1"},
        ],
    },
    "reward": {"coins": 35, "title": "校园日历小管家"},
    "review": {"status": "pending", "reviewer": "", "ts": 0},
    "meta": {"version": 2, "checksum": "", "source": "hk-p3-english-unit2", "audioStandard": "en-GB (RP)"},
    "story": {
        "intro": "你沿着海流继续前进，第2关「My school calendar」的钟声在远处回荡。把日历的秘密带上吧！",
        "guardian_pre": "🌊『海妖·词海之灵』指着一本发光的校历：「哼，第2关「My school calendar」的时间魔法，你懂吗？报上日期，放你过去！」",
        "guardian_post": "『海妖·词海之灵』合上校历，化作一串浪花：「不错嘛，时间的钥匙归你了！」",
    },
}

def main():
    with open(DATA, "r", encoding="utf-8") as f:
        data = json.load(f)
    # 答案一致性校验
    for tier in ("A", "B", "C"):
        for it in L2["items"][tier]:
            if it["answer"] not in it["options"]:
                raise SystemExit(f"答案不在选项: {it['id']} -> {it['answer']}")
    data["levels"][1] = L2
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("已注入 L2 My school calendar（items A/B/C =",
          len(itemsA), len(itemsB), len(itemsC), "），trial 同步。")
    print("L1 标题:", data["levels"][0]["title"], "| L2 标题:", data["levels"][1]["title"],
          "| L3 标题:", data["levels"][2]["title"])

if __name__ == "__main__":
    main()
