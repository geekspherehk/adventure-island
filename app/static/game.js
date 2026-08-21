// 三年级冒险岛 · 前端控制器
(function () {
  "use strict";
  const $ = (s) => document.querySelector(s);
  const SAVE_KEY = "adventure_island_save_v1";

  let apiData = { characters: [], kingdoms: [] };
  let isPaid = false;
  let save = loadSave();
  let current = { subject: null, level: 1, data: null, gen: null, step: 0, trialTier: 0, trialCorrect: 0, trialTotal: 0 };

  // B2 断点续学：关卡进行中会话态（用 state-machine.js 的 createStore 持久化）
  // 存储结构：{ "<subject>:<level>": { step, trialTier, trialCorrect, trialTotal, trialShown, trialDone, savedAt } }
  const sessionStore = (window.AdventureState && window.AdventureState.createStore({}, "adventure_island_session_v1"));
  function sessionKey(subject, level) { return subject + ":" + level; }
  function saveLevelSession() {
    if (!sessionStore || !current || !current.subject) return;
    const map = sessionStore.get() || {};
    map[sessionKey(current.subject, current.level)] = {
      step: current.step, maxStep: current.maxStep || 0, trialTier: current.trialTier,
      trialCorrect: current.trialCorrect, trialTotal: current.trialTotal,
      trialShown: current.trialShown, trialDone: current.trialDone,
      savedAt: Date.now()
    };
    sessionStore.set(map);
  }
  function getLevelSession(subject, level) {
    if (!sessionStore) return null;
    const map = sessionStore.get() || {};
    return map[sessionKey(subject, level)] || null;
  }
  function clearLevelSession(subject, level) {
    if (!sessionStore) return;
    const map = sessionStore.get() || {};
    delete map[sessionKey(subject, level)];
    sessionStore.set(map);
  }

  // ---------------- 音效（Web Audio 合成，无外部文件） ----------------
  let __audio = null;
  function ensureAudio() {
    if (__audio) { if (__audio.state === "suspended") __audio.resume(); return; }
    try { __audio = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { __audio = null; }
  }
  function tone(freq, start, dur, type, gain) {
    if (!__audio) return;
    const t0 = __audio.currentTime + start;
    const osc = __audio.createOscillator();
    const g = __audio.createGain();
    osc.type = type || "sine";
    osc.frequency.value = freq;
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(gain || 0.18, t0 + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    osc.connect(g); g.connect(__audio.destination);
    osc.start(t0); osc.stop(t0 + dur + 0.02);
  }
  function playSfx(kind) {
    ensureAudio();
    if (!__audio) return;
    if (kind === "right") { tone(660, 0, 0.12, "triangle", 0.2); tone(880, 0.1, 0.16, "triangle", 0.2); }
    else if (kind === "wrong") { tone(200, 0, 0.18, "sawtooth", 0.14); tone(150, 0.12, 0.22, "sawtooth", 0.14); }
    else if (kind === "win") { [523, 659, 784, 1047].forEach((f, i) => tone(f, i * 0.1, 0.22, "triangle", 0.2)); }
    else if (kind === "click") { tone(440, 0, 0.06, "sine", 0.1); }
  }

  // ---------------- 撒花 ----------------
  const CONFETTI_COLORS = ["#ea580c", "#f59e0b", "#16a34a", "#0ea5e9", "#a855f7", "#ec4899", "#22c55e"];
  function confetti(count) {
    const layer = $("#confetti-layer");
    if (!layer) return;
    for (let i = 0; i < (count || 24); i++) {
      const p = document.createElement("div");
      p.className = "confetti-piece";
      const c = CONFETTI_COLORS[(Math.random() * CONFETTI_COLORS.length) | 0];
      p.style.background = c;
      p.style.left = Math.random() * 100 + "vw";
      const dur = 1.4 + Math.random() * 1.1;
      p.style.animationDuration = dur + "s";
      p.style.animationDelay = Math.random() * 0.3 + "s";
      p.style.transform = "rotate(" + (Math.random() * 360) + "deg)";
      if (Math.random() > 0.5) p.style.borderRadius = "50%";
      layer.appendChild(p);
      setTimeout(() => p.remove(), (dur + 0.4) * 1000);
    }
  }

  // ---------------- 题目朗读（TTS） ----------------
  function speak(text) {
    try {
      if (!("speechSynthesis" in window)) return;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = "zh-CN"; u.rate = 0.95; u.pitch = 1.05;
      window.speechSynthesis.speak(u);
    } catch (e) {}
  }

  // ---------------- 背景装饰 ----------------
  function injectBgDeco() {
    const layer = $("#bg-deco");
    if (!layer || layer.childElementCount) return;
    const clouds = 5, stars = 10;
    for (let i = 0; i < clouds; i++) {
      const c = document.createElement("div");
      c.className = "bg-cloud";
      const s = 36 + Math.random() * 44;
      c.style.width = s + "px"; c.style.height = s * 0.55 + "px";
      // 云朵只在顶部飘，避免遮挡中部内容
      c.style.top = 2 + Math.random() * 22 + "vh";
      c.style.animationDuration = 42 + Math.random() * 32 + "s";
      c.style.animationDelay = -Math.random() * 45 + "s";
      layer.appendChild(c);
    }
    for (let i = 0; i < stars; i++) {
      const s = document.createElement("div");
      s.className = "bg-star"; s.textContent = "✦";
      s.style.left = Math.random() * 100 + "vw";
      s.style.top = Math.random() * 55 + "vh";
      s.style.animationDelay = -Math.random() * 3 + "s";
      layer.appendChild(s);
    }
  }

  const GUARDIANS = {
    math_volcano: { emoji: "🔥", name: "炎魔 · 算无遗策", rarity: "传说", desc: "掌控烈焰与数字的远古存在，唯有算无遗策者能令其臣服。" },
    english: { emoji: "🌊", name: "海妖 · 词海之灵", rarity: "稀有", desc: "沉睡于词海深处的灵兽，吞吐着万千词汇的潮汐。" },
    chinese: { emoji: "🌿", name: "树灵 · 文心", rarity: "稀有", desc: "守护文心森林的古老树灵，叶落之间皆是诗意。" },
    common_sense: { emoji: "⛅", name: "云兽 · 万象", rarity: "史诗", desc: "遨游于万千气象之上的云兽，通晓天地间的常识万象。" },
  };
  // 我的神兽：随亲密度进化的形态（按等级）
  const PET_STAGES = [
    { max: 2, emoji: "🥚", name: "神兽蛋" },
    { max: 4, emoji: "🐣", name: "萌雏" },
    { max: 7, emoji: "🦎", name: "幼龙" },
    { max: 99, emoji: "🐲", name: "守护神龙" },
  ];
  const TRIAL_COIN = 2;            // 试炼每答对一题奖励金币
  const PET_FEED_COST = 10, PET_FEED_GAIN = 25, PET_PET_GAIN = 5;
  // 守护兽技能名（挨打时的攻击招式，增加战斗氛围）
  const GUARDIAN_SKILLS = {
    math_volcano: ["烈焰斩", "熔岩爆", "火球术", "炎爆冲"],
    english: ["潮汐击", "漩涡缚", "声波刺", "浪涌"],
    chinese: ["藤蔓缚", "落叶刀", "根须刺", "花语"],
    common_sense: ["惊雷", "疾风", "冰雹", "云雾"],
  };
  // 战斗参数：守护兽血量 / 玩家心数 / 最多回合数
  const BATTLE = { GUARDIAN_HP: 5, PLAYER_HP: 4, MAX_ROUNDS: 7 };
  // index.json 王国 subject 与数据文件/守护兽 key 的兼容映射（math/common 为旧别名）
  const SUBJECT_ALIAS = { math: "math_volcano", common: "common_sense", english: "english", chinese: "chinese" };
  // 資源版本號：每次更新數據或靜態檔時遞增，強制瀏覽器刷新快取
  const ASSET_VERSION = "20260821-ppt3";
  function gkey(subject) { return SUBJECT_ALIAS[subject] || subject; }
  const ENCOURAGE = [
    "别灰心，看解析就懂啦～", "错一次没关系，怪兽已经被记下了！",
    "聪明的小脑瓜，下题一定行！", "复习一下，下次轻松拿下！",
  ];
  // 试炼之地答对时的语音表扬词（预生成粤语儿童音，取代撒花）
  const PRAISE = [
    { t: "叻叻！過關喇！", f: "audio/praise_yue_1.mp3" },
    { t: "你好叻呀，繼續衝！", f: "audio/praise_yue_2.mp3" },
    { t: "嘩，你係遊戲小高手！", f: "audio/praise_yue_3.mp3" },
    { t: "完美！呢一關俾你拿下啦！", f: "audio/praise_yue_4.mp3" },
    { t: "犀利呀，再下一城！", f: "audio/praise_yue_5.mp3" },
    { t: "好嘢！你係冒險小英雄！", f: "audio/praise_yue_6.mp3" },
    { t: "勁喎，升級啦！", f: "audio/praise_yue_7.mp3" },
    { t: "棒棒嘅，越玩越叻！", f: "audio/praise_yue_8.mp3" },
  ];
  // 播放预生成表扬语音；若音频缺失则退回浏览器朗读，避免静音
  function playPraise() {
    const p = PRAISE[(Math.random() * PRAISE.length) | 0];
    try {
      const a = new Audio(p.f + "?v=" + ASSET_VERSION);
      a.volume = 1;
      const done = a.play();
      if (done && done.catch) done.catch(() => speak(p.t));
    } catch (e) { speak(p.t); }
  }

  // D3 图标字典：语义 → emoji 单一来源（权威见《图标字典.md》，禁止渲染处硬编码 emoji）
  const ICONS = {
    island: "🏝️", play: "▶", done: "✅", lock: "🔒", unreviewed: "🚧",
    star: "⭐", master: "🌟", coin: "🪙", level: "🎚️", title: "🏅",
    pro: "🔓", cloud: "☁️", cloudSync: "🔄", card: "🎴", pet: "🐾",
    cave: "🕳️", rank: "🏆", home: "🏠", report: "👨‍👩‍👧", guide: "❓",
    win: "🎉", right: "✅", wrong: "❌", hint: "💡",
    download: "📥", copy: "📋", heart: "❤️",
  };
  function icon(name) { return ICONS[name] || "•"; }

  async function fetchState() {
    try {
      const r = await fetch("/api/state");
      if (r.ok) { const d = await r.json(); if (d && d.kingdoms) return d; }
    } catch (e) {}
    return await (await fetch("/data/index.json?v=" + ASSET_VERSION)).json();
  }
  function demoVariant(level) {
    // 格式无关：优先读 13 字段契约的 items，旧格式回退 trial（增量模式下两版共存）
    const t = (level.items || level.trial || {});
    const out = {};
    ["A", "B", "C"].forEach((tier) => {
      out[tier] = (t[tier] || []).map((q) => {
        const opts = (q.options || []).slice();
        for (let i = opts.length - 1; i > 0; i--) {
          const j = Math.floor(Math.random() * (i + 1));
          const tmp = opts[i]; opts[i] = opts[j]; opts[j] = tmp;
        }
        return { q: q.q, options: opts, answer: q.answer, explain: q.explain, demo: true };
      });
    });
    const g = Object.assign({}, level.guardian || {}, { demo: true });
    return { mode: "demo", trial: out, guardian: g };
  }

  function loadSave() {
    try { return Object.assign(def(), JSON.parse(localStorage.getItem(SAVE_KEY)) || {}); }
    catch (e) { return def(); }
  }
  function def() {
    return {
      character: null, coins: 0, titles: [], cleared: {}, wrong: [], streak: 0, lastDay: null,
      medals: 0, xp: 0, level: 1, stars: {}, lastBonusDay: null, seenGuide: false,
      pet: { intimacy: 0, level: 1 }, petName: "小神兽", cards: [],
    };
  }
  function persist() { localStorage.setItem(SAVE_KEY, JSON.stringify(save)); Cloud.schedulePush(); }
  function escapeHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  // ---------------- B6 云端同步（可选能力，全部失败静默、不阻塞游戏） ----------------
  const CLOUD_UID_KEY = "adventure_island_uid";
  const Cloud = {
    uid: null,
    _pushTimer: null,
    ensureUid() {
      if (!this.uid) {
        try { this.uid = localStorage.getItem(CLOUD_UID_KEY) || null; } catch (e) { this.uid = null; }
        if (!this.uid) {
          this.uid = (window.crypto && crypto.randomUUID)
            ? crypto.randomUUID()
            : "u" + Date.now().toString(36) + Math.random().toString(16).slice(2);
          try { localStorage.setItem(CLOUD_UID_KEY, this.uid); } catch (e) {}
        }
      }
      return this.uid;
    },
    _post(path, body) {
      if (!this.uid) this.ensureUid();
      try {
        return fetch("/api/" + path, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }).then((r) => r.json().catch(() => null)).catch(() => null);
      } catch (e) { return Promise.resolve(null); }
    },
    _get(path) {
      try {
        return fetch("/api/" + path).then((r) => r.json().catch(() => null)).catch(() => null);
      } catch (e) { return Promise.resolve(null); }
    },
    // 启动时拉取云端进度并合并到本地（跨设备续玩）
    async pull() {
      this.ensureUid();
      const d = await this._get("sync?uid=" + encodeURIComponent(this.uid));
      if (d && d.ok && d.progress) {
        save = mergeProgress(save, d.progress);
        try { persist(); } catch (e) {}
        updateTopbar();
      }
    },
    // 进度变化后防抖上传
    schedulePush() {
      if (!this.uid) this.ensureUid();
      if (this._pushTimer) clearTimeout(this._pushTimer);
      this._pushTimer = setTimeout(() => this.pushNow(), 1500);
    },
    pushNow() {
      this._pushTimer = null;
      this._post("sync", {
        uid: this.uid,
        progress: {
          cleared: save.cleared, stars: save.stars, cards: save.cards,
          coins: save.coins, titles: save.titles, pet: save.pet,
          level: save.level, xp: save.xp, medals: save.medals,
          wrong: save.wrong, streak: save.streak,
        },
      });
    },
    addCard(cardId) { this._post("cards", { uid: this.uid, card: cardId }); },
    track(event, props) { this._post("track", { uid: this.uid, event, props: props || {} }); },
  };
  // 进度合并：cleared 并集、stars 取大、cards/titles/wrong 并集、数值取大
  function mergeProgress(local, server) {
    if (!server) return local;
    const out = JSON.parse(JSON.stringify(local));
    const sc = server.cleared || {};
    Object.keys(sc).forEach((s) => {
      out.cleared[s] = Array.from(new Set((out.cleared[s] || []).concat(sc[s] || [])));
    });
    const ss = server.stars || {};
    Object.keys(ss).forEach((s) => {
      out.stars[s] = out.stars[s] || {};
      Object.keys(ss[s] || {}).forEach((lv) => {
        out.stars[s][lv] = Math.max(out.stars[s][lv] || 0, ss[s][lv] || 0);
      });
    });
    out.cards = Array.from(new Set((out.cards || []).concat(server.cards || [])));
    out.titles = Array.from(new Set((out.titles || []).concat(server.titles || [])));
    ["coins", "level", "xp", "medals", "streak"].forEach((k) => {
      out[k] = Math.max(Number(out[k] || 0), Number(server[k] || 0));
    });
    const lp = out.pet || {}, sp = server.pet || {};
    out.pet = {
      intimacy: Math.max(Number(lp.intimacy || 0), Number(sp.intimacy || 0)),
      level: Math.max(Number(lp.level || 1), Number(sp.level || 1)),
    };
    const seen = {}, wrong = [];
    (out.wrong || []).concat(server.wrong || []).forEach((w) => {
      const k = (w.subject || "") + "|" + (w.level || "") + "|" + (w.q || "");
      if (!seen[k]) { seen[k] = 1; wrong.push(w); }
    });
    out.wrong = wrong;
    return out;
  }

  function kingdomName(subject) {
    const k = apiData.kingdoms.find((x) => x.subject === subject);
    return k ? k.kingdom : subject;
  }
  function toast(msg) {
    const t = $("#toast");
    t.textContent = msg; t.classList.remove("hidden");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => t.classList.add("hidden"), 2000);
  }
  function todayKey() {
    const n = new Date();
    return `${n.getFullYear()}-${n.getMonth() + 1}-${n.getDate()}`;
  }
  // 金币增加：落盘 + 刷新顶栏 + 在 host 元素附近飘出 +n 🪙
  function addCoins(n, host) {
    save.coins += n; persist(); updateTopbar();
    if (host) {
      const f = document.createElement("div");
      f.className = "coin-pop"; f.textContent = "+" + n + " 🪙";
      host.style.position = "relative";
      host.appendChild(f);
      setTimeout(() => f.remove(), 900);
    }
  }
  function petStage() {
    const lv = save.pet.level || 1;
    for (const s of PET_STAGES) if (lv <= s.max) return s;
    return PET_STAGES[PET_STAGES.length - 1];
  }

  // ---------------- 开始 / 选角色 ----------------
  function renderStart() {
    const list = $("#char-list");
    list.innerHTML = "";
    apiData.characters.forEach((c) => {
      const card = document.createElement("div");
      card.className = "char-card" + (save.character === c.id ? " sel" : "");
      card.innerHTML =
        `<div class="char-emoji">${c.emoji}</div>` +
        `<div class="char-name">${escapeHtml(c.name)}</div>` +
        `<div class="char-desc">${escapeHtml(c.desc)}</div>`;
      card.addEventListener("click", () => {
        ensureAudio(); playSfx("click");
        save.character = c.id; persist();
        document.querySelectorAll(".char-card").forEach((x) => x.classList.remove("sel"));
        card.classList.add("sel");
        $("#btn-start").disabled = false;
        const sh = $("#start-hint");
        if (sh) sh.textContent = "准备好了吗？点击开始冒险！";
      });
      list.appendChild(card);
    });
    $("#btn-start").disabled = !save.character;
    $("#btn-start").onclick = () => { ensureAudio(); updateTopbar(); showScreen("map"); };
  }

  // ---------------- 王国地图 ----------------
  // 掌握门槛：试炼正确率≥70%得2星，视为"掌握"，才解锁下一关。可调。
  const MASTERY_STARS = 2;
  function isMastered(subject, level) {
    return ((save.stars[subject] || {})[level] || 0) >= MASTERY_STARS;
  }
  // A2 解锁图：基于知识点依赖(prereq)判定解锁，而非仅线性序号
  function prereqOf(subject, level) {
    const kd = apiData.kingdoms.find((x) => x.subject === subject);
    const lv = kd && (kd.levels || []).find((l) => l.level === level);
    return (lv && lv.prereq) || [];
  }
  function titleOf(subject, level) {
    const kd = apiData.kingdoms.find((x) => x.subject === subject);
    const lv = kd && (kd.levels || []).find((l) => l.level === level);
    return lv ? lv.title : (subject + " 第" + level + "关");
  }
  function isUnlocked(subject, level) {
    const kd = apiData.kingdoms.find((x) => x.subject === subject);
    const lv = kd && (kd.levels || []).find((l) => l.level === level);
    if (!lv || lv.locked || lv.reviewed === false) return false;
    const pr = prereqOf(subject, level);
    if (!pr.length) return level <= 2 || isMastered(subject, level - 1); // 无显式依赖则回退线性：开发预览放开前两关，生产可改回 <=1
    return pr.every((p) => isMastered(p.subject, p.level)); // 所有前置知识点均达到掌握
  }
  function isAllCleared() {
    let total = 0, done = 0;
    apiData.kingdoms.forEach((kd) => {
      (kd.levels || []).forEach((lv) => {
        if (lv.locked || lv.reviewed === false) return;
        total++;
        if ((save.cleared[kd.subject] || []).indexOf(lv.level) !== -1) done++;
      });
    });
    return total > 0 && done >= total;
  }
  function renderClearedBanner(list) {
    const banner = document.createElement("div");
    banner.className = "map-cleared-banner";
    banner.innerHTML =
      '<div class="mcb-emoji">👑</div>' +
      '<div class="mcb-body">' +
      '<div class="mcb-title">太厉害了！你已通关全部关卡，成为「全岛冒险大师」🎉</div>' +
      '<div class="mcb-sub">还想继续挑战？激活 <b>PRO</b>，云端 AI 会实时生成 <b>无限新题</b>，练习永不重复、难度自适应，同样经过正确性护栏保障。</div>' +
      '<div class="mcb-actions">' +
      '<button type="button" class="btn-primary btn-activate-pro">🔓 激活 PRO</button>' +
      '<button type="button" class="btn-ghost" id="mcb-donate">💛 友情支持</button>' +
      '</div>' +
      '</div>';
    list.appendChild(banner);
    const donateWrap = document.createElement("div");
    donateWrap.className = "map-donate hidden";
    donateWrap.innerHTML = donateCardHTML();
    list.appendChild(donateWrap);
    bindDonateCopy(donateWrap);
    banner.querySelector(".btn-activate-pro").addEventListener("click", tryActivate);
    banner.querySelector("#mcb-donate").addEventListener("click", () => {
      donateWrap.classList.toggle("hidden");
    });
  }
  // 关卡 tile 构建（地图预览与王国详情复用）
  function buildLevelTile(kd, lv, cleared, curState) {
    const i = lv.level;
    const isUnreviewed = lv.reviewed === false;
    const isLocked = !!lv.locked || isUnreviewed;
    const isDone = cleared.includes(i);
    const isOpen = isUnlocked(kd.subject, i);
    let cls = "lv-tile", icon = "", label = "", stars = "";
    if (isLocked) {
      cls += " locked";
      icon = isUnreviewed ? ICONS.unreviewed : ICONS.lock;
      label = isUnreviewed ? "待审·暂未开放" : "即将开放";
    }
    else if (isDone) {
      const st = (save.stars[kd.subject] || {})[i] || 0;
      stars = st ? "★".repeat(st) : "";
      if (st >= MASTERY_STARS) { cls += " done"; icon = ICONS.done; label = lv.title; }
      else { cls += " done weak"; icon = ICONS.done; label = lv.title + " · 待巩固"; }
    }
    else if (isOpen) {
      cls += " open"; icon = ICONS.play; label = lv.title;
      if (!isDone && curState && !curState.marked) { cls += " cur"; curState.marked = true; }
    }
    else {
      cls += " plock"; icon = ICONS.lock;
      const missing = prereqOf(kd.subject, i).filter((p) => !isMastered(p.subject, p.level));
      label = missing.length ? "需先掌握：" + missing.map((p) => titleOf(p.subject, p.level)).join("、") : "需先掌握上一关 ⭐⭐";
    }
    return '<button type="button" class="' + cls + '"' +
      ' data-subject="' + escapeHtml(kd.subject) + '"' +
      ' data-level="' + i + '"' +
      ' data-locked="' + isLocked + '"' +
      ' data-open="' + isOpen + '">' +
      '<span class="lv-num">第' + i + '关</span>' +
      '<span class="lv-icon">' + icon + '</span>' +
      '<span class="lv-label">' + escapeHtml(label) + '</span>' +
      '<span class="lv-stars">' + stars + '</span>' +
      '</button>';
  }

  function bindLevelTile(btn) {
    btn.addEventListener("click", () => {
      const subject = btn.dataset.subject;
      const level = parseInt(btn.dataset.level, 10);
      if (btn.dataset.locked === "true") { toast("该关卡暂未开放，敬请期待 🔒"); return; }
      if (btn.dataset.open !== "true") { toast("先把前面的关卡练到 2★ 掌握，就能解锁啦～"); return; }
      openLevel(subject, level);
    });
  }

  const PREVIEW_LEVELS = 7;
  function renderMap(targetList) {
    const list = targetList || $("#kingdom-list");
    list.innerHTML = "";
    if (!isPaid && isAllCleared()) renderClearedBanner(list);
    apiData.kingdoms.forEach((kd) => {
      const cleared = save.cleared[kd.subject] || [];
      const allLevels = kd.levels || [];
      const openCount = allLevels.filter((l) => !l.locked && l.reviewed !== false).length;
      const card = document.createElement("div");
      card.className = "kingdom-card";
      card.setAttribute("data-k", kd.subject);
      const kEmoji = kd.emoji || (GUARDIANS[gkey(kd.subject)] || {}).emoji || "🏰";
      card.innerHTML =
        '<div class="k-head">' +
        '<div class="k-emoji">' + kEmoji + '</div>' +
        '<div class="k-info">' +
        '<div class="k-name">' + escapeHtml(kd.kingdom) + '</div>' +
        '<div class="k-desc">' + escapeHtml(kd.desc || "") + '</div>' +
        '</div>' +
        '<div class="k-progress">' + openCount + '/' + allLevels.length + ' 已开放</div>' +
        '</div>' +
        '<div class="lv-grid"></div>';
      const grid = card.querySelector(".lv-grid");
      const curState = { marked: false };
      allLevels.slice(0, PREVIEW_LEVELS).forEach((lv) => {
        grid.insertAdjacentHTML("beforeend", buildLevelTile(kd, lv, cleared, curState));
      });
      if (allLevels.length > PREVIEW_LEVELS) {
        grid.insertAdjacentHTML("beforeend",
          '<button type="button" class="lv-tile more-tile" data-subject="' + escapeHtml(kd.subject) + '">' +
          '<span class="lv-num">关卡</span>' +
          '<span class="lv-icon">➡️</span>' +
          '<span class="lv-label">更多关卡</span>' +
          '<span class="lv-stars"></span>' +
          '</button>');
      }
      list.appendChild(card);
    });
    list.querySelectorAll(".lv-tile:not(.more-tile)").forEach(bindLevelTile);
    list.querySelectorAll(".more-tile").forEach((btn) => {
      btn.addEventListener("click", () => openKingdom(btn.dataset.subject));
    });
  }

  let pendingKingdom = null;
  function openKingdom(subject) {
    pendingKingdom = subject;
    showScreen("kingdom");
  }

  function renderKingdom(subject) {
    const kd = apiData.kingdoms.find((x) => x.subject === subject);
    const screen = $("#screen-kingdom");
    if (!kd) { screen.innerHTML = '<p class="hint">王国不存在</p>'; return; }
    const allLevels = kd.levels || [];
    const cleared = save.cleared[kd.subject] || [];
    const openCount = allLevels.filter((l) => !l.locked && l.reviewed !== false).length;
    const kEmoji = kd.emoji || (GUARDIANS[gkey(kd.subject)] || {}).emoji || "🏰";
    screen.innerHTML =
      '<div class="kdetail-head">' +
      '<button class="btn-ghost" id="kdetail-back" type="button">← 返回地图</button>' +
      '<div class="kdetail-title">' +
      '<span class="kdetail-emoji">' + kEmoji + '</span>' +
      '<div><div class="kdetail-name">' + escapeHtml(kd.kingdom) + '</div>' +
      '<div class="kdetail-desc">' + escapeHtml(kd.desc || "") + '</div></div>' +
      '</div>' +
      '<div class="kdetail-progress">' + openCount + '/' + allLevels.length + ' 已开放</div>' +
      '</div>' +
      '<div class="lv-grid kdetail-grid"></div>';
    const grid = screen.querySelector(".kdetail-grid");
    const curState = { marked: false };
    allLevels.forEach((lv) => {
      grid.insertAdjacentHTML("beforeend", buildLevelTile(kd, lv, cleared, curState));
    });
    screen.querySelector("#kdetail-back").addEventListener("click", () => showScreen("map"));
    grid.querySelectorAll(".lv-tile").forEach(bindLevelTile);
  }

  // ---------------- 关卡 ----------------
  async function openLevel(subject, level) {
    const k = apiData.kingdoms.find((x) => x.subject === subject);
    const lvMeta = k && (k.levels || []).find((l) => l.level === level);
    if (lvMeta && lvMeta.locked) { toast("该关卡暂未开放，敬请期待 🔒"); return; }
    if (lvMeta && lvMeta.reviewed === false) { toast("该关卡待审核，暂未开放 🚧"); return; }
    current = { subject, level, data: null, gen: null, step: 0, maxStep: 0, trialTier: 0, trialCorrect: 0, trialTotal: 0, opening: "", levelWrong: [] };
    Cloud.track("level_enter", { subject, level });   // B6 埋点
    showScreen("level");
    closeDrawers();
    $("#level-title").textContent = `第${level}关 · 加载中…`;
    $("#level-body").innerHTML = '<div class="loading-wrap"><div class="spinner"></div><div class="loading-text">正在加载关卡，马上就好 ⏳</div></div>';
    let meta = { emoji: "", kingdom: "" }, lvObj = null, gen = null, kb = null;
    const fileUrl = "/data/" + (k ? k.file : subject + ".json");
    try { kb = await (await fetch(fileUrl + "?v=" + ASSET_VERSION)).json(); } catch (e) { kb = null; }
    try {
      const [r1, r2] = await Promise.all([
        fetch(`/api/level?subject=${encodeURIComponent(subject)}&level=${level}`),
        fetch("/api/generate", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ subject, level }),
        }),
      ]);
      if (!r1.ok) throw new Error("no api");
      const resp = await r1.json();
      meta = { emoji: resp.emoji, kingdom: resp.kingdom };
      lvObj = resp.level;
      gen = await r2.json();
    } catch (e) {
      if (!kb) { toast("关卡数据加载失败，请返回重试"); showScreen("map"); return; }
      meta = { emoji: kb.emoji, kingdom: kb.kingdom };
      lvObj = kb.levels.find((l) => l.level === level);
      gen = demoVariant(lvObj);
    }
    if (current.subject !== subject || current.level !== level) return; // 旧请求：快速切换关卡时丢弃，避免覆盖新关卡
    current.data = lvObj;
    current.gen = gen;
    current.opening = (kb && kb.opening) || "";
    setLocation(meta.kingdom, `第${level}关 · ${lvObj.title}`);
    // B2 断点续学：本关有进行中的会话且尚未通关 → 直接恢复到原阶段，跳过串场剧情
    const subjEmoji = meta.emoji || (GUARDIANS[gkey(subject)] || {}).emoji || "📘";
    $("#level-title").textContent =
      `${subjEmoji} ${meta.kingdom} · 第${level}关：${lvObj.title}`;
    const sess = getLevelSession(subject, level);
    if (sess && !(save.cleared[subject] || []).includes(level)) {
      Object.assign(current, sess);
      setLocation(kingdomName(subject), titleOf(subject, level));
      renderStep();
      return;
    }
    // 关卡串场剧情（intro）
    const st = (lvObj && lvObj.story) || {};
    let introText = st.intro || `${meta.kingdom} 第${level}关：${lvObj.title}。把学到的本领用上吧！`;
    if (level === 1 && current.opening) introText = current.opening + "\n\n" + introText;
    renderCutscene($("#level-body"), {
      icon: meta.emoji || "📜",
      title: `${meta.kingdom} · 第${level}关`,
      text: introText,
      cta: "开始探索 →",
      onCta: () => { current.step = 0; renderStep(); },
    });
  }

  // ---------------- 串场剧情面板 ----------------
  function renderCutscene(b, opts) {
    const text = escapeHtml(opts.text || "").replace(/\n/g, "<br>");
    b.innerHTML =
      `<div class="cutscene">` +
      `<div class="cutscene-icon">${opts.icon || "📜"}</div>` +
      `<div class="cutscene-title">${escapeHtml(opts.title || "剧情")}</div>` +
      `<div class="cutscene-text">${text}</div>` +
      `<button class="btn-next cutscene-cta" id="cut-cta">${escapeHtml(opts.cta || "继续 →")}</button>` +
      `</div>`;
    const btn = $("#cut-cta");
    if (btn) btn.addEventListener("click", () => { ensureAudio(); playSfx("click"); if (opts.onCta) opts.onCta(); });
  }

  function updateStepBar() {
    // 阶段标签单一来源：state-machine.js 的 PhaseMachine（B2）
    const steps = (window.AdventureState && window.AdventureState.PhaseMachine.STEPS || [
      { label: "① 知识碎片" }, { label: "② 试炼之地" }, { label: "③ 守护兽" }, { label: "④ 通关奖励" }
    ]).map((s, i) => [s.label, i]);
    const bar = $("#step-bar");
    const maxStep = current.maxStep || 0;
    // 已解锁（到达过，含当前）的阶段可点回；未到达（更靠后）的阶段灰显禁用
    // 概念同关卡标签：一旦到达即解锁，返回前面的阶段不会重新锁住后面的阶段
    bar.innerHTML = steps.map(([n, i]) => {
      const isActive = current.step === i;
      const isReached = i <= maxStep;
      const clickable = !isActive && isReached;
      const cls = "step " + (isActive ? "active" : isReached ? "done" : "future") + (clickable ? " clickable" : "");
      return `<span class="${cls}"${clickable ? ` data-step="${i}" role="button" tabindex="0"` : ""}>${n}</span>`;
    }).join("");
    // 绑定点击：跳回已解锁的对应阶段（无需重做前置阶段）
    bar.querySelectorAll(".step[data-step]").forEach((el) => {
      const go = () => {
        const target = parseInt(el.getAttribute("data-step"), 10);
        if (isNaN(target) || target > maxStep) return;
        playSfx("click");
        current.step = target;
        renderStep();
      };
      el.addEventListener("click", go);
      el.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
    });
  }

  function renderStep() {
    current.maxStep = Math.max(current.maxStep || 0, current.step); // 记录已到达的最远阶段，作为「解锁」边界
    updateStepBar();
    saveLevelSession();
    const b = $("#level-body");
    if (current.step === 0) renderFragment(b);
    else if (current.step === 1) { current.trialTier = 0; renderTrial(b); }
    else if (current.step === 2) renderGuardianBattle(b);
    else if (current.step === 3) renderRemediate(b);
    else if (current.step === 4) renderTransfer(b);
  }

  // 兩級結構：單元=章，知識卡=站。每站 = 學知識 → 看該卡視頻 → 做該卡練習。
  // 僅當每張知識卡都自帶 practice 時啟用（見 renderFragment 開頭委派）。
  // 渲染單張知識卡的視頻：本地 mp4/webm/ogg 用 <video>，外鏈（如 B 站）用 <iframe>
  function cardVideoHtml(c) {
    const src = c.video || "";
    const isFile = /\.(mp4|webm|ogg)($|\?)/i.test(src);
    if (isFile) {
      const busted = src + (src.indexOf("?") === -1 ? "?" : "&") + "v=" + ASSET_VERSION;
      return '<div class="kcard-video"><video class="kcard-video-el" src="' + escapeHtml(busted) + '" controls preload="metadata"></video></div>' +
        '<div class="kcard-video-note">本視頻由 AI 根據知識點生成，自托管可離線觀看。</div>';
    }
    return '<div class="kcard-video"><div class="kcard-iframe-wrap">' +
      '<iframe class="kcard-iframe" src="' + escapeHtml(src) + '" scrolling="no" border="0" frameborder="no" framespacing="0" allowfullscreen="true"></iframe>' +
      '</div></div>' +
      '<div class="kcard-video-note">視頻來自 B 站，需聯網觀看。</div>';
  }

  function renderStations(b) {
    const k = current.data.knowledge || {};
    const cards = (k.cards || []).filter((c) => c && (c.title || c.body));
    const total = cards.length;

    // 線性步驟序列：章導入 → 各站[學知識 → (看視頻) → 逐題練習] → 守護獸
    // 單元總視頻已取消（與卡片視頻重複），章導入屏直接承擔情境鉤子。
    // 每一項都單獨一屏顯示，做完才進下一項，不在同一頁面追加。
    const seq = [];
    seq.push({ kind: "intro" });
    cards.forEach((c, ci) => {
      seq.push({ kind: "knowledge", c, ci });
      if (c.video) seq.push({ kind: "video", c, ci });
      (c.practice || []).forEach((q, qi) => seq.push({ kind: "quiz", c, ci, q, qi }));
    });
    let idx = 0;

    function nextBtn(label, onClick) {
      const nx = document.createElement("button");
      nx.className = "btn-next";
      nx.textContent = label;
      nx.addEventListener("click", () => { playSfx("click"); onClick(); });
      return nx;
    }

    function renderGuardian() {
      const gi = GUARDIANS[gkey(current.subject)] || { emoji: "🐲", name: "守护兽" };
      const st = (current.data && current.data.story) || {};
      const preText = st.guardian_pre || (gi.emoji + "『" + gi.name + "』挡住了去路，用你学到的本领击败它！");
      renderCutscene(b, { icon: gi.emoji, title: "⚔️ 守护兽降临", text: preText, cta: "应战！⚔️", onCta: () => { current.step = 2; renderStep(); } });
    }

    function draw() {
      if (idx >= seq.length) { renderGuardian(); return; }
      const st = seq[idx];

      // 章導入
      if (st.kind === "intro") {
        const plot = k.plot ? '<p class="fragment-plot">' + kcRich(k.plot) + "</p>" : "";
        const html = '<div class="fragment-bubble">' +
          '<div class="fragment-emoji">' + escapeHtml(k.emoji || "📖") + "</div>" + plot +
          '<p class="fragment-lead">' + kcRich(k.fragment || "") + "</p>" +
          '<div class="kcards-intro">📚 本關共 ' + total + ' 站，逐屏學知識 → 看視頻 → 做練習：</div>' +
          "</div>";
        b.innerHTML = html;
        b.querySelector(".fragment-bubble").appendChild(
          nextBtn("開始闖關 🚀", () => { idx++; draw(); })
        );
        return;
      }

      const c = st.c;
      const ci = st.ci;

      // ① 學知識（單獨一屏）
      if (st.kind === "knowledge") {
        const html = '<div class="station">' +
          '<div class="station-head">📍 第 ' + (ci + 1) + " / " + total + " 站 · " + escapeHtml(c.title || ("第 " + (ci + 1) + " 節")) + "</div>" +
          '<div class="kcard">' +
            '<div class="kcard-title">' + escapeHtml(c.title || "") + "</div>" +
            '<div class="kcard-body">' + kcRich(c.body) + "</div>" +
            (c.tip ? '<div class="kcard-tip">提示：' + kcRich(c.tip) + "</div>" : "") +
            (c.example ? '<div class="kcard-example"><div class="kcard-example-lab">例子</div><div class="kcard-example-body">' + kcRich(c.example) + "</div></div>" : "") +
          "</div></div>";
        b.innerHTML = html;
        let label;
        if (c.video) label = "看視頻 ▶";
        else if (c.practice && c.practice.length) label = "做練習 ▶";
        else label = (ci + 1 === total) ? "前往守護獸 🐲" : "下一站 ▶";
        b.querySelector(".station").appendChild(nextBtn(label, () => { idx++; draw(); }));
        return;
      }

      // ② 看視頻（單獨一屏）
      if (st.kind === "video") {
        b.innerHTML = '<div class="station">' +
          '<div class="station-head">🎬 第 ' + (ci + 1) + " 站 · 看視頻學習</div>" +
          cardVideoHtml(c) +
          "</div>";
        const label = (c.practice && c.practice.length) ? "做練習 ▶" : ((ci + 1 === total) ? "前往守護獸 🐲" : "下一站 ▶");
        b.querySelector(".station").appendChild(nextBtn(label, () => { idx++; draw(); }));
        return;
      }

      // ③ 逐題練習（每題單獨一屏，不追加）
      const q = st.q;
      const pq = (c.practice || []);
      b.innerHTML = '<div class="station">' +
        '<div class="station-head">🎯 第 ' + (ci + 1) + " 站 · 練習 " + (st.qi + 1) + " / " + pq.length + "</div>" +
        '<div id="station-quiz"></div></div>';
      const box = b.querySelector("#station-quiz");
      const el = renderQuestionCard(q, () => {
        if (st.qi + 1 >= pq.length) { idx++; draw(); }   // 本站最後一題答完 → 進下一項
        else { el.appendChild(nextBtn("下一題 ▶", () => { idx++; draw(); })); }
      }, true);
      box.appendChild(el);
    }

    draw();
  }

  // 講解文字富文本：把 **重點** 標記為高亮（加粗+醒目色），
  // 把換行變成 PPT 式逐行段落。用於「知識碎片」的講解頁。
  function kcRich(text) {
    const lines = String(text || "").split("\n");
    return lines.map((line) => {
      const safe = escapeHtml(line);
      const hl = safe.replace(/\*\*(.+?)\*\*/g, '<span class="kc-key">$1</span>');
      return '<p class="kc-line">' + hl + "</p>";
    }).join("");
  }

  function renderFragment(b) {
    const k = current.data.knowledge || {};
    const cards = (k.cards || []).filter((c) => c && (c.title || c.body));
    // 統一兩級流程：所有科目（含英文）在「知識碎片」只學知識 + 看視頻，
    // 練習集中到「試煉之地」(step 1)，再由試煉之地前往守護獸(step 2)。
    // 即使知識卡自帶 practice，也不在知識碎片內出題，避免與試煉之地混淆、並確保試煉之地必經。
    if (cards.length) { renderLinearKnowledge(b); return; }

    // 無知識卡：舊結構（直接顯示要點）+ Lesson 3 風格詞彙卡 / 句型
    const plot = k.plot ? `<p class="fragment-plot">${escapeHtml(k.plot)}</p>` : "";
    const vocabHtml = (k.vocab && k.vocab.length) ? (
      `<div class="vocab-section"><div class="sub-h">🛒 本课词汇卡 · Vocabulary</div>` +
      `<div class="vocab-grid">` +
      k.vocab.map((v) =>
        `<div class="vocab-card"><div class="vocab-emoji">${escapeHtml(v.emoji || "📘")}</div>` +
        `<div class="vocab-en">${escapeHtml(v.en)}</div>` +
        `<div class="vocab-cn">${escapeHtml(v.cn || "")}</div>` +
        (v.act ? `<div class="vocab-act">${escapeHtml(v.act)}</div>` : "") +
        `</div>`).join("") +
      `</div></div>`
    ) : "";
    const patHtml = (k.patterns && k.patterns.length) ? (
      `<div class="pat-section"><div class="sub-h">💬 重点句型 · Key Patterns</div>` +
      k.patterns.map((p) =>
        `<div class="pat-card"><div class="pat-q">${escapeHtml(p.q)}</div>` +
        `<div class="pat-a">${escapeHtml(p.a)}</div>` +
        (p.ex ? `<div class="pat-ex">${escapeHtml(p.ex)}</div>` : "") +
        `</div>`).join("") +
      `</div>`
    ) : "";
    let html = `<div class="fragment-bubble">` +
      `<div class="fragment-emoji">${escapeHtml(k.emoji || "📖")}</div>` + plot +
      `<p class="fragment-lead">${escapeHtml(k.fragment || "")}</p>` +
      `<div class="points">${(k.points || []).map((p, i) =>
        `<span class="point-chip" style="animation-delay:${i * 0.08}s">${escapeHtml(p)}</span>`).join("")}</div>` +
      vocabHtml + patHtml +
      `<button class="btn-next" id="frag-next">進入試煉之地 ⚔️</button></div>`;
    b.innerHTML = html;
    $("#frag-next").addEventListener("click", () => { playSfx("click"); current.step = 1; renderStep(); });
  }

  // 數/中/常識：知識卡逐屏展示，每張卡可含獨立視頻，看完再進入試煉之地（不單頁展開）
  function renderLinearKnowledge(b) {
    const k = current.data.knowledge || {};
    const cards = (k.cards || []).filter((c) => c && (c.title || c.body));
    const total = cards.length;

    function nextBtn(label, onClick) {
      const nx = document.createElement("button");
      nx.className = "btn-next";
      nx.textContent = label;
      nx.addEventListener("click", () => { playSfx("click"); onClick(); });
      return nx;
    }

    // 線性步驟序列：章導入 → 各卡[學知識 → (看視頻)] → 試煉之地
    // 單元總視頻已取消（與卡片視頻重複），章導入屏直接承擔情境鉤子。
    // 每一項都單獨一屏顯示，做完才進下一項，不在同一頁面追加。
    const seq = [];
    seq.push({ kind: "intro" });
    cards.forEach((c, ci) => {
      seq.push({ kind: "knowledge", c, ci });
      if (c.video) seq.push({ kind: "video", c, ci });
    });
    let idx = 0;

    function draw() {
      if (idx >= seq.length) { current.step = 1; renderStep(); return; }
      const st = seq[idx];

      if (st.kind === "intro") {
        const plot = k.plot ? '<p class="fragment-plot">' + kcRich(k.plot) + "</p>" : "";
        const html = '<div class="fragment-bubble">' +
          '<div class="fragment-emoji">' + escapeHtml(k.emoji || "📖") + "</div>" + plot +
          '<p class="fragment-lead">' + kcRich(k.fragment || "") + "</p>" +
          '<div class="kcards-intro">📚 本關共 ' + total + ' 節知識，逐屏學習：</div>' +
          "</div>";
        b.innerHTML = html;
        b.querySelector(".fragment-bubble").appendChild(
          nextBtn("開始學習 📚", () => { idx++; draw(); })
        );
        return;
      }

      const c = st.c;
      const ci = st.ci;

      if (st.kind === "knowledge") {
        const html = '<div class="station">' +
          '<div class="station-head">📍 第 ' + (ci + 1) + " / " + total + " 節 · " + escapeHtml(c.title || ("第 " + (ci + 1) + " 節")) + "</div>" +
          '<div class="kcard">' +
            '<div class="kcard-title">' + escapeHtml(c.title || "") + "</div>" +
            '<div class="kcard-body">' + kcRich(c.body) + "</div>" +
            (c.tip ? '<div class="kcard-tip">提示：' + kcRich(c.tip) + "</div>" : "") +
            (c.example ? '<div class="kcard-example"><div class="kcard-example-lab">例子</div><div class="kcard-example-body">' + kcRich(c.example) + "</div></div>" : "") +
          "</div></div>";
        b.innerHTML = html;
        const label = c.video ? "看視頻 ▶" : ((ci + 1 === total) ? "進入試煉之地 ⚔️" : "下一節 ▶");
        const last = (ci + 1 === total);
        b.querySelector(".station").appendChild(nextBtn(label, () => {
          if (last) { current.step = 1; renderStep(); } else { idx++; draw(); }
        }));
        return;
      }

      // video
      b.innerHTML = '<div class="station">' +
        '<div class="station-head">🎬 第 ' + (ci + 1) + " 節 · 看視頻學習</div>" +
        cardVideoHtml(c) +
        "</div>";
      const last = (ci + 1 === total);
      b.querySelector(".station").appendChild(nextBtn(last ? "進入試煉之地 ⚔️" : "下一節 ▶", () => {
        if (last) { current.step = 1; renderStep(); } else { idx++; draw(); }
      }));
    }
    draw();
  }

  function renderQuestionCard(q, onAnswered, earnCoins, countStats) {
    const card = document.createElement("div");
    card.className = "q-card";
    const t = document.createElement("div"); t.className = "q-text"; t.textContent = q.q;
    card.appendChild(t);
    if ("speechSynthesis" in window) {
      const tts = document.createElement("button");
      tts.className = "btn-tts"; tts.type = "button"; tts.textContent = "🔊 朗读";
      tts.addEventListener("click", () => speak(q.q));
      card.appendChild(tts);
    }

    let attempts = 0, resEl = null;
    function showRes(text, color) {
      if (resEl) resEl.remove();
      resEl = document.createElement("div");
      resEl.className = "q-result"; resEl.style.color = color;
      resEl.textContent = text;
      card.appendChild(resEl);
    }
    function showExplain() {
      const ex = document.createElement("div");
      ex.className = "explain";
      ex.textContent = "解析：" + (q.explain || "");
      card.appendChild(ex);
    }
    function showEncourage() {
      const enc = document.createElement("div");
      enc.className = "encourage";
      enc.textContent = ENCOURAGE[(Math.random() * ENCOURAGE.length) | 0];
      card.appendChild(enc);
    }
    function pulseShake() {
      card.classList.add("shake");
      setTimeout(() => card.classList.remove("shake"), 420);
    }

    function handleChoice(o, btn) {
      const correct = o === q.answer;
      Cloud.track("answer", { subject: current.subject, level: current.level, tier: current.trialTier, correct });   // B6 埋点
      // 答对
      if (correct) {
        btn.classList.add("right");
        card.querySelectorAll(".opt").forEach((x) => (x.disabled = true));
        card.classList.remove("shake");
        card.classList.add("bounce");
        playSfx("right");
        playPraise();
        showRes("✅ 答对了！", "var(--green)");
        showExplain();
        if (earnCoins) addCoins(TRIAL_COIN, card);
        if (attempts === 0 && countStats !== false) current.trialCorrect++;
        if (countStats !== false) current.trialTotal++;
        onAnswered(true);
        return;
      }
      // 答错
      attempts++;
      btn.classList.add("wrong"); btn.disabled = true;
      if (attempts === 1) {
        // 第一次答错：不给答案，排除错误项 + 提示，允许重答
        pulseShake();
        const hb = document.createElement("div");
        hb.className = "hint-bubble";
        hb.innerHTML = "💡 提示：" + (q.hint
          ? escapeHtml(q.hint)
          : "别急，再读一遍题目，用排除法想想～已经帮你排除了一个错误选项，再试一次吧！");
        card.appendChild(hb);
        card.querySelectorAll(".opt").forEach((x) => { if (x.textContent !== o) x.disabled = false; });
        showEncourage();
      } else {
        // 第二次答错：揭示答案 + 解析，记入错题洞穴
        pulseShake();
        card.querySelectorAll(".opt").forEach((x) => {
          if (x.textContent === q.answer) x.classList.add("right");
          x.disabled = true;
        });
        showRes("❌ 正确答案是 " + q.answer + "，下次加油！", "var(--red)");
        showExplain();
        showEncourage();
        addWrong(q);
        openForgeForWrong(q); // 答错就地滑入熔炉，不脱离主旅程
        current.trialTotal++;
        onAnswered(false);
      }
    }
    saveLevelSession();

    (q.options || []).forEach((o) => {
      const btn = document.createElement("button");
      btn.className = "opt"; btn.textContent = o;
      btn.addEventListener("click", () => handleChoice(o, btn));
      card.appendChild(btn);
    });
    return card;
  }

  // 试炼之地：每场固定题量 + 难度配比（无论题库大小，体验一致）
  const TRIAL_SESSION_SIZE = 8;    // 每场固定题数
  const TRIAL_MIX = { A: 3, B: 3, C: 2 }; // 难度配比：易3 + 中3 + 难2

  // 按难度配比从题库随机抽一组固定题量的小测；某层题不够配额时从其余层补足。
  // 同一场内部不重复；每场（或「再来一组」）重新随机 → 题不同但长度/形状一致。
  function buildTrialSession(gen) {
    const banks = {};
    ["A", "B", "C"].forEach((t) => {
      banks[t] = (gen && gen.trial && gen.trial[t] || []).slice();
      banks[t].forEach((q) => { q.tier = t; });
      for (let i = banks[t].length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        const tmp = banks[t][i]; banks[t][i] = banks[t][j]; banks[t][j] = tmp;
      }
    });
    const session = [];
    ["A", "B", "C"].forEach((t) => {
      const want = TRIAL_MIX[t] || 0, bank = banks[t];
      let got = 0;
      while (got < want && bank.length) { session.push(bank.pop()); got++; }
    });
    // 某层题不够配额时，从其余层剩余题中补足，确保每场题量一致（除非题库本身更少）
    const remain = [];
    ["A", "B", "C"].forEach((t) => banks[t].forEach((q) => remain.push(q)));
    for (let i = remain.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = remain[i]; remain[i] = remain[j]; remain[j] = tmp;
    }
    let r = 0;
    while (session.length < TRIAL_SESSION_SIZE && r < remain.length) session.push(remain[r++]);
    for (let i = session.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = session[i]; session[i] = session[j]; session[j] = tmp;
    }
    return session;
  }

  // 试炼之地：每題單獨一屏（不追加），做完才進下一題；本批結束可繼續挑戰或前往守護獸
  function renderTrial(b) {
    current.trialBody = b;
    // 每场按难度配比抽一组固定题量的小测（题库大小不影响体验）
    current.trialSession = buildTrialSession(current.gen);

    function goGuardian() {
      const gi = GUARDIANS[gkey(current.subject)] || { emoji: "🐲", name: "守护兽" };
      const st = (current.data && current.data.story) || {};
      const preText = st.guardian_pre || `${gi.emoji}『${gi.name}』挡住了去路，用你学到的本领击败它！`;
      renderCutscene(b, { icon: gi.emoji, title: "⚔️ 守护兽降临", text: preText, cta: "应战！⚔️", onCta: () => { current.step = 2; renderStep(); } });
    }

    if (!current.trialSession.length) { goGuardian(); return; }

    function nextBtn(label, onClick) {
      const nx = document.createElement("button");
      nx.className = "btn-next";
      nx.textContent = label;
      nx.addEventListener("click", () => { playSfx("click"); onClick(); });
      return nx;
    }

    // 返回知識碎片：重新逐屏複習本關知識卡（看完可再進試煉之地）
    function backToKnowledgeBtn() {
      const bx = document.createElement("button");
      bx.className = "btn-ghost";
      bx.textContent = "← 复习知识碎片";
      bx.addEventListener("click", () => { playSfx("click"); renderLinearKnowledge(b); });
      return bx;
    }

    let qIdx = 0;                                            // 當前題索引

    function drawIntro() {
      const sc = current.trialSession, tierCnt = { A: 0, B: 0, C: 0 };
      sc.forEach((q) => { if (q && q.tier) tierCnt[q.tier]++; });
      const mixTxt = (tierCnt.A + tierCnt.B + tierCnt.C) === sc.length
        ? `（易${tierCnt.A}·中${tierCnt.B}·难${tierCnt.C}）` : "";
      b.innerHTML = `<div class="tier-h">② 试炼之地 · 闯关练习</div>` +
        `<div class="trial-intro">本场共 <b>${sc.length}</b> 题${mixTxt}，每题单独一屏，练得越多金币越多 🪙</div>`;
      b.appendChild(nextBtn("開始挑戰 ▶", () => { qIdx = 0; drawQ(); }));
      b.appendChild(backToKnowledgeBtn());
    }

    // 每題單獨一屏，答完才進下一題（不追加到同一頁）
    function drawQ() {
      const total = current.trialSession.length;
      b.innerHTML = `<div class="station"><div class="station-head">🎯 練習 ${qIdx + 1} / ${total}</div><div id="trial-q"></div></div>`;
      const box = b.querySelector("#trial-q");
      const el = renderQuestionCard(current.trialSession[qIdx], () => {
        if (qIdx + 1 < total) {
          el.appendChild(nextBtn("下一題 ▶", () => { qIdx++; drawQ(); }));
        } else {
          batchEnd();
        }
      }, true);
      box.appendChild(el);
      b.appendChild(backToKnowledgeBtn());
    }

    // 本场答完：可换一批题重做 / 前往守护兽（无尽模式仅 PRO 可用）
    function batchEnd() {
      b.innerHTML = `<div class="tier-h">🎯 本场练习完成！</div>` +
        `<div class="trial-intro">换个批次题目再练一次，或去挑战守护兽 🐲</div>`;
      const again = document.createElement("button");
      again.className = "btn-primary";
      again.textContent = "🔁 再来一组（换一批题）";
      again.addEventListener("click", () => {
        playSfx("click");
        // 换一批全新随机题，并重置本场计分（星数按最近一组算）
        current.trialSession = buildTrialSession(current.gen);
        current.trialCorrect = 0; current.trialTotal = 0;
        qIdx = 0;
        drawQ();
      });
      b.appendChild(again);
      if (isPaid) {
        const more = document.createElement("button");
        more.className = "btn-primary";
        more.textContent = "🎯 无限挑战（永久·永不重复）";
        more.addEventListener("click", () => { playSfx("click"); renderTrialEndless(b); });
        b.appendChild(more);
      }
      const go = document.createElement("button");
      go.className = "btn-next";
      go.textContent = "前往守护兽挑战 🐲";
      go.addEventListener("click", () => { playSfx("click"); goGuardian(); });
      b.appendChild(go);
      b.appendChild(backToKnowledgeBtn());
    }

    drawIntro();
  }

  // 无限挑战模式：复用本关已校验题库（打乱），答对持续得金币；练得越多积分越多
  function renderTrialEndless(b) {
    const pool = [];
    const refill = () => ["A", "B", "C"].forEach((t) =>
      (current.gen.trial && current.gen.trial[t] || []).forEach((q) => pool.push(q)));
    refill();
    let earned = 0;
    b.innerHTML = "";
    const head = document.createElement("div");
    head.className = "tier-h";
    head.innerHTML = `🎯 无限挑战模式 · <span id="endless-earned">本次已得 ${earned} 🪙</span>`;
    b.appendChild(head);
    const box = document.createElement("div");
    b.appendChild(box);
    if (!isPaid) {
      const tip = document.createElement("div");
      tip.className = "endless-tip";
      tip.innerHTML = "激活 <b>PRO</b> 解锁 AI 实时新题，挑战永不重复 ✨";
      b.appendChild(tip);
    }
    const endBtn = document.createElement("button");
    endBtn.className = "btn-next"; endBtn.textContent = "🏁 结束，去挑战守护兽 🐲";
    endBtn.addEventListener("click", () => {
      playSfx("click");
      const gi = GUARDIANS[gkey(current.subject)] || { emoji: "🐲", name: "守护兽" };
      const st = (current.data && current.data.story) || {};
      const preText = st.guardian_pre || `${gi.emoji}『${gi.name}』挡住了去路，用你学到的本领击败它！`;
      renderCutscene(b, {
        icon: gi.emoji, title: "⚔️ 守护兽降临",
        text: preText, cta: "应战！⚔️",
        onCta: () => { current.step = 2; renderStep(); },
      });
    });
    b.appendChild(endBtn);
    function next() {
      if (!pool.length) refill();
      if (!pool.length) return;
      const q = pool.splice(Math.floor(Math.random() * pool.length), 1)[0];
      box.innerHTML = "";
      const card = renderQuestionCard(q, () => {
        earned += TRIAL_COIN;
        const e = document.getElementById("endless-earned");
        if (e) e.textContent = `本次已得 ${earned} 🪙`;
        setTimeout(next, 550);
      }, true);
      box.appendChild(card);
    }
    next();
  }

  // ---------------- 守护兽战斗：血量 / 回合小游戏 ----------------
  function renderGuardianBattle(b) {
    const g = (current.gen.guardian || {});
    const gi = GUARDIANS[gkey(current.subject)] || { emoji: "🐲", name: "守护兽" };
    const skills = GUARDIAN_SKILLS[gkey(current.subject)] || ["攻击", "重击", "突袭"];
    const ch = apiData.characters.find((c) => c.id === save.character) || { emoji: "🧑" };

    // 战斗弹药：优先用本场试炼抽出的同一组题（练什么打什么，长度一致）；
    // 若未抽到（如直接进守护兽），则按固定题量临时抽一组。
    const pool = (current.trialSession && current.trialSession.slice()) || buildTrialSession(current.gen);
    for (let i = pool.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = pool[i]; pool[i] = pool[j]; pool[j] = tmp;
    }
    const rounds = pool.slice(0, Math.min(BATTLE.MAX_ROUNDS, pool.length));
    let gHP = BATTLE.GUARDIAN_HP, pHp = BATTLE.PLAYER_HP, idx = 0, hits = 0, combo = 0, monCharge = false;

    b.innerHTML =
      `<div class="battle">` +
      `<div class="battle-top">` +
        `<div class="fighter monster" id="b-mon">` +
          `<div class="f-emoji" id="b-mon-emoji">${gi.emoji}</div>` +
          `<div class="f-name">${escapeHtml(gi.name)}</div>` +
          `<div class="hp-bar"><div class="hp-fill mon" id="b-mon-hp"></div></div>` +
          `<div class="hp-num" id="b-mon-num"></div>` +
        `</div>` +
        `<div class="vs">VS</div>` +
        `<div class="fighter player" id="b-pl">` +
          `<div class="f-emoji">${ch.emoji}</div>` +
          `<div class="f-name">你</div>` +
          `<div class="hearts" id="b-hearts"></div>` +
        `</div>` +
      `</div>` +
      `<div class="battle-skill" id="b-skill"></div>` +
      `<div class="battle-combo" id="b-combo"></div>` +
      `<div class="charge-warn hidden" id="b-charge">⚡ 守护兽正在蓄力，下一击将造成重创！</div>` +
      `<div class="battle-round" id="b-round"></div>` +
      `<div id="b-q"></div>` +
      `<div class="battle-log" id="b-log"></div>` +
      `</div>`;

    function paintHP() {
      const m = $("#b-mon-hp"); if (m) m.style.width = Math.max(0, gHP / BATTLE.GUARDIAN_HP * 100) + "%";
      const mn = $("#b-mon-num"); if (mn) mn.textContent = (gHP > 0 ? "❤️ ".repeat(gHP) : "✖").trim();
      const h = $("#b-hearts"); if (h) {
        let s = ""; for (let i = 0; i < BATTLE.PLAYER_HP; i++) s += i < pHp ? "❤️" : "🤍";
        h.innerHTML = s;
      }
    }
    function paintCombo() {
      const c = $("#b-combo"); if (c) c.textContent = combo >= 2 ? ("🔥 连击 x" + combo) : "";
    }
    function paintCharge() {
      const c = $("#b-charge"); if (c) c.classList.toggle("hidden", !monCharge);
    }
    function comboPop(n) {
      const host = b.querySelector(".battle"); if (!host) return;
      const el = document.createElement("div");
      el.className = "combo-pop"; el.textContent = "🔥 连击 x" + n + "!";
      host.appendChild(el); setTimeout(() => el.remove(), 1000);
    }
    function flashSkill(text) {
      const s = $("#b-skill"); if (!s) return;
      s.textContent = text; s.classList.remove("show"); void s.offsetWidth; s.classList.add("show");
    }
    function dmg(target, txt, extraCls) {
      const host = target === "mon" ? $("#b-mon") : $("#b-pl");
      if (!host) return;
      const el = document.createElement("div");
      el.className = "dmg " + target + (extraCls ? " " + extraCls : ""); el.textContent = txt;
      host.appendChild(el);
      setTimeout(() => el.remove(), 1000);
    }
    function bigFlash() {
      const host = b.querySelector(".battle"); if (!host) return;
      host.classList.add("flash-red");
      setTimeout(() => { if (host) host.classList.remove("flash-red"); }, 420);
      b.classList.add("shake-big");
      setTimeout(() => b.classList.remove("shake-big"), 520);
    }
    function endCheck() {
      if (gHP <= 0) return victory();
      if (pHp <= 0) return defeat();
      idx++;
      if (idx >= rounds.length) return (gHP <= pHp) ? victory() : defeat();
      loadRound();
    }
    function loadRound() {
      // 守护兽蓄力大招：上一回合已蓄力则本回合释放（半血以下概率触发）
      if (monCharge) {
        monCharge = false; paintCharge();
        pHp--; hits++;
        flashSkill("⚡ " + gi.name + " 蓄力大招·" + (skills[0] || "重击") + "！！");
        dmg("pl", "-1", "crit"); bigFlash(); playSfx("wrong");
        paintHP();
        const log = $("#b-log"); if (log) log.textContent = "⚡ 守护兽的蓄力大招命中了！稳住，反击！";
        if (pHp <= 0) { defeat(); return; }
      }
      $("#b-round").textContent = `第 ${idx + 1} / ${rounds.length} 回合`;
      paintHP();
      const q = rounds[idx];
      const qb = $("#b-q");
      qb.innerHTML = "";
      const card = document.createElement("div"); card.className = "q-card";
      const t = document.createElement("div"); t.className = "q-text"; t.textContent = q.q;
      card.appendChild(t);
      if ("speechSynthesis" in window) {
        const tts = document.createElement("button");
        tts.className = "btn-tts"; tts.type = "button"; tts.textContent = "🔊 朗读";
        tts.addEventListener("click", () => speak(q.q));
        card.appendChild(tts);
      }
      const onPick = (correct) => {
        qb.querySelectorAll(".opt").forEach((x) => (x.disabled = true));
        if (correct) {
          combo++;
          const crit = combo >= 3;
          const dmgN = crit ? 2 : 1;
          gHP -= dmgN; card.classList.add("bounce"); playSfx(crit ? "win" : "right"); playPraise();
          flashSkill(crit ? "暴击！致命一击！！" : "你的攻击命中！");
          dmg("mon", "-" + dmgN, crit ? "crit" : "");
          if (crit) bigFlash();
          paintHP(); paintCombo();
          if (combo >= 2) comboPop(combo);
          const res = document.createElement("div");
          res.className = "q-result"; res.style.color = "var(--green)";
          res.textContent = crit ? ("💥 暴击！守护兽 -" + dmgN + " ❤️") : "✅ 命中！守护兽 -1 ❤️";
          card.appendChild(res);
        } else {
          combo = 0; paintCombo();
          pHp--; hits++; card.classList.add("shake"); playSfx("wrong");
          const sk = skills[(Math.random() * skills.length) | 0];
          flashSkill(`${gi.name} 使出『${sk}』！`); dmg("pl", "-1"); paintHP();
          // 守护兽半血以下，概率蓄力大招
          if (gHP <= 2 && !monCharge && Math.random() < 0.45) {
            monCharge = true; paintCharge();
            const log = $("#b-log"); if (log) log.textContent = "⚡ 守护兽受到重创，开始积蓄力量……";
          }
          addWrong(q);
          const res = document.createElement("div");
          res.className = "q-result"; res.style.color = "var(--red)";
          res.textContent = "❌ 被「" + sk + "」击中！你 -1 ❤️";
          card.appendChild(res);
          const enc = document.createElement("div");
          enc.className = "encourage"; enc.textContent = ENCOURAGE[(Math.random() * ENCOURAGE.length) | 0];
          card.appendChild(enc);
        }
        const ex = document.createElement("div");
        ex.className = "explain"; ex.textContent = "解析：" + (q.explain || "");
        card.appendChild(ex);
        setTimeout(endCheck, 1100);
      };
      (q.options || []).forEach((o) => {
        const btn = document.createElement("button");
        btn.className = "opt"; btn.textContent = o;
        btn.addEventListener("click", () => onPick(o === q.answer));
        card.appendChild(btn);
      });
      qb.appendChild(card);
    }
    function victory() {
      paintHP();
      current._newCard = unlockCard(current.subject);
      const grade = hits === 0 ? "S" : hits <= 1 ? "A" : "B";
      const gradeText = { S: "完美连击！守护兽毫无还手之力 🌟", A: "很棒！只挨了一下 💪", B: "过关！再多练会更稳 📚" }[grade];
      const rubricItems = g.rubric || [];
      const rubricHtml = rubricItems.length
        ? `<div class="self-check"><b>📝 对照要点，勾选你做到了的：</b>` +
          `<ul class="check-list">` +
          rubricItems.map((r) => `<li><label class="sc-item"><input type="checkbox" class="sc-box"> <span>${escapeHtml(r)}</span></label></li>`).join("") +
          `</ul>` +
          `<div class="self-check-tip" id="sc-tip">✅ 全部勾上，就说明你真正掌握啦！</div>` +
          `</div>`
        : "";
      b.innerHTML =
        `<div class="battle-win">` +
        `<div class="win-emoji">🎉</div>` +
        `<div class="win-title">${gi.emoji} ${escapeHtml(gi.name)} 被击败！</div>` +
        `<div class="grade-badge grade-${grade}">评级 ${grade}</div>` +
        `<p style="text-align:center;color:var(--muted);margin:4px 0 8px">${gradeText}</p>` +
        `<div class="rubric">${rubricHtml}</div>` +
        `<button class="btn-next" id="b-reward">领取通关奖励 🎁</button>` +
        `</div>`;
      playSfx("win"); confetti(40);
      $("#b-reward").addEventListener("click", () => {
        playSfx("click");
        const st = (current.data && current.data.story) || {};
        const postText = st.guardian_post || `${gi.emoji}『${gi.name}』心服口服，把宝藏交给了你！接下来进入『智慧熔炉』，把刚才答错的题炼透。`;
        renderCutscene(b, {
          icon: gi.emoji, title: "🏆 守护兽被击败！",
          text: postText, cta: "进入智慧熔炉 🔥",
          onCta: () => { current.step = 3; renderStep(); },
        });
      });
      b.querySelectorAll(".sc-box").forEach((c) => c.addEventListener("change", updateSelfCheck));
    }
    function defeat() {
      paintHP();
      b.innerHTML =
        `<div class="battle-lose">` +
        `<div class="lose-emoji">💥</div>` +
        `<div class="lose-title">你被 ${escapeHtml(gi.name)} 击倒了……</div>` +
        `<p style="text-align:center;color:var(--muted)">别灰心！复习一下「${escapeHtml(current.data.title)}」再战，一定能赢。</p>` +
        `<div class="btn-row">` +
          `<button class="btn-next" id="b-retry">🔄 再战一次</button>` +
          `<button class="btn-ghost" id="b-give">返回地图</button>` +
        `</div>` +
        `</div>`;
      playSfx("wrong");
      $("#b-retry").addEventListener("click", () => { playSfx("click"); renderGuardianBattle(b); });
      $("#b-give").addEventListener("click", () => showScreen("map"));
    }
    paintHP(); paintCombo(); paintCharge();
    if (!rounds.length) { victory(); return; }
    loadRound();
  }

  function updateStreak() {
    const key = todayKey();
    if (save.lastDay === key) return;
    const y = new Date(); y.setDate(y.getDate() - 1);
    const yk = `${y.getFullYear()}-${y.getMonth() + 1}-${y.getDate()}`;
    save.streak = save.lastDay === yk ? save.streak + 1 : 1;
    save.lastDay = key;
  }

  function donateCardHTML() {
    return (
      `<div class="donate-card">` +
      `<div class="donate-title">💛 友情支持</div>` +
      `<div class="donate-text">如果「三年级冒险岛」帮到了孩子的学习，<br>欢迎请开发者喝杯奶茶 ☕<br>你的支持会让更多免费关卡与功能持续开放！</div>` +
      `<div class="donate-qr-wrap">` +
      `<img class="donate-qr" src="data/donate.png" alt="打赏收款码" ` +
      `onerror="this.style.display='none';this.nextElementSibling.style.display='flex'">` +
      `<div class="donate-qr-ph" style="display:none">` +
      `<span class="ph-corner tl"></span><span class="ph-corner tr"></span><span class="ph-corner bl"></span>` +
      `<div class="ph-text">收款码待配置<br><b>donate.png</b><br><span>将微信/支付宝收款码放到 data/ 目录</span></div>` +
      `</div>` +
      `</div>` +
      `<button class="btn-ghost donate-copy" id="donate-copy" type="button">📋 复制支持链接</button>` +
      `</div>`
    );
  }

  function bindDonateCopy(scope) {
    const cp = (scope || document).querySelector("#donate-copy");
    if (!cp || cp._bound) return;
    cp._bound = true;
    cp.addEventListener("click", () => {
      const link = window.location.origin + window.location.pathname;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(link).then(
          () => toast("支持链接已复制，分享给更多朋友吧 💛"),
          () => toast("复制失败，请手动复制地址栏链接")
        );
      } else { toast("当前环境不支持复制，请手动复制链接"); }
    });
  }

  function renderReward(b) {
    const r = current.data.reward || { coins: 20, title: "冒险者" };
    save.coins += r.coins;
    if (save.titles.indexOf(r.title) === -1) save.titles.push(r.title);
    const key = current.subject;
    save.cleared[key] = save.cleared[key] || [];
    if (save.cleared[key].indexOf(current.level) === -1) save.cleared[key].push(current.level);
    clearLevelSession(key, current.level); // B2 通关后清除进行中会话，下次进入从串场剧情开始
    // 星级（基于试炼答对率）
    const total = current.trialTotal, correct = current.trialCorrect;
    const stars = total === 0 ? 3 : (correct === total ? 3 : (correct >= total * 0.7 ? 2 : 1));
    save.stars[key] = save.stars[key] || {};
    save.stars[key][current.level] = Math.max(save.stars[key][current.level] || 0, stars);
    // 成长：经验与等级
    save.xp += 10 + stars * 5;
    save.level = Math.floor(save.xp / 50) + 1;
    updateStreak();
    save.medals = save.titles.length;
    persist(); updateTopbar();
    Cloud.track("level_clear", { subject: key, level: current.level, stars });   // B6 埋点
    confetti(46); playSfx("win");
    // 解锁反馈：依赖驱动——本次掌握后，哪些关因此解锁
    const _kd = apiData.kingdoms.find((x) => x.subject === key);
    const _mastered = stars >= MASTERY_STARS;
    const _dependent = _kd ? (_kd.levels || []).filter((l) => (l.prereq || []).some((p) => p.subject === key && p.level === current.level)) : [];
    const _newly = _dependent.filter((l) => isUnlocked(key, l.level)).map((l) => l.level);
    let unlockTip;
    if (_newly.length) {
      unlockTip = `<div class="reward-unlock">🔓 掌握达标（${stars}★），已解锁：第 ${_newly.join("、第 ")} 关！</div>`;
    } else if (_mastered) {
      unlockTip = `<div class="reward-unlock">✅ 已掌握（${stars}★）！后续关卡需满足各自前置知识点才能解锁</div>`;
    } else {
      unlockTip = `<div class="reward-unlock weak">⭐ 本次 ${stars} 星，需达 ${MASTERY_STARS}★ 才算掌握，再练到 ${MASTERY_STARS}★ 即可解锁后续关卡</div>`;
    }
    b.innerHTML =
      `<div class="reward-box">` +
      `<div class="reward-emoji">🎉</div>` +
      `<div>恭喜通关！</div>` +
      `<div class="reward-stars">${"⭐".repeat(stars)}</div>` +
      (current._newCard ? guardianCardHTML(gkey(key), true) + `<div class="reward-card-tip">🎴 你收集到了一张守护兽卡片！去「🎴 图鉴」查看全部收藏</div>` : "") +
      `<div class="reward-coins">+${r.coins} 🪙</div>` +
      `<div class="reward-title">获得称号：${escapeHtml(r.title)}</div>` +
      `<div style="font-size:12px;color:var(--muted);margin-top:6px">本次获得经验 +${10 + stars * 5} · 当前 Lv.${save.level}</div>` +
      unlockTip +
      (!isPaid ? donateCardHTML() : "") +
      `<button class="btn-next" id="rew-map">返回地图 →</button>` +
      `</div>`;
    $("#rew-map").addEventListener("click", () => showScreen("map"));
    if (!isPaid) bindDonateCopy(b);
    toast("通关奖励已入账！");
  }

  // ---------------- ④ 智慧熔炉（纠 / remediate）----------------
  // 把本关答错的题集中重练，答对即移出「本关错题」；全部清空即掌握。
  function renderRemediate(b) {
    const wrong = (current.levelWrong || []).slice();
    if (!wrong.length) {
      b.innerHTML =
        `<div class="remediate-box all-master">` +
        `<div class="rem-emoji">🎉</div>` +
        `<div class="rem-title">本关全部做对，无需补救！</div>` +
        `<p class="rem-sub">你的薄弱点已经清零，直接进入「跨岛迁移」挑战吧。</p>` +
        `<button class="btn-next" id="rem-next">前往跨岛迁移 🧭</button>` +
        `</div>`;
      $("#rem-next").addEventListener("click", () => { playSfx("click"); current.step = 4; renderStep(); });
      return;
    }
    let idx = 0;
    function draw() {
      const total = wrong.length;
      b.innerHTML = `<div class="tier-h">④ 智慧熔炉 · 纠偏补漏</div>` +
        `<div class="rem-intro">本关有 <b>${total}</b> 道题需要再练，把薄弱点炼透就掌握啦 🔥</div>`;
      const box = document.createElement("div"); box.id = "rem-q"; b.appendChild(box);
      const el = renderQuestionCard(wrong[idx], (correct) => {
        if (correct) {
          current.levelWrong = (current.levelWrong || []).filter((w) => w.q !== wrong[idx].q);
          // 同步从全局错题（地图「熔炉」）移除，避免重复
          save.wrong = (save.wrong || []).filter((w) =>
            !(w.subject === current.subject && w.level === current.level && w.q === wrong[idx].q));
          persist(); saveLevelSession();
        }
        if (idx + 1 < total) { idx++; draw(); } else { batchEnd(); }
      }, false, false);
      box.appendChild(el);
    }
    function batchEnd() {
      b.innerHTML = `<div class="tier-h">🔥 熔炉炼成！</div>` +
        `<div class="rem-intro">薄弱点已清空，你已经掌握本关重点。</div>`;
      const go = document.createElement("button");
      go.className = "btn-next"; go.textContent = "前往跨岛迁移 🧭";
      go.addEventListener("click", () => { playSfx("click"); current.step = 4; renderStep(); });
      b.appendChild(go);
    }
    draw();
  }

  // ---------------- ⑤ 跨岛迁移（迁 / transfer）----------------
  // 把本课本领用到一个新场景；有 transfer 字段按类型渲染，否则通用兜底（兼容旧关卡）。
  function renderTransfer(b) {
    const t = (current.data && current.data.transfer) || null;
    const host = b;
    function toReward() { playSfx("click"); renderReward(host); }
    if (!t) {
      const pts = (current.data.knowledge && current.data.knowledge.points) || [];
      b.innerHTML =
        `<div class="transfer-box">` +
        `<div class="tier-h">⑤ 跨岛迁移 · 学以致用</div>` +
        `<div class="transfer-intro">太棒了！最后一步：把刚才学到的本领，用到一个新场景里。</div>` +
        `<div class="transfer-task">🧭 迁移挑战：请用本课学到的内容，造 2–3 个句子描述「你周末想去哪里、想做什么」。</div>` +
        (pts.length ? `<div class="transfer-hint">💡 提示：可参考本课要点 —— ${pts.slice(0, 3).map((x) => escapeHtml(x)).join("；")}</div>` : "") +
        `<textarea class="transfer-area" id="transfer-area" placeholder="例如：I want to go to the book shop. I want to buy a comic. ..."></textarea>` +
        `<button class="btn-next" id="tr-go">完成，领取奖励 🎁</button>` +
        `</div>`;
      $("#tr-go").addEventListener("click", toReward);
      return;
    }
    const type = t.type || "writing";
    const rubricHtml = (t.rubric && t.rubric.length) ?
      `<div class="self-check"><b>📝 对照要点，勾选你做到了的：</b>` +
      `<ul class="check-list">` +
      t.rubric.map((r) => `<li><label class="sc-item"><input type="checkbox" class="sc-box"> <span>${escapeHtml(r)}</span></label></li>`).join("") +
      `</ul><div class="self-check-tip" id="sc-tip">✅ 全部勾上，就说明你真正掌握啦！</div></div>` : "";
    b.innerHTML =
      `<div class="transfer-box">` +
      `<div class="tier-h">⑤ 跨岛迁移 · 学以致用</div>` +
      `<div class="transfer-intro">${escapeHtml(t.prompt || "把学到的本领用到一个新场景里。")}</div>` +
      (t.example ? `<div class="transfer-example"><div class="kcard-example-lab">参考示例</div><div class="kcard-example-body">${escapeHtml(t.example).replace(/\n/g, "<br>")}</div></div>` : "") +
      (type === "writing" ? `<textarea class="transfer-area" id="transfer-area" placeholder="在这里写一写吧～"></textarea>` : "") +
      rubricHtml +
      `<button class="btn-next" id="tr-go">完成，领取奖励 🎁</button>` +
      `</div>`;
    $("#tr-go").addEventListener("click", toReward);
    if (rubricHtml) b.querySelectorAll(".sc-box").forEach((c) => c.addEventListener("change", updateSelfCheck));
  }

  function addWrong(q) {
    const item = {
      subject: current.subject, level: current.level,
      q: q.q, options: q.options, answer: q.answer, explain: q.explain,
    };
    const dup = save.wrong.find((w) => w.subject === item.subject && w.level === item.level && w.q === item.q);
    if (!dup) save.wrong.push(item);
    // 同时收集到「本关错题」，供 ④ 智慧熔炉（纠）步骤重练
    if (!current) { persist(); return; }
    current.levelWrong = current.levelWrong || [];
    if (!current.levelWrong.some((w) => w.q === q.q)) {
      current.levelWrong.push({ q: q.q, options: q.options, answer: q.answer, explain: q.explain });
    }
    persist();
  }
  // 击败守护兽首次通关：解锁该科神兽收藏卡，返回是否本次新解锁
  function unlockCard(subject) {
    const key = gkey(subject);
    if (save.cards.indexOf(key) === -1) {
      save.cards.push(key); persist();
      Cloud.addCard(key);                                   // B6 成长卡云端
      Cloud.track("card_unlock", { subject: key, card: key });
      const gi = GUARDIANS[key] || {};
      toast("🎴 解锁守护兽卡片：" + (gi.name || "守护兽") + "！");
      return true;
    }
    return false;
  }

  // ---------------- 错题洞穴 ----------------
  // renderCave 已移除：错题洞穴整页合并进「智慧熔炉」底部浮层（见 renderForgeIndex/forgeFight）

  // fightWrong 已移除：整页洞穴战斗合并进熔炉叠加层（见 forgeFight）

  // ---------------- 排行榜 ----------------
  function renderRank() {
    $("#rank-streak").textContent = save.streak || 0;
    $("#rank-medals").textContent = save.medals || 0;
    let cleared = 0;
    Object.keys(save.cleared).forEach((k) => (cleared += save.cleared[k].length));
    $("#rank-cleared").textContent = cleared;
    let totalStars = 0;
    Object.keys(save.stars).forEach((k) => Object.values(save.stars[k]).forEach((s) => (totalStars += s)));
    const wall = $("#title-wall");
    wall.innerHTML = save.titles.length
      ? save.titles.map((t) => `<span class="title-pill">🎖️ ${escapeHtml(t)}</span>`).join("")
      : '<span class="title-pill">暂无称号</span>';
    const ach = $("#ach-row");
    if (ach) {
      const pills = [];
      if (cleared >= 1) pills.push("🌟 初次通关");
      if (cleared >= 12) pills.push("🗺️ 征服一王国");
      if (cleared >= 48) pills.push("👑 全岛通关");
      if (totalStars >= 48) pills.push("⭐ 全星大师");
      if (save.streak >= 3) pills.push("🔥 三日连胜");
      ach.innerHTML = pills.length ? pills.map((p) => `<span class="ach-pill">${p}</span>`).join("") : "";
    }
  }

  // ---------------- 通用 ----------------
  function updateTopbar() {
    const ch = apiData.characters.find((c) => c.id === save.character);
    $("#stat-char").textContent = ch ? ch.emoji : "🧑";
    $("#bag-char-name").textContent = (ch && ch.name) || "小冒险家";
    $("#stat-coins").textContent = save.coins || 0;
    if ($("#stat-coins-top")) $("#stat-coins-top").textContent = save.coins || 0;
    const lastTitle = save.titles[save.titles.length - 1];
    $("#stat-title").textContent = lastTitle || "新手";
    $("#stat-level").textContent = "Lv." + (save.level || 1);
    $("#stat-streak").textContent = save.streak || 0;
    $("#stat-pro-badge").textContent = isPaid ? "PRO" : "免费版";
  }

  // ---------------- Pro 激活 / 模式状态 ----------------
  function updateProUI() {
    const st = $("#pro-status");
    const btn = $("#btn-activate");
    const cmp = $("#pro-compare");
    const badge = $("#stat-pro-badge");
    if (isPaid) {
      if (st) { st.textContent = "PRO 已激活 · AI 实时出题"; st.classList.add("pro-on"); }
      if (btn) btn.classList.add("hidden");
      if (badge) badge.textContent = "PRO";
      if (cmp) cmp.classList.add("hidden");
    } else {
      if (st) { st.textContent = "免费版 · 已校验题库"; st.classList.remove("pro-on"); }
      if (btn) btn.classList.remove("hidden");
      if (badge) badge.textContent = "免费版";
      // 付费对比卡默认折叠，避免首屏信息过载；用户点「激活 Pro」后展开
      if (cmp) cmp.classList.add("hidden");
    }
  }

  async function tryActivate() {
    const code = prompt("请输入 Pro 激活码：");
    if (!code) return;
    const uid = Cloud.ensureUid();
    try {
      const r = await fetch("/api/activate", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code, uid }),
      });
      const d = await r.json();
      if (d && d.ok) {
        isPaid = true; updateProUI();
        toast("🎉 PRO 已激活，畅享 AI 实时出题！");
        Cloud.track("activate", { paid: true });
        Cloud.pull();   // 拉取该激活码关联的云端进度
        if (!$("#screen-map").classList.contains("hidden")) renderMap();
      } else {
        toast("激活码无效，请检查后重试");
      }
    } catch (e) {
      toast("激活服务暂时连不上，请检查网络后重试");
    }
  }

  function bindActivate() {
    document.querySelectorAll(".btn-activate-pro").forEach((btn) => {
      btn.addEventListener("click", tryActivate);
    });
  }

  // ---------------- 每日登录奖励 ----------------
  function dailyBonus() {
    const key = todayKey();
    if (save.lastBonusDay === key) return;
    const bonus = 15;
    save.coins += bonus;
    save.lastBonusDay = key;
    persist(); updateTopbar();
    setTimeout(() => toast(`🌟 每日登录奖励 +${bonus} 🪙，继续冒险吧！`), 600);
  }

  function openGuide() { $("#guide-modal").classList.remove("hidden"); }
  function updateSelfCheck() {
    const boxes = document.querySelectorAll(".sc-box");
    if (!boxes.length) return;
    const all = Array.from(boxes).every((x) => x.checked);
    const tip = $("#sc-tip");
    if (tip) {
      tip.textContent = all ? "🌟 太棒了，你已掌握本关全部要点！" : "✅ 全部勾上，就说明你真正掌握啦！";
      tip.classList.toggle("all-done", all);
    }
    if (all) confetti(16);
  }
  function copyText(t) {
    return new Promise((res, rej) => {
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(res, rej);
      else rej(new Error("no clipboard"));
    });
  }
  function buildReportText(charName, totalCleared) {
    const lines = [];
    lines.push("三年级冒险岛 · 学习报告");
    lines.push("角色：" + charName + "  等级：Lv." + save.level);
    lines.push("已通关卡：" + totalCleared + "/48  连续天数：" + (save.streak || 0) + "  金币：" + save.coins + "  称号：" + save.titles.length);
    lines.push("");
    lines.push("【各科掌握度】");
    apiData.kingdoms.forEach((kd) => {
      const cleared = save.cleared[kd.subject] || [];
      const st = save.stars[kd.subject] || {};
      let sum = 0, n = 0;
      cleared.forEach((lv) => { if (st[lv]) { sum += st[lv]; n++; } });
      lines.push("- " + kd.kingdom + "：" + cleared.length + "/12 关，平均 ★" + (n ? (sum / n).toFixed(1) : "0"));
    });
    lines.push("");
    lines.push("【薄弱点（错题）】");
    const bySubj = {};
    (save.wrong || []).forEach((w) => { (bySubj[w.subject] = bySubj[w.subject] || []).push(w); });
    const ks = Object.keys(bySubj);
    if (!ks.length) lines.push("- 暂无错题，掌握得很棒！");
    else ks.forEach((s) => { lines.push("- " + kingdomName(s) + "：" + bySubj[s].length + " 道"); });
    lines.push("");
    lines.push("（报告由本地生成，数据仅存于本设备）");
    return lines.join("\n");
  }
  function renderReport() {
    const wrap = $("#report-body");
    const charName = (apiData.characters.find((c) => c.id === save.character) || {}).name || "小冒险家";
    let totalCleared = 0;
    apiData.kingdoms.forEach((kd) => { totalCleared += (save.cleared[kd.subject] || []).length; });
    let subjHtml = "";
    apiData.kingdoms.forEach((kd) => {
      const cleared = save.cleared[kd.subject] || [];
      const st = save.stars[kd.subject] || {};
      let sum = 0, n = 0;
      cleared.forEach((lv) => { if (st[lv]) { sum += st[lv]; n++; } });
      const avg = n ? (sum / n).toFixed(1) : "0";
      const pct = Math.round((cleared.length / 12) * 100);
      subjHtml += '<div class="rep-subj"><span class="rep-emoji">' + kd.emoji + '</span>' +
        '<div class="rep-subj-main"><div class="rep-subj-name">' + escapeHtml(kd.kingdom) + '</div>' +
        '<div class="rep-bar"><i style="width:' + pct + '%"></i></div></div>' +
        '<div class="rep-subj-num">' + cleared.length + '/12 · ⭐' + avg + '</div></div>';
    });
    const bySubj = {};
    (save.wrong || []).forEach((w) => { (bySubj[w.subject] = bySubj[w.subject] || []).push(w); });
    const ks = Object.keys(bySubj);
    const weakHtml = ks.length
      ? ks.map((s) => {
          const items = bySubj[s].slice(0, 5).map((w) => "<li>" + escapeHtml((w.q || "").slice(0, 40)) + "</li>").join("");
          return '<div class="rep-weak"><b>' + escapeHtml(kingdomName(s)) + "</b> · " + bySubj[s].length + " 道<div class=\"rep-weak-list\"><ul>" + items + "</ul></div></div>";
        }).join("")
      : '<div class="empty-tip">🎉 暂无错题，掌握得很棒！</div>';
    wrap.innerHTML =
      '<div class="rep-overview">' +
        '<div class="rep-ov"><span class="rep-ov-num">' + escapeHtml(charName) + '</span><span class="rep-ov-lab">角色</span></div>' +
        '<div class="rep-ov"><span class="rep-ov-num">Lv.' + save.level + '</span><span class="rep-ov-lab">等级</span></div>' +
        '<div class="rep-ov"><span class="rep-ov-num">' + totalCleared + '</span><span class="rep-ov-lab">已通关卡</span></div>' +
        '<div class="rep-ov"><span class="rep-ov-num">' + (save.streak || 0) + '</span><span class="rep-ov-lab">连续天数</span></div>' +
        '<div class="rep-ov"><span class="rep-ov-num">🪙' + save.coins + '</span><span class="rep-ov-lab">金币</span></div>' +
        '<div class="rep-ov"><span class="rep-ov-num">' + save.titles.length + '</span><span class="rep-ov-lab">称号</span></div>' +
      '</div>' +
      '<h3 class="rep-h">📚 各科掌握度</h3>' + subjHtml +
      '<h3 class="rep-h">⚠️ 薄弱点（错题）</h3>' + weakHtml +
      '<div class="rep-export">' +
        '<button class="btn-ghost" id="rep-copy" type="button">📋 复制报告</button>' +
        '<button class="btn-ghost" id="rep-dl" type="button">⬇️ 下载报告</button>' +
      '</div>';
    const txt = () => buildReportText(charName, totalCleared);
    const cp = $("#rep-copy");
    if (cp) cp.addEventListener("click", () => {
      copyText(txt()).then(() => toast("报告已复制，可发给家长 📋"), () => toast("复制失败，请手动选择"));
    });
    const dl = $("#rep-dl");
    if (dl) dl.addEventListener("click", () => {
      const blob = new Blob([txt()], { type: "text/plain;charset=utf-8" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob); a.download = "三年级冒险岛-学习报告.txt"; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      toast("报告已下载 📄");
    });
  }

  // ---------------- 守护兽图鉴 ----------------
  function guardianCardHTML(key, forceUnlocked) {
    const g = GUARDIANS[key] || { emoji: "🐲", name: "守护兽", rarity: "", desc: "" };
    const owned = forceUnlocked || save.cards.indexOf(key) !== -1;
    return (
      `<div class="gc-card ${owned ? "owned" : "locked"}" data-key="${escapeHtml(key)}">` +
        `<div class="gc-shine"></div>` +
        `<div class="gc-rarity">${escapeHtml(g.rarity || "")}</div>` +
        `<div class="gc-emoji">${owned ? g.emoji : "❔"}</div>` +
        `<div class="gc-name">${owned ? escapeHtml(g.name) : "未解锁"}</div>` +
        `<div class="gc-desc">${owned ? escapeHtml(g.desc || "") : "击败该王国守护兽即可解锁这张卡片"}</div>` +
        (owned ? `<div class="gc-stamp">已收藏</div>` : `<div class="gc-lock">🔒</div>`) +
      `</div>`
    );
  }
  function renderCollection(b) {
    const order = Object.keys(GUARDIANS);
    const owned = save.cards.length;
    b.innerHTML =
      `<h2>🎴 守护兽图鉴</h2>` +
      `<p class="hint">击败各王国守护兽即可收集神兽卡片，集齐 4 张成为「神兽大师」！已收集 ${owned}/4</p>` +
      `<div class="gc-grid">` + order.map((k) => guardianCardHTML(k)).join("") + `</div>` +
      (owned >= 4 ? `<div class="rep-ov" style="margin:14px auto 0;max-width:320px"><span class="rep-ov-num">👑 神兽大师</span><span class="rep-ov-lab">已集齐全部守护兽卡片</span></div>` : "") +
      `<button class="btn-ghost" id="gc-back">← 返回地图</button>`;
    $("#gc-back").addEventListener("click", () => showScreen("map"));
  }

  // ---------------- 我的神兽（金币喂养进化） ----------------
  function gainIntimacy(n, msg) {
    const before = save.pet.level;
    save.pet.intimacy += n;
    save.pet.level = Math.floor(save.pet.intimacy / 100) + 1;
    persist(); updateTopbar();
    const host = $("#pet-emoji");
    if (host) { host.classList.remove("pet-bounce"); void host.offsetWidth; host.classList.add("pet-bounce"); }
    if (save.pet.level > before) toast("🌟 神兽进化了！升级为 Lv." + save.pet.level);
    else toast(msg + " +" + n);
    if (!$("#screen-pet").classList.contains("hidden")) renderPet($("#screen-pet"));
  }
  function feedPet() {
    if (save.coins < PET_FEED_COST) { toast("金币不够啦，去试炼之地多挑战几题赚金币吧 🪙"); return; }
    save.coins -= PET_FEED_COST;
    gainIntimacy(PET_FEED_GAIN, "🍖 神兽吃得好开心！亲密度");
  }
  function petPet() {
    gainIntimacy(PET_PET_GAIN, "🤚 神兽蹭了蹭你，亲密度");
  }
  function renderPet(b) {
    const pet = save.pet;
    const st = petStage();
    const need = 100 - (pet.intimacy % 100);
    const pct = pet.intimacy % 100;
    // 进化预告：找到当前形态之后的下一个阶段
    let nextIdx = PET_STAGES.findIndex((s) => s.max >= pet.level) + 1;
    const nx = PET_STAGES[nextIdx];
    const nextHint = nx
      ? `<div class="pet-next">下一形态 <span class="pet-next-emoji">${nx.emoji}</span> ${nx.name}（Lv.${nx.max + 1} 解锁）</div>`
      : `<div class="pet-next pet-next-max">🌟 已达最终形态，守护神龙与你并肩作战！</div>`;
    b.innerHTML =
      `<h2>🐾 我的神兽</h2>` +
      `<p class="hint">用试炼赚来的金币喂养神兽，亲密度越高，它进化得越强大！</p>` +
      `<div class="pet-stage">` +
        `<div class="pet-emoji" id="pet-emoji" role="button" tabindex="0" title="戳一戳它">${st.emoji}</div>` +
        `<div class="pet-name">${escapeHtml(save.petName || "小神兽")}</div>` +
        `<div class="pet-stage-name">${st.name} · Lv.${pet.level}</div>` +
        `<div class="pet-bar"><i style="width:${pct}%"></i></div>` +
        `<div class="pet-bar-lab">亲密度 ${pet.intimacy}（距下一级 +${need}）</div>` +
        nextHint +
      `</div>` +
      `<div class="pet-actions">` +
        `<button class="btn-primary" id="pet-feed">🍖 喂养（-${PET_FEED_COST} 🪙）</button>` +
        `<div class="pet-secondary">` +
          `<button class="btn-ghost" id="pet-pet">🤚 抚摸（+${PET_PET_GAIN}）</button>` +
          `<button class="btn-ghost" id="pet-rename">📝 改名</button>` +
        `</div>` +
      `</div>`;
    const emoji = $("#pet-emoji");
    const bounce = () => { emoji.classList.remove("pet-bounce"); void emoji.offsetWidth; emoji.classList.add("pet-bounce"); };
    emoji.addEventListener("click", bounce);
    emoji.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); bounce(); } });
    $("#pet-feed").addEventListener("click", feedPet);
    $("#pet-pet").addEventListener("click", () => { bounce(); petPet(); });
    $("#pet-rename").addEventListener("click", () => {
      const n = prompt("给神兽起个名字：", save.petName || "小神兽");
      if (n && n.trim()) { save.petName = n.trim().slice(0, 12); persist(); renderPet(b); toast("📝 神兽改名成功！"); }
    });
  }

  // ---------------- 全局骨架：顶栏位置 + 背包面板 + 熔炉叠加层 ----------------
  // 导航中枢唯一为「地图」；关卡内 #step-bar 为唯一进度条（见 updateStepBar）
  function setLocation(kingdom, levelLabel) {
    $("#tb-kingdom").textContent = kingdom || "冒险岛";
    $("#tb-level").textContent = levelLabel || "";
  }
  function updateSkeleton(name) {
    const isStart = name === "start";
    $("#topbar").classList.toggle("hidden", isStart); // 开始页不显示顶栏
    const locFor = {
      map: ["冒险岛", "选择王国"],
      kingdom: ["冒险岛", "选择关卡"],
      pet: ["冒险岛", "我的神兽"],
      collection: ["冒险岛", "守护兽图鉴"],
      rank: ["冒险岛", "排行榜"],
      report: ["冒险岛", "家长报告"]
    };
    if (locFor[name]) setLocation(locFor[name][0], locFor[name][1]);
  }
  function closeDrawers() {
    $("#bag-panel").classList.add("hidden"); // 仅背包面板保留为叠加层
  }
  function openDrawer(which) {
    if (which === "bag") { closeForge(); $("#bag-panel").classList.remove("hidden"); }
  }
  function openForge() {
    $("#forge-mask").classList.remove("hidden");
    $("#forge-sheet").classList.remove("hidden");
    document.body.classList.add("forge-open");
    updateNavActive("forge");
  }
  function closeForge() {
    $("#forge-mask").classList.add("hidden");
    $("#forge-sheet").classList.add("hidden");
    document.body.classList.remove("forge-open");
    const navActiveFor = { start: "map", map: "map", kingdom: "map", level: "map" };
    updateNavActive(navActiveFor[currentScreenName()] || currentScreenName());
  }
  // 熔炉索引：底部叠加层呈现待炼化题（世界语言入口，不脱离主旅程）
  function renderForgeIndex() {
    const body = $("#forge-body");
    if (!save.wrong.length) {
      body.innerHTML = '<div class="empty-tip">熔炉空空如也，没有黑化怪物～保持战绩！' +
        (isPaid ? '' : '<br><span class="cave-pro">想要更多挑战？激活 <b>PRO</b> 解锁 AI 实时新题 🌟</span>') + '</div>';
      return;
    }
    let html = '<p class="forge-hint">🔥 智慧熔炉：把做错的题炼化成「黑块」，就地巩固后再出发。点题目可重练。</p>';
    save.wrong.forEach((w, idx) => {
      html += '<div class="cave-item"><div class="cave-q">' + escapeHtml(w.q) + '</div>' +
        '<div class="cave-meta">' + escapeHtml(kingdomName(w.subject)) + ' · 第' + w.level + '关</div>' +
        '<button class="btn-fight" type="button" data-fight="' + idx + '">⚔️ 炼化</button></div>';
    });
    body.innerHTML = html;
    body.querySelectorAll("[data-fight]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = parseInt(btn.getAttribute("data-fight"), 10);
        forgeFight(save.wrong[idx], idx);
      });
    });
  }
  // 熔炉内单题重练（复用错题战斗，但渲染在底部叠加层）
  function forgeFight(w, idx) {
    const body = $("#forge-body");
    body.innerHTML = "";
    const back = document.createElement("button");
    back.className = "btn-ghost"; back.textContent = "← 返回熔炉";
    back.addEventListener("click", renderForgeIndex);
    body.appendChild(back);
    const card = renderQuestionCard(w, (correct) => {
      if (correct) {
        save.wrong.splice(idx, 1); persist();
        playSfx("right"); playPraise();
        toast("🧹 怪物净化成功！");
        setTimeout(renderForgeIndex, 500);
      }
    });
    body.appendChild(card);
    if (!isPaid) {
      const note = document.createElement("div");
      note.className = "cave-pro-practice";
      note.innerHTML = '<span class="cpp-emoji">🌟</span><div class="cpp-body">' +
        '<div class="cpp-title">想彻底掌握这个知识点？</div>' +
        '<div class="cpp-sub">激活 <b>PRO</b>，AI 会生成 <b>更多同类题</b> 帮你反复巩固。</div></div>' +
        '<button type="button" class="btn-primary btn-activate-pro">🔓 激活 PRO</button>';
      body.appendChild(note);
    }
  }
  // 答错（二次）后就地滑入熔炉，不切断主旅程
  function openForgeForWrong(q) {
    const body = $("#forge-body");
    body.innerHTML =
      '<p class="forge-hint">这道题暂时没完全炼化，黑块记下了～回地图后可在「熔炉」巩固。先继续当前冒险吧！</p>' +
      '<div class="cave-item"><div class="cave-q">' + escapeHtml(q.q) + '</div>' +
      '<div class="cave-meta">' + escapeHtml(kingdomName(current.subject)) + ' · 第' + current.level + '关</div></div>' +
      '<button class="btn-primary" id="forge-continue" type="button">知道了，继续 →</button>';
    const cont = $("#forge-continue");
    if (cont) cont.addEventListener("click", closeForge);
    openForge();
  }

  function updateNavActive(go) {
    document.querySelectorAll("#global-nav .gn-btn").forEach((btn) =>
      btn.classList.toggle("active", btn.dataset.go === go));
  }
  function currentScreenName() {
    for (const s of ["start", "map", "level", "rank", "report", "pet", "collection", "kingdom"]) {
      if (!$("#screen-" + s).classList.contains("hidden")) return s;
    }
    return "map";
  }
  function showScreen(name) {
    closeDrawers(); closeForge();
    ["start", "map", "level", "rank", "report", "pet", "collection", "kingdom"].forEach((s) =>
      $("#screen-" + s).classList.toggle("hidden", s !== name));
    document.body.classList.toggle("has-global-nav", name !== "start");
    $("#global-nav").classList.toggle("hidden", name === "start");
    const navActiveFor = { start: "map", map: "map", kingdom: "map", level: "map" };
    updateNavActive(navActiveFor[name] || name);
    if (name === "map") renderMap();
    if (name === "kingdom") renderKingdom(pendingKingdom);
    if (name === "rank") renderRank();
    if (name === "report") renderReport();
    if (name === "pet") renderPet($("#screen-pet"));
    if (name === "collection") renderCollection($("#screen-collection"));
    updateSkeleton(name);
  }

  async function init() {
    injectBgDeco();
    document.addEventListener("pointerdown", ensureAudio, { once: true });
    apiData = await fetchState();
    Cloud.ensureUid();
    Cloud.pull();   // B6 跨设备续玩：拉取云端进度
    isPaid = !!(apiData && apiData.paid);
    updateProUI();
    renderStart();
    dailyBonus();
    document.querySelectorAll("[data-go]").forEach((b) => {
      b.addEventListener("click", () => {
        closeDrawers();
        const t = b.dataset.go;
        if (t === "forge") { renderForgeIndex(); openForge(); }
        else if (t === "map") { showScreen("map"); }
        else { showScreen(t === "home" ? "start" : t); }
      });
    });
    $("#btn-map").addEventListener("click", () => showScreen("map")); // 地图即家，直接返回
    $("#btn-bag").addEventListener("click", () => openDrawer("bag"));
    $("#btn-streak").addEventListener("click", () => showScreen("rank"));
    $("#bag-close").addEventListener("click", closeDrawers);
    $("#forge-close").addEventListener("click", closeForge);
    $("#forge-mask").addEventListener("click", closeForge);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        const s = $("#forge-sheet");
        if (s && !s.classList.contains("hidden")) closeForge();
      }
    });
    $("#link-guide").addEventListener("click", (e) => { e.preventDefault(); openGuide(); });
    $("#guide-start").addEventListener("click", () => {
      save.seenGuide = true; persist(); $("#guide-modal").classList.add("hidden"); playSfx("click");
    });
    const skip = $("#guide-skip");
    if (skip) skip.addEventListener("click", () => { save.seenGuide = true; persist(); $("#guide-modal").classList.add("hidden"); });
    // 首页「激活 Pro」按钮：第一次点展开对比卡，之后走激活流程
    const homeActivate = $("#btn-activate");
    if (homeActivate) {
      homeActivate.addEventListener("click", () => {
        const cmp = $("#pro-compare");
        if (cmp && cmp.classList.contains("hidden")) { cmp.classList.remove("hidden"); }
        else { tryActivate(); }
      });
    }
    bindActivate();
    if (save.character) updateTopbar();
    const params = new URLSearchParams(location.search);
    const startFrom = params.get("screen") || (location.hash === "#map" ? "map" : "start");
    showScreen(startFrom);
    if (params.get("kingdom")) { pendingKingdom = params.get("kingdom"); showScreen("kingdom"); }
    // 引导不再首屏自动弹出，避免遮挡「选角色→开始」主路径；用户可点 footer「怎么玩」主动查看
    // if (!save.seenGuide) openGuide();
  }

  init();
})();
