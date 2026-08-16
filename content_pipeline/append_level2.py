#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 Chapter 2 关卡追加到 english.json。"""
import json
import os

p = r'D:\src\advanture\adventure-island\knowledge_base\english.json'

with open(p, 'r', encoding='utf-8') as f:
    kb = json.load(f)

level2 = {
    "level": 2,
    "subject": "english",
    "kingdom": "英文海洋",
    "grade": "香港小三",
    "title": "校园日历大冒险",
    "reviewed": False,
    "knowledge": {
        "emoji": "📅",
        "fragment": "欢迎来到香港小三英文第二课！这一课叫“My school calendar”（我的校园日历）。我们要学会问日期：“What's the date?” 和问活动时间：“When's the school picnic?”，还要用正确的介词回答：具体日期用 on（on the first of October），月份用 in（in October），一段时间用 from...to（from 17th October to 21st October）。另外要认识 1st–31st 的序数词，以及学校里常见的活动：Sports Day、Open Day、Parents' Day、Test Week、Exam Week、the school picnic、English Camp。",
        "metaphor": "校园日历就像一张藏宝图，每个活动都是一个时间关卡；“on”是精准定位某一天，“in”是进入某个月份大门，“from...to”则是从起点走到终点的路线。",
        "points": [
            "What's the date? 回答：It's the first of October.",
            "When's the school picnic? 回答：It's on the thirteenth of October.",
            "具体日期用 on，月份用 in，一段时间用 from...to",
            "序数词：1st=first, 2nd=second, 3rd=third, 21st=twenty-first, 31st=thirty-first",
            "学校活动词汇：Sports Day, Open Day, Parents' Day, Test Week, Exam Week, the school picnic, English Camp"
        ]
    },
    "trial": {
        "A": [
            {
                "q": "看日历，National Day 是十月一日。应该怎么说？",
                "options": [
                    "It's on the first of October.",
                    "It's in the first of October.",
                    "It's from the first of October.",
                    "It's at the first of October."
                ],
                "answer": "It's on the first of October.",
                "explain": "具体日期要用 on，例如 on the first of October；月份才用 in。"
            },
            {
                "q": "Book Week 从 2 月 27 日到 3 月 3 日。哪一句正确？",
                "options": [
                    "It's in 27th February to 3rd March.",
                    "It's from 27th February to 3rd March.",
                    "It's on 27th February to 3rd March.",
                    "It's at 27th February."
                ],
                "answer": "It's from 27th February to 3rd March.",
                "explain": "表示“从……到……”的一段时间，要用 from...to...。"
            },
            {
                "q": "What's the date? 图片显示 January 1st。应回答：",
                "options": [
                    "It's the first of January.",
                    "It's one of January.",
                    "It's January one.",
                    "It's on first January."
                ],
                "answer": "It's the first of January.",
                "explain": "日期的标准说法是 “It's the + 序数词 + of + 月份”，所以是 the first of January。"
            }
        ],
        "B": [
            {
                "q": "根据 Emma 的网页，Book Week 是什么时候？",
                "options": [
                    "on 27th February",
                    "from 27th February to 3rd March",
                    "in March",
                    "on 3rd March"
                ],
                "answer": "from 27th February to 3rd March",
                "explain": "Emma 说 “This year it is from 27th February to 3rd March.”，所以是持续一段时间。"
            },
            {
                "q": "看课本第 21 页的年历，Sports Day 在什么时候？",
                "options": [
                    "on the twenty-third of February",
                    "in February",
                    "from 1st to 23rd February",
                    "at February"
                ],
                "answer": "on the twenty-third of February",
                "explain": "年历上 Sports Day 圈在 February 的 23 号，具体日期用 on，23rd 读作 twenty-third。"
            }
        ],
        "C": [
            {
                "q": "根据 Skill Practice 的范文，为什么要庆祝 Teachers' Day？",
                "options": [
                    "Because students want to thank their teachers.",
                    "Because students want to play games.",
                    "Because students want to win books.",
                    "Because students want to have races."
                ],
                "answer": "Because students want to thank their teachers.",
                "explain": "范文中写 “We have this event because we want to thank our teachers.”。"
            }
        ]
    },
    "guardian": {
        "type": "comprehensive",
        "prompt": "Write about your favourite school event. Use at least 4 of the 5W1H questions (What, Where, When, Who, Why, How). Use the simple present tense, correct prepositions (in / on / from ... to), and linking words (and, because, too). Write at least 50 words.",
        "rubric": [
            "回答了 What/Where/When/Who/Why/How 中至少 4 个问题",
            "正确使用了 on / in / from...to 至少各一次",
            "使用了 and 或 because 连接句子",
            "字数 ≥ 50 词，拼写与语法基本正确"
        ]
    },
    "reward": {
        "coins": 35,
        "title": "校园日历小管家"
    }
}

kb["levels"].append(level2)
kb["levels"].sort(key=lambda x: x.get("level", 0))

with open(p, 'w', encoding='utf-8') as f:
    json.dump(kb, f, ensure_ascii=False, indent=2)

print(f"Appended level {level2['level']}. Total levels: {len(kb['levels'])}")
