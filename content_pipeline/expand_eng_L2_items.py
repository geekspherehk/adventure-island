#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Expand English L2 (My school calendar) item bank from 15 to ~35 questions,
grounded in Longman English Leap 3A Chapter 2 textbook content (pages 14-25)."""

import json, os, copy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "app", "static", "data", "english.json")

def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

def find_level(kb, level_num):
    for lv in kb.get("levels", []):
        if lv.get("level") == level_num:
            return lv
    raise KeyError(f"level {level_num} not found")

def next_id(existing, tier):
    nums = [int(x["id"].split("-")[-1][1:]) for x in existing if x["id"].startswith(f"eng-L2-{tier}")]
    return max(nums, default=0) + 1

NEW_QUESTIONS = {
    "A": [
        {
            "q": "Which month comes before May?",
            "options": ["April", "March", "June", "February"],
            "answer": "April",
            "bloom": "Remember",
            "zpd": "A",
        },
        {
            "q": "Which month comes after August?",
            "options": ["September", "July", "October", "November"],
            "answer": "September",
            "bloom": "Remember",
            "zpd": "A",
        },
        {
            "q": "Which school event is for running races?",
            "options": ["Sports Day", "Book Week", "Open Day", "Parents' Day"],
            "answer": "Sports Day",
            "bloom": "Remember",
            "zpd": "A",
        },
        {
            "q": "Which event is for showing our work to guests?",
            "options": ["Open Day", "Sports Day", "Test Week", "Parents' Day"],
            "answer": "Open Day",
            "bloom": "Remember",
            "zpd": "A",
        },
        {
            "q": "At which event do we eat picnic food with friends?",
            "options": ["the school picnic", "English Camp", "Sports Day", "the Christmas party"],
            "answer": "the school picnic",
            "bloom": "Remember",
            "zpd": "A",
        },
        {
            "q": "Which event do we have to thank our teachers?",
            "options": ["Teachers' Day", "Parents' Day", "Sports Day", "Open Day"],
            "answer": "Teachers' Day",
            "bloom": "Remember",
            "zpd": "A",
        },
        {
            "q": "What is the ordinal word for 20?",
            "options": ["twentieth", "twenty", "twentyth", "twentyeth"],
            "answer": "twentieth",
            "bloom": "Remember",
            "zpd": "A",
        },
        {
            "q": "What is the ordinal word for 21?",
            "options": ["twenty-first", "twenty-one", "twenty-oneth", "twentieth-first"],
            "answer": "twenty-first",
            "bloom": "Remember",
            "zpd": "A",
        },
    ],
    "B": [
        {
            "q": "According to Emma, what do pupils dress up as during Book Week?",
            "options": [
                "their favourite book characters",
                "their teachers",
                "sports players",
                "animals",
            ],
            "answer": "their favourite book characters",
            "bloom": "Understand",
            "zpd": "B",
        },
        {
            "q": "What can pupils win at Book Week?",
            "options": ["books", "toys", "food", "medals"],
            "answer": "books",
            "bloom": "Understand",
            "zpd": "B",
        },
        {
            "q": "When is Sports Day this year?",
            "options": [
                "on 10th June",
                "on 23rd February",
                "on 27th February",
                "on 30th June",
            ],
            "answer": "on 10th June",
            "bloom": "Understand",
            "zpd": "B",
        },
        {
            "q": "Who takes part in Sports Day races?",
            "options": [
                "pupils, teachers and parents",
                "pupils only",
                "teachers only",
                "parents only",
            ],
            "answer": "pupils, teachers and parents",
            "bloom": "Understand",
            "zpd": "B",
        },
        {
            "q": "Which funny race does Ivan mention?",
            "options": [
                "the three-legged race",
                "the egg-and-spoon race",
                "the sack race",
                "the relay race",
            ],
            "answer": "the three-legged race",
            "bloom": "Understand",
            "zpd": "B",
        },
        {
            "q": "Look at the Sunshine Primary School poster. When is the school picnic?",
            "options": [
                "on the thirteenth of October",
                "on the thirtieth of November",
                "on the first of October",
                "on the tenth of June",
            ],
            "answer": "on the thirteenth of October",
            "bloom": "Understand",
            "zpd": "B",
        },
        {
            "q": "What can we do at the Christmas party?",
            "options": [
                "eat party food and exchange presents",
                "run in races and cheer",
                "play English games and watch cartoons",
                "show our work to guests",
            ],
            "answer": "eat party food and exchange presents",
            "bloom": "Understand",
            "zpd": "B",
        },
        {
            "q": "What do we do at English Camp?",
            "options": [
                "play English games and watch English cartoons",
                "eat picnic food with friends",
                "run in races and win prizes",
                "sing songs for our teachers",
            ],
            "answer": "play English games and watch English cartoons",
            "bloom": "Understand",
            "zpd": "B",
        },
    ],
    "C": [
        {
            "q": "Why does Ivan like Sports Day?",
            "options": [
                "Because everyone can relax and have fun after Exam Week.",
                "Because he can win lots of books.",
                "Because it is before the exams.",
                "Because pupils dress up as book characters.",
            ],
            "answer": "Because everyone can relax and have fun after Exam Week.",
            "bloom": "Analyze",
            "zpd": "C",
        },
        {
            "q": "What do pupils do on Teachers' Day according to the model text?",
            "options": [
                "They put cards on the noticeboard, sing songs and perform plays.",
                "They run in races and play games.",
                "They exchange presents and eat party food.",
                "They watch English cartoons.",
            ],
            "answer": "They put cards on the noticeboard, sing songs and perform plays.",
            "bloom": "Analyze",
            "zpd": "C",
        },
        {
            "q": "Which of the following is TRUE about Book Week?",
            "options": [
                "Pupils dress up as book characters and can win books.",
                "Pupils run races with their parents.",
                "Pupils eat fish balls and candy floss.",
                "Pupils watch English cartoons.",
            ],
            "answer": "Pupils dress up as book characters and can win books.",
            "bloom": "Analyze",
            "zpd": "C",
        },
        {
            "q": "When is Teachers' Day this year in the model text?",
            "options": [
                "on 30th June",
                "on 10th June",
                "on 1st October",
                "on 12th July",
            ],
            "answer": "on 30th June",
            "bloom": "Understand",
            "zpd": "C",
        },
    ],
}


def main():
    kb = load(DATA)
    lv = find_level(kb, 2)

    # The v2 schema uses 'items'; 'trial' is legacy and ignored when items exists.
    field = "items"
    bank = lv[field]
    for tier in ("A", "B", "C"):
        existing = bank.get(tier, [])
        start = next_id(existing, tier)
        for idx, q in enumerate(NEW_QUESTIONS[tier]):
            new_q = copy.deepcopy(q)
            new_q["id"] = f"eng-L2-{tier}{start + idx}"
            # All L2 questions share the level's kpId.
            new_q["kpId"] = lv.get("kpId", "eng-L2")
            existing.append(new_q)
        bank[tier] = existing

    save(DATA, kb)

    # Summary
    items = lv.get("items") or {}
    a = len(items.get("A", []))
    b = len(items.get("B", []))
    c = len(items.get("C", []))
    print(f"L2 expanded to A{a}/B{b}/C{c} = {a+b+c} questions")


if __name__ == "__main__":
    main()
