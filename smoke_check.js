// 前端冒烟测试：校验线上部署产物（deploy/hostinger-public_html）的关键契约
// 覆盖：JS 语法 / 版本一致性 / 关卡标签已移除 / 表扬音频 8 个到位 / 试炼 8 题逻辑
const fs = require("fs");
const path = require("path");

const DEP = path.join(__dirname, "deploy", "hostinger-public_html");
const STATIC = path.join(__dirname, "app", "static");
let fails = 0, oks = 0;
function check(name, cond, extra) {
  if (cond) { oks++; console.log("  ✅", name, extra || ""); }
  else { fails++; console.log("  ❌", name, extra || ""); }
}

const game = fs.readFileSync(path.join(DEP, "game.js"), "utf-8");
const html = fs.readFileSync(path.join(DEP, "index.html"), "utf-8");
const css = fs.readFileSync(path.join(DEP, "style.css"), "utf-8");

console.log("=== 1. JS 语法 ===");
const { execSync } = require("child_process");
try { execSync(`"C:/Users/avade/.workbuddy/binaries/node/versions/22.22.2/node.exe" --check "${path.join(DEP, "game.js")}"`); check("game.js 语法 OK", true); }
catch (e) { check("game.js 语法 OK", false, String(e).slice(0, 120)); }

console.log("=== 2. 版本一致性 ===");
const av = (game.match(/const ASSET_VERSION = "([^"]+)"/) || [])[1];
const htmlGame = (html.match(/game\.js\?v=([^"]+)/) || [])[1];
const htmlCss = (html.match(/style\.css\?v=([^"]+)/) || [])[1];
check("ASSET_VERSION 存在", !!av, "= " + av);
check("index.html game.js 标签版本一致", htmlGame === av, `html=${htmlGame}`);
check("index.html style.css 标签版本一致", htmlCss === av, `html=${htmlCss}`);

console.log("=== 3. 关卡标签已移除 ===");
check("game.js 无 renderLevelTabs", !game.includes("renderLevelTabs"));
check("index.html 无 #level-tabs", !html.includes('id="level-tabs"'));
check("style.css 无 .level-tabs", !css.includes(".level-tabs"));
check("style.css 无 .ltab", !css.includes(".ltab"));
check("保留 返回地图 按钮", html.includes('id="btn-back-map"'));

console.log("=== 4. 表扬语音 ===");
const praiseFiles = (game.match(/praise_yue_\d+\.mp3/g) || []);
const uniquePraise = [...new Set(praiseFiles)];
check("PRAISE 引用 8 个音频", uniquePraise.length === 8, "found=" + uniquePraise.length);
check("playPraise 函数已定义", game.includes("function playPraise("));
check("答对分支调用 playPraise()", /playPraise\(\);/.test(game));
const audioDir = path.join(DEP, "audio");
let audioOk = true;
uniquePraise.forEach((f) => {
  const p = path.join(audioDir, f);
  if (!fs.existsSync(p) || fs.statSync(p).size < 1000) { audioOk = false; console.log("     missing/too small:", f); }
});
check("deploy/audio 下 8 个 mp3 均存在且非空", audioOk);

console.log("=== 5. 试炼 8 题逻辑（用真实数据复跑）===");
// 抽取真实 buildTrialSession + 常量
function extractFn(src, sig) {
  const i = src.indexOf(sig);
  if (i < 0) return null;
  let depth = 0, started = false, j = i;
  for (; j < src.length; j++) {
    if (src[j] === "{") { depth++; started = true; }
    else if (src[j] === "}") { depth--; if (started && depth === 0) { j++; break; } }
  }
  return src.slice(i, j);
}
const fnSrc = extractFn(game, "function buildTrialSession(gen) {");
const sizeLine = (game.match(/const TRIAL_SESSION_SIZE = (\d+);/) || [])[1];
const mixLine = (game.match(/const TRIAL_MIX = (\{[^}]+\});/) || [])[1];
check("抽取到 buildTrialSession 源码", !!fnSrc, fnSrc ? fnSrc.length + " chars" : "NULL");
check("常量 TRIAL_SESSION_SIZE 存在", !!sizeLine, "= " + sizeLine);
check("常量 TRIAL_MIX 存在", !!mixLine, "= " + mixLine);

let sessionsValid = true, detail = [];
if (fnSrc && sizeLine && mixLine) {
  const sandbox = {};
  new Function("sandbox", `const TRIAL_SESSION_SIZE = ${sizeLine};\nconst TRIAL_MIX = ${mixLine};\n${fnSrc}\nsandbox.buildTrialSession = buildTrialSession;`)(sandbox);
  const dataDir = path.join(DEP, "data");
  const files = fs.readdirSync(dataDir).filter((f) => f.endsWith(".json"));
  const contentGaps = [];
  for (const f of files) {
    let kb;
    try { kb = JSON.parse(fs.readFileSync(path.join(dataDir, f), "utf-8")); }
    catch (e) { check("数据 JSON 合法: " + f, false, String(e).slice(0, 80)); continue; }
    (kb.levels || []).forEach((lv) => {
      const node = (lv && typeof lv.level === "object") ? lv.level : lv;
      const t = (node.items || node.trial || {});
      const A = t.A || [], B = t.B || [], C = t.C || [];
      const gen = { trial: { A, B, C } };
      const s = sandbox.buildTrialSession(gen);
      const total = A.length + B.length + C.length;
      const lvlNo = (lv && lv.level) || (node && node.level);
      const want = sandbox.TRIAL_SESSION_SIZE;
      const ok = s.length === want;
      // 仅当题库总量 >= 8 时才应稳定产出 8；否则为内容缺口（非代码回归）
      if (total >= want && s.length !== want) {
        sessionsValid = false;
        detail.push(`${f} L${lvlNo}: bank A${A.length}/B${B.length}/C${C.length} total=${total} -> session ${s.length} ❌(应8)`);
      } else if (total < want) {
        contentGaps.push(`${f} L${lvlNo}: total=${total} (<${want})`);
        detail.push(`${f} L${lvlNo}: bank A${A.length}/B${B.length}/C${C.length} total=${total} -> session ${s.length} (内容缺口)`);
      } else {
        detail.push(`${f} L${lvlNo}: bank A${A.length}/B${B.length}/C${C.length} total=${total} -> session ${s.length} ✅`);
      }
    });
  }
  console.log("    " + detail.join("\n    "));
  if (contentGaps.length) console.log(`  ⚠️ 内容缺口：${contentGaps.length} 个关卡题库 < 8，session 不足 8（需补题，非代码回归）`);
}
check("题库充足(>=8)的关卡均稳定产出 8 题", sessionsValid);

console.log("=== 6. 数学卡片视频到位（抽样）===");
let mathVidOk = true;
try {
  const m = JSON.parse(fs.readFileSync(path.join(DEP, "data", "math_volcano.json"), "utf-8"));
  const want = [];
  (m.levels || []).forEach((lv, li) => {
    const node = (lv && typeof lv.level === "object") ? lv.level : lv;
    (node.knowledge && node.knowledge.cards || []).forEach((cd, ci) => {
      if (cd.video) want.push({ lv: li + 1, ci: ci + 1, v: cd.video });
    });
  });
  want.forEach((w) => {
    const rel = w.v.replace(/^videos\//, "");
    const p = path.join(DEP, "videos", rel);
    if (!fs.existsSync(p)) { mathVidOk = false; console.log("     missing:", w.v); }
  });
  check(`数学卡片视频 ${want.length} 个均存在`, mathVidOk, "referenced=" + want.length);
} catch (e) { check("数学视频检查", false, String(e).slice(0, 80)); }

console.log(`\n=== 结果：✅ ${oks} 通过，❌ ${fails} 失败 ===`);
process.exit(fails ? 1 : 0);
