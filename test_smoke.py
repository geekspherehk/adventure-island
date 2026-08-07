import json
import urllib.request

BASE = "http://localhost:8000"


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


def post(path, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(BASE + path, data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


print("=== ping ===")
print(get("/api/ping"))

print("=== state ===")
s = get("/api/state")
print("llm=", s["llm"])
print("characters=", [c["name"] for c in s["characters"]])
print("kingdoms=", [(k["kingdom"], len(k["levels"])) for k in s["kingdoms"]])

print("=== level ===")
lv = get("/api/level?subject=math&level=1")
print("title=", lv["level"]["title"])
print("trial A/B/C counts=",
      len(lv["level"]["trial"]["A"]),
      len(lv["level"]["trial"]["B"]),
      len(lv["level"]["trial"]["C"]))
print("guardian prompt=", lv["level"]["guardian"]["prompt"][:24])

print("=== generate (demo) ===")
g = post("/api/generate", {"subject": "math", "level": 1})
print("mode=", g["mode"])
print("A0 options=", g["trial"]["A"][0]["options"])
print("A0 answer preserved=", g["trial"]["A"][0]["answer"] in g["trial"]["A"][0]["options"])
print("guardian prompt=", g["guardian"]["prompt"][:24])

print("ALL OK")
