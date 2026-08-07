# -*- coding: utf-8 -*-
"""Directly reset english level 1 reviewed=false in english.json and index.json.
Reliable one-off data fix (bypasses session-dependent admin API)."""
import json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

def dump(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=4)
        f.write("\n")

# english.json: levels[].reviewed
ep = os.path.join(ROOT, "app", "static", "data", "english.json")
d = json.load(open(ep, encoding="utf-8"))
changed = False
for lv in d.get("levels", []):
    if lv.get("level") == 1 and lv.get("reviewed") is not False:
        lv["reviewed"] = False
        changed = True
        print("english.json: set level 1 reviewed=false")
dump(ep, d)

# index.json: kingdoms[].levels[].reviewed for english
ip = os.path.join(ROOT, "app", "static", "data", "index.json")
ix = json.load(open(ip, encoding="utf-8"))
for kg in ix.get("kingdoms", []):
    if kg.get("subject") == "english":
        for lv in kg.get("levels", []):
            if lv.get("level") == 1:
                lv["reviewed"] = False
                print("index.json: set english level 1 reviewed=false")
dump(ip, ix)

print("done. verifying:")
d2 = json.load(open(ep, encoding="utf-8"))
print("  english.json level1 reviewed =", [lv.get("reviewed") for lv in d2["levels"] if lv.get("level")==1])
ix2 = json.load(open(ip, encoding="utf-8"))
for kg in ix2["kingdoms"]:
    if kg.get("subject")=="english":
        print("  index.json english level1 reviewed =", [lv.get("reviewed") for lv in kg["levels"] if lv.get("level")==1])
