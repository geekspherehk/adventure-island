#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PDF -> PNG 转图工具（供 agent 亲自读图提取用，不调用外部 LLM）

用法:
  python rasterize.py <pdf路径或pdfs目录> [--out 输出目录] [--scale 2.0]

- 单 PDF: 渲染每一页为 page_NN.png
- 目录:   遍历目录下所有 *.pdf，每个单独建子目录
- 输出目录默认: content_pipeline/pages/<pdf名(去扩展名)>/
"""
import os
import sys
import glob
import argparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def rasterize_one(pdf_path, out_dir, scale=2.0):
    import pypdfium2 as pdfium
    from PIL import Image
    os.makedirs(out_dir, exist_ok=True)
    doc = pdfium.PdfDocument(pdf_path)
    paths = []
    for i in range(len(doc)):
        page = doc[i]
        bitmap = page.render(scale=scale)
        pil = bitmap.to_pil()
        p = os.path.join(out_dir, f"page_{i + 1:02d}.png")
        pil.save(p)
        paths.append(p)
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="PDF 文件 或 含 PDF 的目录")
    ap.add_argument("--out", default=None, help="输出目录（默认 pages/<名>/）")
    ap.add_argument("--scale", type=float, default=2.0)
    args = ap.parse_args()

    src = args.src
    pdfs = []
    if os.path.isdir(src):
        pdfs = sorted(glob.glob(os.path.join(src, "*.pdf")))
    elif os.path.isfile(src) and src.lower().endswith(".pdf"):
        pdfs = [src]
    else:
        print("错误: 请提供 PDF 文件或含 PDF 的目录")
        sys.exit(1)

    if not pdfs:
        print("未找到 PDF")
        sys.exit(1)

    total = 0
    for pdf in pdfs:
        base = os.path.splitext(os.path.basename(pdf))[0]
        out_dir = args.out or os.path.join(BASE_DIR, "pages", base)
        paths = rasterize_one(pdf, out_dir, args.scale)
        total += len(paths)
        print(f"{base}: {len(paths)} 页 -> {out_dir}")
    print(f"\n共渲染 {total} 页")


if __name__ == "__main__":
    main()
