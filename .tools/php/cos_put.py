# -*- coding: utf-8 -*-
"""COS PUT uploader via curl subprocess (avoids urllib header quirks).
Usage: python cos_put.py <creds_json_file> <local_file_path>
creds_json_file = verbatim JSON from tdrive.file_upload (keys: domain, path, headers)."""
import sys, json, subprocess

if len(sys.argv) < 3:
    print("usage: cos_put.py <creds_json_file> <local_file_path>"); sys.exit(2)

creds_file = sys.argv[1]
local = sys.argv[2]
with open(creds_file, "r", encoding="utf-8") as f:
    creds = json.load(f)

url = "https://" + creds["domain"] + creds["path"]
headers = creds.get("headers", {}) or {}

cmd = ["curl", "-sSL", "-X", "PUT"]
# signed headers first (must match q-header-list), then the rest
order = ["Authorization", "Cache-Control", "Content-Type", "x-cos-acl",
         "x-cos-security-token", "x-cos-storage-class"]
for k in order:
    if k in headers:
        cmd += ["-H", k + ": " + str(headers[k])]
cmd += ["-T", local, "-o", "-", "-w", "\nHTTP:%{http_code} SIZE_UP:%{size_upload}", url]

r = subprocess.run(cmd, capture_output=True, timeout=120)
out = r.stdout.decode("utf-8", "replace")
err = r.stderr.decode("utf-8", "replace")
print("curl_exit:", r.returncode)
print(out[:600])
if err.strip():
    print("stderr:", err[:300])
