"""Rebuild the public, static walkthrough from the same templates as the live app."""
from pathlib import Path
from zipfile import ZipFile
from interface import FORM, page, album, viewer

ROOT = Path(__file__).resolve().parent
DEMO_PIN = "4826"


def build():
    photos = [ROOT / f"sample-{n}.jpg" for n in (1, 2, 3)]
    files = [(n, "jpeg", file.stat().st_size) for n, file in enumerate(photos)]
    with ZipFile(ROOT / "samples.zip", "w") as archive:
        for n, photo in enumerate(photos, 1):
            archive.writestr(f"photo-{n}.jpeg", photo.read_bytes())
    form = FORM.replace("PHOTO COLLECTION", "TRY PHOTOPICKUP").replace(
        "Enter the four-digit PIN you received with your gallery link.",
        "Try a guest gallery with three sample photos.").replace(
        '<form method="post">', f'<div class="hint">Demo PIN &nbsp; <b>{DEMO_PIN}</b></div>'
        '<form method="dialog">').replace(
        '</form>', '<p role="alert" hidden></p></form>')
    content = f"""<section class="demo" id="entry">
<img alt="Two huskies running on the beach at sunset" src="sample-2.jpg">{form}</section>
<noscript>Enable JavaScript to try the interactive demo.</noscript>
<section hidden id="gallery">{album(files, "", 0, 0, demo=True)}</section>
{viewer()}<script src="viewer.js"></script><script>
const entry = document.getElementById('entry');
const gallery = document.getElementById('gallery');
const pin = document.getElementById('pin');
const warning = entry.querySelector('[role=alert]');
let deadline, interval;
function updateClock() {{
  const minutes = Math.max(0, Math.ceil((deadline - Date.now()) / 60000));
  document.getElementById('clock').textContent =
    Math.floor(minutes / 60) + 'h ' + minutes % 60 + 'm left in demo';
  if (!minutes) restart();
}}
function restart() {{
  clearInterval(interval);
  document.querySelector('dialog').close();
  gallery.hidden = true;
  entry.hidden = false;
  pin.value = '';
  warning.hidden = true;
  pin.focus();
  window.scrollTo(0, 0);
}}
entry.querySelector('form').onsubmit = event => {{
  event.preventDefault();
  if (pin.value !== '{DEMO_PIN}') {{
    warning.textContent = 'Try the sample PIN shown above.';
    warning.hidden = false;
    pin.select();
    return;
  }}
  deadline = Date.now() + 24 * 3600000;
  updateClock();
  interval = setInterval(updateClock, 15000);
  entry.hidden = true;
  gallery.hidden = false;
  gallery.querySelector('h1').focus();
  window.scrollTo(0, 0);
}};
document.getElementById('reset').onclick = restart;
</script>"""
    (ROOT / "index.html").write_bytes(page(content, demo=True))


if __name__ == "__main__":
    build()
