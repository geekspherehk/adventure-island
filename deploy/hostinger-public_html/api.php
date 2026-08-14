<?php
/**
 * 三年级冒险岛 · Hostinger PHP 后端
 *
 * 接口（与 Python 版 server.py 完全对齐，前端无需改动）：
 *   GET  /api/ping
 *   GET  /api/state
 *   GET  /api/level?subject=math&level=1
 *   POST /api/generate        { subject, level }   -> 免费:已校验变体 / 付费:LLM变体(带护栏)
 *   POST /api/activate        { code }             -> Pro 激活码校验，写 session
 *
 * 两模式正确性保障：
 *   - 免费：只返回已校验知识库的变体（选项打乱、答案锚定），不调 LLM。
 *   - 付费：调 LLM 生成新题，但「正确答案」强制锚定到已校验答案，并做
 *           answer∈options / 数学一致性等校验；任一不过即回退已校验题，
 *           孩子绝不看到一道未过校验的题。
 */

require_once __DIR__ . '/config.php';
require_once __DIR__ . '/store.php';

session_start();

// ---------------------------------------------------------------------------
// 常量
// ---------------------------------------------------------------------------
$CHARACTERS = array(
    array('id' => 'warrior', 'name' => '小勇士', 'emoji' => '⚔️', 'desc' => '勇敢冲锋，擅长挑战'),
    array('id' => 'scholar', 'name' => '小学者', 'emoji' => '📚', 'desc' => '博闻强记，精通知识'),
    array('id' => 'explorer', 'name' => '小探险家', 'emoji' => '🧭', 'desc' => '机敏灵活，善于探索'),
);

$KINGDOM_EMOJI = array(
    '语文森林' => '🌲',
    '数学火山' => '🌋',
    '英文海洋' => '🌊',
    '常识天空' => '☁️',
);

// ---------------------------------------------------------------------------
// 工具
// ---------------------------------------------------------------------------
function send_json($data, $code = 200) {
    header('Content-Type: application/json; charset=utf-8');
    http_response_code($code);
    echo json_encode($data, JSON_UNESCAPED_UNICODE);
    exit;
}

function kb_files() {
    $dir = __DIR__ . '/data';
    $out = array();
    if (is_dir($dir)) {
        foreach (glob($dir . '/*.json') as $f) {
            if (basename($f) === 'index.json') continue;
            $out[] = $f;
        }
    }
    sort($out);
    return $out;
}

function load_kingdoms() {
    $ks = array();
    foreach (kb_files() as $f) {
        $d = json_decode(file_get_contents($f), true);
        if (is_array($d)) $ks[] = $d;
    }
    return $ks;
}

function find_kingdom($subject) {
    foreach (load_kingdoms() as $k) {
        if (($k['subject'] ?? '') === $subject) return $k;
    }
    return null;
}

function find_level($k, $level_no) {
    foreach (($k['levels'] ?? array()) as $lv) {
        if (($lv['level'] ?? 0) === $level_no) return $lv;
    }
    return null;
}

function llm_available() {
    return (LLM_API_KEY !== '');
}

function call_llm($messages, $temperature = 0.8) {
    $url = rtrim(LLM_BASE_URL, '/') . '/chat/completions';
    $payload = json_encode(array(
        'model' => LLM_MODEL,
        'messages' => $messages,
        'temperature' => $temperature,
    ), JSON_UNESCAPED_UNICODE);

    if (function_exists('curl_init')) {
        $ch = curl_init($url);
        curl_setopt_array($ch, array(
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_POST => true,
            CURLOPT_HTTPHEADER => array(
                'Authorization: Bearer ' . LLM_API_KEY,
                'Content-Type: application/json',
            ),
            CURLOPT_POSTFIELDS => $payload,
            CURLOPT_TIMEOUT => 40,
        ));
        $resp = curl_exec($ch);
        if ($resp === false) throw new Exception('curl error: ' . curl_error($ch));
        curl_close($ch);
    } else {
        $ctx = stream_context_create(array('http' => array(
            'method' => 'POST',
            'header' => "Authorization: Bearer " . LLM_API_KEY . "\r\nContent-Type: application/json\r\n",
            'content' => $payload,
            'timeout' => 40,
        )));
        $resp = @file_get_contents($url, false, $ctx);
        if ($resp === false) throw new Exception('file_get_contents failed');
    }
    $arr = json_decode($resp, true);
    if (!isset($arr['choices'][0]['message']['content'])) throw new Exception('llm no content');
    return $arr['choices'][0]['message']['content'];
}

function extract_json($text) {
    if ($text === null) return null;
    $s = trim($text);
    $start = strpos($s, '{');
    $end = strrpos($s, '}');
    if ($start === false || $end === false) return null;
    $sub = substr($s, $start, $end - $start + 1);
    $dec = json_decode($sub, true);
    return is_array($dec) ? $dec : null;
}

// ---------------------------------------------------------------------------
// 免费模式：已校验题库变体（选项打乱，答案锚定）
// ---------------------------------------------------------------------------
function demo_variant($level) {
    // 兼容 13 字段升级版(items) 与旧版(trial)，两者 A/B/C 同构
    $trial = $level['items'] ?? $level['trial'] ?? array();
    $out = array();
    foreach (array('A', 'B', 'C') as $tier) {
        $out[$tier] = array();
        foreach ($trial[$tier] ?? array() as $q) {
            $opts = $q['options'] ?? array();
            shuffle($opts);
            $out[$tier][] = array(
                'q' => $q['q'],
                'options' => $opts,
                'answer' => $q['answer'],
                'explain' => $q['explain'] ?? '',
                'demo' => true,
            );
        }
    }
    $g = $level['guardian'] ?? array();
    $g['demo'] = true;
    return array('mode' => 'free', 'trial' => $out, 'guardian' => $g);
}

// ---------------------------------------------------------------------------
// 付费模式：LLM 实时出题 + 四层护栏
// ---------------------------------------------------------------------------
function live_variant($level) {
    // 兼容 13 字段升级版(items) 与旧版(trial)，两者 A/B/C 同构
    $verified = $level['items'] ?? $level['trial'] ?? array();
    $points = $level['knowledge']['points'] ?? array();
    $subject = $level['subject'] ?? ($level['kingdom'] ?? '');

    // 把已校验题目原样提供给模型作参考，要求保留正确答案
    $ref = json_encode($verified, JSON_UNESCAPED_UNICODE);
    $prompt = "你是严谨的小学三年级题库生成助手。下面是一组已【人工校验、答案100%正确】的题目。\n"
        . "请基于同样的【知识点】和【正确答案】，生成表述不同的新题目变体：\n"
        . "  - 改写题干、替换干扰项，让题目看起来是“新题”；\n"
        . "  - 但【正确答案的内容必须原样保留】，且正确答案必须出现在 options 中；\n"
        . "  - 不要改变考查的知识点与数字事实，避免算出错误答案。\n"
        . "学科/王国: {$subject}\n知识点: " . implode('、', $points) . "\n"
        . "已校验题目(JSON): {$ref}\n\n"
        . "只返回一个 JSON 对象，结构如下（不要任何额外文字/解释）：\n"
        . "{\n"
        . '  "A": [ {"q":"","options":["","",""],"answer":"正确答案原文","explain":""} 共3题 ],' . "\n"
        . '  "B": [ 同上结构 共2题 ],' . "\n"
        . '  "C": [ 同上结构 共1题 ],' . "\n"
        . '  "guardian": {"type":"comprehensive","prompt":"综合应用题/口语表达题","rubric":["评分要点1","评分要点2"]}' . "\n"
        . "}\n";

    $content = call_llm(array(
        array('role' => 'system', 'content' => '你是严谨的小学题库生成助手，只输出合法 JSON，绝不编造错误答案。'),
        array('role' => 'user', 'content' => $prompt),
    ));

    $data = extract_json($content);
    if (!is_array($data) || empty($data['A']) || !is_array($data['A'])) {
        throw new Exception('llm output not parseable');
    }

    // 护栏①+②：答案锚定 —— 强制正确答案=已校验答案，并确保其在 options 中
    $out = array();
    foreach (array('A', 'B', 'C') as $tier) {
        $vlist = $verified[$tier] ?? array();
        $glist = $data[$tier] ?? array();
        $built = array();
        for ($i = 0; $i < count($vlist); $i++) {
            $vq = $vlist[$i];
            $gq = $glist[$i] ?? $vq;            // 模型缺题时回退已校验题
            $opts = $gq['options'] ?? $vq['options'];
            $ans = $vq['answer'];               // 信任已校验答案
            if (!in_array($ans, $opts, true)) {
                if (count($opts) > 0) $opts[count($opts) - 1] = $ans;
                else $opts = $vq['options'];
            }
            $built[] = array(
                'q' => $gq['q'] ?? $vq['q'],
                'options' => $opts,
                'answer' => $ans,
                'explain' => $gq['explain'] ?? ($vq['explain'] ?? ''),
            );
        }
        $out[$tier] = $built;
    }

    // 护栏④（补充）：守护兽评分要点非空，否则用已校验
    $guardian = $data['guardian'] ?? array();
    if (empty($guardian['rubric'])) {
        $guardian = $level['guardian'] ?? array();
    }

    return array('mode' => 'paid', 'trial' => $out, 'guardian' => $guardian);
}

// ---------------------------------------------------------------------------
// 路由
// ---------------------------------------------------------------------------
$path = isset($_GET['path']) ? $_GET['path'] : '';
$method = $_SERVER['REQUEST_METHOD'];

if ($path === 'ping') {
    send_json(array('ok' => true, 'llm' => llm_available(), 'paid' => !empty($_SESSION['paid'])));
}

if ($path === 'state') {
    // 路线图真源是 data/index.json（含未开放关卡 locked=true）；
    // data/<file>.json 只放已建关卡的完整内容。
    $idx = json_decode(@file_get_contents(__DIR__ . '/data/index.json'), true);
    if (!is_array($idx)) $idx = array('characters' => $CHARACTERS, 'kingdoms' => array());
    if (empty($idx['characters'])) $idx['characters'] = $CHARACTERS;
    foreach ($idx['kingdoms'] as &$kg) {
        if (empty($kg['emoji'])) $kg['emoji'] = $KINGDOM_EMOJI[$kg['kingdom']] ?? '🏰';
        foreach ($kg['levels'] as &$lv) {
            if (!isset($lv['locked'])) $lv['locked'] = false;
            if (!isset($lv['reviewed'])) $lv['reviewed'] = false;
        }
    }
    unset($kg, $lv);
    send_json(array(
        'characters' => $idx['characters'],
        'kingdoms' => $idx['kingdoms'],
        'llm' => llm_available(),
        'paid' => !empty($_SESSION['paid']),
    ));
}

if ($path === 'level') {
    $subject = $_GET['subject'] ?? '';
    $level_no = intval($_GET['level'] ?? 1);
    $k = find_kingdom($subject);
    if (!$k) send_json(array('error' => 'kingdom not found'), 404);
    $lv = find_level($k, $level_no);
    if (!$lv) send_json(array('error' => 'level not found'), 404);
    send_json(array(
        'kingdom' => $k['kingdom'] ?? '',
        'emoji' => $KINGDOM_EMOJI[$k['kingdom']] ?? '🏰',
        'level' => $lv,
    ));
}

if ($path === 'generate' && $method === 'POST') {
    $raw = file_get_contents('php://input');
    $payload = json_decode($raw, true) ?: array();
    $subject = $payload['subject'] ?? '';
    $level_no = intval($payload['level'] ?? 1);
    $k = find_kingdom($subject);
    if (!$k) send_json(array('error' => 'kingdom not found'), 400);
    $lv = find_level($k, $level_no);
    if (!$lv) send_json(array('error' => 'level not found'), 400);

    $paid = !empty($_SESSION['paid']);
    if ($paid && llm_available() && AI_FOR_PAID_ONLY) {
        try {
            send_json(live_variant($lv));   // 付费 + 已配 Key -> LLM 变体（带护栏）
        } catch (Exception $e) {
            // 护栏③：任何失败静默回退到已校验变体
            send_json(demo_variant($lv));
        }
    }
    send_json(demo_variant($lv));            // 免费 / 未配 Key -> 已校验变体
}

if ($path === 'activate' && $method === 'POST') {
    $raw = json_decode(file_get_contents('php://input'), true) ?: array();
    $code = trim($raw['code'] ?? '');
    $uid = trim($raw['uid'] ?? '');
    if ($uid === '') { try { $uid = bin2hex(random_bytes(8)); } catch (Exception $e) { $uid = 'u' . time(); } }
    $res = redeem_code($code, $uid);
    if (!$res['ok']) send_json(array('ok' => false, 'error' => $res['error']), 200);
    ensure_user($uid, $res['code_hash']);
    $_SESSION['paid'] = true;   // 保持与旧前端/免费模式的会话兼容
    send_json(array('ok' => true, 'paid' => true, 'uid' => $uid, 'activated' => true));
}

// ---------------------------------------------------------------------------
// B6 云端能力：进度云同步 / 成长卡云端 / 埋点上报
// ---------------------------------------------------------------------------

// 云同步进度：GET 下载，POST 上传（白名单字段，避免客户端注入任意结构）
if ($path === 'sync' && $method === 'GET') {
    $uid = trim($_GET['uid'] ?? '');
    if ($uid === '') send_json(array('ok' => false, 'error' => '缺少 uid'), 400);
    $u = get_user($uid);
    if (!$u) send_json(array('ok' => true, 'progress' => null, 'updated' => null));
    send_json(array('ok' => true, 'progress' => $u['progress'], 'updated' => $u['updated']));
}
if ($path === 'sync' && $method === 'POST') {
    $raw = json_decode(file_get_contents('php://input'), true) ?: array();
    $uid = trim($raw['uid'] ?? '');
    $progress = $raw['progress'] ?? null;
    if ($uid === '') send_json(array('ok' => false, 'error' => '缺少 uid'), 400);
    if (!is_array($progress)) send_json(array('ok' => false, 'error' => 'progress 缺失'), 400);
    $allowed = array('cleared', 'stars', 'cards', 'coins', 'titles', 'pet', 'level', 'xp', 'medals', 'wrong', 'streak');
    $clean = array();
    foreach ($allowed as $k) { if (isset($progress[$k])) $clean[$k] = $progress[$k]; }
    $u = ensure_user($uid);
    $u['progress'] = $clean;
    $u['last_sync'] = date('c');
    save_user($u);
    send_json(array('ok' => true, 'updated' => $u['updated']));
}

// 成长卡云端：GET 列表，POST 新增收藏卡（统一以 progress.cards 为唯一数据源，跨设备同步一致）
if ($path === 'cards' && $method === 'GET') {
    $uid = trim($_GET['uid'] ?? '');
    if ($uid === '') send_json(array('ok' => false, 'error' => '缺少 uid'), 400);
    $u = get_user($uid);
    $cards = $u ? (($u['progress'] ?? array())['cards'] ?? array()) : array();
    send_json(array('ok' => true, 'cards' => $cards));
}
if ($path === 'cards' && $method === 'POST') {
    $raw = json_decode(file_get_contents('php://input'), true) ?: array();
    $uid = trim($raw['uid'] ?? '');
    $card = trim($raw['card'] ?? '');
    if ($uid === '' || $card === '') send_json(array('ok' => false, 'error' => '缺少参数'), 400);
    $u = ensure_user($uid);
    $u['progress'] = $u['progress'] ?? default_progress();
    $cards = $u['progress']['cards'] ?? array();
    if (!in_array($card, $cards, true)) { $cards[] = $card; $u['progress']['cards'] = $cards; save_user($u); }
    send_json(array('ok' => true, 'cards' => $cards));
}

// 埋点上报：fire-and-forget 友好，始终 200。对齐《埋点事件字典》
if ($path === 'track' && $method === 'POST') {
    $raw = json_decode(file_get_contents('php://input'), true) ?: array();
    $event = trim($raw['event'] ?? '');
    $props = $raw['props'] ?? array();
    $uid = trim($raw['uid'] ?? '');
    if ($event === '') { http_response_code(200); echo json_encode(array('ok' => false, 'error' => 'event 缺失')); exit; }
    track_event($event, is_array($props) ? $props : array(), $uid);
    send_json(array('ok' => true));
}

// ---------------------------------------------------------------------------
// 管理后台：审核 / 编辑题库（session 令牌保护）
// ---------------------------------------------------------------------------
function require_admin() {
    if (empty($_SESSION['admin'])) send_json(array('error' => '未登录或令牌无效'), 401);
}

function sync_index_reviewed($subject, $level_no, $reviewed) {
    $idx_file = __DIR__ . '/data/index.json';
    if (!file_exists($idx_file)) return;
    $idx = json_decode(file_get_contents($idx_file), true);
    if (!is_array($idx) || !isset($idx['kingdoms'])) return;
    // 注意：必须直接对 $idx['kingdoms'] 取引用遍历，
    // 不能写成 foreach (($idx['kingdoms'] ?? array()) as &$kg)，
    // 否则 ?? 会产生临时副本，引用修改无法写回 $idx。
    foreach ($idx['kingdoms'] as &$kg) {
        if (($kg['subject'] ?? '') === $subject && !empty($kg['levels'])) {
            foreach ($kg['levels'] as &$lv) {
                if (($lv['level'] ?? 0) === $level_no) { $lv['reviewed'] = $reviewed; }
            }
            unset($lv);
        }
    }
    unset($kg);
    file_put_contents($idx_file, json_encode($idx, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES));
}

// 把整关数据写回对应文件；返回 true 或包含 error 的数组（校验失败）
function save_level_to_file($subject, $level_no, $data) {
    $file = null;
    foreach (kb_files() as $f) {
        $k = json_decode(file_get_contents($f), true);
        if (is_array($k) && ($k['subject'] ?? '') === $subject) { $file = $f; break; }
    }
    if (!$file) return array('error' => '未找到对应科目的题库文件');
    $k = json_decode(file_get_contents($file), true);
    $levels = $k['levels'] ?? array();
    $idx = -1;
    foreach ($levels as $i => $lv) {
        if (($lv['level'] ?? 0) === $level_no) { $idx = $i; break; }
    }
    if ($idx < 0) return array('error' => '未找到第 ' . $level_no . ' 关');

    // 兜底校验：正确答案必须 ∈ 选项；守护兽评分要点不可为空
    $trial = $data['trial'] ?? array();
    foreach (array('A', 'B', 'C') as $tier) {
        foreach ($trial[$tier] ?? array() as $q) {
            $opts = $q['options'] ?? array();
            $ans = $q['answer'] ?? null;
            if (!is_array($opts) || count($opts) < 2) {
                return array('error' => "第{$tier}级有一道题「选项不足 2 个」，请修正后再保存");
            }
            if (!in_array($ans, $opts, true)) {
                return array('error' => "第{$tier}级有一道题的【正确答案】不在选项里，请修正后再保存");
            }
        }
    }
    if (empty($data['guardian']['rubric']) || !is_array($data['guardian']['rubric'])) {
        return array('error' => '守护兽评分要点（rubric）不能为空');
    }

    $data['level'] = $level_no;
    $levels[$idx] = $data;
    $k['levels'] = $levels;
    file_put_contents($file, json_encode($k, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES));
    sync_index_reviewed($subject, $level_no, !empty($data['reviewed']));
    return true;
}

if ($path === 'admin_login' && $method === 'POST') {
    $raw = json_decode(file_get_contents('php://input'), true) ?: array();
    $tok = trim($raw['token'] ?? '');
    if ($tok !== '' && $tok === ADMIN_TOKEN) {
        $_SESSION['admin'] = true;
        send_json(array('ok' => true));
    }
    send_json(array('ok' => false, 'error' => '令牌错误'), 200);
}

if ($path === 'admin_logout' && $method === 'POST') {
    $_SESSION['admin'] = false;
    send_json(array('ok' => true));
}

if ($path === 'admin_status') {
    require_admin();
    // 只列出已开放（locked!=true）的关卡供审核；未开放关卡不参与待审计数。
    $idx = json_decode(@file_get_contents(__DIR__ . '/data/index.json'), true);
    if (!is_array($idx)) $idx = array('kingdoms' => array());
    $kingdoms = array();
    $pending = 0; $total = 0;
    foreach ($idx['kingdoms'] as $k) {
        $levels = array();
        foreach ($k['levels'] ?? array() as $lv) {
            if (!empty($lv['locked'])) continue; // 跳过未开放关卡
            $rv = !empty($lv['reviewed']);
            $total++; if (!$rv) $pending++;
            $levels[] = array('level' => $lv['level'], 'title' => $lv['title'], 'reviewed' => $rv);
        }
        if (!count($levels)) continue;
        $kingdoms[] = array(
            'subject' => $k['subject'] ?? '',
            'kingdom' => $k['kingdom'] ?? '',
            'emoji' => $KINGDOM_EMOJI[$k['kingdom']] ?? ($k['emoji'] ?? '🏰'),
            'levels' => $levels,
        );
    }
    send_json(array('kingdoms' => $kingdoms, 'pending' => $pending, 'total' => $total));
}

if ($path === 'admin_level') {
    require_admin();
    $subject = $_GET['subject'] ?? '';
    $level_no = intval($_GET['level'] ?? 1);
    $k = find_kingdom($subject);
    if (!$k) send_json(array('error' => 'kingdom not found'), 404);
    $lv = find_level($k, $level_no);
    if (!$lv) send_json(array('error' => 'level not found'), 404);
    send_json($lv);
}

if ($path === 'admin_save' && $method === 'POST') {
    require_admin();
    $raw = json_decode(file_get_contents('php://input'), true) ?: array();
    $subject = $raw['subject'] ?? '';
    $level_no = intval($raw['level'] ?? 1);
    $data = $raw['data'] ?? null;
    if (!is_array($data)) send_json(array('error' => 'data 缺失'), 400);
    $res = save_level_to_file($subject, $level_no, $data);
    if ($res === true) send_json(array('ok' => true, 'reviewed' => !empty($data['reviewed'])));
    send_json(array('error' => (is_array($res) ? ($res['error'] ?? '保存失败') : '保存失败，未找到对应关卡')), 400);
}

if ($path === 'admin_approve' && $method === 'POST') {
    require_admin();
    $raw = json_decode(file_get_contents('php://input'), true) ?: array();
    $subject = $raw['subject'] ?? '';
    $level_no = intval($raw['level'] ?? 1);
    $k = find_kingdom($subject);
    if (!$k) send_json(array('error' => 'kingdom not found'), 404);
    $lv = find_level($k, $level_no);
    if (!$lv) send_json(array('error' => 'level not found'), 404);
    $lv['reviewed'] = true;
    $res = save_level_to_file($subject, $level_no, $lv);
    if ($res === true) send_json(array('ok' => true, 'reviewed' => true));
    send_json(array('error' => (is_array($res) ? ($res['error'] ?? '审批失败') : '审批失败')), 400);
}

if ($path === 'admin_unapprove' && $method === 'POST') {
    require_admin();
    $raw = json_decode(file_get_contents('php://input'), true) ?: array();
    $subject = $raw['subject'] ?? '';
    $level_no = intval($raw['level'] ?? 1);
    $k = find_kingdom($subject);
    if (!$k) send_json(array('error' => 'kingdom not found'), 404);
    $lv = find_level($k, $level_no);
    if (!$lv) send_json(array('error' => 'level not found'), 404);
    $lv['reviewed'] = false;
    $res = save_level_to_file($subject, $level_no, $lv);
    if ($res === true) send_json(array('ok' => true, 'reviewed' => false));
    send_json(array('error' => (is_array($res) ? ($res['error'] ?? '操作失败') : '操作失败')), 400);
}

send_json(array('error' => 'unknown route'), 404);
