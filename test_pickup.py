import base64
import io
import json
import os
import secrets
import unittest
from unittest.mock import patch
import zipfile

import pickup

# A single transparent pixel. No real photographs are needed.
PIXEL = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")


class Gallery(unittest.TestCase):
    def setUp(self):
        self.db = pickup.connect(":memory:")
        self.addCleanup(self.db.close)
        self.now = 100000
        self.gallery = pickup.create(self.db, [PIXEL, PIXEL], self.now)
        self.path = self.gallery["path"]

    def request(self, path, body=None, cookie="", auth=""):
        response = {}
        def start(status, headers):
            response.update(status=int(status[:3]), headers=dict(headers))
        env = {"PATH_INFO": path, "REQUEST_METHOD": "POST" if body is not None else "GET",
               "CONTENT_LENGTH": str(len(body or b"")), "wsgi.input": io.BytesIO(body or b""),
               "wsgi.url_scheme": "https", "HTTP_COOKIE": cookie, "HTTP_AUTHORIZATION": auth}
        response["body"] = b"".join(pickup.serve(self.db, env, start, self.now))
        return response

    def unlock(self):
        result = self.request(self.path, ("pin=" + self.gallery["pin"]).encode())
        self.assertEqual(result["status"], 303)
        cookie = result["headers"]["Set-Cookie"]
        self.assertIn("Secure", cookie)
        self.assertIn("HttpOnly", cookie)
        return cookie.split(";")[0]

    def test_originals(self):
        self.assertEqual(self.request(self.path + "/0")["status"], 403)
        cookie = self.unlock()
        self.assertIn(b"24h 0m", self.request(self.path, cookie=cookie)["body"])
        self.assertEqual(self.request(self.path + "/0", cookie=cookie)["body"], PIXEL)
        data = self.request(self.path + "/all", cookie=cookie)["body"]
        with zipfile.ZipFile(io.BytesIO(data)) as batch:
            self.assertEqual(batch.namelist(), ["photo-1.png", "photo-2.png"])
            self.assertEqual(batch.read("photo-2.png"), PIXEL)

    def test_lockout(self):
        wrong = str((int(self.gallery["pin"]) + 1) % 10000).zfill(4)
        for _ in range(5):
            self.assertEqual(self.request(self.path, ("pin=" + wrong).encode())["status"], 403)
        self.assertEqual(self.request(self.path, ("pin=" + self.gallery["pin"]).encode())["status"], 403)
        self.now += 600
        self.unlock()

    def test_other_gallery(self):
        other = pickup.create(self.db, [PIXEL], self.now)
        self.assertEqual(self.request(other["path"] + "/all", cookie=self.unlock())["status"], 403)

    def test_session_expiry(self):
        cookie = self.unlock()
        self.now += 1800
        self.assertEqual(self.request(self.path + "/0", cookie=cookie)["status"], 403)

    def test_expiry(self):
        self.now = self.gallery["expires"] - 1
        cookie = self.unlock()
        self.now += 1
        self.assertEqual(self.request(self.path + "/all", cookie=cookie)["status"], 404)
        for table in ("galleries", "sessions", "photos"):
            self.assertEqual(self.db.execute("SELECT count(*) FROM " + table).fetchone()[0], 0)

    def test_rollback(self):
        self.assertRaises(ValueError, pickup.create, self.db, [PIXEL, b"invalid"], self.now)
        self.assertEqual(self.db.execute("SELECT count(*) FROM galleries").fetchone()[0], 1)
        self.assertRaises(ValueError, pickup.create, self.db, [PIXEL] * 33, self.now)

    def test_upload(self):
        key = secrets.token_hex(32)
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as batch:
            batch.writestr("example.png", PIXEL)
        with patch.dict(os.environ, PICKUP_UPLOAD_KEY=key):
            self.assertEqual(self.request("/upload", stream.getvalue())["status"], 403)
            auth = "Bearer " + key
            self.assertEqual(self.request("/upload", b"invalid", auth=auth)["status"], 400)
            result = self.request("/upload", stream.getvalue(), auth=auth)
            self.assertEqual(result["status"], 201)
            self.assertEqual(len(json.loads(result["body"])["pin"]), 4)

    def test_lock_only_this_device(self):
        first, second = self.unlock(), self.unlock()
        close = self.path + "/close"
        self.assertEqual(self.request(close, cookie=first)["status"], 405)
        response = self.request(close, b"", first)
        self.assertEqual(response["status"], 303)
        self.assertEqual(response["headers"]["Location"], self.path)
        self.assertIn("Max-Age=0", response["headers"]["Set-Cookie"])
        for endpoint in ["/0", "/all"]:
            self.assertEqual(self.request(self.path + endpoint, cookie=first)["status"], 403)
            self.assertEqual(self.request(self.path + endpoint, cookie=second)["status"], 200)

    def test_viewer_and_cache_policy(self):
        import hashlib
        import re
        response = self.request(self.path, cookie=self.unlock())
        body = response["body"]
        self.assertIn(b'aria-label="Preview photo 2"', body)
        self.assertIn(b'download="photo-2.png"', body)
        self.assertIn(b'Lock gallery', body)
        self.assertIn("no-store", response["headers"]["Cache-Control"])
        source = re.search(b"<script>(.*?)</script>", body, re.S)[1]
        digest = base64.b64encode(hashlib.sha256(source).digest()).decode()
        self.assertIn("'sha256-" + digest + "'", response["headers"]["Content-Security-Policy"])

    def test_private_gallery_excludes_demo(self):
        for cookie in ("", self.unlock()):
            body = self.request(self.path, cookie=cookie)["body"]
            for fragment in [b"sample-1.jpg", b"Demo PIN", b"Interactive demo", b"samples.zip"]:
                self.assertNotIn(fragment, body)

    def test_pin_retry_message(self):
        wrong = str((int(self.gallery["pin"]) + 1) % 10000).zfill(4)
        attempt = lambda: self.request(self.path, ("pin=" + wrong).encode())["body"]
        self.assertIn(b"pause: 4", attempt())
        for _ in range(3):
            attempt()
        self.assertIn(b"Try again in 10 min", attempt())
        self.now += 120
        self.assertIn(b"Try again in 8 min", attempt())

    def test_single_photo_label(self):
        self.gallery = pickup.create(self.db, [PIXEL], self.now)
        self.path = self.gallery["path"]
        body = self.request(self.path, cookie=self.unlock())["body"]
        self.assertIn(b"1 PHOTO ", body)
        self.assertNotIn(b"1 PHOTOS", body)


class Demo(unittest.TestCase):
    def test_bundle(self):
        from build_demo import ROOT, DEMO_PIN
        demo = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn(f"<b>{DEMO_PIN}</b>", demo)
        self.assertIn('href="samples.zip"', demo)
        self.assertNotIn("PICKUP_UPLOAD_KEY", demo)
        with zipfile.ZipFile(ROOT / "samples.zip") as archive:
            self.assertEqual(len(archive.namelist()), 3)
            for i in [1, 2, 3]:
                src = f"sample-{i}.jpg"
                self.assertIn(f'src="{src}"', demo)
                self.assertEqual(archive.read(f"photo-{i}.jpeg"), (ROOT / src).read_bytes())
