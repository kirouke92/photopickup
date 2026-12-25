# PhotoPickup

Give guests their original photos without asking them to create an account. Designed for photographers, workshops and visitor attractions that hand over a small gallery after each session.

**[Try the live demo](https://kirouke92.github.io/photopickup/)** &nbsp; · &nbsp; **Demo PIN `4826`** &nbsp; · &nbsp; [Share feedback](https://github.com/kirouke92/photopickup/issues/new)

[![PhotoPickup gallery showing three sample photos and download controls](https://github.com/user-attachments/assets/bc346982-138b-4717-ace7-08394ad5d8fc)](https://kirouke92.github.io/photopickup/)

The demo runs in your browser. Its three AI-generated husky pictures are public. The sample PIN illustrates the flow and the timer resets with the demo. Only the Python app enforces access controls and expiry. Never put customer photos in a public repository.

## How it works

1. **At the desk**, import a batch of JPEG or PNG files. PhotoPickup returns a random gallery link, a four-digit PIN and an expiry time.
2. **For the guest**, open the link and enter the PIN. Swipe through previews or use the arrow keys. Save individual originals or download a ZIP. The page shows the file sizes and time left at page load.
3. **On a shared device**, choose **Lock gallery** to end the current session. Other devices stay signed in. Downloaded copies remain on the device.

## Try it locally

Download the source and open its directory in a terminal. Python 3.9+ with SQLite is sufficient. The guest page uses optional JavaScript for the viewer. Standard image links and downloads work without it.

```sh
python3 -m unittest -v
python3 pickup.py add --hours 2 sample-1.jpg sample-2.jpg sample-3.jpg
python3 pickup.py serve
```

Open the printed **local_url** in a browser on the same computer and use the **random PIN printed by the command**. Stop the server with Ctrl+C. To run a new batch, replace the example filenames with paths to your own files outside the repository. The app uses numbered download names.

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

## Contributing

Run `python3 -m unittest -v` after changes. To refresh the static demo after changing the templates, run `python3 build_demo.py` with the bundled public samples only. Open index.html in your browser to check the result. Publish only these demo assets on static hosting. Private galleries require the Python service on a separate host.

If something fails, open an issue with the browser, device, steps, expected result and actual result. Please use the public samples to reproduce it. Omit private links, PINs, customer photos and credentials.

[MIT license](LICENSE)
