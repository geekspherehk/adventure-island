/**
 * 状态机与轻量自研 Store（P0 · B2 · 纯原生·无构建）
 * ---------------------------------------------------------------
 * 设计原则（对齐 B1 决策）：不引入任何框架/构建工具/状态库，
 * 全部自研，纯浏览器原生 JS，随 game.js 一同加载即可。
 *
 * 对外暴露 window.AdventureState：
 *   - PhaseMachine：五阶段学习模型（learn/practice/test/remediate/transfer）
 *                    与现有 4 步 UI（碎片/试炼/守护兽/奖励）的映射。
 *   - createStore：极简可观察状态树 + 订阅 + localStorage 持久化，
 *                    作为后续「断点续学 / 零模态 / 多端同步」的单一状态源。
 */
(function (global) {
  'use strict';

  // 五阶段学习模型（A2 护栏、B2 状态层的语义底座）
  var PHASES = ['learn', 'practice', 'test', 'remediate', 'transfer'];

  // 五步法 UI 与五阶段的映射（学→练→测→纠→迁），每一步都成为独立一屏
  var STEPS = [
    { label: '① 知识碎片', phases: ['learn'] },
    { label: '② 试炼之地', phases: ['practice'] },
    { label: '③ 守护兽测验', phases: ['test'] },
    { label: '④ 智慧熔炉', phases: ['remediate'] },
    { label: '⑤ 跨岛迁移', phases: ['transfer'] }
  ];

  function phaseForStep(step) {
    var s = STEPS[step];
    return s ? s.phases : [];
  }

  var PhaseMachine = {
    PHASES: PHASES,
    STEPS: STEPS,
    phaseForStep: phaseForStep,
    // 任意 step 索引是否已完成（step < current）
    isDone: function (idx, current) { return idx < current; },
    isActive: function (idx, current) { return idx === current; }
  };

  // 极简 Store：单一可观察状态树 + 订阅 + 持久化
  // 用法：
  //   var store = AdventureState.createStore({step:0}, 'adventure_island_state_v1');
  //   store.subscribe(function(s){ ... });
  //   store.set({ step: 1 });
  //   store.get().step === 1
  function createStore(initial, persistKey) {
    var state = initial || {};
    var subs = [];
    var loaded = false;

    function load() {
      if (!persistKey || loaded) return state;
      try {
        var raw = global.localStorage && global.localStorage.getItem(persistKey);
        if (raw) state = Object.assign({}, initial, JSON.parse(raw));
      } catch (e) { /* 忽略损坏的存档 */ }
      loaded = true;
      return state;
    }

    function persist() {
      if (!persistKey || !global.localStorage) return;
      try { global.localStorage.setItem(persistKey, JSON.stringify(state)); } catch (e) { /* 配额/隐私模式忽略 */ }
    }

    function get() { return load(); }

    function set(patch) {
      state = Object.assign({}, state, typeof patch === 'function' ? patch(state) : patch);
      persist();
      subs.forEach(function (fn) { try { fn(state); } catch (e) {} });
      return state;
    }

    function subscribe(fn) { if (typeof fn === 'function') subs.push(fn); return function () { subs = subs.filter(function (f) { return f !== fn; }); }; }

    return { get: get, set: set, subscribe: subscribe };
  }

  global.AdventureState = {
    PhaseMachine: PhaseMachine,
    createStore: createStore,
    PHASES: PHASES
  };
})(window);
