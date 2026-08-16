# -*- coding: utf-8 -*-
"""
Generate self-hosted explainer videos for the maths knowledge cards (HK P3,
「香港小學三年級數學」) and drop them into app/static/videos/ with the exact
names the live game (app/static/data/math_volcano.json) will reference:

  videos/math_L{n}_card{k}_yue.mp4   <- GENERATED (Cantonese, HK context)

These REPLACE the Bilibili iframe embeds that were previously in each card's
`video` field. The game's cardVideoHtml() renders any *.mp4 it finds in
`c.video` as a local <video>, so once math_volcano.json points at these files
the B站 embeds go away.

Reuses draw_slide / gen_seg / run / fonts / voices from make_eng_video.py
(via make_eng_game_videos.py) so the visual + narration style is identical to
the shipped English explainer cards.

Usage:
    python make_math_game_videos.py          # build all maths card videos (L1+L2)
    python make_math_game_videos.py 1        # build only Level 1
    python make_math_game_videos.py 2        # build only Level 2
"""
import os, sys, json, re
import make_eng_game_videos as G

M = G.M
OUT = G.OUT
ROOT = M.ROOT

# ---------------------------------------------------------------------------
# Cantonese PER-ITEM narration (game-required _yue track).
# Instructional-design rule: knowledge must be concrete ITEMS, not a paragraph.
# Each card's concept is split into 3-4 self-contained points; the renderer
# shows them as highlighted bullets and narrates one item at a time, so the
# on-screen text and the voiceover always line up. The worked `example` is a
# separate silent slide (self-reading), not part of the spoken explanation.
# ---------------------------------------------------------------------------
MATH_CARD_ITEMS = {
    1: [
        [  # ① 什麼是五位數？
            "五位數有五個數位，由高位到低位係：萬、千、百、十、個。",
            "分界線喺 9999 同 10000 之間：9999 再多 1，就變成 10000，即係一萬。",
            "記住口訣：9999 + 1 = 10000，呢個位係四位數同五位數嘅分界線。",
        ],
        [  # ② 五個數位：萬、千、百、十、個
            "把五位數想像成一棟五層樓：萬位最高，個位喺最底層。",
            "每一位嘅數值都唔同：以 25813 為例，2 個萬即 20000、5 個千即 5000。",
            "跟住落去：8 個百即 800、1 個十即 10、3 個一即 3，加埋就係 25813。",
        ],
        [  # ③ 一位值是多少？
            "位值嘅意思：睇個數字擺喺邊個數位，先至知佢真正代表幾多。",
            "萬位上嘅 4，係『4 個萬』即 40000，唔係單純嘅『4』。",
            "例：43176 入面，千位上嘅 3 代表 3 個千，即係 3000。",
        ],
        [  # ④ 怎樣讀數？
            "讀數最容易錯喺『零』：中間嘅零要讀出嚟，連續嘅零只算一個。",
            "例：讀 31020，中間嗰個 0 讀『零』，所以讀做『三萬一千零二十』。",
            "末尾嘅 0 唔讀：31020 最後嗰個 0 收尾，唔使讀出嚟。",
        ],
        [  # ⑤ 怎樣寫數？
            "寫數嗰陣，『零』嘅位置最關鍵：題目冇提到嘅數位，記得補 0。",
            "例：寫『五萬零四百』，萬位 5、百位 4，其餘冇提到嘅位全部補 0。",
            "所以五萬零四百寫成 50400：千位、十位、個位都係 0。",
        ],
        [  # ⑥ 順數、倒數、奇數與偶數
            "順數越數越大，倒數越數越小；中間可以填啱嘅數。",
            "判斷奇偶最快捷：唔使睇前面幾位，淨係睇個位就夠。",
            "例：17 同 21 之間填一個奇數，個位係 9，所以填 19。",
        ],
    ],
    2: [
        [  # ① 比大小的順序
            "比兩個五位數大細，好似比身高：先比『萬位』呢一層。",
            "邊個萬位高，邊個就大；一樣高，先至落去下一層（千位）比。",
            "例：43250 同 50126，先比萬位 4 < 5，所以 43250 < 50126。",
        ],
        [  # ② 由小至大 / 由大至小排序
            "排序先搵『最大位』嘅分別，可以即刻排走一大半，慳時間又準確。",
            "例：42780、42156、49172，萬位都係 4；再比百位，1 < 7，所以 42156 < 42780。",
            "49172 嘅千位係 9，最大，所以排最後：42156 < 42780 < 49172。",
        ],
        [  # ③ 排出最大的五位數
            "排最大數最簡單：直接將啲數字『由大到小』順手排上去就搞掂。",
            "例：用 4、6、3、9、1 排最大五位數，9、6、4、3、1 由大到小排。",
            "所以最大五位數係 96431。",
        ],
        [  # ④ 排出最小的五位數
            "排最小數要注意 0：萬位先放最細嘅非零數字，0 往後挪。",
            "例：用 3、0、7、6、2 排最小，0 唔可以放萬位，萬位放最細非零數 2。",
            "其餘由小至大排，所以最小五位數係 20367。",
        ],
        [  # ⑤ 排最大 / 最小奇數或偶數
            "排奇數或偶數，先決定個位（要奇定要偶），再安排前面嘅高位。",
            "0 一樣唔可以放萬位；個位按『奇定偶』揀好。",
            "例：用 2、1、8、7、5 排最小奇數，個位放最細奇數 5，萬位放 1，得 12785。",
        ],
        [  # ⑥ 生活裡的比大小
            "生活統計數據入面，先比最高位（呢度係萬位）就可以好快判斷邊個多邊個少。",
            "例：香港大球場坐 40000 人，香港體育館坐 12500 人。",
            "先比萬位：4 > 1，所以香港大球場比較大。",
        ],
    ],
}


def main():
    if not M.FONT_PATH:
        print("No font found, cannot generate."); raise SystemExit(1)
    only = int(sys.argv[1]) if len(sys.argv) > 1 else None
    data_path = os.path.join(ROOT, "app", "static", "data", "math_volcano.json")
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)
    levels = {lv["level"]: lv for lv in data["levels"]}

    print("== Generating maths card videos (item-based, Cantonese) ==")
    for n in sorted(levels):
        if only and n != only:
            continue
        if n not in MATH_CARD_ITEMS:
            continue
        cards = (levels[n].get("knowledge") or {}).get("cards") or []
        for k, card in enumerate(cards, start=1):
            title = card["title"]
            example = (card.get("example") or "").replace("**", "").replace("*", "").strip()
            items = MATH_CARD_ITEMS[n][k - 1]
            intro = "呢張卡我哋學：" + re.sub(r"^\s*[①-⑳⑴-⑷0-9]+[.\、]\s*", "", title) + "。"
            yue_out = os.path.join(OUT, f"math_L{n}_card{k}_yue.mp4")
            G.render_items_card(yue_out, title, items, example,
                                M.YUE_VOICE, M.RATE_YUE, M.PITCH_YUE, intro=intro)
    print("Done.")


if __name__ == "__main__":
    main()
