# 生成试炼之地「答对」语音表扬词（粤语 · 儿童/游戏风）
# 音色：zh-HK-HiuGaaiNeural（Female, Friendly/Positive）
import asyncio, edge_tts, os

OUT = os.path.join(os.path.dirname(__file__), "..", "app", "static", "audio")
os.makedirs(OUT, exist_ok=True)

VOICE = "zh-HK-HiuGaaiNeural"
# 儿童 / 游戏 风味表扬词（粤语）
PHRASES = [
    "叻叻！過關喇！",
    "你好叻呀，繼續衝！",
    "嘩，你係遊戲小高手！",
    "完美！呢一關俾你拿下啦！",
    "犀利呀，再下一城！",
    "好嘢！你係冒險小英雄！",
    "勁喎，升級啦！",
    "棒棒嘅，越玩越叻！",
]

async def gen(i, text):
    path = os.path.join(OUT, f"praise_yue_{i}.mp3")
    comm = edge_tts.Communicate(text, VOICE, rate="+8%", pitch="+6Hz")
    await comm.save(path)
    print("OK", path, "->", text)

async def main():
    for idx, t in enumerate(PHRASES, 1):
        for attempt in range(4):
            try:
                await gen(idx, t)
                break
            except Exception as e:
                print("retry", idx, repr(e))
                await asyncio.sleep(2)

asyncio.run(main())
print("ALL DONE")
