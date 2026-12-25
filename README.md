# PhotoPickup

Give a guest a private gallery link and a separate four-digit PIN. Deliver original JPEG or PNG files individually or in one ZIP. Each gallery has a deadline and can be revoked early.

The desk works from a terminal. Guests use a responsive, script-free web page. The app uses Python 3.9+ with SQLite and the standard library.

## Try it locally

Download the source and open its directory in a terminal. The example uses a synthetic one-pixel PNG.

```sh
python3 -m unittest -v
python3 -c 'from test_pickup import PIXEL; open("sample.png","xb").write(PIXEL)'
python3 pickup.py add --hours 2 sample.png
python3 pickup.py serve
```

Append the printed **path** to `http://127.0.0.1:8765` in a browser on the same computer. Enter the printed PIN, then select **Save all originals**. Stop the development server with Ctrl+C. Use `python3 pickup.py add first.jpg second.png` to import your own files. No filename is published.

| Control | Behavior |
|---|---|
| Access | Random per-gallery path plus a PIN. Five failures lock the gallery for ten minutes |
| Downloads | Session bound to one gallery for up to 30 minutes. A new PIN entry can reopen it until expiry |
| Limits | 1–32 originals, up to 64 MiB total. Local lifetime 1–168 hours, default 24 |
| Expiry | Requests reject expired galleries and purge them. Run `python3 pickup.py purge` periodically for idle periods |
| Revoke | Run `python3 pickup.py revoke /g/REPLACE_WITH_GALLERY_ID` using the original path |

## Optional remote uploader

Use a trusted HTTPS host that serves `pickup:application` at the root through a maintained WSGI server and reverse proxy. Keep the development server on loopback. Set PICKUP_DB to an absolute private database path and PICKUP_SECURE=1 on the server. Restrict directory access to the service account. Disable request path logging and caching at every layer. Apply request throttling, timeouts and a body limit of 65 MiB at the proxy. Size worker memory for several copies of each batch.

Uploads are disabled by default. Generate a separate random key with `python3 -c 'import secrets; print(secrets.token_hex(32))'` and set PICKUP_UPLOAD_KEY privately on both uploader and host. Keep this key out of command history and source control.

```sh
python3 pickup.py send https://photos.example.org first.jpg second.png
```

Replace the example origin with your own trusted host. Remote batches last 24 hours. The sender submits an uncompressed ZIP. The service reads entries in memory and discards names. No files are extracted to disk.

## Privacy and limits

Share the link and PIN through separate channels. Anyone with both can save copies. Protect the database, terminal output and logs. Original bytes may contain GPS or other EXIF metadata. Remove sensitive metadata before upload if needed. Expiry cannot recall downloads or erase backup copies.

This small-volume starter checks image signatures only. Allow trusted staff to upload vetted images. Test HTTPS, cookie behavior, storage limits and scheduled purging in your own environment before accepting customer data. The included tests exercise the WSGI handler in memory.

Contributions should include synthetic tests. Do not post real links, credentials or photographs in issues. MIT licensed.
