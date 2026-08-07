#!/usr/bin/env bash
# 本地后端验证脚本（不依赖回环网络，用 php-cgi 直接驱动 api.php）
set -u
ROOT="C:/Users/xuchx/WorkBuddy/2026-08-04-16-50-22/adventure-island"
PHP="$ROOT/.tools/php"
INI="$PHP/php-dev.ini"
CGI="$PHP/php-cgi.exe"
API="$ROOT/app/static/api.php"
mkdir -p "$ROOT/.phpsession"

call_get () {
  local path="$1"; local qs="${2:-}"; local cookie="${3:-}"; local full="path=$path"
  [ -n "$qs" ] && full="$full&$qs"
  if [ -n "$cookie" ]; then
    REQUEST_METHOD=GET QUERY_STRING="$full" SCRIPT_FILENAME="$API" SCRIPT_NAME="/api.php" REDIRECT_STATUS=1 HTTP_COOKIE="$cookie" "$CGI" -c "$INI" "$API" 2>/dev/null | sed '1,/^$/d'
  else
    REQUEST_METHOD=GET QUERY_STRING="$full" SCRIPT_FILENAME="$API" SCRIPT_NAME="/api.php" REDIRECT_STATUS=1 "$CGI" -c "$INI" "$API" 2>/dev/null | sed '1,/^$/d'
  fi
}
call_post () {
  local path="$1"; local body="$2"; local cookie="${3:-}"; local clen=${#body}
  if [ -n "$cookie" ]; then
    echo -n "$body" | REQUEST_METHOD=POST QUERY_STRING="path=$path" CONTENT_TYPE="application/json" CONTENT_LENGTH="$clen" SCRIPT_FILENAME="$API" SCRIPT_NAME="/api.php" REDIRECT_STATUS=1 HTTP_COOKIE="$cookie" "$CGI" -c "$INI" "$API" 2>/dev/null | sed '1,/^$/d'
  else
    echo -n "$body" | REQUEST_METHOD=POST QUERY_STRING="path=$path" CONTENT_TYPE="application/json" CONTENT_LENGTH="$clen" SCRIPT_FILENAME="$API" SCRIPT_NAME="/api.php" REDIRECT_STATUS=1 "$CGI" -c "$INI" "$API" 2>/dev/null | sed '1,/^$/d'
  fi
}
ok () { echo "   -> $( [ "$1" = "1" ] && echo PASS || echo "FAIL ($2)" )"; }

echo "========== 1) /api/ping =========="
P=$(call_get ping ""); echo "$P"; echo "$P" | grep -q '"ok":true' && ok 1 || ok 0 "no ok:true"

echo "========== 2) /api/state =========="
S=$(call_get state ""); echo "$S" | head -c 400; echo
echo "$S" | grep -q '"subject":"math"' && ok 1 || ok 0 "no math kingdom"
echo "$S" | grep -q '"subject":"english"' && ok 1 || ok 0 "no english kingdom"

echo "========== 3) /api/level math 1 =========="
L=$(call_get level "subject=math&level=1"); echo "$L" | head -c 300; echo
echo "$L" | grep -q '"title"' && ok 1 || ok 0 "no title"

echo "========== 4) /api/generate math (免费/无Key -> free变体) =========="
G=$(call_post generate '{"subject":"math","level":1}'); echo "$G" | head -c 400; echo
echo "$G" | grep -q '"mode":"free"' && ok 1 || ok 0 "mode!=free"

echo "========== 5) /api/generate english (免费) =========="
GE=$(call_post generate '{"subject":"english","level":1}'); echo "$GE" | grep -q '"mode":"free"' && ok 1 || ok 0 "mode!=free"

echo "========== 6) /api/activate 正确码 =========="
A=$(call_post activate '{"code":"ADVENTURE-PRO-2026"}'); echo "$A"
echo "$A" | grep -q '"paid":true' && ok 1 || ok 0 "activate failed"

echo "========== 7) /api/activate 错误码 =========="
AW=$(call_post activate '{"code":"WRONG-CODE"}'); echo "$AW"
echo "$AW" | grep -q '"ok":false' && ok 1 || ok 0 "should fail"

echo "========== 8) 管理员登录 + 审核全链路 =========="
BODY='{"token":"ADVENTURE-ADMIN-2026"}'
LOGIN=$(echo -n "$BODY" | REQUEST_METHOD=POST QUERY_STRING="path=admin_login" CONTENT_TYPE="application/json" CONTENT_LENGTH=${#BODY} SCRIPT_FILENAME="$API" SCRIPT_NAME="/api.php" REDIRECT_STATUS=1 "$CGI" -c "$INI" "$API" 2>/dev/null)
echo "$LOGIN" | sed '1,/^$/d'
SID=$(echo "$LOGIN" | grep -i 'Set-Cookie' | sed -E 's/.*PHPSESSID=([^;]+);.*/\1/')
COOKIE="PHPSESSID=$SID"
echo "   session id: $SID"

ST=$(call_get admin_status "" "$COOKIE"); echo "$ST"
echo "$ST" | grep -q '"pending"' && ok 1 || ok 0 "no pending field"

echo "--- admin_level english 1 (审核前 reviewed 应为 false) ---"
AL=$(call_get admin_level "subject=english&level=1" "$COOKIE"); echo "$AL" | grep -o '"reviewed":[a-z]*' | head -1

echo "--- admin_approve english 1 ---"
AP=$(call_post admin_approve '{"subject":"english","level":1}' "$COOKIE"); echo "$AP"
echo "$AP" | grep -q '"reviewed":true' && ok 1 || ok 0 "approve failed"
echo "   文件核实 english.json reviewed="; grep -o '"reviewed":[a-z ]*' "$ROOT/app/static/data/english.json" | head -1
echo "   文件核实 index.json english 关 reviewed="; grep -o '"reviewed":[a-z ]*' "$ROOT/app/static/data/index.json" | tail -1

echo "--- admin_unapprove english 1 (还原) ---"
UN=$(call_post admin_unapprove '{"subject":"english","level":1}' "$COOKIE"); echo "$UN"
echo "   还原后 english.json reviewed="; grep -o '"reviewed":[a-z ]*' "$ROOT/app/static/data/english.json" | head -1
echo "   还原后 index.json english 关 reviewed="; grep -o '"reviewed":[a-z ]*' "$ROOT/app/static/data/index.json" | tail -1

echo "========== DONE =========="
