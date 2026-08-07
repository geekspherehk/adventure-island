#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""三年级冒险岛 - 零依赖后端服务

职责:
  1. 托管前端静态文件 (app/static)
  2. 提供知识库读取接口 (/api/state, /api/level)
  3. 动态出题接口 (/api/generate):
       - 配置了 OPENAI_API_KEY 时, 调用云端多模态/对话 LLM 实时生成变体题
       - 未配置时自动进入「演示模式」, 基于本地知识库做选项打乱等确定性变体

依赖: 仅 Python 3.8+ 标准库, 无需 pip install。
运行: python server.py   (端口可用 PORT 环境变量覆盖, 默认 8000)
"""
import os
import json
import random
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KB_DIR = os.path.join(BASE_DIR, "..", "knowledge_base")
STATIC_DIR = os.path.join(BASE_DIR, "static")

CHARACTERS = [
    {"id": "warrior", "name": "小勇士", "emoji": "⚔️", "desc": "勇敢冲锋，擅长挑战"},
    {"id": "scholar", "name": "小学者", "emoji": "📚", "desc": "博闻强记，精通知识"},
    {"id": "explorer", "name": "小探险家", "emoji": "🧭", "desc": "机敏灵活，善于探索"},
]

KINGDOM_EMOJI = {
    "语文森林": "🌲",
    "数学火山": "🌋",
    "英文海洋": "🌊",
    "常识天空": "☁️",
}


def load_kingdoms():
    kingdoms = []
    if not os.path.isdir(KB_DIR):
        return kingdoms
    for fn in sorted(os.listdir(KB_DIR)):
        if fn.endswith(".json"):
            try:
                with open(os.path.join(KB_DIR, fn), "r", encoding="utf-8") as f:
                    data = json.load(f)
                kingdoms.append(data)
            except Exception as e:  # noqa: BLE001
                print("[warn] 加载知识库失败:", fn, e)
    return kingdoms


KINGDOMS = load_kingdoms()


# ---------------------------------------------------------------------------
# 云端 LLM 调用 (OpenAI 兼容)
# ---------------------------------------------------------------------------
def _llm_available():
    return bool(os.environ.get("OPENAI_API_KEY"))


def _call_llm(messages, temperature=0.8):
    """调用 OpenAI 兼容的 chat/completions, 返回 content 字符串。失败抛异常。"""
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    key = os.environ.get("OPENAI_API_KEY")
    url = base + "/chat/completions"
    payload = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=40) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return body["choices"][0]["message"]["content"]


def _extract_json(text):
    """从模型返回中尽量稳健地提取 JSON 对象。"""
    if text is None:
        return None
    s = text.strip()
    start = s.find("{")
    end = s.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(s[start:end + 1])
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------------------
# 演示模式: 基于知识库的确定性变体 (选项打乱)
# ---------------------------------------------------------------------------
def _shuffle_question(q):
    opts = list(q.get("options", []))
    random.shuffle(opts)
    return {
        "q": q.get("q"),
        "options": opts,
        "answer": q.get("answer"),
        "explain": q.get("explain", ""),
        "demo": True,
    }


def _demo_variant(level):
    trial = level.get("trial", {})
    out = {}
    for tier in ("A", "B", "C"):
        out[tier] = [_shuffle_question(q) for q in trial.get(tier, [])]
    guardian = level.get("guardian", {})
    guardian = dict(guardian)
    guardian["demo"] = True
    return {"mode": "demo", "trial": out, "guardian": guardian}


# ---------------------------------------------------------------------------
# 实时模式: 调用 LLM 生成新题
# ---------------------------------------------------------------------------
def _live_variant(level):
    points = level.get("knowledge", {}).get("points", [])
    subject = level.get("subject") or level.get("kingdom")
    prompt = (
        "你是小学三年级题库生成器。基于以下知识点，生成一套新的闯关题目，"
        "严格符合三年级认知水平，答案必须正确。\n"
        f"学科/王国: {subject}\n知识点: {', '.join(points)}\n\n"
        "请只返回一个 JSON 对象，结构如下（不要任何额外文字/解释）：\n"
        "{\n"
        '  "A": [ {"q":"","options":["","",""],"answer":"正确选项原文","explain":""} 共3题 ],\n'
        '  "B": [ 同上结构 共2题 ],\n'
        '  "C": [ 同上结构 共1题 ],\n'
        '  "guardian": {"type":"comprehensive","prompt":"综合应用题/口语表达题","rubric":["评分要点1","评分要点2"]}\n'
        "}"
    )
    content = _call_llm([
        {"role": "system", "content": "你是严谨的小学题库生成助手，只输出合法 JSON。"},
        {"role": "user", "content": prompt},
    ])
    data = _extract_json(content)
    if not data or "A" not in data:
        raise ValueError("LLM 返回无法解析为题库 JSON")
    return {"mode": "live", "trial": data.get("trial", data), "guardian": data.get("guardian", {})}


# ---------------------------------------------------------------------------
# HTTP 处理
# ---------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path):
        ext = os.path.splitext(path)[1].lower()
        ctype = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".json": "application/json; charset=utf-8",
            ".svg": "image/svg+xml",
            ".png": "image/png",
            ".ico": "image/x-icon",
        }.get(ext, "application/octet-stream")
        try:
            with open(path, "rb") as f:
                data = f.read()
        except FileNotFoundError:
            self._send(404, {"error": "not found"})
            return
        self._send(200, data, ctype)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path
        if route in ("/", "/index.html"):
            self._send_file(os.path.join(STATIC_DIR, "index.html"))
            return
        if route.startswith("/static/"):
            self._send_file(os.path.join(STATIC_DIR, route[len("/static/"):]))
            return
        if route == "/api/ping":
            self._send(200, {"ok": True, "llm": _llm_available()})
            return
        if route == "/api/state":
            kingdoms = []
            for k in KINGDOMS:
                levels = [
                    {
                        "level": lv.get("level"),
                        "title": lv.get("title"),
                        "reviewed": lv.get("reviewed", False),
                    }
                    for lv in k.get("levels", [])
                ]
                kingdoms.append({
                    "subject": k.get("subject"),
                    "kingdom": k.get("kingdom"),
                    "emoji": KINGDOM_EMOJI.get(k.get("kingdom"), "🏰"),
                    "levels": levels,
                })
            self._send(200, {"characters": CHARACTERS, "kingdoms": kingdoms,
                             "llm": _llm_available()})
            return
        if route == "/api/level":
            qs = urllib.parse.parse_qs(parsed.query)
            subject = qs.get("subject", [None])[0]
            level_no = int(qs.get("level", ["1"])[0])
            k = next((x for x in KINGDOMS if x.get("subject") == subject), None)
            if not k:
                self._send(404, {"error": "kingdom not found"})
                return
            lv = next((x for x in k.get("levels", []) if x.get("level") == level_no), None)
            if not lv:
                self._send(404, {"error": "level not found"})
                return
            self._send(200, {"kingdom": k.get("kingdom"),
                             "emoji": KINGDOM_EMOJI.get(k.get("kingdom"), "🏰"),
                             "level": lv})
            return
        self._send(404, {"error": "unknown route"})

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/api/generate":
            self._send(404, {"error": "unknown route"})
            return
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            payload = {}
        subject = payload.get("subject")
        level_no = int(payload.get("level", 1))
        k = next((x for x in KINGDOMS if x.get("subject") == subject), None)
        if not k:
            self._send(400, {"error": "kingdom not found"})
            return
        lv = next((x for x in k.get("levels", []) if x.get("level") == level_no), None)
        if not lv:
            self._send(400, {"error": "level not found"})
            return
        if _llm_available():
            try:
                variant = _live_variant(lv)
                self._send(200, variant)
                return
            except Exception as e:  # noqa: BLE001
                print("[warn] 实时出题失败, 回退演示模式:", e)
        self._send(200, _demo_variant(lv))

    def log_message(self, fmt, *args):  # 安静日志
        pass


def main():
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    mode = "实时(云端LLM)" if _llm_available() else "演示模式(本地知识库)"
    print(f"三年级冒险岛 已启动 [{mode}]  http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
