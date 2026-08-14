// 生成种子单元「可交互预览」单文件 HTML —— 数据内联、选项可点击答题，无需服务器/Python，file:// 即可打开。
// 用法：node content_pipeline/preview_seed.js [--out <path>]
const fs = require("fs");
const path = require("path");

const DATA_DIR = path.resolve(__dirname, "../app/static/data");
const OUT = process.argv.includes("--out")
  ? process.argv[process.argv.indexOf("--out") + 1]
  : path.resolve(__dirname, "preview_seed.html");

const SUBJECT_LABEL = { math: "数学", english: "英语", chinese: "语文", common_sense: "常识" };

function load(file) {
  return JSON.parse(fs.readFileSync(path.join(DATA_DIR, file), "utf8"));
}

// 格式无关读取：优先 items，回退 trial
function getItems(level) {
  const t = level.items || level.trial || {};
  return { via: level.items ? "items(13字段)" : "trial(旧格式兜底)", t };
}

function buildUnit(subject, file, levelNo) {
  const data = load(file);
  const lv = data.levels.find((l) => l.level === levelNo);
  if (!lv) return null;
  const { via, t } = getItems(lv);
  const kp = lv.kpId || (lv.knowledge && lv.knowledge.cards && lv.knowledge.cards.map((c) => c.kpId).join(", ")) || "—";

  const cards = (lv.knowledge && lv.knowledge.cards) || [];
  const guardian = lv.guardian || {};
  const subType = guardian.submission && guardian.submission.type
    ? guardian.submission.type
    : (typeof guardian.submission === "string" ? guardian.submission : "—");

  // 试炼题（合并 A/B/C）
  const qs = [];
  for (const k of ["A", "B", "C"]) {
    for (const q of t[k] || []) {
      qs.push({
        tier: { A: "基础", B: "进阶", C: "挑战" }[k] || k,
        q: q.q || q.prompt || "",
        options: q.options || [],
        answer: q.answer,
        explain: q.explain || "",
        bloom: q.bloom || "",
        zpd: q.zpd != null ? q.zpd : "-",
      });
    }
  }

  return {
    subject: SUBJECT_LABEL[subject] || subject,
    level: levelNo,
    title: lv.title || "",
    via, kp, subType, cards, qs,
  };
}

// 种子单元：math U1/U2 + english U1
const units = [
  buildUnit("math", "math_volcano.json", 1),
  buildUnit("math", "math_volcano.json", 2),
  buildUnit("english", "english.json", 1),
].filter(Boolean);

const payload = JSON.stringify(units).replace(/</g, "\\u003c");
const CLIENT = fs.readFileSync(path.resolve(__dirname, "preview_client.js"), "utf8").replace("/*__UNITS__*/[]", payload);

const htmlHead = `<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>三年级冒险岛 · 种子单元可交互预览</title>
<style>
:root{--bg:#0f172a;--card:#1e293b;--ink:#e2e8f0;--mut:#94a3b8;--green:#22c55e;--red:#ef4444;--blue:#38bdf8;--gold:#fbbf24}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 system-ui,"PingFang SC","Microsoft YaHei",sans-serif;padding:24px}
h1{font-size:22px;margin:0 0 4px}.sub{color:var(--mut);margin-bottom:18px}
.unit{background:var(--card);border-radius:14px;padding:18px 20px;margin-bottom:22px;border:1px solid #334155}
.unit-head h2{margin:0 0 10px;font-size:18px}.meta-row{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px}
.chip{background:#0b1220;border:1px solid #334155;border-radius:999px;padding:3px 10px;font-size:12px;color:var(--mut)}
.phases{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0 14px}
.phase{background:#0b1220;border:1px solid #334155;border-radius:10px;padding:6px 10px;font-size:12px}
.phase small{display:block;color:var(--mut);font-size:10px}.phase.cur{border-color:var(--blue);box-shadow:0 0 0 1px var(--blue)}
h3{font-size:14px;color:var(--blue);margin:16px 0 8px;border-left:3px solid var(--blue);padding-left:8px}
.cards{display:flex;flex-direction:column;gap:8px}.kcard{background:#0b1220;border:1px solid #334155;border-radius:10px;padding:10px 12px}
.kcard-kp{font-size:11px;color:var(--gold);margin-bottom:4px}
.qs{display:flex;flex-direction:column;gap:12px}
.q{background:#0b1220;border:1px solid #334155;border-radius:10px;padding:12px;transition:.15s}
.q-meta{font-size:11px;color:var(--mut);margin-bottom:4px}
.q-prompt{font-size:15px;margin-bottom:8px}
.opts{display:flex;flex-direction:column;gap:6px}
.opt{text-align:left;background:#1e293b;color:var(--ink);border:1px solid #475569;border-radius:8px;padding:8px 10px;font-size:14px;cursor:pointer;transition:.12s}
.opt:hover:not(:disabled){border-color:var(--blue)}
.opt:disabled{cursor:default}
.opt.right{border-color:var(--green);background:rgba(34,197,94,.14)}
.opt.wrong{border-color:var(--red);background:rgba(239,68,68,.12)}
.explain{margin-top:8px;font-size:12px;color:var(--mut);display:none}
.res{margin-top:8px;font-size:13px;font-weight:600}
.shake{animation:sk .4s}@keyframes sk{0%,100%{transform:translateX(0)}20%{transform:translateX(-6px)}40%{transform:translateX(6px)}60%{transform:translateX(-4px)}80%{transform:translateX(4px)}}
.score{position:sticky;top:0;background:#0b1220;border:1px solid #334155;border-radius:10px;padding:8px 12px;margin-bottom:14px;font-size:14px;z-index:5}
.score b{color:var(--gold)}
.muted{color:var(--mut);font-size:13px}
footer{color:var(--mut);font-size:12px;margin-top:8px}
</style></head>
<body>
<h1>三年级冒险岛 · 种子单元可交互预览</h1>
<div class="sub">单文件 · 数据内联 · 选项可点击答题（对了变绿+解析，错了抖动+提示）。无需服务器/Python，file:// 直接打开。</div>
<div class="score" id="score">总答题：<b id="done">0</b> · 答对：<b id="correct">0</b> · 正确率：<b id="rate">0%</b></div>
<div id="root"></div>
<footer>本页为引擎数据的交互式预览，用于核查「items||trial 格式无关读取」修复后种子单元（math U1/U2 + english U1）的渲染与答题效果；真实工程交互见 game.js。</footer>
`;

const html = htmlHead + "<script>\n" + CLIENT + "\n</script>\n</body></html>";

fs.writeFileSync(OUT, html, "utf8");
console.log("已生成可交互预览:", OUT, "(", fs.statSync(OUT).size, "bytes,", units.length, "个单元,", units.reduce((s, u) => s + u.qs.length, 0), "道题 )");
