# -*- coding: utf-8 -*-
"""
Generate English explainer videos for Grade 3 Adventure Island (HK Longman English Leap 3A).
Same local pipeline as the maths videos:
    Pillow draws slide frames -> edge_tts narrates -> ffmpeg muxes to mp4.

Notes on the three presentation rules applied here:
  1) Speed & tone: English narration is slowed to ~0.8x (rate="-20%") and
     brightened (pitch="+30Hz") for children; Cantonese stays at normal speed
     with a light brighten (pitch="+20Hz"). Both use edge_tts native rate/pitch
     (no ffmpeg atempo). Sentences are split and a short ~0.32s pause is inserted
     between them so the delivery is not one monotone run.
  2) Knowledge points with several sentences are rendered as bullet ITEMS (one
     point per line) so the slide reads clearly instead of one long paragraph.
  3) All-caps emphasis words (CAN, THE, ON, AND ...) are lowercased before TTS so
     they are read as WORDS, not spelled out letter-by-letter. Slides keep the
     caps for visual emphasis; only the spoken text is normalised.

Dependencies (install into the project venv):
    pip install edge_tts imageio-ffmpeg pillow

Usage:
    python make_eng_video.py                 # build all English chapters (en + yue)
    python make_eng_video.py l1eng           # build only Unit 1
    python make_eng_video.py l2eng           # build only Unit 2
"""
import os, re, asyncio, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg
import edge_tts

# British English voice (matches Hong Kong Longman / UK English variety)
ENG_VOICE = "en-GB-SoniaNeural"
# Cantonese voice for the Cantonese-adapted explanation track
YUE_VOICE = "zh-HK-HiuGaaiNeural"
# Narration tuning (edge_tts 7.x native rate/pitch — no ffmpeg atempo needed):
#   English is slowed ~20% (~0.8x) and brightened for children.
#   Cantonese stays at normal speed with a light brighten.
#   rate/pitch strings must match edge_tts validation: rate="^[+-]\d+%$", pitch="^[+-]\d+Hz$".
RATE_EN = "-20%"
RATE_YUE = "+0%"
PITCH_EN = "+30Hz"
PITCH_YUE = "+20Hz"
SENT_PAUSE = 0.32  # seconds of natural pause inserted between sentences

# Spoken-form ordinal words (1..31) so "27th"/"3rd" are read as WORDS, not as
# "twenty seven th" / letters. Slides keep the original "27th"/"3rd" text.
_ORD = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth",
        6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth", 10: "tenth",
        11: "eleventh", 12: "twelfth", 13: "thirteenth", 14: "fourteenth",
        15: "fifteenth", 16: "sixteenth", 17: "seventeenth", 18: "eighteenth",
        19: "nineteenth", 20: "twentieth", 30: "thirtieth"}
for _n in range(21, 30):
    _ORD[_n] = "twenty-" + _ORD[_n % 10]
_ORD[31] = "thirty-first"
def _expand_ord(m):
    n = int(m.group(1))
    return _ORD.get(n, m.group(0))


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "app", "static", "videos")
os.makedirs(OUT, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

W, H = 1280, 720

def normalize_tts(text):
    """Lowercase all-caps English words so TTS reads them as WORDS
    (e.g. 'CAN' -> 'can') instead of spelling them letter-by-letter.
    Chinese characters and normally-cased text are left untouched."""
    if not text:
        return text
    t = re.sub(r"\b[A-Z]{2,}(?:'[A-Z]{1,2})?\b",
               lambda m: m.group(0).lower(), text)
    # Drop literal "..." so TTS does not read "dot dot dot" (e.g. "FROM...TO" -> "from to").
    t = t.replace("...", " ")
    # Expand ordinal numbers to words so "27th"/"3rd" are read correctly
    # (e.g. "27th February" -> "twenty-seventh February", "3rd March" -> "third March").
    t = re.sub(r"\b(\d{1,2})(st|nd|rd|th)\b", _expand_ord, t)
    return t

def find_font():
    # Prefer a CJK-capable font FIRST so Chinese (card body / tip / example)
    # renders with real glyphs instead of tofu boxes. These fonts also render
    # Latin cleanly, so English on-screen text stays sharp. Arial/Calibri
    # (Latin-only) are kept only as a last-resort fallback.
    cands = [
        "C:/Windows/Fonts/msyh.ttc",          # 微軟雅黑 (用戶指定, 2026-08-15)
        "C:/Windows/Fonts/msjh.ttc",          # 微軟正黑體 (繁體, HK) 後備
        "C:/Windows/Fonts/NotoSansSC-VF.ttf", # 思源黑體 (CJK)
        "C:/Windows/Fonts/simhei.ttf",        # 黑體
        "C:/Windows/Fonts/arial.ttf",         # 純拉丁後備 (最後)
        "C:/Windows/Fonts/calibri.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]
    for c in cands:
        if os.path.exists(c):
            return c
    return None

FONT_PATH = find_font()
print("Font:", FONT_PATH)

def font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except Exception:
        return ImageFont.truetype(FONT_PATH, size, index=0)

def wrap_en(draw, text, fnt, max_w):
    """Word-aware wrap for Latin text, character-aware wrap for CJK runs.
    Handles multi-line input (e.g. a card body joined with its tip) by wrapping
    each paragraph independently, so the caller receives a flat list of display
    lines. This lets the same slide renderer handle both English bullet points
    and Chinese card body/example text without overflowing the 1280px canvas."""
    if text is None:
        return []
    out = []
    for para in str(text).split("\n"):
        if not para.strip():
            continue
        # Break the paragraph into pieces: individual CJK chars, runs of
        # non-CJK non-space chars (Latin words), and whitespace.
        pieces = re.findall(
            r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]"
            r"|[^\s\u3000-\u303f\u3400-\u9fff\uff00-\uffef]+"
            r"|\s+", para)
        lines, cur = [], ""
        for p in pieces:
            trial = cur + p
            if draw.textlength(trial, font=fnt) > max_w and cur.strip():
                lines.append(cur.rstrip())
                # Drop a leading space on the wrapped line so it stays left-aligned.
                cur = p[1:] if (p and p[0] == " ") else p
            else:
                cur = trial
        if cur.strip():
            lines.append(cur.rstrip())
        out.extend(lines or [para])
    return out

# ---- Cartoon / child-friendly theme --------------------------------------
PALETTE = [
    (255, 99, 132),   # pink-red
    (255, 159, 67),   # orange
    (255, 205, 86),   # amber
    (75, 192, 192),   # teal
    (54, 162, 235),   # blue
    (153, 102, 255),  # purple
    (120, 200, 120),  # green
]
BANNER = (255, 138, 101)        # friendly coral
PANEL_BORDER = (100, 181, 246)  # sky blue
TIP_BG = (255, 241, 158)        # soft yellow
TIP_BORDER = (255, 193, 71)
INK = (60, 60, 90)              # readable text


def font_b(size):
    """Bold weight of the chosen family (falls back to regular)."""
    for p in ("C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/simhei.ttf", FONT_PATH):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return font(size)


def _gradient_bg(width, height, top, bottom):
    """Fast vertical gradient via PIL's built-in linear gradient mask."""
    t = Image.new("RGB", (width, height), top)
    b = Image.new("RGB", (width, height), bottom)
    mask = Image.linear_gradient("L").resize((width, height))  # 0 (top) -> 255 (bottom)
    return Image.composite(t, b, mask)


def _star(d, cx, cy, r, fill, outline=None):
    import math
    pts = []
    for i in range(10):
        ang = math.pi / 5 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=fill, outline=outline)


def _decor(d, W, H):
    """Playful doodles in the margins (outside the white panel)."""
    for (x, y, r) in [(70, 210, 16), (1180, 230, 13), (90, 470, 12),
                      (1170, 500, 15), (60, 660, 14), (1200, 660, 12)]:
        _star(d, x, y, r, (255, 224, 130))
    for (x, y, r, c) in [(1100, 122, 22, (180, 225, 255)), (150, 120, 16, (200, 235, 255)),
                         (1140, 662, 18, (200, 240, 220)), (120, 360, 14, (255, 214, 224))]:
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)


def _draw_items(d, items, x, y0, bottom, fnt_size=32, highlight=None):
    """Numbered, colorful circular bullets — friendly for kids.
    When `highlight` (an item index) is given, that item is emphasised with a
    soft accent panel + bold text while the others are dimmed, so an explainer
    video can walk through the list one point at a time (screen == voice)."""
    fnt = font(fnt_size)
    line_h = 50
    gap = 16
    max_w = W - 320
    y = y0
    for i, it in enumerate(items):
        lines = wrap_en(d, it, fnt, max_w)
        if y + line_h * len(lines) > bottom - 26:
            break
        c = PALETTE[i % len(PALETTE)]
        is_hl = (highlight is not None and i == highlight)
        r0 = 17
        tx = x + 2 * r0 + 18
        if is_hl:
            box_l, box_t = x - 16, y - 16
            box_r, box_b = W - 104, y + line_h * len(lines) + 8
            d.rounded_rectangle([box_l, box_t, box_r, box_b], radius=16,
                                fill=(255, 237, 209), outline=(255, 167, 38), width=4)
            num_c = (255, 138, 101)
            txt_c = (170, 75, 15)
            tf = font_b(fnt_size + 4)
        else:
            num_c = c
            txt_c = (150, 158, 172) if highlight is not None else INK
            tf = fnt
        d.ellipse([x, y - r0, x + 2 * r0, y + r0], fill=num_c)
        d.text((x + r0, y), str(i + 1), font=font_b(24), fill=(255, 255, 255), anchor="mm")
        for ln in lines:
            d.text((tx, y), ln, font=tf, fill=txt_c, anchor="lm")
            y += line_h
        y += gap


def _draw_tip(d, text, x, y, w, h):
    d.rounded_rectangle([x, y, x + w, y + h], radius=18, fill=TIP_BG, outline=TIP_BORDER, width=4)
    d.rounded_rectangle([x + 18, y + 14, x + 122, y + 46], radius=12, fill=(255, 167, 38))
    d.text((x + 70, y + 30), "小提示", font=font_b(22), fill=(255, 255, 255), anchor="mm")
    ty = y + 66
    for ln in wrap_en(d, text, font(28), w - 54):
        d.text((x + 30, ty), ln, font=font(28), fill=(140, 100, 20), anchor="lm")
        ty += 42


def draw_slide(title, big=None, body=None, items=None, example=None,
               example_mode="full", show_example=True, highlight=None):
    img = _gradient_bg(W, H, (173, 216, 255), (224, 247, 255))
    d = ImageDraw.Draw(img)
    _decor(d, W, H)
    # title banner (rounded, friendly coral)
    d.rounded_rectangle([60, 26, W - 60, 104], radius=20, fill=BANNER)
    d.text((W // 2, 65), title, font=font_b(46), fill=(255, 255, 255), anchor="mm")
    # white panel with thick sky-blue border
    d.rounded_rectangle([80, 140, W - 80, 648], radius=30, fill=(255, 255, 255),
                        outline=PANEL_BORDER, width=6)
    if show_example and example:
        _draw_big_example(d, example, example_mode)
    else:
        cx = W // 2
        TIP = "小提示："
        real = [it for it in (items or []) if not it.startswith(TIP)]
        tips = [it[len(TIP):].strip() for it in (items or []) if it.startswith(TIP)]
        if big:
            d.text((cx, 250), big, font=font_b(78), fill=(41, 98, 160), anchor="mm")
            y0 = 350
        else:
            y0 = 190
        if tips:
            tip_box_y = 520
            _draw_items(d, real, 108, y0, tip_box_y - 10, highlight=highlight)
            _draw_tip(d, "\n".join(tips), 100, tip_box_y, W - 200, 112)
        elif real:
            _draw_items(d, real, 108, y0, 612, highlight=highlight)
        elif body:
            cy = y0 + 6
            for ln in wrap_en(d, body, font(34), W - 240):
                d.text((cx, cy), ln, font=font(34), fill=(60, 70, 85), anchor="mm")
                cy += 50
    # footer
    d.text((W // 2, H - 40), "Adventure Island", font=font(22),
           fill=(120, 150, 190), anchor="mm")
    return img


def _draw_big_example(d, example, mode):
    """Example panel, restyled to match the cartoon theme."""
    d.rounded_rectangle([100, 160, W - 100, 628], radius=24, fill=(240, 248, 255),
                        outline=PANEL_BORDER, width=4)
    d.rounded_rectangle([130, 184, 280, 226], radius=14, fill=(102, 187, 106))
    d.text((205, 205), "Example", font=font_b(24), fill=(255, 255, 255), anchor="mm")
    q_font, a_font = font(44), font(38)
    max_w = W - 260
    yy = 270
    q_text = example["q"] if isinstance(example, dict) else example
    for ln in wrap_en(d, q_text, q_font, max_w):
        d.text((130, yy), ln, font=q_font, fill=(40, 60, 80), anchor="lm")
        yy += 62
    if mode == "full" and isinstance(example, dict) and example.get("a"):
        yy += 10
        d.line([130, yy, W - 130, yy], fill=(200, 226, 240), width=2)
        yy += 26
        d.rounded_rectangle([130, yy, 270, yy + 40], radius=12, fill=(255, 167, 38))
        d.text((200, yy + 20), "Answer", font=font_b(22), fill=(255, 255, 255), anchor="mm")
        yy += 64
        for ln in wrap_en(d, example["a"], a_font, max_w):
            d.text((130, yy), ln, font=a_font, fill=(30, 110, 70), anchor="lm")
            yy += 54

# Each level: pages (slides) + audio (narration tracks: English + Cantonese).
# Example pages use {intro, q, a} so the video shows: explain -> show question -> pause -> reveal answer.
# Knowledge pages use "items" (a list of bullet points) so multi-sentence explanations read clearly.
LEVELS = {
    "l1eng": {
        "pages": [
            {"title": "Unit 1: Fun at school", "big": None, "body": "Grade 3 Adventure Island . English", "example": None},
            {"title": "Talking about ability", "big": "can / can't",
             "items": [
                 "CAN . what we ARE able to do",
                 "CAN'T . what we are NOT able to do",
             ],
             "example": {"q": "Example: I can swim.  I can't ride a horse.", "a": "'can' means able to; 'can't' means not able to."}},
            {"title": "Asking questions", "big": "Can you ... ?",
             "items": [
                 "Start with 'Can you'",
                 "Add a verb after it",
             ],
             "example": {"q": "Example: Can you play basketball?", "a": "Answer: Yes, I can.  /  No, I can't."}},
            {"title": "Joining ideas", "big": "and / but / or",
             "items": [
                 "AND . joins similar ideas",
                 "BUT . shows a difference",
                 "OR . gives a choice",
             ],
             "example": {"q": "Example: I can swim and I can run.", "a": "Use 'but' for contrast: I can swim but I can't dive."}},
            {"title": "Play + the", "big": "play the piano",
             "items": [
                 "Sports / games . NO 'the'   (play football)",
                 "Instruments . use 'the'   (play the piano)",
             ],
             "example": {"q": "Right or wrong?  play the basketball", "a": "Wrong. Say 'play basketball' (no 'the'). Instruments need 'the'."}},
            {"title": "Let's review", "big": None,
             "items": [
                 "Use can / can't for ability",
                 "Ask 'Can you ...?'",
                 "Join ideas with and / but / or",
                 "Remember 'the' with instruments",
             ], "example": None},
        ],
        "audio": {
            "en": {
                "voice": ENG_VOICE,
                "scripts": [
                    "Hello! Today we learn Unit One, Fun at school. Let's look at some useful English for talking about what we can do.",
                    {"intro": "First, talking about ability. We use the word CAN to say what we are able to do, and CAN'T to say what we cannot do.",
                     "q": "For example: I can swim. But I can't ride a horse. Can you hear the difference?",
                     "a": "Yes. 'can' means able to, and 'can't' means not able to. Easy!"},
                    {"intro": "Next, asking questions about ability. We start with 'Can you' and then add a verb.",
                     "q": "For example, we can ask: Can you play basketball?",
                     "a": "We answer: Yes, I can. Or: No, I can't. Try asking a friend!"},
                    {"intro": "Now, joining ideas. We use three little words: and, but, and or. AND joins similar ideas. BUT shows a difference. OR gives a choice.",
                     "q": "For example: I can swim and I can run. Both are things I can do.",
                     "a": "Use 'but' for contrast: I can swim but I can't dive. One yes, one no."},
                    {"intro": "Here is an important rule: the word 'play'. With sports and games we do NOT use 'the'. We say play football. But with musical instruments we DO use 'the'. We say play the piano.",
                     "q": "Is this right or wrong? play the basketball.",
                     "a": "That is wrong. We say 'play basketball' with no 'the'. Only instruments need 'the'. Well done!"},
                    "Let's review. Use can and can't for ability. Ask 'Can you ...?'. Join ideas with and, but, or. And remember 'the' with instruments. See you in the next unit!",
                ],
            },
            "yue": {
                "voice": YUE_VOICE,
                "scripts": [
                    "哈囉！今日我哋學 Unit One，Fun at school。等我哋睇吓啲有用嘅英文，講吓我哋可以做嘅嘢。",
                    {"intro": "首先，講能力。我哋用 CAN 呢個字講自己做得到嘅嘢，用 CAN'T 講自己做不到嘅嘢。",
                     "q": "例如：I can swim，即係我識游水。但係 I can't ride a horse，即係我唔識騎馬。你聽唔聽到個分別？",
                     "a": "係呀。can 即係『做到』，can't 即係『做唔到』。好簡單！"},
                    {"intro": "跟住，問問題。問人哋嘅能力，我哋用 Can you 開頭，再加個動詞。",
                     "q": "例如，我哋可以問：Can you play basketball? 即係『你識唔識打籃球？』",
                     "a": "答就係：Yes, I can. 即係識嘅。或者 No, I can't. 即係唔識。搵個朋友試吓啦！"},
                    {"intro": "而家講連接詞。有三個細字：and、but、or。AND 係加埋啲類似嘅嘢；BUT 就講唔同；OR 就畀個選擇你。",
                     "q": "例如：I can swim and I can run. 即係我識游水，又識跑步。兩樣都做到。",
                     "a": "用 but 就講對比：I can swim but I can't dive. 即係我識游水，但係唔識潛水。一係一唔係。"},
                    {"intro": "呢個規則好重要：play 呢個字。打波、玩遊戲唔使加 the，講 play football。但係樂器就要加 the，講 play the piano。",
                     "q": "呢句啱定錯？play the basketball。",
                     "a": "錯嘅。我哋講 play basketball，唔使 the。得樂器先要 the。叻叻！"},
                    "總結吓。用 can 同 can't 講能力。問 Can you ...? 用 and、but、or 連接。記住樂器要加 the。下一課見！",
                ],
            },
        },
    },
    "l2eng": {
        "pages": [
            {"title": "Unit 2: My school calendar", "big": None, "body": "Grade 3 Adventure Island . English", "example": None},
            {"title": "Talking about dates", "big": "What's the date?",
             "items": [
                 "Ask: What's the date?",
                 "Answer: THE + ordinal + OF + month",
             ],
             "example": {"q": "Example: What's the date?  It's the first of October.", "a": "Use ordinal numbers: first, second, third, fourth..."}},
            {"title": "On / In / From...To", "big": "on / in / from...to",
             "items": [
                 "ON . a specific date",
                 "IN . a month or a year",
                 "FROM...TO . a period of time",
             ],
             "example": {"q": "Example: on the first of October / in October / from 27th Feb to 3rd March", "a": "Date = ON, Month = IN, Period = FROM...TO"}},
            {"title": "Months of the year", "big": "12 months",
             "items": [
                 "一月到三月：January, February, March",
                 "四到六月：April, May, June",
                 "七到九月：July, August, September",
                 "十到十二月：October, November, December",
             ],
             "example": {"q": "Example: The school year starts in September.", "a": "Say the month with the word IN."}},
            {"title": "School events", "big": "Sports Day",
             "items": [
                 "Sports Day",
                 "Open Day",
                 "Parents' Day",
                 "Book Week",
             ],
             "example": {"q": "Example: Sports Day is on the 14th of November.", "a": "Use ON with the date of the event."}},
            {"title": "Let's review", "big": None,
             "items": [
                 "Ask 'What's the date?'",
                 "Dates . ON,  Months . IN",
                 "Periods . FROM...TO",
                 "Name events with their dates",
             ], "example": None},
        ],
        "audio": {
            "en": {
                "voice": ENG_VOICE,
                "scripts": [
                    "Hi everyone! This is Unit Two, My school calendar. Today we learn how to talk about dates and school events in English.",
                    {"intro": "First, talking about dates. We ask 'What's the date?' And we answer with THE, then an ordinal number, then OF, then the month.",
                     "q": "For example: What's the date? It's the first of October.",
                     "a": "We use ordinal numbers like first, second, third, and fourth. Great!"},
                    {"intro": "Now, three small words that tell us time: on, in, and from...to. We use ON for a specific date. IN for a month or a year. And FROM...TO for a period of time.",
                     "q": "For example: on the first of October. In October. From the 27th of February to the 3rd of March.",
                     "a": "So: a date uses ON, a month uses IN, and a period uses FROM...TO. Remember that!"},
                    {"intro": "There are twelve months in a year. Let's say them: January, February, March, April, May, June, July, August, September, October, November, and December.",
                     "q": "For example: The school year starts in September.",
                     "a": "Yes, we say the month with the word IN. Nicely done."},
                    {"intro": "Our school has special days through the year. We call them school events: Sports Day, Open Day, Parents' Day, and Book Week.",
                     "q": "For example: Sports Day is on the 14th of November.",
                     "a": "We use ON with the date of the event. Perfect!"},
                    "Let's review. Ask 'What's the date?'. Use ON for dates, IN for months, and FROM...TO for periods. Then name your school events with their dates. Well done, see you soon!",
                ],
            },
            "yue": {
                "voice": YUE_VOICE,
                "scripts": [
                    "各位同學你好！呢課係 Unit Two，My school calendar。今日學點用英文講日期同埋學校活動。",
                    {"intro": "首先，講日期。我哋問 What's the date? 即係『今日幾號？』。答嘅時候用 THE，加序數詞，加 OF，加月份。",
                     "q": "例如：What's the date? It's the first of October. 即係『今日係十月一號』。",
                     "a": "我哋用序數詞，好似 first、second、third、fourth 咁。叻！"},
                    {"intro": "而家有三個講時間嘅細字：on、in、from...to。特定日期用 ON。月份或者年份用 IN。一段時間就用 FROM...TO。",
                     "q": "例如：on the first of October 即係十月一號；in October 即係十月；from 27th Feb to 3rd March 即係由二月二十七到三月三號。",
                     "a": "即係：日期用 ON，月份用 IN，一段時間用 FROM...TO。記低佢！"},
                    {"intro": "一年有十二個月。一齊讀：January、February、March、April、May、June、July、August、September、October、November、December。",
                     "q": "例如：The school year starts in September. 即係『學年九月開始』。",
                     "a": "係呀，講月份要加個 IN 字。做得好。"},
                    {"intro": "我哋學校一年有幾個特別日子，叫 school events：Sports Day、Open Day、Parents' Day，同埋 Book Week。",
                     "q": "例如：Sports Day is on the 14th of November. 即係『運動日係十一月十四號』。",
                     "a": "講活動日期要加 ON。完美！"},
                    "總結吓。問 What's the date? 日期用 ON，月份用 IN，一段時間用 FROM...TO。再講吓你學校活動嘅日期。做得好，下次見！",
                ],
            },
        },
    },
}

async def _tts_one(text, voice, rate, pitch, out_mp3):
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume="+0%")
    await comm.save(out_mp3)

async def gen_audio(text, voice, rate, pitch, out_mp3):
    """Narrate `text` with natural sentence pauses, returning the muxed mp3.
    Splits on sentence boundaries and inserts a short silence between them so the
    delivery is less monotone than one continuous run. English is also slowed and
    brightened via edge_tts native rate/pitch (no ffmpeg atempo)."""
    text = normalize_tts(text)
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    tmp = os.path.dirname(out_mp3)
    if len(sents) <= 1:
        await _tts_one(text, voice, rate, pitch, out_mp3)
        return
    segs = []
    for i, s in enumerate(sents):
        sp = os.path.join(tmp, f"_sen{i}.mp3")
        await _tts_one(s, voice, rate, pitch, sp)
        segs.append(sp)
    silence = os.path.join(tmp, "_sil.mp3")
    run([FFMPEG, "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
         "-t", f"{SENT_PAUSE:.2f}", "-c:a", "libmp3lame", "-q:a", "2", silence])
    fl = os.path.join(tmp, "_sen_concat.txt")
    with open(fl, "w", encoding="utf-8") as f:
        for sp in segs:
            f.write(f"file '{sp}'\nfile '{silence}'\n")
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", fl, "-c", "copy", out_mp3])
    for sp in segs:
        try:
            os.remove(sp)
        except OSError:
            pass
    try:
        os.remove(silence)
        os.remove(fl)
    except OSError:
        pass

def duration(mp3):
    out = subprocess.run([FFMPEG, "-i", mp3], stderr=subprocess.PIPE, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out)
    if not m:
        return 3.0
    h, mi, s = map(float, m.groups())
    return h * 3600 + mi * 60 + s

def run(cmd):
    r = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        print("FFMPEG ERR:\n", r.stderr[-800:])
        raise SystemExit(1)

def gen_seg(img, text, tmp, idx, voice, rate, pitch, pause=3.0):
    """One video segment: a still frame + narration (text=None -> silent pause).
    Narration uses edge_tts native rate/pitch (slow + brighten for children) and
    is split into sentences with short pauses for a more natural delivery.
    All-caps emphasis words are lowercased before TTS so they read as words."""
    png = os.path.join(tmp, f"page_{idx}.png")
    img.save(png)
    mp3 = os.path.join(tmp, f"seg_{idx}.mp3")
    if text:
        asyncio.run(gen_audio(text, voice, rate, pitch, mp3))
        dur = duration(mp3)
    else:
        run([FFMPEG, "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
             "-t", f"{pause:.1f}", "-c:a", "libmp3lame", "-q:a", "2", mp3])
        dur = pause
    seg = os.path.join(tmp, f"seg_{idx}.mp4")
    run([FFMPEG, "-y", "-loop", "1", "-i", png, "-t", f"{dur:.3f}",
         "-r", "25", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-vf", "scale=1280:720", seg])
    return seg, mp3

def make_one(key_name, lang):
    lvl = LEVELS[key_name]
    pages = lvl["pages"]
    key = lvl["audio"][lang]
    # English: slowed ~0.8x + brightened; Cantonese: normal speed + light brighten.
    rate = RATE_EN if lang == "en" else RATE_YUE
    pitch = PITCH_EN if lang == "en" else PITCH_YUE
    tmp = os.path.join(OUT, "_tmp_" + key_name + "_" + lang)
    os.makedirs(tmp, exist_ok=True)
    segs, audios = [], []
    idx = 0
    for i, p in enumerate(pages):
        ex = p.get("example")
        scr = key["scripts"][i]
        items = p.get("items")
        if isinstance(ex, dict):
            # intro frame: show the knowledge items (example hidden -> full card)
            intro_img = draw_slide(p["title"], p["big"], p.get("body"), items, ex, "full", show_example=False)
            intro_scr = scr["intro"] if isinstance(scr, dict) else None
            s, a = gen_seg(intro_img, intro_scr, tmp, idx, key["voice"], rate, pitch); segs.append(s); audios.append(a); idx += 1
            # question / answer frames: focus on the example, hide the item list
            q_img = draw_slide(p["title"], p["big"], p.get("body"), None, ex, "q")
            q_scr = scr["q"] if isinstance(scr, dict) else None
            s, a = gen_seg(q_img, q_scr, tmp, idx, key["voice"], rate, pitch); segs.append(s); audios.append(a); idx += 1
            s, a = gen_seg(q_img, None, tmp, idx, key["voice"], rate, pitch); segs.append(s); audios.append(a); idx += 1
            a_img = draw_slide(p["title"], p["big"], p.get("body"), None, ex, "full")
            a_scr = scr["a"] if isinstance(scr, dict) else None
            s, a = gen_seg(a_img, a_scr, tmp, idx, key["voice"], rate, pitch); segs.append(s); audios.append(a); idx += 1
        else:
            img = draw_slide(p["title"], p["big"], p.get("body"), items, ex, "full")
            s, a = gen_seg(img, scr if isinstance(scr, str) else None, tmp, idx, key["voice"], rate, pitch); segs.append(s); audios.append(a); idx += 1
    vlist = os.path.join(tmp, "vlist.txt")
    with open(vlist, "w", encoding="utf-8") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    silent = os.path.join(tmp, "silent.mp4")
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", vlist, "-c", "copy", silent])
    alist = os.path.join(tmp, "alist.txt")
    with open(alist, "w", encoding="utf-8") as f:
        for a in audios:
            f.write(f"file '{a}'\n")
    audio = os.path.join(tmp, "audio.mp3")
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", alist, "-c", "copy", audio])
    out = os.path.join(OUT, f"eng_{key_name}_{lang}.mp4")
    run([FFMPEG, "-y", "-i", silent, "-i", audio, "-c:v", "copy",
         "-c:a", "aac", "-shortest", "-movflags", "+faststart", out])
    print(f"[{key_name}/{lang}] generated: {out}  ({os.path.getsize(out)//1024} KB)")
    return out

if __name__ == "__main__":
    if not FONT_PATH:
        print("No font found, cannot generate."); raise SystemExit(1)
    level_filter = sys.argv[1] if len(sys.argv) > 1 else None
    for kn in LEVELS:
        if level_filter and kn != level_filter:
            continue
        print(f"== Level {kn} ==")
        for lang in LEVELS[kn]["audio"]:
            make_one(kn, lang)
    print("Done.")
