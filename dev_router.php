<?php
/**
 * 本地开发路由（仅 php -S 内置服务器使用；生产环境用 Hostinger 的 .htaccess）
 *
 * 用法：
 *   php -S localhost:8000 -c .tools/php/php-dev.ini -t app/static dev_router.php
 *
 * 作用：把前端调用的 /api/* 转发给 api.php?path=*（模拟 Apache RewriteRule），
 *      并为沙箱/本地配置一个可写的 session 目录（管理员登录、Pro 激活依赖 session）。
 */

$uri = urldecode($_SERVER['REQUEST_URI'] ?? '/');

if (strpos($uri, '/api/') === 0) {
    $parts = parse_url($uri);
    $path = isset($parts['path']) ? trim($parts['path'], '/') : '';
    $path = substr($path, strlen('api/')); // 去掉 "api/" 前缀 -> "state"

    $_GET = array();
    parse_str($parts['query'] ?? '', $_GET);
    $_GET['path'] = $path;

    $sp = __DIR__ . '/.phpsession';
    if (!is_dir($sp)) mkdir($sp, 0777, true);
    ini_set('session.save_path', $sp);

    require __DIR__ . '/app/static/api.php';
    return true;
}

// 非 /api 请求：交给内置服务器返回静态文件（index.html / game.js / data/*.json 等）
return false;
