#!/usr/bin/env node
/**
 * 内容契约校验工具（P0 增量模式 · 无构建）
 * ---------------------------------------------------------------
 * 用途：
 *   1. 校验各科目内容 JSON 是否符合 13 字段 MasteryUnit 契约（A3）。
 *   2. 检测 knowledge_base / app/static/data / deploy 三处内容漂移。
 *   3. 作为无 CI 环境下的内容质量门禁（B5）：发现错误则 exit 1。
 *
 * 运行：
 *   node content_pipeline/validate_content.js
 *   node content_pipeline/validate_content.js --fix-drift   # 仅打印漂移建议，不写文件
 *
 * 设计原则（对齐 B1 决策）：纯原生、零依赖、无构建，仅用 Node 内置模块。
 */

'use strict';

const fs = require('fs');
const path = require('path');

// 仓库根 = 本文件的上两级（content_pipeline/ -> adventure-island/）
const ROOT = path.resolve(__dirname, '..');
const LOCATIONS = [
  { key: 'kb',      label: 'knowledge_base',                 dir: path.join(ROOT, 'knowledge_base') },
  { key: 'dev',     label: 'app/static/data',                dir: path.join(ROOT, 'app', 'static', 'data') },
  { key: 'deploy',  label: 'deploy/hostinger-public_html/data', dir: path.join(ROOT, 'deploy', 'hostinger-public_html', 'data') },
];

// 期望出现在各 location 的科目文件
const SUBJECT_FILES = {
  chinese: 'chinese.json',
  math: 'math_volcano.json',
  english: 'english.json',
  common: 'common_sense.json',
};

// 内容契约：允许校验器在不改代码的情况下扩展规则
const STRING = (v) => typeof v === 'string';
const BOOL = (v) => typeof v === 'boolean';
const ARR = (v) => Array.isArray(v);
const OBJ = (v) => v && typeof v === 'object' && !Array.isArray(v);

const PHASE_KEYS = ['learn', 'practice', 'test', 'remediate', 'transfer'];

let ERROR_COUNT = 0;
let WARN_COUNT = 0;
const errors = [];
const warns = [];

function err(loc, subject, where, msg) {
  ERROR_COUNT++;
  errors.push(`[ERROR] ${loc} / ${subject} :: ${where} — ${msg}`);
}
function warn(loc, subject, where, msg) {
  WARN_COUNT++;
  warns.push(`[WARN]  ${loc} / ${subject} :: ${where} — ${msg}`);
}

// ---- 单文件校验 ----
function validateLevel(level, idx, subject, loc, seenItemIds, seenLevelIds) {
  const where = `levels[${idx}]`;
  if (!OBJ(level)) { err(loc, subject, where, 'level 必须是对象'); return; }

  if (typeof level.level !== 'number') err(loc, subject, `${where}.level`, '缺少数字 level');
  if (!STRING(level.title)) err(loc, subject, `${where}.title`, '缺少 title');
  if (!BOOL(level.reviewed)) err(loc, subject, `${where}.reviewed`, 'reviewed 必须是布尔');
  if (!STRING(level.id)) err(loc, subject, `${where}.id`, '缺少 id');
  else {
    if (seenLevelIds.has(level.id)) err(loc, subject, `${where}.id`, `id 重复: ${level.id}`);
    else seenLevelIds.add(level.id);
  }
  if (!STRING(level.kpId)) err(loc, subject, `${where}.kpId`, '缺少 kpId');
  if (!STRING(level.subject)) err(loc, subject, `${where}.subject`, '缺少 level.subject');
  else if (level.subject !== subject) err(loc, subject, `${where}.subject`, `与顶层 subject 不一致 (${level.subject})`);

  // phaseConfig
  if (!OBJ(level.phaseConfig)) err(loc, subject, `${where}.phaseConfig`, '缺少 phaseConfig');
  else {
    for (const k of PHASE_KEYS) {
      if (!OBJ(level.phaseConfig[k])) err(loc, subject, `${where}.phaseConfig.${k}`, '缺少子阶段配置');
    }
  }

  // knowledge
  if (!OBJ(level.knowledge)) err(loc, subject, `${where}.knowledge`, '缺少 knowledge');
  else {
    const k = level.knowledge;
    if (!STRING(k.emoji)) err(loc, subject, `${where}.knowledge.emoji`, '缺少 emoji');
    if (!STRING(k.fragment)) err(loc, subject, `${where}.knowledge.fragment`, '缺少 fragment(讲解)');
    if (!STRING(k.metaphor)) err(loc, subject, `${where}.knowledge.metaphor`, '缺少 metaphor(比喻)');
    if (!ARR(k.points) || k.points.some((p) => !STRING(p))) err(loc, subject, `${where}.knowledge.points`, 'points 必须是字符串数组');
    if (!ARR(k.cards)) err(loc, subject, `${where}.knowledge.cards`, '缺少 cards 数组');
    else k.cards.forEach((c, ci) => {
      const cw = `${where}.knowledge.cards[${ci}]`;
      if (!OBJ(c)) { err(loc, subject, cw, 'card 必须是对象'); return; }
      if (!STRING(c.title)) err(loc, subject, `${cw}.title`, 'card 缺少 title');
      if (!STRING(c.body)) err(loc, subject, `${cw}.body`, 'card 缺少 body');
      if (!STRING(c.tip)) err(loc, subject, `${cw}.tip`, 'card 缺少 tip');
      if (!STRING(c.example)) err(loc, subject, `${cw}.example`, 'card 缺少 example');
      if (c.video !== undefined && !STRING(c.video)) err(loc, subject, `${cw}.video`, 'video 必须是字符串');
    });
    if (!OBJ(k.videos)) warn(loc, subject, `${where}.knowledge.videos`, '建议提供 videos{yue,cmn}');
  }

  // items A/B/C
  if (!OBJ(level.items)) err(loc, subject, `${where}.items`, '缺少 items');
  else {
    for (const tier of ['A', 'B', 'C']) {
      const list = level.items[tier];
      if (!ARR(list)) { err(loc, subject, `${where}.items.${tier}`, `缺少 ${tier} 级题目数组`); continue; }
      list.forEach((it, i) => {
        const iw = `${where}.items.${tier}[${i}]`;
        if (!STRING(it.id)) err(loc, subject, `${iw}.id`, 'item 缺少 id');
        else {
          if (seenItemIds.has(it.id)) err(loc, subject, `${iw}.id`, `itemId 重复: ${it.id}`);
          else seenItemIds.add(it.id);
        }
        if (!STRING(it.q)) err(loc, subject, `${iw}.q`, '缺少题干 q');
        if (!ARR(it.options) || it.options.length < 2) err(loc, subject, `${iw}.options`, 'options 至少 2 项');
        if (!STRING(it.answer)) err(loc, subject, `${iw}.answer`, '缺少 answer');
        else if (ARR(it.options) && !it.options.includes(it.answer))
          err(loc, subject, `${iw}.answer`, `answer 不在 options 中: "${it.answer}"`);
        if (!STRING(it.explain)) err(loc, subject, `${iw}.explain`, '缺少 explain(解析)');
        if (it.hint !== undefined && !STRING(it.hint)) err(loc, subject, `${iw}.hint`, 'hint 必须是字符串');
        if (it.bloom !== undefined && !STRING(it.bloom)) err(loc, subject, `${iw}.bloom`, 'bloom 必须是字符串');
        if (it.zpd !== undefined && typeof it.zpd !== 'number') err(loc, subject, `${iw}.zpd`, 'zpd 必须是数字');
        if (it.kpId !== undefined && !STRING(it.kpId)) err(loc, subject, `${iw}.kpId`, 'kpId 必须是字符串');
      });
    }
  }

  // guardian
  if (!OBJ(level.guardian)) err(loc, subject, `${where}.guardian`, '缺少 guardian');
  else {
    if (!STRING(level.guardian.type)) err(loc, subject, `${where}.guardian.type`, '缺少 type');
    if (!STRING(level.guardian.prompt)) err(loc, subject, `${where}.guardian.prompt`, '缺少 prompt');
    if (level.guardian.rubric !== undefined && (!ARR(level.guardian.rubric) || level.guardian.rubric.some((r) => !STRING(r))))
      err(loc, subject, `${where}.guardian.rubric`, 'rubric 必须是字符串数组');
    if (level.guardian.submission !== undefined && !(STRING(level.guardian.submission) || OBJ(level.guardian.submission)))
      err(loc, subject, `${where}.guardian.submission`, 'submission 必须是字符串或对象{type,required?,maxSeconds?}');
    if (level.guardian.bloom !== undefined && !STRING(level.guardian.bloom))
      err(loc, subject, `${where}.guardian.bloom`, 'bloom 必须是字符串');
  }

  // reward
  if (!OBJ(level.reward)) err(loc, subject, `${where}.reward`, '缺少 reward');
  else {
    if (typeof level.reward.coins !== 'number') err(loc, subject, `${where}.reward.coins`, 'coins 必须是数字');
    if (!STRING(level.reward.title)) err(loc, subject, `${where}.reward.title`, '缺少 title');
  }

  // P0 推荐但非强制
  if (!OBJ(level.remediation)) warn(loc, subject, `${where}.remediation`, '建议提供 remediation(错题归因)');
  if (!OBJ(level.review)) warn(loc, subject, `${where}.review`, '建议提供 review(远迁移)');
  if (!OBJ(level.meta)) warn(loc, subject, `${where}.meta`, '建议提供 meta(音频标准等)');
}

function validateFile(loc, subject, filePath) {
  let raw;
  try { raw = fs.readFileSync(filePath, 'utf8'); }
  catch (e) { err(loc, subject, '(read)', `无法读取: ${e.message}`); return null; }
  let data;
  try { data = JSON.parse(raw); }
  catch (e) { err(loc, subject, '(parse)', `JSON 解析失败: ${e.message}`); return null; }

  if (!STRING(data.subject)) err(loc, subject, 'subject', '顶层缺少 subject');
  if (!STRING(data.kingdom)) err(loc, subject, 'kingdom', '顶层缺少 kingdom');
  if (!STRING(data.grade)) err(loc, subject, 'grade', '顶层缺少 grade');
  if (!ARR(data.levels) || data.levels.length === 0) { err(loc, subject, 'levels', 'levels 必须是非空数组'); return data; }

  const seenItemIds = new Set();
  const seenLevelIds = new Set();
  data.levels.forEach((lv, i) => validateLevel(lv, i, data.subject || subject, loc, seenItemIds, seenLevelIds));
  return data;
}

// ---- 漂移检测 ----
function normalize(data) {
  // 去掉不影响内容的字段后比较（reviewed 视为内容状态，保留；仅排序 levels/items 以忽略顺序）
  if (!data || !ARR(data.levels)) return null;
  const clone = JSON.parse(JSON.stringify(data));
  clone.levels.sort((a, b) => (a.level || 0) - (b.level || 0));
  return JSON.stringify(clone);
}

function detectDrift() {
  console.log('\n=== 三处内容漂移检测 ===');
  let driftFound = false;
  for (const [subject, file] of Object.entries(SUBJECT_FILES)) {
    const present = {};
    for (const loc of LOCATIONS) {
      const p = path.join(loc.dir, file);
      if (fs.existsSync(p)) {
        try {
          const d = JSON.parse(fs.readFileSync(p, 'utf8'));
          present[loc.key] = { norm: normalize(d), levels: (d.levels || []).length, reviewed: (d.levels || []).filter((l) => l.reviewed).length };
        } catch (e) { present[loc.key] = { error: e.message }; }
      } else {
        present[loc.key] = null;
      }
    }
    const existing = Object.entries(present).filter(([, v]) => v);
    const norms = new Set(existing.map(([, v]) => v.norm).filter(Boolean));
    const levelCounts = existing.map(([k, v]) => `${k}=${v.levels}关(${v.reviewed}审)`).join(', ');
    if (norms.size > 1) {
      driftFound = true;
      console.log(`  ⚠ ${subject.padEnd(8)} 漂移: ${levelCounts}`);
      for (const [k, v] of existing) {
        if (v.error) console.log(`       ${k}: 解析错误 ${v.error}`);
      }
    } else {
      console.log(`  ✓ ${subject.padEnd(8)} 一致: ${levelCounts || '（三处均无）'}`);
    }
  }
  if (!driftFound) console.log('  （无漂移）');
  return driftFound;
}

// ---- 主流程 ----
function main() {
  console.log('=== 内容契约校验（13 字段 MasteryUnit）===');
  for (const loc of LOCATIONS) {
    console.log(`\n--- ${loc.label} (${loc.dir}) ---`);
    if (!fs.existsSync(loc.dir)) { console.log('  （目录不存在，跳过）'); continue; }
    for (const [subject, file] of Object.entries(SUBJECT_FILES)) {
      const p = path.join(loc.dir, file);
      if (!fs.existsSync(p)) { console.log(`  · ${subject}: 无文件`); continue; }
      const data = validateFile(loc.key, subject, p);
      if (data) console.log(`  · ${subject}: ${data.levels.length} 关`);
    }
  }

  const drift = detectDrift();

  console.log('\n=== 结果 ===');
  console.log(`  错误: ${ERROR_COUNT}`);
  console.log(`  警告: ${WARN_COUNT}`);
  if (errors.length) { console.log('\n详细错误:'); errors.forEach((e) => console.log('  ' + e)); }
  if (warns.length) { console.log('\n详细警告(节选前 30):'); warns.slice(0, 30).forEach((w) => console.log('  ' + w)); }
  if (drift) console.log('\n⚠ 存在内容漂移，请先确立源真值后再继续增量灌入。');

  process.exit(ERROR_COUNT > 0 ? 1 : 0);
}

main();
