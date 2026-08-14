<?php
/**
 * 三年级冒险岛 · 文件型轻量存储（B6 云端能力）
 *
 * 设计：纯原生、零依赖、零数据库。所有云端数据落地为 JSON / JSONL 文件，
 * 与现有 data/ 静态 JSON 风格一致，部署到 Hostinger 静态托管无需配置 MySQL。
 *
 * 目录结构（运行时自动创建，已用 store/.htaccess 禁止公网读取）：
 *   store/codes.json           激活码账本（仅存哈希，不存明文）
 *   store/users/<sha256>.json  每用户进度 + 收藏卡
 *   store/events/<date>.jsonl  埋点事件流水（append-only）
 *
 * 说明：文件写入采用「临时文件 + rename」原子替换，规避半写损坏；
 *      低并发 MVP 下足够。若日后上量，可整体替换为 MySQL，接口不变。
 */

if (!defined('CODE_SINGLE_USE')) define('CODE_SINGLE_USE', false);

function store_dir() { return __DIR__ . '/store'; }
function store_path($rel) { return store_dir() . '/' . ltrim($rel, '/'); }

function store_ensure_dir($dir) {
    if (!is_dir($dir)) @mkdir($dir, 0755, true);
}

function store_read_json($file, $default = null) {
    if (!file_exists($file)) return $default;
    $c = @file_get_contents($file);
    if ($c === false) return $default;
    $d = json_decode($c, true);
    return is_array($d) ? $d : $default;
}

function store_write_json($file, $data) {
    store_ensure_dir(dirname($file));
    $tmp = $file . '.' . getmypid() . '.' . mt_rand(1, 999999) . '.tmp';
    $ok = @file_put_contents($tmp, json_encode($data, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES));
    if ($ok === false) return false;
    return @rename($tmp, $file);
}

// 激活码只存哈希，绝不落明文
function code_hash($code) { return hash('sha256', trim($code)); }

// ---------------- 激活码账本 ----------------
function codes_file() { return store_path('codes.json'); }

function ensure_codes() {
    $file = codes_file();
    $data = store_read_json($file, null);
    if (!is_array($data) || !isset($data['codes'])) $data = array('codes' => array());
    $changed = false;
    foreach (($GLOBALS['PRO_CODES'] ?? array()) as $c) {
        $h = code_hash($c);
        if (!isset($data['codes'][$h])) {
            $data['codes'][$h] = array('redeemed' => false, 'redeemed_by' => null, 'redeemed_at' => null);
            $changed = true;
        }
    }
    if ($changed) store_write_json($file, $data);
    return $data;
}

function redeem_code($code, $uid) {
    $code = trim($code);
    if ($code === '') return array('ok' => false, 'error' => '激活码为空');
    ensure_codes();
    $data = store_read_json(codes_file(), array('codes' => array()));
    $h = code_hash($code);
    if (!isset($data['codes'][$h])) return array('ok' => false, 'error' => '激活码无效');
    if (CODE_SINGLE_USE && !empty($data['codes'][$h]['redeemed'])) {
        return array('ok' => false, 'error' => '激活码已被使用');
    }
    $data['codes'][$h]['redeemed'] = true;
    $data['codes'][$h]['redeemed_by'] = $uid;
    $data['codes'][$h]['redeemed_at'] = date('c');
    store_write_json(codes_file(), $data);
    return array('ok' => true, 'code_hash' => $h);
}

// ---------------- 用户记录 ----------------
function user_file($uid) { return store_path('users/' . hash('sha256', $uid) . '.json'); }

function get_user($uid) { return store_read_json(user_file($uid), null); }

function save_user($user) {
    $user['updated'] = date('c');
    return store_write_json(user_file($user['uid']), $user);
}

function default_progress() {
    return array(
        'cleared' => array(), 'stars' => array(), 'cards' => array(),
        'coins' => 0, 'titles' => array(), 'pet' => array('intimacy' => 0, 'level' => 1),
        'level' => 1, 'xp' => 0, 'medals' => 0, 'wrong' => array(), 'streak' => 0,
    );
}

function ensure_user($uid, $code_hash = null) {
    $u = get_user($uid);
    if (!$u) {
        $u = array(
            'uid' => $uid,
            'code_hash' => $code_hash,
            'activated' => $code_hash ? true : false,
            'created' => date('c'),
            'progress' => default_progress(),
            'last_sync' => null,
        );
        save_user($u);
    } else if ($code_hash && empty($u['code_hash'])) {
        $u['code_hash'] = $code_hash;
        $u['activated'] = true;
        save_user($u);
    }
    return $u;
}

// 进度合并：cleared 取并集、stars 取大值、cards/titles/wrong 取并集、数值取大
function merge_progress($local, $server) {
    if (!is_array($server)) return $local;
    $out = $local;
    $sc = $server['cleared'] ?? array();
    foreach ($sc as $subj => $arr) {
        $out['cleared'][$subj] = array_values(array_unique(array_merge($out['cleared'][$subj] ?? array(), $arr ?? array())));
    }
    $ss = $server['stars'] ?? array();
    foreach ($ss as $subj => $m) {
        $out['stars'][$subj] = $out['stars'][$subj] ?? array();
        foreach (($m ?? array()) as $lv => $s) {
            $out['stars'][$subj][$lv] = max($out['stars'][$subj][$lv] ?? 0, $s);
        }
    }
    $out['cards'] = array_values(array_unique(array_merge($out['cards'] ?? array(), $server['cards'] ?? array())));
    $out['titles'] = array_values(array_unique(array_merge($out['titles'] ?? array(), $server['titles'] ?? array())));
    foreach (array('coins', 'level', 'xp', 'medals', 'streak') as $k) {
        $out[$k] = max(intval($out[$k] ?? 0), intval($server[$k] ?? 0));
    }
    $lp = $out['pet'] ?? array(); $sp = $server['pet'] ?? array();
    $out['pet'] = array(
        'intimacy' => max(intval($lp['intimacy'] ?? 0), intval($sp['intimacy'] ?? 0)),
        'level' => max(intval($lp['level'] ?? 1), intval($sp['level'] ?? 1)),
    );
    $seen = array(); $wrong = array();
    foreach (array_merge($out['wrong'] ?? array(), $server['wrong'] ?? array()) as $w) {
        $k = ($w['subject'] ?? '') . '|' . ($w['level'] ?? '') . '|' . ($w['q'] ?? '');
        if (!isset($seen[$k])) { $seen[$k] = 1; $wrong[] = $w; }
    }
    $out['wrong'] = $wrong;
    return $out;
}

// ---------------- 埋点事件流水（append-only JSONL） ----------------
function track_event($event, $props = array(), $uid = null) {
    $dir = store_path('events');
    store_ensure_dir($dir);
    $file = $dir . '/' . date('Y-m-d') . '.jsonl';
    $ip = isset($_SERVER['REMOTE_ADDR']) ? $_SERVER['REMOTE_ADDR'] : '';
    $rec = array(
        'ts' => microtime(true),
        'event' => $event,
        'props' => is_array($props) ? $props : array(),
        'uid' => $uid ? hash('sha256', $uid) : null,
        'ip' => $ip ? hash('sha256', $ip . EVENT_IP_SALT) : null,
    );
    $line = json_encode($rec, JSON_UNESCAPED_UNICODE) . "\n";
    return @file_put_contents($file, $line, FILE_APPEND | LOCK_EX) !== false;
}
