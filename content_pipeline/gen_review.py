"""Generate a human-readable review page from knowledge_base/<subject>.json.

Usage:
    python gen_review.py [subject]

Reads knowledge_base/<subject>.json (default: english) and writes
content_pipeline/review_<subject>.html. The page lays out every level's
knowledge points, A/B/C questions (with the correct answer highlighted),
guardian challenge and reward, plus a per-level review checklist.

This is a review aid only. Flipping "reviewed": false -> true in the JSON
must be done by a human (or the assistant on explicit instruction); this
script never mutates the source data.
"""
import json
import html
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB = os.path.join(ROOT, "knowledge_base")
OUT = os.path.join(ROOT, "content_pipeline")


def esc(s):
    return html.escape(str(s))


def render_options(options, answer):
    items = []
    for o in options:
        cls = "opt correct" if o == answer else "opt"
        mark = " ✓" if o == answer else ""
        items.append(f'<li class="{cls}">{esc(o)}{mark}</li>')
    return "<ol>" + "".join(items) + "</ol>"


def render_trial(trial, label):
    blocks = []
    for tier in ("A", "B", "C"):
        qs = trial.get(tier, [])
        if not qs:
            continue
        blocks.append(f'<h4 class="tier">{label} {tier} 级（{len(qs)} 题）</h4>')
        for i, q in enumerate(qs, 1):
            blocks.append(
                '<div class="q">'
                f'<div class="qtext"><b>Q{i}.</b> {esc(q.get("q",""))}</div>'
                f'{render_options(q.get("options",[]), q.get("answer",""))}'
                f'<div class="explain">💡 {esc(q.get("explain",""))}</div>'
                "</div>"
            )
    return "".join(blocks)


def render_level(lv):
    k = lv.get("knowledge", {})
    points = "".join(f"<li>{esc(p)}</li>" for p in k.get("points", []))
    g = lv.get("guardian", {})
    rubric = "".join(f"<li>{esc(r)}</li>" for r in g.get("rubric", []))
    rw = lv.get("reward", {})
    status = "已复核" if lv.get("reviewed") else "待复核"
    status_cls = "done" if lv.get("reviewed") else "pending"
    return f"""
    <section class="level">
      <div class="lvhead">
        <h2>第 {esc(lv.get('level'))} 关 · {esc(lv.get('title'))}</h2>
        <span class="badge {status_cls}">状态：{status}</span>
      </div>

      <h3>📘 知识点</h3>
      <p class="fragment">{esc(k.get('fragment',''))}</p>
      <p class="metaphor">🔗 {esc(k.get('metaphor',''))}</p>
      <ul class="points">{points}</ul>

      <h3>🧪 试炼（题目）</h3>
      {render_trial(lv.get('trial',{}), '试炼')}

      <h3>🐉 守护兽挑战</h3>
      <p class="guardian-prompt">{esc(g.get('prompt',''))}</p>
      <ul class="rubric">{rubric}</ul>

      <h3>🏆 奖励</h3>
      <p>金币：<b>{esc(rw.get('coins'))}</b> ｜ 称号：<b>{esc(rw.get('title'))}</b></p>

      <h3>✅ 复核清单（全部勾选 = 可入库）</h3>
      <ul class="checklist">
        <li><input type="checkbox"> 知识点准确对应课本</li>
        <li><input type="checkbox"> 每题答案正确</li>
        <li><input type="checkbox"> 干扰选项合理不瞎编</li>
        <li><input type="checkbox"> 答案=选项原文（流水线硬要求）</li>
        <li><input type="checkbox"> 守护兽 prompt 与 rubric 可评</li>
        <li><input type="checkbox"> 奖励金币/称号合适</li>
      </ul>
      <p class="note">勾选全部无误后，把 english.json 里本关的 <code>"reviewed": false</code> 改为 <code>true</code>（或告知助手代为修改）。</p>
    </section>
    """


def main():
    subject = sys.argv[1] if len(sys.argv) > 1 else "english"
    src = os.path.join(KB, f"{subject}.json")
    with open(src, "r", encoding="utf-8") as f:
        data = json.load(f)

    levels_html = "".join(render_level(lv) for lv in data.get("levels", []))

    page = f"""<!doctype html>
<html lang="zh-Hans"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(data.get('subject',''))} 教研内容复核</title>
<style>
  body {{ font-family: "PingFang SC","Microsoft YaHei",system-ui,sans-serif;
         max-width: 860px; margin: 24px auto; padding: 0 18px; color:#1a1a1a; background:#fafafa; }}
  h1 {{ text-align:center; color:#0b5; }}
  h2 {{ color:#1565c0; border-bottom:2px solid #bbdefb; padding-bottom:4px; }}
  h3 {{ color:#00695c; margin-top:22px; }}
  h4.tier {{ color:#ef6c00; margin:14px 0 6px; }}
  .level {{ background:#fff; border:1px solid #e0e0e0; border-radius:10px;
            padding:18px 22px; margin:20px 0; box-shadow:0 1px 3px rgba(0,0,0,.06); }}
  .lvhead {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; }}
  .badge {{ font-size:13px; padding:3px 10px; border-radius:12px; }}
  .badge.pending {{ background:#fff3e0; color:#e65100; }}
  .badge.done {{ background:#e8f5e9; color:#2e7d32; }}
  .fragment {{ background:#f1f8ff; padding:10px 14px; border-radius:8px; line-height:1.7; }}
  .metaphor {{ color:#555; font-style:italic; }}
  .points li, .rubric li {{ margin:4px 0; }}
  .q {{ background:#fafafa; border:1px solid #eee; border-radius:8px; padding:10px 14px; margin:10px 0; }}
  .qtext {{ margin-bottom:6px; }}
  ol {{ margin:6px 0; padding-left:22px; }}
  .opt {{ padding:2px 0; }}
  .opt.correct {{ color:#2e7d32; font-weight:700; }}
  .explain {{ color:#555; font-size:14px; margin-top:6px; }}
  .guardian-prompt {{ background:#fff8e1; padding:10px 14px; border-radius:8px; line-height:1.6; }}
  .checklist li {{ margin:5px 0; }}
  .note {{ color:#777; font-size:13px; }}
  code {{ background:#eceff1; padding:1px 5px; border-radius:4px; }}
</style></head>
<body>
  <h1>{esc(data.get('subject',''))} · {esc(data.get('kingdom',''))} 教研内容复核</h1>
  <p style="text-align:center;color:#666;">年级：{esc(data.get('grade',''))} ｜ 关卡数：{len(data.get('levels',[]))}</p>
  {levels_html}
</body></html>"""

    out_path = os.path.join(OUT, f"review_{subject}.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
