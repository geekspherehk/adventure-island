#!/usr/bin/env node
/**
 * 种子单元迁移脚本（P0 增量模式 · 无构建）
 * ---------------------------------------------------------------
 * 把旧格式 / 数学扩展版(B版) 的单元迁到 13 字段 MasteryUnit 契约(C版)：
 *   - 补 level.id / kpId / subject
 *   - 补 phaseConfig（五阶段：learn/practice/test/remediate/transfer）
 *   - trial.A/B/C → items.A/B/C，并为每题补 id/distractorType/bloom/zpd
 *   - 保留 knowledge(含 cards/videos/plot) / guardian / reward
 *   - remediation/review/meta 留空由教研补全（仅警告，不阻塞）
 *
 * 可重入：已含 items 的单元自动跳过，可安全重复运行。
 *
 * 用法：
 *   node content_pipeline/migrate_seed_to_v2.js --file math_volcano.json --levels 1,2 [--dry]
 *   node content_pipeline/migrate_seed_to_v2.js --file english.json --levels 2,3,4,5,6,7,8,9,10,11,12 [--dry]
 */

'use strict';

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const DEV_DATA = path.join(ROOT, 'app', 'static', 'data');

function parseArgs(argv) {
  const a = { file: null, levels: [], dry: false };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--file') a.file = argv[++i];
    else if (argv[i] === '--levels') a.levels = argv[++i].split(',').map((x) => parseInt(x.trim(), 10));
    else if (argv[i] === '--dry') a.dry = true;
  }
  return a;
}

const STRING = (v) => typeof v === 'string';
const OBJ = (v) => v && typeof v === 'object' && !Array.isArray(v);

function defaultPhaseConfig(subject) {
  return {
    learn: { mode: 'cpa-concrete-first', cpa: ['concrete', 'pictorial', 'abstract'], priorCheck: true, microQuiz: true },
    practice: { interleave: true, zpd: true, scaffold: ['hint', 'eliminate', 'reveal', 'example'] },
    test: { type: 'far-transfer', bloom: ['apply', 'analyze'] },
    remediate: { attribution: true, variantMatrix: true },
    transfer: { expedition: `${subject}-daily-life` },
  };
}

function migrateLevel(level, subject) {
  if (OBJ(level.items)) return { skipped: true, level }; // 已迁，跳过
  const out = Object.assign({}, level);
  out.id = level.id || `${subject}-L${level.level}`;
  out.kpId = level.kpId || `kp-${subject}-L${level.level}`;
  out.subject = subject;

  if (!OBJ(level.phaseConfig)) out.phaseConfig = defaultPhaseConfig(subject);

  if (OBJ(level.trial)) {
    const tierBloom = { A: 'remember', B: 'apply', C: 'analyze' };
    const items = {};
    for (const tier of ['A', 'B', 'C']) {
      const list = level.trial[tier] || [];
      items[tier] = list.map((it, i) => {
        const item = {
          id: `${subject}-L${level.level}-${tier}${i + 1}`,
          q: it.q,
          options: it.options,
          answer: it.answer,
          explain: it.explain,
          distractorType: it.distractorType || 'surface',
          bloom: it.bloom || tierBloom[tier],
          zpd: (typeof it.zpd === 'number') ? it.zpd : 1,
        };
        if (STRING(it.hint)) item.hint = it.hint;
        if (STRING(it.kpId)) item.kpId = it.kpId;
        return item;
      });
    }
    out.items = items;
    delete out.trial;
  }
  return { skipped: false, level: out };
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.file) { console.error('用法: --file <name> --levels 1,2 [--dry]'); process.exit(2); }
  const filePath = path.join(DEV_DATA, args.file);
  if (!fs.existsSync(filePath)) { console.error('文件不存在: ' + filePath); process.exit(2); }

  const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  const subject = data.subject;
  const target = new Set(args.levels);
  let migrated = 0, skipped = 0;

  data.levels = data.levels.map((lv) => {
    if (!target.has(lv.level)) return lv;
    const r = migrateLevel(lv, subject);
    if (r.skipped) skipped++; else migrated++;
    return r.level;
  });

  if (args.dry) {
    console.log(JSON.stringify(data, null, 2));
  } else {
    fs.writeFileSync(filePath, JSON.stringify(data, null, 2) + '\n', 'utf8');
  }
  console.log(`[${args.file}] 迁移 ${migrated} 个单元，跳过(已迁) ${skipped} 个。${args.dry ? '（dry-run 未写盘）' : '（已写回 dev 源）'}`);
}

main();
