# -*- coding: utf-8 -*-
import sys, os, json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import dev_server as ds

class H:
    def get(self, k):
        if k == "Content-Type": return "application/json"
        if k == "Content-Length": return "30"
        return None

st, h, p = ds.run_cgi("GET", "/api/state", "", H(), b"")
d = json.loads(p)
ks = d["kingdoms"]
tot = sum(len(k["levels"]) for k in ks)
lk = sum(1 for k in ks for lv in k["levels"] if lv.get("locked"))
print("kingdoms:", len(ks), "| total levels:", tot, "| locked:", lk, "| open:", tot - lk)
for k in ks:
    op = [lv["level"] for lv in k["levels"] if not lv.get("locked")]
    print("  ", k["emoji"], k["kingdom"], "open=", op, "desc=", k.get("desc", "")[:16])

login_body = b'{"token":"ADVENTURE-ADMIN-2026"}'
class HB:
    def get(self, k):
        if k == "Content-Type": return "application/json"
        if k == "Content-Length": return str(len(login_body))
        return None
st, h, p = ds.run_cgi("POST", "/api/admin_login", "", HB(), login_body)
sid = None
for k, v in h:
    if k.lower() == "set-cookie" and "PHPSESSID=" in v:
        sid = v.split("PHPSESSID=")[1].split(";")[0]

class H2:
    def get(self, k):
        if k == "Cookie": return "PHPSESSID=" + sid if sid else None
        return None

st, h, p = ds.run_cgi("GET", "/api/admin_status", "", H2(), b"")
ad = json.loads(p)
print("admin pending:", ad["pending"], "total:", ad["total"])
print("admin kingdoms:", [(k["kingdom"], [lv["level"] for lv in k["levels"]]) for k in ad["kingdoms"]])
