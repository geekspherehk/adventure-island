#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""渲染单个 PDF 并降采样，供多模态读取 / 离线 OCR 使用。

用法：
    python render_pdf.py <pdf路径> [--width 1400]
输出：
    <pdf同名>_pages/         原图（dpi=200）
    <pdf同名>_pages/_small/  降采样小图（多模态 Read 可直接识别）
"""
import os
import sys
import argparse


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("pdf", nargs="?", default=os.path.join(here, "pdfs", "p3-eng-chapter2.pdf"))
    ap.add_argument("--width", type=int, default=1400)
    args = ap.parse_args()

    import fitz
    from PIL import Image

    src = os.path.abspath(args.pdf)
    if not os.path.exists(src):
        print("PDF 不存在:", src)
        sys.exit(1)

    out_dir = os.path.splitext(src)[0] + "_pages"
    small_dir = os.path.join(out_dir, "_small")
    os.makedirs(small_dir, exist_ok=True)

    doc = fitz.open(src)
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=200)
        big = os.path.join(out_dir, f"p{i + 1:02d}.png")
        pix.save(big)
        im = Image.open(big)
        w, h = im.size
        nw = args.width
        nh = int(h * nw / w)
        im.resize((nw, nh)).save(os.path.join(small_dir, f"p{i + 1:02d}.png"))
    print(f"rendered {doc.page_count} 页 -> {small_dir}")


if __name__ == "__main__":
    main()
