#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""内容工作流 · 课本 → 本地知识库（支持 PDF，一单元一关）

输入约定（二选一）：
  A. 【推荐】把每个教学单元存成一个 PDF，放进 pdfs/ 目录，文件名以关号开头，例如：
         01_greetings.pdf   02_my_family.pdf   ...   12_review.pdf
     脚本按文件名顺序，把每个 PDF 的每一页渲染成图片，交给多模态 LLM 提炼为「一关」。
  B. 兼容旧模式：把若干张页面图片放进 input/ 目录，全部作为「一关」。

每个单元（一个 PDF / 一组图片）产出：
  - 知识点 (knowledge: 讲解/比喻/要点)
  - 试炼之地题库 (trial: A 级3题 / B 级2题 / C 级1题)
  - 守护兽挑战 (guardian: 综合应用题/口语表达)
写入 knowledge_base/<subject>.json 的 levels 数组（按关号追加，可续跑）。

严格校验：生成的题目 reviewed 默认 false，需人工/专家在 JSON 中改为 true 后才算入库生效。

环境变量（必需）：
  OPENAI_API_KEY      LLM 密钥
  OPENAI_BASE_URL     兼容接口地址（默认 https://api.openai.com/v1；通义/智谱亦可）
  OPENAI_MODEL        支持视觉的模型（默认 gpt-4o-mini）
  SUBJECT             王国标识，如 english / math / chinese / common
  KINGDOM             王国显示名，如 英文海洋
  GRADE               年级，默认 三年级

依赖：
  - 运行时（游戏）零依赖；本脚本为内容工具，需联网访问 LLM。
  - 读取 PDF 需 pypdfium2 + pillow：  pip install -r requirements.txt
    若系统已装 poppler-utils（pdftoppm），也可免装 pypdfium2。
"""
import os
import re
import sys
import json
import glob
import base64
import shutil
import tempfile
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(BASE_DIR, "input")      # 旧模式：图片目录
PDF_DIR = os.path.join(BASE_DIR, "pdfs")         # 新模式：每单元一个 PDF
KB_DIR = os.path.join(BASE_DIR, "..", "knowledge_base")
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")


def _rasterize_pdf(pdf_path):
    """把一个 PDF 的每一页渲染为 PNG，返回 (有序图片路径列表, 临时目录)。"""
    out_dir = tempfile.mkdtemp(prefix="extract_pdf_")
    # 优先 pypdfium2（自带 PDFium 引擎，无需系统依赖）
    try:
        import pypdfium2 as pdfium  # noqa: F401
        from PIL import Image       # noqa: F401
        doc = pdfium.PdfDocument(pdf_path)
        paths = []
        for i in range(len(doc)):
            page = doc[i]
            bitmap = page.render(scale=2.0)
            pil = bitmap.to_pil()
            p = os.path.join(out_dir, f"page_{i + 1:02d}.png")
            pil.save(p)
            paths.append(p)
        return sorted(paths), out_dir
    except ImportError:
        pass
    # 回退：系统 pdftoppm（poppler-utils）
    if shutil.which("pdftoppm"):
        subprocess_run(["pdftoppm", "-r", "150", "-png", pdf_path,
                        os.path.join(out_dir, "page")])
        return sorted(glob.glob(os.path.join(out_dir, "page*.png"))), out_dir
    raise SystemExit(
        "无法读取 PDF：需要 pypdfium2（推荐）或系统 pdftoppm。\n"
        "请安装： pip install -r requirements.txt\n"
        "或安装 poppler-utils 后确保 pdftoppm 在 PATH 中。"
    )


def _call_vision(prompt, image_paths):
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise SystemExit("缺少 OPENAI_API_KEY，请在环境变量中配置。")
    url = base + "/chat/completions"
    content = [{"type": "text", "text": prompt}]
    for p in image_paths:
        with open(p, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
        ext = os.path.splitext(p)[1].lstrip(".").lower()
        mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                "webp": "image/webp"}.get(ext, "image/png")
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:{mime};base64,{b64}"},
        })
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "temperature": 0.4,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def _extract_json(text):
    if not text:
        return None
    s = text.strip()
    start = s.find("{")
    end = s.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(s[start:end + 1])
    except Exception:  # noqa: BLE001
        return None


def build_prompt(subject, kingdom, grade, level_num):
    return (
        f"这是小学{grade}的课本页面图片，对应「{kingdom}」第 {level_num} 关（一个教学单元）。\n"
        f"王国: {kingdom} (subject={subject})\n\n"
        "请只返回一个 JSON 对象，不要任何额外文字，结构如下：\n"
        "{\n"
        '  "level": ' + str(level_num) + ',\n'
        '  "title": "本关标题(有趣的名称)",\n'
        '  "knowledge": {\n'
        '    "emoji": "一个 emoji",\n'
        '    "fragment": "面向三年级学生的 AI 讲解，用表情和生活中的比喻解释知识点，约80-150字",\n'
        '    "metaphor": "一句话比喻",\n'
        '    "points": ["知识点1", "知识点2", "知识点3"]\n'
        "  },\n"
        '  "trial": {\n'
        '    "A": [ {"q":"","options":["","","",""],"answer":"正确选项原文","explain":""} 共3题 ],\n'
        '    "B": [ 同上结构 共2题 ],\n'
        '    "C": [ 同上结构 共1题 ]\n'
        "  },\n"
        '  "guardian": {"type":"comprehensive","prompt":"一道综合应用题或口语表达题","rubric":["评分要点1","评分要点2"]},\n'
        '  "reward": {"coins": 30, "title": "通关称号"}\n'
        "}\n\n"
        "要求: 题目必须符合三年级认知水平，答案必须完全正确；选项为纯文本；answer 必须是 options 中的原文。"
    )


def _load_kb(out_path):
    if os.path.exists(out_path):
        with open(out_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"subject": None, "kingdom": None, "grade": None, "levels": []}


def _save_kb(out_path, kb):
    os.makedirs(KB_DIR, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(kb, f, ensure_ascii=False, indent=2)


def main():
    if not os.environ.get("OPENAI_API_KEY"):
        print("错误: 未检测到 OPENAI_API_KEY。请先配置环境变量后重试。")
        sys.exit(1)
    subject = os.environ.get("SUBJECT", "math")
    kingdom = os.environ.get("KINGDOM", "数学火山")
    grade = os.environ.get("GRADE", "三年级")

    os.makedirs(PDF_DIR, exist_ok=True)
    os.makedirs(INPUT_DIR, exist_ok=True)

    # 收集单元：优先 PDF 模式（每 PDF = 一关），其次旧图片模式
    units = []  # (level_num_or_None, image_paths, tmp_dir_or_None)
    for pdf in sorted(glob.glob(os.path.join(PDF_DIR, "*.pdf"))):
        m = re.match(r"(\d+)", os.path.basename(pdf))
        level_num = int(m.group(1)) if m else None
        imgs, tmp = _rasterize_pdf(pdf)
        if not imgs:
            print(f"警告: {pdf} 未渲染出页面，已跳过")
            continue
        units.append((level_num, imgs, tmp))

    if not units:
        imgs = sorted(
            os.path.join(INPUT_DIR, f) for f in os.listdir(INPUT_DIR)
            if f.lower().endswith(IMAGE_EXT)
        )
        if imgs:
            units.append((None, imgs, None))

    if not units:
        print("未在 pdfs/ 找到 PDF，也未在 input/ 找到图片。")
        print("请采用 PDF 模式：把每个单元存成一个 PDF 放进 content_pipeline/pdfs/，")
        print("命名为 01_xxx.pdf, 02_xxx.pdf ...（关号写在文件名最前面）。")
        sys.exit(1)

    out_path = os.path.join(KB_DIR, f"{subject}.json")
    kb = _load_kb(out_path)
    if kb.get("subject") is None:
        kb["subject"], kb["kingdom"], kb["grade"] = subject, kingdom, grade
    existing_levels = {lv.get("level") for lv in kb["levels"]}

    if not kb["levels"]:
        kb["subject"], kb["kingdom"], kb["grade"] = subject, kingdom, grade

    done, skipped = 0, 0
    for (level_num, imgs, tmp) in units:
        # 确定关号
        if level_num is None:
            level_num = (max([l for l in existing_levels if isinstance(l, int)] + [0])) + 1
        if level_num in existing_levels:
            print(f"跳过 第{level_num}关（已存在于知识库，可续跑）")
            skipped += 1
            if tmp:
                shutil.rmtree(tmp, ignore_errors=True)
            continue

        print(f"正在生成 第{level_num}关（{len(imgs)} 张图）...")
        text = _call_vision(build_prompt(subject, kingdom, grade, level_num), imgs)
        data = _extract_json(text)
        if not data or "trial" not in data:
            print(f"第{level_num}关 解析失败，模型返回前 500 字：\n", text[:500])
            if tmp:
                shutil.rmtree(tmp, ignore_errors=True)
            continue

        # 严格校验：默认未复核；关号以文件名/顺序为准
        data["reviewed"] = False
        data["level"] = level_num
        data["subject"] = subject
        data["kingdom"] = kingdom
        data["grade"] = grade

        kb["levels"].append(data)
        kb["levels"].sort(key=lambda x: x.get("level", 0))
        _save_kb(out_path, kb)
        existing_levels.add(level_num)
        print(f"第{level_num}关 已写入 {out_path}  (reviewed=false, 请人工复核)")
        done += 1
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n完成：新增 {done} 关，跳过 {skipped} 关（已存在）。"
          f"知识库共 {len(kb['levels'])} 关。")


if __name__ == "__main__":
    main()
