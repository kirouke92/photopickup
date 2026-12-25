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
