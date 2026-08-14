# -*- coding: utf-8 -*-
"""
生成「認識五位數（一）」講解視頻樣片（粵語 + 普通話兩版）。
流程：Pillow 畫幻燈片幀 -> edge_tts 生成配音 -> ffmpeg 合成 mp4。
依賴：pip install edge_tts imageio-ffmpeg pillow
"""
import os, re, asyncio, subprocess, json, sys
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg
import edge_tts

# 粵語可選音色（edge-tts 提供 3 個）：女聲 HiuGaai / 女聲 HiuMaan / 男聲 WanLung
YUE_VOICES = {
    "hiugaai": "zh-HK-HiuGaaiNeural",   # 女聲（預設）
    "hiumaan": "zh-HK-HiuMaanNeural",   # 女聲（另一把）
    "wanlung": "zh-HK-WanLungNeural",   # 男聲
}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "app", "static", "videos")
os.makedirs(OUT, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

W, H = 1280, 720

def find_font():
    cands = [
        "C:/Windows/Fonts/msjh.ttc",       # 微軟正黑體(繁)
        "C:/Windows/Fonts/NotoSansSC-VF.ttf",  # 思源黑體(CJK)
        "C:/Windows/Fonts/msyh.ttc",       # 微軟雅黑
        "C:/Windows/Fonts/simhei.ttf",     # 黑體
        "C:/Windows/Fonts/simsun.ttc",     # 宋體
        "C:/Windows/Fonts/mingliu.ttc",    # 細明體(繁)
    ]
    for c in cands:
        if os.path.exists(c):
            return c
    return None

FONT_PATH = find_font()
print("字體:", FONT_PATH)

def font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except Exception:
        return ImageFont.truetype(FONT_PATH, size, index=0)

def wrap(draw, text, fnt, max_w):
    lines, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=fnt) > max_w and cur:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines

def draw_slide(title, big, body, example=None, example_mode="full", show_example=True):
    img = Image.new("RGB", (W, H), (255, 251, 242))
    d = ImageDraw.Draw(img)
    # 頂部色帶
    d.rectangle([0, 0, W, 116], fill=(233, 138, 60))
    d.text((W // 2, 58), title, font=font(50), fill=(255, 255, 255), anchor="mm")
    # 卡片
    card_top, card_bot = 150, 610
    d.rounded_rectangle([80, card_top, W - 80, card_bot], radius=26, fill=(255, 255, 255),
                        outline=(246, 220, 191), width=3)
    cx = W // 2
    cy = 220
    if big:
        d.text((cx, 268), big, font=font(88), fill=(214, 108, 40), anchor="mm")
        cy = 360
    for ln in wrap(d, body, font(38), W - 240):
        d.text((cx, cy), ln, font=font(38), fill=(90, 70, 50), anchor="mm")
        cy += 54
    # 例題框（綠色，與網頁卡片風格一致；講完知識點後才出現，先出題、後出答案）
    if show_example and example:
        ex_top, ex_bot = 452, 600
        d.rounded_rectangle([110, ex_top, W - 110, ex_bot], radius=16,
                            fill=(236, 246, 238), outline=(200, 226, 205), width=2)
        d.text((130, ex_top + 18), "例子", font=font(27), fill=(22, 92, 52), anchor="lm")
        yy = ex_top + 66
        if isinstance(example, dict):
            for ln in wrap(d, example["q"], font(26), W - 280):
                d.text((130, yy), ln, font=font(26), fill=(30, 50, 50), anchor="lm")
                yy += 40
            if example_mode == "full" and example.get("a"):
                yy += 8
                for ln in wrap(d, example["a"], font(26), W - 280):
                    d.text((130, yy), ln, font=font(26), fill=(18, 92, 44), anchor="lm")
                    yy += 40
        else:
            for part in example.split("\n"):
                for ln in wrap(d, part, font(26), W - 280):
                    d.text((130, yy), ln, font=font(26), fill=(30, 50, 50), anchor="lm")
                    yy += 40
    # 底部標識
    d.text((W // 2, H - 56), "三年級冒險島 · 數學王國", font=font(26),
           fill=(180, 158, 122), anchor="mm")
    return img

# 每個關卡一組講解：pages 為幻燈片，audio 為粵/普配音（例題頁用 {intro,q,a} 三級）
LEVELS = {
    "l1s1": {
        "pages": [
            {"title": "認識五位數（一）", "big": None, "body": "三年級冒險島 · 數學王國", "example": None},
            {"title": "① 什麼是五位數？", "big": "9999 → 10000",
             "body": "四位數最大係 9999，再加 1 就變成五位數。",
             "example": {"q": "例：依次序數：9997、9998、9999、____、____", "a": "答：10000、10001"}},
            {"title": "最小的五位數", "big": "10000 = 一萬",
             "body": "9999 加 1 等於 10000，讀做「一萬」，呢個就係最細嘅五位數。", "example": None},
            {"title": "五位數的五個數位", "big": "萬 千 百 十 個",
             "body": "由左到右排列：萬位最高、個位最低。",
             "example": "例：25813 → 2萬、5千、8百、1十、3個"},
            {"title": "① 例題：位值", "big": None,
             "body": "同一個數字擺喺唔同位置，代表嘅數值都唔同。",
             "example": {"q": "例：43176 中，千位嘅「3」表示咩？", "a": "答：3 喺千位，代表 3000。"}},
            {"title": "記住口訣", "big": "9999 + 1 = 10000",
             "body": "呢句就係四位數同五位數嘅分界線。", "example": None},
            {"title": "小結", "big": None,
             "body": "呢一節學咗：五位數有五個數位，萬位最高。下一節學讀數同寫數！",
             "example": None},
        ],
        "audio": {
            "yue": {  # 粵語（可經 CLI 切換音色）
                "voice": "zh-HK-HiuGaaiNeural",
                "scripts": [
                    "我哋今日學習認識五位數。首先，咩嘢係五位數呢？",
                    {"intro": "我哋之前學過，四位數最大係九千九百九十九，即係 9999。當 9999 再加多 1，就會變成五位數喇。",
                     "q": "舉個例：依次序數 9997、9998、9999，落去應該係邊兩個數呢？",
                     "a": "答案就係 10000 同 10001，9999 再多 1 就正式進入五位數喇。"},
                    "9999 加 1 等於 10000，讀做一萬，呢個就係最細嘅五位數。",
                    "五位數一共有五個數位，由左到右分別係：萬位、千位、百位、十位、個位，萬位最高、個位最低。舉個例：數 25813，就係 2 個萬、5 個千、8 個百、1 個十、3 個一。",
                    {"intro": "同一個數字擺喺唔同位置，代表嘅數值都唔同。呢個就係位值嘅概念。",
                     "q": "例如喺 43176 呢個數入面，千位上面嘅 3，係代表咩呢？",
                     "a": "答案：3 喺千位上面，代表 3 個千，即係 3000。"},
                    "記住呢句口訣：9999 再多 1 就係 10000，佢就係四位數同五位數嘅分界線。",
                    "呢一節我哋學咗：五位數有五個數位，萬位係最高嗰層。下一節會學點樣讀數同寫數，再見！",
                ],
            },
            "cmn": {  # 普通話
                "voice": "zh-CN-XiaoxiaoNeural",
                "scripts": [
                    "我们今天学习认识五位数。首先，什么是五位数呢？",
                    {"intro": "我们之前学过，四位数最大是九千九百九十九，也就是 9999。当 9999 再加 1，就会变成五位数了。",
                     "q": "举个例子：依次数是 9997、9998、9999，接下来应该是哪两个数呢？",
                     "a": "答案就是 10000 和 10001，9999 再多 1 就正式进入五位数了。"},
                    "9999 加 1 等于 10000，读作一万，这就是最小的五位数。",
                    "五位数一共有五个数位，从左到右分别是：万位、千位、百位、十位、个位，万位最高、个位最低。举个例子：25813 就是 2 个万、5 个千、8 个百、1 个十、3 个一。",
                    {"intro": "同一个数字放在不同位置，代表的数值都不同。这就是位值的概念。",
                     "q": "例如在 43176 这个数里，千位上的 3，代表什么呢？",
                     "a": "答案：3 在千位上，代表 3 个千，也就是 3000。"},
                    "记住这句口诀：9999 再多 1 就是 10000，它就是四位数和五位数的分界线。",
                    "这一节我们学了：五位数有五个数位，万位是最高的一层。下一节会学怎样读数和写数，再见！",
                ],
            },
        },
    },
    "l2s1": {
        "pages": [
            {"title": "比較數的大小", "big": None, "body": "三年級冒險島 · 數學王國", "example": None},
            {"title": "① 比大小嘅順序", "big": "先比萬位",
             "body": "比較兩個五位數，先比萬位；萬位相同再比千位，一位一位往下比。",
             "example": {"q": "例：比較 43250 同 50126，邊個較大？", "a": "答：先比萬位，4 < 5，所以 43250 < 50126。"}},
            {"title": "② 由小至大排序", "big": None,
             "body": "排多個數同樣先按萬位分組，再喺組內逐位比較。",
             "example": {"q": "例：將 42780、42156、49172 由小至大排。", "a": "答：42156 < 42780 < 49172。"}},
            {"title": "③ 排最大五位數", "big": "9 6 4 3 1",
             "body": "將數字由大至小排，大嘅放高位。",
             "example": {"q": "例：用 4、6、3、9、1 排出最大嘅五位數。", "a": "答：96431。"}},
            {"title": "④ 排最小五位數", "big": "0 唔放萬位",
             "body": "將數字由小至大排，但 0 唔可以放萬位（否則變四位數）。",
             "example": {"q": "例：用 3、0、7、6、2 排出最小嘅五位數。", "a": "答：20367。"}},
            {"title": "⑤ 排最大/最小奇數偶數", "big": None,
             "body": "除咗大小，仲要畀個位符合奇偶要求。",
             "example": {"q": "例：用 2、1、8、7、5 排出最小嘅奇數。", "a": "答：12785。"}},
            {"title": "⑥ 生活入面嘅比大小", "big": None,
             "body": "比較數字都可以解決生活問題，例如場地座位多少。",
             "example": {"q": "例：香港大球場可坐 40000 人，香港體育館可坐 12500 人，邊個場地較大？",
                         "a": "答：40000 > 12500，所以香港大球場較大。"}},
            {"title": "小結", "big": None,
             "body": "呢一節學咗：比大小先比萬位，排數卡由大至小或由小至大，0 唔放萬位，奇偶睇個位。再見！",
             "example": None},
        ],
        "audio": {
            "yue": {
                "voice": "zh-HK-HiuGaaiNeural",
                "scripts": [
                    "我哋今日學習比較五位數嘅大小。學識『逐位比』同『排數卡』，你就可以做最公正嘅裁判！",
                    {"intro": "比較兩個五位數，最緊要係先比萬位；萬位相同先再比千位，一位一位往下比。好似比身高，先比最高嗰層。",
                     "q": "舉個例：比較 43250 同 50126，邊個數較大呢？",
                     "a": "答案：先比萬位，4 細過 5，所以 43250 細過 50126，唔使再比後面。"},
                    {"intro": "排多個數嗰陣，同樣先按萬位分組，再喺組內逐位比較，可以慳好多時間。",
                     "q": "例如：將 42780、42156、49172 呢三個數由小至大排，應該點排？",
                     "a": "答案：42156 細過 42780 細過 49172。萬位都係 4；42156 同 42780 比百位 1 細過 7；49172 千位 9 最大。"},
                    {"intro": "想排最大嘅五位數，好簡單：將數字由大至小排，大嘅放高位就得。",
                     "q": "例如：用 4、6、3、9、1 呢五張數卡，排一個最大嘅五位數。",
                     "a": "答案就係 96431，將 9、6、4、3、1 由大到小排落去。"},
                    {"intro": "排最細五位數，就將數字由小至大排；不過要記住，0 唔可以放喺萬位，否則就變咗四位數。",
                     "q": "舉個例：用 3、0、7、6、2 排一個最小嘅五位數。",
                     "a": "答案：20367。0 唔可以放萬位，所以萬位放最細嘅非零數 2，其餘由小至大排。"},
                    {"intro": "如果要排最細或者最大嘅奇數、偶數，除咗大小，仲要畀個位合乎奇偶要求。",
                     "q": "例如：用 2、1、8、7、5 排一個最小嘅奇數。",
                     "a": "答案：12785。個位放最細嘅奇數 5，萬位放最細非零數 1，其餘由小至大排。"},
                    {"intro": "比較數字仲可以解決生活嘅問題，例如比較場地嘅座位多寡。",
                     "q": "舉個例：香港大球場可以坐 40000 人，香港體育館可以坐 12500 人，邊個場地比較大？",
                     "a": "答案：40000 大過 12500，所以香港大球場比較大。先比萬位：4 大過 1。"},
                    "呢一節我哋學咗：比較大小先比萬位；排數卡就由大至小或者由小至大，記住 0 唔可以放萬位，奇偶就睇個位。再見！",
                ],
            },
            "cmn": {
                "voice": "zh-CN-XiaoxiaoNeural",
                "scripts": [
                    "今天我们学习比较五位数的大小。学会『逐位比』和『排数卡』，你就是最公正的裁判！",
                    {"intro": "比较两个五位数，最要紧的是先比万位；万位相同再比千位，一位一位往下比。就像比身高，先比最高的一层。",
                     "q": "举个例子：比较 43250 和 50126，哪个数更大呢？",
                     "a": "答案：先比万位，4 小于 5，所以 43250 小于 50126，不用再比后面。"},
                    {"intro": "排多个数的时候，同样先按万位分组，再在组内逐位比较，能省很多时间。",
                     "q": "例如：把 42780、42156、49172 这三个数从小到大排，应该怎么排？",
                     "a": "答案：42156 小于 42780 小于 49172。万位都是 4；42156 和 42780 比百位 1 小于 7；49172 千位 9 最大。"},
                    {"intro": "要排最大的五位数，很简单：把数字从大到小排，大的放高位就行。",
                     "q": "例如：用 4、6、3、9、1 这五张数卡，排一个最大的五位数。",
                     "a": "答案就是 96431，把 9、6、4、3、1 从大到小排下去。"},
                    {"intro": "排最小的五位数，就把数字从小到大排；不过要记住，0 不能放在万位，否则就变成四位数了。",
                     "q": "举个例子：用 3、0、7、6、2 排一个最小的五位数。",
                     "a": "答案：20367。0 不能放万位，所以万位放最小的非零数 2，其余从小到大排。"},
                    {"intro": "如果要排最小或最大的奇数、偶数，除了大小，还要让个位符合奇偶要求。",
                     "q": "例如：用 2、1、8、7、5 排一个最小的奇数。",
                     "a": "答案：12785。个位放最小的奇数 5，万位放最小的非零数 1，其余从小到大排。"},
                    {"intro": "比较数字还能解决生活里的问题，比如比较场地的座位多少。",
                     "q": "举个例子：香港大球场可以坐 40000 人，香港体育馆可以坐 12500 人，哪个场地比较大？",
                     "a": "答案：40000 大于 12500，所以香港大球场比较大。先比万位：4 大于 1。"},
                    "这一节我们学了：比较大小先比万位；排数卡就从大到小或从小到大，记住 0 不能放万位，奇偶就看个位。再见！",
                ],
            },
        },
    },
}

async def tts(text, voice, out_mp3):
    comm = edge_tts.Communicate(text, voice)
    await comm.save(out_mp3)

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

def gen_seg(img, text, tmp, idx, voice, pause=3.0):
    """生成一個視頻片段：一張靜幀 + 一段配音（text=None 則為 3 秒靜音停頓）。"""
    png = os.path.join(tmp, f"page_{idx}.png")
    img.save(png)
    mp3 = os.path.join(tmp, f"seg_{idx}.mp3")
    if text:
        asyncio.run(tts(text, voice, mp3))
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
    tmp = os.path.join(OUT, "_tmp_" + key_name + "_" + lang)
    os.makedirs(tmp, exist_ok=True)
    segs, audios = [], []
    idx = 0
    for i, p in enumerate(pages):
        ex = p.get("example")
        scr = key["scripts"][i]
        if isinstance(ex, dict):
            # 知識點段：先講解知識點（不顯示例題框）
            intro_img = draw_slide(p["title"], p["big"], p["body"], ex, "full", show_example=False)
            intro_scr = scr["intro"] if isinstance(scr, dict) else None
            s, a = gen_seg(intro_img, intro_scr, tmp, idx, key["voice"]); segs.append(s); audios.append(a); idx += 1
            # 題目段：例題框出現，只顯示題目
            q_img = draw_slide(p["title"], p["big"], p["body"], ex, "q")
            q_scr = scr["q"] if isinstance(scr, dict) else None
            s, a = gen_seg(q_img, q_scr, tmp, idx, key["voice"]); segs.append(s); audios.append(a); idx += 1
            # 停頓 2 秒（題目幀靜音，等觀眾思考）
            s, a = gen_seg(q_img, None, tmp, idx, key["voice"]); segs.append(s); audios.append(a); idx += 1
            # 答案段：顯示題目 + 答案講解
            a_img = draw_slide(p["title"], p["big"], p["body"], ex, "full")
            a_scr = scr["a"] if isinstance(scr, dict) else None
            s, a = gen_seg(a_img, a_scr, tmp, idx, key["voice"]); segs.append(s); audios.append(a); idx += 1
        else:
            img = draw_slide(p["title"], p["big"], p["body"], ex, "full")
            s, a = gen_seg(img, scr if isinstance(scr, str) else None, tmp, idx, key["voice"]); segs.append(s); audios.append(a); idx += 1
    # concat 視頻
    vlist = os.path.join(tmp, "vlist.txt")
    with open(vlist, "w", encoding="utf-8") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    silent = os.path.join(tmp, "silent.mp4")
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", vlist, "-c", "copy", silent])
    # concat 音頻
    alist = os.path.join(tmp, "alist.txt")
    with open(alist, "w", encoding="utf-8") as f:
        for a in audios:
            f.write(f"file '{a}'\n")
    audio = os.path.join(tmp, "audio.mp3")
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", alist, "-c", "copy", audio])
    # mux
    out = os.path.join(OUT, f"sample_{key_name}_{lang}.mp4")
    run([FFMPEG, "-y", "-i", silent, "-i", audio, "-c:v", "copy",
         "-c:a", "aac", "-shortest", "-movflags", "+faststart", out])
    print(f"[{key_name}/{lang}] 生成: {out}  ({os.path.getsize(out)//1024} KB)")
    return out

if __name__ == "__main__":
    if not FONT_PATH:
        print("未找到中文字體，無法生成。"); raise SystemExit(1)
    # 可選：python make_sample_video.py [hiugaai|hiumaan|wanlung] [level_key]  指定粵語音色 / 單關
    yue_key = sys.argv[1].lower() if len(sys.argv) > 1 else "hiugaai"
    if yue_key not in YUE_VOICES:
        print("未知粵語音色，可選：", ", ".join(YUE_VOICES.keys())); raise SystemExit(1)
    level_filter = sys.argv[2] if len(sys.argv) > 2 else None
    for kn in LEVELS:
        if level_filter and kn != level_filter:
            continue
        LEVELS[kn]["audio"]["yue"]["voice"] = YUE_VOICES[yue_key]
        print(f"== 關卡 {kn}  粵語音色：{YUE_VOICES[yue_key]} ==")
        for lang in ("yue", "cmn"):
            make_one(kn, lang)
    print("完成。")
