<?php
/**
 * 三年级冒险岛 · Hostinger 配置（仅服务端读取）
 *
 * 安全提示：本文件含 API Key 与激活码，已用 .htaccess 禁止浏览器直接访问。
 * 部署后请确保 config.php 不可被公网读取。
 */

// ---------- 云端 LLM（OpenAI 兼容） ----------
// 可改为通义/智谱等任意 OpenAI 兼容接口地址
define('LLM_BASE_URL', 'https://api.openai.com/v1');
// 填入你的 API Key；留空时，即便付费用户也会安全回退到「已校验题库变体」
define('LLM_API_KEY', '');
define('LLM_MODEL', 'gpt-4o-mini');

// ---------- 付费判定：Pro 激活码（MVP 最简实现） ----------
// 把允许的激活码写进此数组。前端输入匹配即视为付费，开启 AI 实时出题。
// 生产环境建议改为数据库/支付回调动态管理，避免激活码被分享。
$GLOBALS['PRO_CODES'] = array(
    'ADVENTURE-PRO-2026',
    // 'YOUR-CODE-2',
);

// 付费才允许走 AI；免费永远只用品库（零风险）
define('AI_FOR_PAID_ONLY', true);

// ---------- 管理后台访问令牌 ----------
// 审核页面 admin.html 需要输入此令牌登录。请改成你自己的强口令后再部署。
define('ADMIN_TOKEN', 'ADVENTURE-ADMIN-2026');
