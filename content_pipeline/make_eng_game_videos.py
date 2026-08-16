# -*- coding: utf-8 -*-
"""
Generate game-contract English explainer videos for L1 & L2 (HK Longman English
Leap 3A) and drop them into app/static/videos/ with the exact names the live
game (app/static/data/english.json) expects:

  eng_L{n}_card{k}_yue.mp4 <- GENERATED (Cantonese)   [referenced by the game]
  eng_L{n}_card{k}_en.mp4  <- GENERATED (English) iff --with-en is passed
                             (the game only references _yue for cards, so this
                              is an optional preservation of the English asset)

NOTE: The unit-level "main" walkthrough videos (eng_L{n}_main_*.mp4) were
dropped — every knowledge point now has its own per-card video, so a separate
unit summary would be redundant. This script therefore only produces card
videos. english.json no longer carries `knowledge.videos`; the game renders
only `cards[].video`.

Reuses draw_slide / gen_seg / run / fonts from make_eng_video.py so the visual
style is identical to the shipped explainer videos.
"""
import os, re, sys, json, shutil
import make_eng_video as M

ROOT = M.ROOT
OUT = M.OUT
FFMPEG = M.FFMPEG

# Mandarin (Putonghua) voice + light brighten, matching the Cantonese tuning.
CMN_VOICE = "zh-CN-XiaoxiaoNeural"
RATE_CN = "+0%"
PITCH_CN = "+20Hz"

# ---------------------------------------------------------------------------
# Mandarin narration for the two unit "main" walkthroughs.
# Structure mirrors make_eng_video.LEVELS[kn]["pages"]: pages whose `example`
# is a dict need a {intro, q, a} script; pages with example=None need a string.
# ---------------------------------------------------------------------------
CMN_MAIN = {
    1: [
        "同学们好！今天我们学习第一课 Fun at school，一起来学怎么用英语说说我们会做的事。",
        {"intro": "首先，我们说能力。用 can 表示“会、能做到”，用 can't 表示“不会、做不到”。",
         "q": "比如：I can swim，我会游泳；I can't ride a horse，我不会骑马。大家听得出区别吗？",
         "a": "对，can 是“会”，can't 是“不会”，很简单！"},
        {"intro": "接着，怎么提问呢？我们用 Can you 开头，再加上动词。",
         "q": "比如：Can you play basketball? 你会打篮球吗？",
         "a": "回答：Yes, I can，会；或者 No, I can't，不会。"},
        {"intro": "然后，连接想法，用三个小词：and、but、or。and 连接相同的想法，but 表示转折，or 表示选择。",
         "q": "比如：I can swim and I can run，我会游泳也会跑步，两样都做得到。",
         "a": "用 but 表示对比：I can swim but I can't dive，我会游泳但不会潜水。"},
        {"intro": "有个重要规则：play 这个词。球类和游戏前面不加 the，比如 play football；但乐器前面要加 the，比如 play the piano。",
         "q": "这句话对还是错？play the basketball。",
         "a": "错。我们说 play basketball，不加 the。只有乐器才要 the，很棒！"},
        "总结一下：用 can 和 can't 说能力；问 Can you...?；用 and、but、or 连接；记住乐器前面加 the。我们下节课见！",
    ],
    2: [
        "同学们好！这是第二课 My school calendar，今天学习怎么用英语说日期和学校活动。",
        {"intro": "首先，说日期。我们问 What's the date? 回答用 the，加序数词，加 of，加月份。",
         "q": "比如：What's the date? It's the first of October，也就是十月一号。",
         "a": "我们用序数词，像 first、second、third，很好！"},
        {"intro": "三个表示时间的小词：on、in、from...to。具体日期用 on，月份或年份用 in，一段时间用 from...to。",
         "q": "比如：on the first of October，十月一号；in October，十月；from 27th February to 3rd March，从二月二十七到三月三号。",
         "a": "也就是：日期用 on，月份用 in，一段时间用 from...to，记住啦！"},
        {"intro": "一年有十二个月，我们一起读：January、February、March、April、May、June、July、August、September、October、November、December。",
         "q": "比如：The school year starts in September，学年九月开始。",
         "a": "对，说月份要加 in，做得好。"},
        {"intro": "学校一年有几个特别日子，叫 school events：Sports Day、Open Day、Parents' Day，还有 Book Week。",
         "q": "比如：Sports Day is on the 14th of November，运动日是十一月十四号。",
         "a": "说活动日期要加 on，完美！"},
        "总结一下：问 What's the date?；日期用 on，月份用 in，一段时间用 from...to；再说说学校活动的日期。做得好，下次见！",
    ],
}

# ---------------------------------------------------------------------------
# Cantonese per-card narration (game-required _yue tracks).
# ---------------------------------------------------------------------------
CARD_YUE = {
    1: [
        "呢張卡講課外活動嘅詞彙。分三類：球類，好似 badminton、basketball、football、table tennis；樂器，好似 guitar、piano、recorder、violin；同埋棋類，好似 Chinese chess。見到圖先諗英文，再聽發音跟住讀。例如 play badminton、play basketball、play the violin、play Chinese chess。",
        "呢張卡學句型。用 Can you play 加活動，嚟問人哋識唔識。識就答 Yes, I can，唔識就答 No, I can't。記住回答嗰陣，主語同 can 唔可以漏咗。例如：Can you play football? Yes, I can，或者 No, I can't。",
        "呢張卡講 the 嘅規則。打波同下棋前面通常唔使加 the；但係樂器前面通常要加 the。口訣：球棋無 the，樂器有 the。例如 play basketball 啱，play the basketball 錯；play the piano 啱，play piano 錯。",
        "呢張卡學連詞。and 連接兩樣都鍾意；but 連接轉折；or 用喺否定句或者選擇。先判斷句係肯定、轉折定係否定，再揀連詞。例如 I like sports and music；I like sports but I don't like music；I don't like sports or music。",
        "呢張卡係閱讀。訪問入面 Mr Walker 識 play football and rugby，但佢唔識 play table tennis or badminton，佢仲識 play the bagpipes。讀題嗰陣先圈出人名同活動詞，再返去文中搵句子。例如：What can Mr Walker play? He can play football, rugby and the bagpipes。",
        "呢張卡學自然拼讀。all 組合讀 /ɔːl/，喺 football、basketball、tall、mall、wall、fall 入面發一樣嘅音。仲有 call、small、walk、talk、ball。將啲 rhyming words 排埋一齊，當唱歌咁讀出嚟。",
    ],
    2: [
        "呢張卡學問日期。用 What's the date? 問今日幾號，回答用 the 加序數詞 加 of 加月份。例如 It's the first of October。日期公式就係 the 加序數 加 of 加月份。",
        "呢張卡學時間介詞。具體一日用 on，好似 on the first of October；月份或者年份用 in，好似 in October、in 2026；一段時間用 from...to，好似 from 17th October to 21st October。口訣：日 on、月 in、段 from...to。",
        "呢張卡學序數詞。1st = first、2nd = second、3rd = third、4th = fourth，21st = twenty-first、31st = thirty-first。日期要用序數詞，唔係基數詞。例如 1 唔講 one 要講 first；21 講 twenty-first，有連字符。",
        "呢張卡學月份。一年十二個月：January、February、March、April、May、June、July、August、September、October、November、December。月份開頭大寫；講月份用 in，好似 in September。",
        "呢張卡學學校活動。學校特別日子：Sports Day、Open Day、Parents' Day、Test Week、Exam Week、the school picnic、English Camp。呢啲名常常大寫；活動喺具體某日，用 on。例如 Sports Day is on the 14th of November。",
    ],
}

# ---------------------------------------------------------------------------
# English per-card narration (optional, --with-en). Preserves the English
# narration investment; not referenced by the live game's card video field.
# ---------------------------------------------------------------------------
CARD_EN = {
    1: [
        "In this card we learn after-school activity words. They come in three groups: sports like badminton, basketball, football, table tennis; instruments like guitar, piano, recorder, violin; and board games like Chinese chess. Look at the picture, think of the English word, then listen and repeat. For example: play badminton, play basketball, play the violin, play Chinese chess.",
        "This card teaches the question pattern. Ask 'Can you play' plus an activity to find out if someone can do it. If they can, answer 'Yes, I can.' If not, 'No, I can't.' Remember not to drop the subject and 'can' in your answer. For example: Can you play football? Yes, I can, or No, I can't.",
        "This card reveals the secret of 'the'. With sports and board games we usually do NOT use 'the'. With musical instruments we usually DO use 'the'. A quick rule: no 'the' for balls and chess, 'the' for instruments. For example: play basketball is right, play the basketball is wrong. Play the piano is right, play piano is wrong.",
        "This card is about joining ideas. Use 'and' to link two things you like. Use 'but' for a contrast. Use 'or' in negative sentences or for choices. First decide if your sentence is positive, contrasting, or negative, then pick the word. For example: I like sports and music. I like sports but I don't like music. I don't like sports or music.",
        "This card is a reading task. In the interview, Mr Walker can play football and rugby, but he can't play table tennis or badminton. He can also play the bagpipes. When reading, first circle the person's name and the activity words, then find the matching sentence in the text. For example: What can Mr Walker play? He can play football, rugby and the bagpipes.",
        "This card is about phonics. The 'all' pattern sounds /ɔːl/, the same in football, basketball, tall, mall, wall, fall. More words: call, small, walk, talk, ball. Line up the rhyming words and read them like a song.",
    ],
    2: [
        "This card teaches asking the date. Use 'What's the date?' to ask what day it is today. Answer with THE, then an ordinal number, then OF, then the month. For example: It's the first of October. The formula is: the plus ordinal plus of plus month.",
        "This card is about time prepositions. Use 'on' for a specific day, like on the first of October. Use 'in' for a month or a year, like in October or in 2026. Use 'from...to' for a period, like from 17th October to 21st October. A rule to remember: day on, month in, period from...to.",
        "This card is about ordinal numbers. 1st is first, 2nd is second, 3rd is third, 4th is fourth. 21st is twenty-first, 31st is thirty-first. In dates we use ordinals, not cardinals. For example, say 'first' not 'one'; say 'twenty-first' with a hyphen.",
        "This card is about the months. There are twelve in a year: January, February, March, April, May, June, July, August, September, October, November, December. Months start with a capital letter. To talk about a month, use 'in', like in September.",
        "This card is about school events. Special days at school include Sports Day, Open Day, Parents' Day, Test Week, Exam Week, the school picnic, and English Camp. These names are usually capitalised. An event happens on a specific day, so use 'on'. For example: Sports Day is on the 14th of November.",
    ],
}


def render_pages(out_name, pages, scripts, voice, rate, pitch):
    """Render a multi-slide walkthrough (used for the unit 'main' videos)."""
    tmp = out_name + "_tmp"
    os.makedirs(tmp, exist_ok=True)
    segs, audios = [], []
    idx = 0
    for i, p in enumerate(pages):
        ex = p.get("example")
        scr = scripts[i]
        items = p.get("items")
        if isinstance(ex, dict):
            intro_img = M.draw_slide(p["title"], p["big"], p.get("body"), items, ex, "full", show_example=False)
            intro_scr = scr["intro"] if isinstance(scr, dict) else None
            s, a = M.gen_seg(intro_img, intro_scr, tmp, idx, voice, rate, pitch)
            segs.append(s); audios.append(a); idx += 1
            q_img = M.draw_slide(p["title"], p["big"], p.get("body"), None, ex, "q")
            q_scr = scr["q"] if isinstance(scr, dict) else None
            s, a = M.gen_seg(q_img, q_scr, tmp, idx, voice, rate, pitch)
            segs.append(s); audios.append(a); idx += 1
            s, a = M.gen_seg(q_img, None, tmp, idx, voice, rate, pitch)
            segs.append(s); audios.append(a); idx += 1
            a_img = M.draw_slide(p["title"], p["big"], p.get("body"), None, ex, "full")
            a_scr = scr["a"] if isinstance(scr, dict) else None
            s, a = M.gen_seg(a_img, a_scr, tmp, idx, voice, rate, pitch)
            segs.append(s); audios.append(a); idx += 1
        else:
            img = M.draw_slide(p["title"], p["big"], p.get("body"), items, ex, "full")
            s, a = M.gen_seg(img, scr if isinstance(scr, str) else None, tmp, idx, voice, rate, pitch)
            segs.append(s); audios.append(a); idx += 1
    _mux(out_name, tmp, segs, audios)
    return out_name


def render_card(out_name, title, points, tip, example, script, voice, rate, pitch, pause=3.4):
    """Render a short, focused card clip: concept slide (knowledge points as
    ITEM bullets, narrated) + example slide (silent pause so kids can read).
    Knowledge points are shown as clear bullet ITEMs, never as one continuous
    paragraph, per the user's design requirement."""
    tmp = out_name + "_tmp"
    os.makedirs(tmp, exist_ok=True)
    segs, audios = [], []
    items = list(points) if points else []
    if tip:
        # Plain text only — emoji glyphs are not in Microsoft YaHei and would
        # render as tofu boxes. The bullet dot is added by _draw_items().
        items = items + ["小提示：" + tip]
    img1 = M.draw_slide(title, None, None, items, None, "full")
    s1, a1 = M.gen_seg(img1, script, tmp, 0, voice, rate, pitch)
    segs.append(s1); audios.append(a1)
    if example:
        img2 = M.draw_slide(title, None, None, None, example, "full")
        s2, a2 = M.gen_seg(img2, None, tmp, 1, voice, rate, pitch, pause=pause)
        segs.append(s2); audios.append(a2)
    _mux(out_name, tmp, segs, audios)
    return out_name


def render_items_card(out_name, title, items, example, voice, rate, pitch,
                      pause=3.4, intro=None):
    """Item-based card clip — the canonical renderer for EVERY subject.

    Pedagogical rule (instructional-design guidance): the video must present
    knowledge as discrete, scannable ITEMS, never as one paragraph. So:
      * every item gets its own slide where it is HIGHLIGHTED (the rest dimmed),
        and the voiceover narrates exactly that one item  ->  what you see is
        what you hear, one point at a time;
      * an optional `intro` line gives a one-slide framing overview first;
      * the worked `example` is a final silent slide for self-reading.

    This replaces the old pattern where the screen showed bullets but the voice
    read a long paragraph — now screen == voice == items, for maths and English
    alike.
    """
    tmp = out_name + "_tmp"
    os.makedirs(tmp, exist_ok=True)
    segs, audios = [], []
    idx = 0
    # Optional framing overview: show all items, none highlighted.
    if intro:
        img0 = M.draw_slide(title, None, None, items, None, "full", highlight=None)
        s0, a0 = M.gen_seg(img0, intro, tmp, idx, voice, rate, pitch)
        segs.append(s0); audios.append(a0); idx += 1
    # Walk through each item, highlighting it while its narration plays.
    for i, it in enumerate(items):
        img = M.draw_slide(title, None, None, items, None, "full", highlight=i)
        s, a = M.gen_seg(img, it, tmp, idx, voice, rate, pitch)
        segs.append(s); audios.append(a); idx += 1
    # Worked example — silent pause so the child can read at their own pace.
    if example:
        img2 = M.draw_slide(title, None, None, None, example, "full")
        s2, a2 = M.gen_seg(img2, None, tmp, idx, voice, rate, pitch, pause=pause)
        segs.append(s2); audios.append(a2)
    _mux(out_name, tmp, segs, audios)
    return out_name


def _mux(out_name, tmp, segs, audios):
    vlist = os.path.join(tmp, "vlist.txt")
    with open(vlist, "w", encoding="utf-8") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    silent = os.path.join(tmp, "silent.mp4")
    M.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", vlist, "-c", "copy", silent])
    alist = os.path.join(tmp, "alist.txt")
    with open(alist, "w", encoding="utf-8") as f:
        for a in audios:
            f.write(f"file '{a}'\n")
    audio = os.path.join(tmp, "audio.mp3")
    M.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", alist, "-c", "copy", audio])
    M.run([FFMPEG, "-y", "-i", silent, "-i", audio, "-c:v", "copy",
           "-c:a", "aac", "-shortest", "-movflags", "+faststart", out_name])
    print(f"  -> {os.path.basename(out_name)}  ({os.path.getsize(out_name)//1024} KB)")


def _clean_md(s):
    return (s or "").replace("**", "").replace("*", "").strip()


def _strip_num(title):
    """Drop a leading circled/numbered marker like '① ' or '1. ' from a title
    so it reads naturally inside a narration sentence."""
    return re.sub(r"^\s*[①-⑳⑴-⑷0-9]+[.\、]\s*", "", title or "").strip()


def main():
    with_en = "--with-en" in sys.argv
    cards_only = "--cards-only" in sys.argv
    if not M.FONT_PATH:
        print("No font found, cannot generate."); raise SystemExit(1)

    data_path = os.path.join(ROOT, "app", "static", "data", "english.json")
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)
    levels = {lv["level"]: lv for lv in data["levels"]}

    # Per-card videos only (the unit-level "main" walkthroughs were dropped:
    # each knowledge point already has its own card video, so a separate unit
    # summary would be redundant).
    # Every card uses the item-based renderer: the data's `points` are shown as
    # highlighted bullets and narrated item-by-item (screen == voice), never as
    # one paragraph. The old paragraph narration (CARD_YUE / CARD_EN) is no
    # longer used for the in-game card videos.
    print("== Generating card videos (item-based) ==")
    for n in (1, 2):
        cards = levels[n]["knowledge"]["cards"]
        for k, card in enumerate(cards, start=1):
            title = card["title"]
            items = [p for p in (card.get("points") or []) if p.strip()]
            example = _clean_md(card.get("example"))
            intro = "呢張卡我哋學：" + _strip_num(title) + "。"
            # Cantonese (game-required)
            yue_out = os.path.join(OUT, f"eng_L{n}_card{k}_yue.mp4")
            render_items_card(yue_out, title, items, example,
                              M.YUE_VOICE, M.RATE_YUE, M.PITCH_YUE, intro=intro)
            # English (optional preservation)
            if with_en:
                en_items = items
                en_out = os.path.join(OUT, f"eng_L{n}_card{k}_en.mp4")
                render_items_card(en_out, title, en_items, example,
                                 M.ENG_VOICE, M.RATE_EN, M.PITCH_EN,
                                 intro="In this card we learn: " + _strip_num(title) + ".")

    print("Done.")


if __name__ == "__main__":
    main()
