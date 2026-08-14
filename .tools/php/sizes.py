# -*- coding: utf-8 -*-
import os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
files = [
 ("deploy/hostinger-public_html", ".htaccess"),
 ("deploy/hostinger-public_html", "admin.html"),
 ("deploy/hostinger-public_html", "api.php"),
 ("deploy/hostinger-public_html", "config.php"),
 ("deploy/hostinger-public_html", "game.js"),
 ("deploy/hostinger-public_html", "index.html"),
 ("deploy/hostinger-public_html", "style.css"),
 ("deploy/hostinger-public_html/data", "english.json"),
 ("deploy/hostinger-public_html/data", "index.json"),
 ("deploy/hostinger-public_html/data", "math_volcano.json"),
 ("deploy", "部署说明.md"),
 ("app/static", ".htaccess"),
 ("app/static", "admin.html"),
 ("app/static", "api.php"),
 ("app/static", "config.php"),
 ("app/static", "game.js"),
 ("app/static", "index.html"),
 ("app/static", "style.css"),
 ("app/static/data", "english.json"),
 ("app/static/data", "index.json"),
 ("app/static/data", "math_volcano.json"),
 ("", "dev_server.py"),
 ("", "dev_router.php"),
 ("", "start-dev.bat"),
 ("", "start-local.bat"),
 ("", "start-static.bat"),
 ("", "README.md"),
]
for d, f in files:
    p = os.path.join(d, f) if d else f
    print(p + "|" + str(os.path.getsize(p)))
