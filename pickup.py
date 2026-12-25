"""Short-lived photo galleries with a private link and a separate four-digit PIN."""
import argparse
from datetime import datetime, timezone
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from wsgiref.simple_server import make_server, WSGIRequestHandler
import zipfile

LIMIT = 64 * 1024 * 1024
BASE = Path(os.getenv("PICKUP_DB", "pickup.sqlite"))
FORM = """<h1>Your photos</h1><p>Enter the four digits you received at the desk.</p>
<form method="post"><label>Collection PIN
<input name="pin" inputmode="numeric" pattern="[0-9]{4}" maxlength="4"
autocomplete="off" required></label><button>Open gallery</button></form>"""


def page(content):
    return ("""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PhotoPickup</title><style>
*{box-sizing:border-box}body{margin:0 auto;padding:7vh 5%;max-width:58rem;
background:#faf6ec;color:#153d3a;font:17px/1.55 system-ui}
header{font-weight:750;letter-spacing:.12em;font-size:.8rem}
h1{font:normal clamp(2.4rem,6vw,4rem)/1.05 Georgia;margin:.7em 0 .3em}
form{max-width:20rem}input,button,.all{display:block;width:100%;padding:1rem;
margin:.6rem 0 1rem;border-radius:.65rem;border:1px solid #21594e;font:inherit}
input{font-size:1.6rem;letter-spacing:.5em}button,.all{background:#165749;
color:white;cursor:pointer;text-decoration:none;text-align:center;font-weight:650}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(14rem,100%),1fr));gap:1rem}
a{color:inherit}img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:.7rem}
</style><header>PHOTO / PICKUP</header><main>""" + content + "</main></html>").encode()


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript("""
        PRAGMA foreign_keys=ON;
        PRAGMA secure_delete=ON;
        CREATE TABLE IF NOT EXISTS galleries(
            id TEXT PRIMARY KEY, verifier BLOB, expires INTEGER, failures INTEGER DEFAULT 0,
            blocked INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS photos(
            gallery TEXT REFERENCES galleries(id) ON DELETE CASCADE,
            idx INTEGER, ext TEXT, data BLOB, PRIMARY KEY(gallery,idx));
        CREATE TABLE IF NOT EXISTS sessions(
            token BLOB PRIMARY KEY, gallery TEXT REFERENCES galleries(id) ON DELETE CASCADE,
            expires INTEGER);
    """)
    return db


def purge(db, now):
    with db:
        db.execute("DELETE FROM sessions WHERE expires<=?", (now,))
        db.execute("DELETE FROM galleries WHERE expires<=?", (now,))


def verifier(key, pin):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), key.encode(), 300000)


def extension(photo):
    if photo.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if photo.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    raise ValueError("JPEG or PNG required")


def create(db, photos, now, hours=24):
    if not 1 <= len(photos) <= 32 or sum(map(len, photos)) > LIMIT or not 1 <= hours <= 168:
        raise ValueError("Check file count, bytes or lifetime")
    key, pin = secrets.token_urlsafe(24), f"{secrets.randbelow(10000):04d}"
    with db:
        db.execute("INSERT INTO galleries(id,verifier,expires) VALUES(?,?,?)",
                   (key, verifier(key, pin), now + hours * 3600))
        for i, photo in enumerate(photos):
            db.execute("INSERT INTO photos VALUES(?,?,?,?)", (key, i, extension(photo), photo))
    return {"path": "/g/" + key, "pin": pin, "expires": now + hours * 3600}


def login(db, key, pin, now):
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM galleries WHERE id=? AND expires>?", (key, now)).fetchone()
        if not row or row["blocked"] > now:
            return None
        if not re.fullmatch("[0-9]{4}", pin) or not hmac.compare_digest(
                row["verifier"], verifier(key, pin)):
            failures = row["failures"] + 1
            db.execute("UPDATE galleries SET failures=?,blocked=? WHERE id=?",
                       (failures % 5, now + 600 if failures >= 5 else 0, key))
            return None
        db.execute("UPDATE galleries SET failures=0,blocked=0 WHERE id=?", (key,))
        token = secrets.token_hex(32)
        db.execute("INSERT INTO sessions VALUES(?,?,?)",
                   (hashlib.sha256(token.encode()).digest(), key, min(row["expires"], now + 1800)))
        return token


def upload(db, body, now):
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        files = archive.infolist()
        if not 1 <= len(files) <= 32 or sum(f.file_size for f in files) > LIMIT:
            raise ValueError("Too many photos or bytes")
        if any(f.compress_type != zipfile.ZIP_STORED or f.is_dir() for f in files):
            raise ValueError("Only stored entries allowed")
        return create(db, [archive.read(f) for f in files], now)


def application(env, start_response):
    db = connect(BASE)
    try:
        return serve(db, env, start_response, int(time.time()))
    finally:
        db.close()


def serve(db, env, start_response, now):
    purge(db, now)
    path, method = env["PATH_INFO"], env["REQUEST_METHOD"]
    secure = env.get("wsgi.url_scheme") == "https" or os.getenv("PICKUP_SECURE") == "1"

    def reply(data, status="200 OK", mime="text/html; charset=utf-8", extra=()):
        headers = [("Content-Type", mime), ("Content-Length", str(len(data))),
                   ("Cache-Control", "private, no-store"), ("Referrer-Policy", "no-referrer"),
                   ("X-Content-Type-Options", "nosniff"),
                   ("Content-Security-Policy", "default-src 'none'; img-src 'self'; "
                    "style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'")]
        start_response(status, headers + list(extra))
        return [data]

    def body(limit):
        size = env.get("CONTENT_LENGTH", "")
        if not re.fullmatch("[0-9]{1,9}", size) or not 0 < int(size) <= limit:
            raise ValueError("Invalid size")
        data = env["wsgi.input"].read(int(size))
        if len(data) != int(size):
            raise ValueError("Incomplete request")
        return data

    if path == "/upload" and method == "POST":
        secret = os.getenv("PICKUP_UPLOAD_KEY", "")
        if not re.fullmatch("[a-f0-9]{64}", secret) or not hmac.compare_digest(
                env.get("HTTP_AUTHORIZATION", "").encode(), ("Bearer " + secret).encode()):
            return reply(b"", "403 Forbidden")
        try:
            result = upload(db, body(LIMIT + 65536), now)
        except (ValueError, zipfile.BadZipFile, RuntimeError, EOFError):
            return reply(b"", "400 Bad Request")
        return reply(json.dumps(result).encode(), "201 Created", "application/json")

    route = re.fullmatch(r"/g/([A-Za-z0-9_-]{32})(?:/(all|[0-9]{1,2}))?", path)
    missing = page("<h1>Gallery unavailable</h1><p>Check your link or ask the desk.</p>")
    if not route or method not in ("GET", "POST"):
        return reply(missing, "404 Not Found")
    key, item = route.groups()
    gallery = db.execute("SELECT * FROM galleries WHERE id=? AND expires>?", (key, now)).fetchone()
    if not gallery:
        return reply(missing, "404 Not Found")
    if method == "POST" and item is None:
        try:
            pin = parse_qs(body(80).decode("ascii"), max_num_fields=2).get("pin", [""])[0]
        except ValueError:
            return reply(b"", "400 Bad Request")
        token = login(db, key, pin, now)
        if not token:
            return reply(page(FORM + "<p>Check your PIN. After 5 misses, wait 10 minutes.</p>"),
                         "403 Forbidden")
        cookie = f"pickup={token}; HttpOnly; SameSite=Strict; Max-Age=1800; Path=/g/{key}"
        return reply(b"", "303 See Other", extra=[("Location", path),
                     ("Set-Cookie", cookie + ("; Secure" if secure else ""))])
    cookie = re.search(r"(?:^|;\s*)pickup=([a-f0-9]{64})(?:;|$)", env.get("HTTP_COOKIE", ""))
    if not cookie or not db.execute(
            "SELECT 1 FROM sessions WHERE token=? AND gallery=? AND expires>?",
            (hashlib.sha256(cookie[1].encode()).digest(), key, now)).fetchone():
        return reply(page(FORM)) if item is None else reply(b"", "403 Forbidden")

    if item is None:
        files = db.execute("SELECT idx,ext FROM photos WHERE gallery=? ORDER BY idx", (key,)).fetchall()
        deadline = datetime.fromtimestamp(gallery["expires"], timezone.utc).strftime("%d %b %Y %H:%M UTC")
        minutes = (gallery["expires"] - now + 59) // 60
        links = "".join(f'<a href="{path}/{i}" download="photo-{i+1}.{ext}">'
                        f'<img loading="lazy" src="{path}/{i}" alt="Photo {i+1}">Save photo {i+1}</a>'
                        for i, ext in files)
        return reply(page(f"<h1>{len(files)} photos</h1><p>Download soon. About "
                          f"{minutes // 60}h {minutes % 60}m left as of page load. "
                          f"Expires {deadline}.</p><a class='all' href='{path}/all'>"
                          f"Save all originals (ZIP)</a><section>{links}</section>"))
    if item == "all":
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            for i, ext, data in db.execute(
                    "SELECT idx,ext,data FROM photos WHERE gallery=? ORDER BY idx", (key,)):
                archive.writestr(f"photo-{i+1}.{ext}", data)
        return reply(output.getvalue(), mime="application/zip",
                     extra=[("Content-Disposition", "attachment; filename=photos.zip")])
    photo = db.execute("SELECT ext,data FROM photos WHERE gallery=? AND idx=?",
                       (key, int(item))).fetchone()
    if not photo:
        return reply(missing, "404 Not Found")
    return reply(photo["data"], mime="image/" + photo["ext"], extra=[
        ("Content-Disposition", f"inline; filename=photo-{int(item)+1}.{photo['ext']}")])


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class QuietHandler(WSGIRequestHandler):
    def log_message(self, *args):
        pass  # Gallery paths are private.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    for name in ("add", "send"):
        sub = commands.add_parser(name)
        if name == "send":
            sub.add_argument("origin")
        else:
            sub.add_argument("--hours", type=int, default=24)
        sub.add_argument("files", nargs="+", type=Path)
    commands.add_parser("serve")
    commands.add_parser("purge")
    commands.add_parser("revoke").add_argument("path")
    args = parser.parse_args()
    os.umask(0o077)
    if args.cmd == "serve":
        with make_server("127.0.0.1", 8765, application, handler_class=QuietHandler) as server:
            print("Listening on http://127.0.0.1:8765")
            server.serve_forever()
        return
    if args.cmd in ("add", "send"):
        if len(args.files) > 32 or sum(p.stat().st_size for p in args.files) > LIMIT:
            parser.error("Use up to 32 files and 64 MiB per batch")
        photos = [p.read_bytes() for p in args.files]
        for photo in photos:
            extension(photo)
    if args.cmd == "send":
        dest = urlsplit(args.origin)
        secret = os.getenv("PICKUP_UPLOAD_KEY", "")
        if (dest.scheme != "https" or not dest.hostname or dest.username is not None
                or dest.path not in ("", "/") or dest.query or dest.fragment
                or not re.fullmatch("[a-f0-9]{64}", secret)):
            parser.error("Use a trusted HTTPS origin and configure PICKUP_UPLOAD_KEY")
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            for i, photo in enumerate(photos):
                archive.writestr(str(i), photo)
        req = Request(args.origin.rstrip("/") + "/upload", output.getvalue(),
                      {"Authorization": "Bearer " + secret, "Content-Type": "application/zip"})
        with build_opener(NoRedirect()).open(req, timeout=60) as response:
            print(response.read(2048).decode())
        return
    db = connect(BASE)
    now = int(time.time())
    purge(db, now)
    if args.cmd == "add":
        print(json.dumps(create(db, photos, now, args.hours)))
    if args.cmd == "revoke":
        if not re.fullmatch("/g/[A-Za-z0-9_-]{32}", args.path):
            parser.error("Provide the exact /g/... path")
        with db:
            print("Revoked:", db.execute("DELETE FROM galleries WHERE id=?",
                                        (args.path[3:],)).rowcount)
    db.close()


if __name__ == "__main__":
    main()
