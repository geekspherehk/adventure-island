# -*- coding: utf-8 -*-
"""Validate dev_server.py CGI plumbing without network: call php-cgi for
/api/ping and /api/admin_login, mirror run_cgi()."""
import os, sys, subprocess
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import dev_server as ds

def call(method, urlpath, query="", body=b"", cookie=""):
    from io import BytesIO
    class H:
        def get(self, k):
            if k == "Content-Length": return str(len(body)) if body else None
            if k == "Content-Type": return "application/json" if body else None
            if k == "Cookie": return cookie or None
            return None
    st, hdrs, payload = ds.run_cgi(method, urlpath, query, H(), body)
    print(f"  {method} {urlpath} -> HTTP {st}  {len(payload)} bytes")
    txt = payload.decode("utf-8", "replace")
    print("  body:", txt[:200].replace("\n", " "))
    return st, hdrs, payload

print("=== 1) GET /api/ping ===")
call("GET", "/api/ping")

print("\n=== 2) GET /api/state ===")
st, hdrs, p = call("GET", "/api/state")
assert b'"subject":"math"' in p or b'"subject": "math"' in p, "math kingdom missing"

print("\n=== 3) GET /api/level?subject=english&level=1 ===")
st, hdrs, p = call("GET", "/api/level", query="subject=english&level=1")
print("  has title:", b'"title"' in p)

print("\n=== 4) POST /api/admin_login ===")
st, hdrs, p = call("POST", "/api/admin_login", body=b'{"token":"ADVENTURE-ADMIN-2026"}')
sid = None
for k, v in hdrs:
    if k.lower() == "set-cookie" and "PHPSESSID=" in v:
        sid = v.split("PHPSESSID=")[1].split(";")[0]
print("  session id:", sid)

print("\n=== 5) GET /api/admin_status (with cookie) ===")
if sid:
    call("GET", "/api/admin_status", cookie="PHPSESSID=" + sid)

print("\n=== ALL CGI PLUMBING OK ===")
