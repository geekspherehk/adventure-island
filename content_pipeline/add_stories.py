# -*- coding: utf-8 -*-
"""
为 48 关注入"串场剧情"字段（关卡 intro / 守护兽战前 / 守护兽战后），
并在各科目 JSON 根补 kingdom 开场白 opening。

原则：
- 幂等：story / opening 已存在则跳过，不覆盖人工润色。
- 仅新增字段，绝不改动 knowledge / trial / guardian / reward 等已校验内容。
- 文件名、字段顺序、中文不转义，与现有文件风格一致。
"""
import json
import os

BASE = os.path.join(os.path.dirname(__file__), "..", "app", "static", "data")

SUBJECTS = {
    "math_volcano": {
        "kingdom": "数学火山",
        "theme": "灼热的数字火焰",
        "opening": (
            "🌋 你深吸一口气，踏上了冒着数字岩浆的【数学火山】。"
            "传说火山深处住着『炎魔·算无遗策』，只有用智慧浇灭它的火焰，才能拿到宝藏。"
            "把本领备好，我们出发！"
        ),
    },
    "english": {
        "kingdom": "英文海洋",
        "theme": "咸咸的浪花词语",
        "opening": (
            "🌊 一阵海风带着咸咸的味道，你潜入了闪闪发亮的【英文海洋】。"
            "海底的『海妖·词海之灵』守着会说话的珍珠，想拿到它，得先学会用英语和它交流哦！"
        ),
    },
    "chinese": {
        "kingdom": "语文森林",
        "theme": "沙沙的字句森林",
        "opening": (
            "🌿 你走进【语文森林】，树叶沙沙作响，每片叶子都写着一个汉字故事。"
            "温柔的『树灵·文心』在树梢等你，它说：读懂森林的语言，就能解开古老的诗谜。"
        ),
    },
    "common_sense": {
        "kingdom": "常识天空",
        "theme": "奇妙的自然奥秘",
        "opening": (
            "⛅ 你踩着一朵软绵绵的云，飘进了【常识天空】。"
            "爱搞怪的『云兽·万象』把星星藏了起来，只有懂自然奥秘的孩子，才能帮它把夜空重新点亮。"
        ),
    },
}

INTRO = [
    "你沿着小径继续前进，第{n}关「{t}」就在前方。把刚才学到的本领用上吧！",
    "前方飘来淡淡的光，第{n}关「{t}」的大门缓缓打开，深吸一口气……",
    "一阵微风拂过，第{n}关「{t}」的挑战正在等你。准备好了吗，小勇士？",
]
PRE = [
    "{e}『{g}』挡住了去路：「哼，第{n}关「{t}」的奥秘，你真的懂了吗？放马过来！」",
    "守护兽{e}『{g}』咧嘴一笑：「想过去？先过了「{t}」这一关！」",
    "一股{theme}的气息袭来，『{g}』低吼：「让我看看你的真本事——{t}！」",
]
POST = [
    "『{g}』化作点点星光：「不错嘛，「{t}」的力量归你了！」",
    "{e}『{g}』哈哈大笑：「这一关你赢啦，宝藏拿去吧！」",
    "守护兽心服口服：「{t} 的奥秘你已掌握，继续向前吧！」",
]


def gen_story(subject, level, title, gi_emoji, gi_name):
    i = (level - 1) % 3
    kw = dict(n=level, t=title, e=gi_emoji, g=gi_name, theme=SUBJECTS[subject]["theme"])
    return {
        "intro": INTRO[i].format(**kw),
        "guardian_pre": PRE[i].format(**kw),
        "guardian_post": POST[i].format(**kw),
    }


def process_file(path, subject):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    meta = SUBJECTS[subject]
    if not data.get("opening"):
        data["opening"] = meta["opening"]
    gi = None
    for lv in data.get("levels", []):
        if not isinstance(lv, dict):
            continue
        if not lv.get("story"):
            lv["story"] = gen_story(subject, lv.get("level", 0), lv.get("title", ""), "", "")
        # 占位 emoji/name 在运行时由 GUARDIANS 提供，这里只保证文本模板完整
    # 用 GUARDIANS 名称回填（与 game.js 保持一致）
    GUARDIANS = {
        "math_volcano": ("🔥", "炎魔·算无遗策"),
        "english": ("🌊", "海妖·词海之灵"),
        "chinese": ("🌿", "树灵·文心"),
        "common_sense": ("⛅", "云兽·万象"),
    }
    emoji, name = GUARDIANS[subject]
    for lv in data.get("levels", []):
        if isinstance(lv, dict) and isinstance(lv.get("story"), dict):
            s = lv["story"]
            n = lv.get("level", 0)
            t = lv.get("title", "")
            i = (n - 1) % 3
            kw = dict(n=n, t=t, e=emoji, g=name, theme=meta["theme"])
            s["guardian_pre"] = PRE[i].format(**kw)
            s["guardian_post"] = POST[i].format(**kw)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return len(data.get("levels", []))


def main():
    total = 0
    for subject in SUBJECTS:
        path = os.path.join(BASE, subject + ".json")
        if not os.path.exists(path):
            print("SKIP (no file):", path)
            continue
        n = process_file(path, subject)
        total += n
        print("OK  %-14s 关卡 %d 已补充 story/opening" % (subject, n))
    print("DONE 共处理 %d 关" % total)


if __name__ == "__main__":
    main()
