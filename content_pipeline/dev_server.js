// 本地 dev 等价服务器（Node 版，替代 php -S，因 agent 环境无 PHP）
// 复刻 api.php 的 /api/level 与 /api/generate，并兼容 items||trial。
// 用法: node content_pipeline/dev_server.js  (默认 8000)
const http = require('http');
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..', 'app', 'static');
const DATA = path.join(ROOT, 'data');
const PORT = process.env.PORT || 8000;

const SUBJECT_FILE = {
  math: 'math_volcano.json',
  english: 'english.json',
  chinese: 'chinese.json',
  common_sense: 'common_sense.json',
};

function readJson(p) { try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch (e) { return null; } }

function loadSubject(subject) {
  const file = SUBJECT_FILE[subject];
  if (!file) return null;
  const d = readJson(path.join(DATA, file));
  if (!d) return null;
  return { kingdom: subject, emoji: d.emoji || '🏰', levels: d.levels || [] };
}

function findLevel(k, levelNo) { return (k.levels || []).find((l) => l.level === levelNo); }

// 复刻 api.php demo_variant，且兼容 13 字段升级版(items) 与旧版(trial)
function demoVariant(level) {
  const src = level.items || level.trial || {};
  const out = {};
  for (const tier of ['A', 'B', 'C']) {
    out[tier] = [];
    for (const q of (src[tier] || [])) {
      const opts = (q.options || []).slice();
      for (let i = opts.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [opts[i], opts[j]] = [opts[j], opts[i]]; }
      out[tier].push({ q: q.q, options: opts, answer: q.answer, explain: q.explain || '', demo: true });
    }
  }
  const g = Object.assign({}, level.guardian || {});
  g.demo = true;
  return { mode: 'free', trial: out, guardian: g };
}

const MIME = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.mp4': 'video/mp4', '.mp3': 'audio/mpeg' };

const server = http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x');
  if (u.pathname === '/api/level') {
    const subject = u.searchParams.get('subject') || '';
    const levelNo = parseInt(u.searchParams.get('level') || '1', 10);
    const k = loadSubject(subject);
    if (!k) { res.writeHead(404); res.end(JSON.stringify({ error: 'kingdom not found' })); return; }
    const lv = findLevel(k, levelNo);
    if (!lv) { res.writeHead(404); res.end(JSON.stringify({ error: 'level not found' })); return; }
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
    res.end(JSON.stringify({ kingdom: k.kingdom, emoji: k.emoji, level: lv }));
    return;
  }
  if (u.pathname === '/api/generate') {
    let body = '';
    req.on('data', (c) => (body += c));
    req.on('end', () => {
      let p = {}; try { p = JSON.parse(body) || {}; } catch (e) {}
      const subject = p.subject || '';
      const levelNo = parseInt(p.level || '1', 10);
      const k = loadSubject(subject);
      if (!k) { res.writeHead(400); res.end(JSON.stringify({ error: 'kingdom not found' })); return; }
      const lv = findLevel(k, levelNo);
      if (!lv) { res.writeHead(400); res.end(JSON.stringify({ error: 'level not found' })); return; }
      res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
      res.end(JSON.stringify(demoVariant(lv)));
    });
    return;
  }
  let p = u.pathname === '/' ? '/index.html' : u.pathname;
  const fp = path.join(ROOT, p);
  if (!fp.startsWith(ROOT)) { res.writeHead(403); res.end('forbidden'); return; }
  fs.readFile(fp, (err, data) => {
    if (err) { res.writeHead(404); res.end('not found'); return; }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(fp)] || 'application/octet-stream' });
    res.end(data);
  });
});

server.listen(PORT, '127.0.0.1', () => console.log('dev server on http://127.0.0.1:' + PORT));
