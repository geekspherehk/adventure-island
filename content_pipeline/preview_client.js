// 预览页客户端交互逻辑（由 preview_seed.js 内联进 HTML），不要直接运行。
const UNITS = /*__UNITS__*/[];
let totalDone = 0, totalCorrect = 0;
function updateScore() {
  document.getElementById('done').textContent = totalDone;
  document.getElementById('correct').textContent = totalCorrect;
  document.getElementById('rate').textContent = (totalDone ? Math.round(totalCorrect / totalDone * 100) : 0) + '%';
}
function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
}
function renderUnit(u) {
  const phases = [['① 知识碎片', 'learn'], ['② 试炼之地', 'practice'], ['③ 守护兽', 'test'], ['④ 错题纠偏', 'remediate'], ['⑤ 远迁移', 'transfer']];
  const cardsHtml = u.cards.length
    ? u.cards.map(c => '<div class="kcard"><div class="kcard-kp">' + esc(c.kpId || '') + '</div><div>' + esc(c.title || c.text || c.concept || '') + '</div></div>').join('')
    : '<div class="muted">（本单元无 knowledge.cards 结构）</div>';
  const qsHtml = u.qs.map((q, qi) => {
    const opts = q.options.map(o => '<button class="opt" data-q="' + qi + '" data-o="' + esc(o) + '">' + esc(o) + '</button>').join('');
    return '<div class="q" id="q' + qi + '"><div class="q-meta">' + q.tier + ' · ' + esc(q.bloom) + ' · ZPD ' + q.zpd + '</div><div class="q-prompt">' + esc(q.q) + '</div><div class="opts">' + opts + '</div><div class="explain" id="ex' + qi + '">解析：' + esc(q.explain) + '</div><div class="res" id="res' + qi + '"></div></div>';
  }).join('');
  return '<section class="unit"><header class="unit-head"><h2>' + u.subject + ' · L' + u.level + ' <span class="muted">' + esc(u.title) + '</span></h2>'
    + '<div class="meta-row"><span class="chip">数据源：' + u.via + '</span><span class="chip">kpId：' + esc(u.kp) + '</span><span class="chip">试炼题数：' + u.qs.length + '</span><span class="chip">知识卡：' + u.cards.length + '</span><span class="chip">守护兽提交：' + esc(u.subType) + '</span></div></header>'
    + '<div class="phases">' + phases.map((p, i) => '<span class="phase ' + (i === 1 ? 'cur' : '') + '">' + p[0] + '<small>' + p[1] + '</small></span>').join('') + '</div>'
    + '<h3>知识碎片（learn）</h3><div class="cards">' + cardsHtml + '</div>'
    + '<h3>试炼之地（practice）· 共 ' + u.qs.length + ' 题</h3><div class="qs">' + qsHtml + '</div></section>';
}
document.getElementById('root').innerHTML = UNITS.map(renderUnit).join('');
const QS = [];
UNITS.forEach(u => u.qs.forEach(q => QS.push(q)));
function handle(btn) {
  const qi = +btn.dataset.q, o = btn.dataset.o, q = QS[qi];
  const correct = o === q.answer;
  const card = document.getElementById('q' + qi);
  const res = document.getElementById('res' + qi);
  const ex = document.getElementById('ex' + qi);
  if (correct) {
    btn.classList.add('right');
    card.querySelectorAll('.opt').forEach(x => x.disabled = true);
    res.textContent = '✅ 答对了！'; res.style.color = 'var(--green)'; ex.style.display = 'block';
    if (!card.dataset.done) { card.dataset.done = '1'; totalDone++; totalCorrect++; updateScore(); }
  } else {
    btn.classList.add('wrong'); btn.disabled = true;
    if (!card.dataset.attempts) {
      card.dataset.attempts = '1'; card.classList.add('shake'); setTimeout(() => card.classList.remove('shake'), 420);
      res.textContent = '❌ 再想想，已排除一个错误项'; res.style.color = 'var(--red)';
    } else {
      card.querySelectorAll('.opt').forEach(x => { x.disabled = true; if (x.dataset.o === q.answer) x.classList.add('right'); });
      res.textContent = '💡 正确答案：' + q.answer; res.style.color = 'var(--gold)'; ex.style.display = 'block';
      if (!card.dataset.done) { card.dataset.done = '1'; totalDone++; updateScore(); }
    }
  }
}
document.querySelectorAll('.opt').forEach(b => b.addEventListener('click', () => handle(b)));
