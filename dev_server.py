# -*- coding: utf-8 -*-
"""Adventure Island local dev server.

Python front-end (reliable on Windows) + php-cgi back-end for /api/*.
This bypasses `php -S` (which is flaky on some Windows setups) while running
the EXACT same app/static/api.php that Hostinger (Apache+PHP-FPM) runs in
production -- zero logic duplication, zero behaviour drift.

Usage:
    python dev_server.py [port] [host]   # default port 10001, host 127.0.0.1
    python dev_server.py 10005 0.0.0.0   # bind on all interfaces (LAN access)

Then open http://127.0.0.1:10001/  (use 127.0.0.1, not localhost, to avoid
IPv6 ::1 vs IPv4 127.0.0.1 mismatch). For LAN access from other devices, pass
host 0.0.0.0 and open http://<this-pc-lan-ip>:<port>/ on the other device
(same network; you may also need to allow the port through the Windows firewall).
"""
import os
import sys
import subprocess
import mimetypes
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(ROOT, "app", "static")
API_PHP = os.path.join(STATIC_DIR, "api.php")
PHP_CGI = os.path.join(ROOT, ".tools", "php", "php-cgi.exe")
PHP_INI = os.path.join(ROOT, ".tools", "php", "php-dev.ini")
SESSION_DIR = os.path.join(ROOT, ".phpsession")

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 10001
# Host to bind. Default 127.0.0.1 (local only). Pass a 2nd arg or set DEV_HOST=0.0.0.0
# to allow LAN access from other devices on the same network.
HOST = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("DEV_HOST", "127.0.0.1")

# Make sure json is served with a proper content type
mimetypes.add_type("application/json", ".json")
mimetypes.add_type("text/javascript", ".js")


def run_cgi(method, full_path, query, headers, body):
    """Invoke php-cgi on api.php with CGI env mirroring dev_router.php.

    `full_path` is the URL path like '/api/level'; we extract the endpoint
    ('level') and inject it as $_GET['path'] exactly like dev_router.php does,
    so api.php routes correctly. Returns (status, header_list, body_bytes).
    """
    endpoint = full_path[len("/api/"):].strip("/")
    qs = "path=" + endpoint
    if query:
        qs += "&" + query

    env = os.environ.copy()
    env.update({
        "REQUEST_METHOD": method,
        "QUERY_STRING": qs,
        "SCRIPT_FILENAME": API_PHP,
        "SCRIPT_NAME": "/api.php",
        "REDIRECT_STATUS": "1",
        "GATEWAY_INTERFACE": "CGI/1.1",
        "SERVER_PROTOCOL": "HTTP/1.1",
        "REMOTE_ADDR": "127.0.0.1",
        "REQUEST_URI": full_path + ("?" + query if query else ""),
    })
    cl = headers.get("Content-Length")
    if cl:
        env["CONTENT_LENGTH"] = cl
    ct = headers.get("Content-Type")
    if ct:
        env["CONTENT_TYPE"] = ct
    ck = headers.get("Cookie")
    if ck:
        env["HTTP_COOKIE"] = ck

    os.makedirs(SESSION_DIR, exist_ok=True)
    proc = subprocess.run(
        [PHP_CGI, "-c", PHP_INI, API_PHP],
        input=body if body else b"",
        env=env,
        capture_output=True,
    )
    out = proc.stdout or b""
    err = proc.stderr or b""

    # Split CGI headers from body (blank line separator).
    sep = out.find(b"\r\n\r\n")
    if sep == -1:
        sep = out.find(b"\n\n")
        hlen = sep + 2 if sep != -1 else len(out)
    else:
        hlen = sep + 4
    header_blob = out[:sep] if sep != -1 else out
    payload = out[hlen:] if sep != -1 else b""

    status = 200
    header_list = []
    for raw in header_blob.replace(b"\r\n", b"\n").split(b"\n"):
        if not raw.strip():
            continue
        if b":" not in raw:
            continue
        k, v = raw.split(b":", 1)
        k = k.strip().decode("latin-1")
        v = v.strip().decode("latin-1")
        if k.lower() == "status":
            try:
                status = int(v.split()[0])
            except (ValueError, IndexError):
                pass
        elif k.lower() == "content-length":
            # we recompute from actual payload length
            continue
        else:
            header_list.append((k, v))

    if not out and err:
        status = 500
        header_list = [("Content-Type", "text/plain; charset=utf-8")]
        payload = b"[php-cgi error] " + err
    return status, header_list, payload


def serve_static(relpath, head=False):
    """Return (status, headers, body) for a static file under app/static."""
    relpath = urllib.parse.unquote(relpath)
    if relpath.startswith("/"):
        relpath = relpath[1:]
    # Prevent path traversal
    target = os.path.normpath(os.path.join(STATIC_DIR, relpath))
    if not target.startswith(STATIC_DIR + os.sep) and target != STATIC_DIR:
        return 403, [("Content-Type", "text/plain")], b"Forbidden"
    if os.path.isdir(target):
        target = os.path.join(target, "index.html")
    if not os.path.isfile(target):
        return 404, [("Content-Type", "text/plain")], b"Not Found"
    ctype = mimetypes.guess_type(target)[0] or "application/octet-stream"
    if ctype.startswith("text/") or ctype in ("application/json", "text/javascript"):
        ctype = ctype + "; charset=utf-8"
    with open(target, "rb") as f:
        data = f.read()
    return 200, [("Content-Type", ctype),
                  ("Cache-Control", "no-store, max-age=0")], data


class Handler(BaseHTTPRequestHandler):
    server_version = "AdventureDev/1.0"
    protocol_version = "HTTP/1.1"

    def _handle(self):
        parsed = urllib.parse.urlsplit(self.path)
        url_path = parsed.path
        query = parsed.query
        try:
            if url_path.startswith("/api/"):
                cl = self.headers.get("Content-Length")
                body = self.rfile.read(int(cl)) if cl else b""
                status, hdrs, payload = run_cgi(
                    self.command, url_path, query, self.headers, body
                )
            else:
                status, hdrs, payload = serve_static(url_path, head=(self.command == "HEAD"))
        except BrokenPipeError:
            return
        except Exception as e:  # noqa
            status, hdrs, payload = 500, [("Content-Type", "text/plain; charset=utf-8")], \
                ("[dev_server error] " + str(e)).encode("utf-8")

        self.send_response(status)
        for k, v in hdrs:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(payload)
            except BrokenPipeError:
                pass

    do_GET = _handle
    do_POST = _handle
    do_HEAD = _handle

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main():
    if not os.path.isfile(PHP_CGI):
        print("[ERROR] php-cgi.exe not found at: " + PHP_CGI)
        sys.exit(1)
    if not os.path.isfile(API_PHP):
        print("[ERROR] api.php not found at: " + API_PHP)
        sys.exit(1)
    os.makedirs(SESSION_DIR, exist_ok=True)
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    print("Adventure Island dev server")
    print("  static  : " + STATIC_DIR)
    print("  api.php : " + API_PHP)
    print("  php-cgi : " + PHP_CGI)
    bind_msg = "http://%s:%d" % (HOST, PORT)
    if HOST in ("0.0.0.0", ""):
        import socket
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            lan_ip = s.getsockname()[0]
            s.close()
            bind_msg += "  (LAN devices use http://%s:%d)" % (lan_ip, PORT)
        except Exception:
            pass
    print("Listening on " + bind_msg + "  (use 127.0.0.1, NOT localhost)")
    print("Press Ctrl+C to stop.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
