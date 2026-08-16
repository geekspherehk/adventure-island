#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地 OCR 工具：把 pdfs/_pages 下的扫描页识别为文字，产出 ocr.txt。

用于无 OPENAI_API_KEY 环境：替代 extract.py 的多模态 LLM 视觉调用，
先把课本页面文字抽取出来，再由人工/AI 按 extract.py 的 JSON schema 整理成关卡。

依赖：easyocr（已装，离线模型缓存于 ~/.EasyOCR/model）、Pillow（pypdfium2 渲染同包）。
用法：
    python ocr_pages.py [--src DIR] [--out FILE] [--width 1400] [--lang en]
"""
import os
import sys
import glob
import argparse

# 沙箱会拦截 temp.zip 等临时文件清理，patch 掉 os.remove 避免崩溃。
_real_remove = os.remove


def _safe_remove(p, *a, **k):
    try:
        _real_remove(p, *a, **k)
    except OSError:
        pass


os.remove = _safe_remove


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--src", default=os.path.join(here, "pdfs", "_pages"))
    ap.add_argument("--out", default=os.path.join(here, "pdfs", "_pages", "ocr.txt"))
    ap.add_argument("--width", type=int, default=1400)
    ap.add_argument("--lang", default="en")
    args = ap.parse_args()

    from PIL import Image
    import easyocr

    model_dir = os.path.join(os.path.expanduser("~"), ".EasyOCR", "model")
    reader = easyocr.Reader(
        [args.lang], gpu=False, verbose=False,
        model_storage_directory=model_dir,
    )

    pages = sorted(glob.glob(os.path.join(args.src, "p*.png")))
    if not pages:
        print("未找到 p*.png，先运行渲染（fitz）生成 _pages。")
        sys.exit(1)

    small_dir = os.path.join(args.src, "_small")
    os.makedirs(small_dir, exist_ok=True)
    results = []
    for p in pages:
        im = Image.open(p)
        w, h = im.size
        nw = args.width
        nh = int(h * nw / w)
        im2 = im.resize((nw, nh))
        sp = os.path.join(small_dir, os.path.basename(p))
        im2.save(sp)
        res = reader.readtext(sp, detail=0, paragraph=True)
        results.append((os.path.basename(p), res))
        print(f"OCR {os.path.basename(p)}: {len(res)} 段", flush=True)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        for name, res in results:
            f.write(f"\n===== {name} =====\n")
            f.write("\n".join(res))
    print(f"\nOCR 完成 {len(results)} 页 -> {args.out}")


if __name__ == "__main__":
    main()
