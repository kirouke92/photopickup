"""HTML shared between the WSGI app and the offline demo."""
from datetime import datetime, timezone

MARK = """<svg viewBox="0 0 36 36" width="33" height="33" aria-hidden="true">
<rect width="36" height="36" rx="11" fill="#203f37"/>
<rect x="7.5" y="10" width="21" height="16" rx="4" fill="none" stroke="#fff" stroke-width="1.7"/>
<circle cx="18" cy="18" r="4.7" fill="none" stroke="white" stroke-width="1.7"/>
<circle cx="25" cy="13.6" r="1.5" fill="#ffd487"/></svg>"""
DOWNLOAD = """<svg viewBox="0 0 24 24" width="19" height="19" stroke="currentColor"
fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
<path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/></svg>"""
STYLE = """
:root{color-scheme:light;--ink:#1c332d;--pine:#20483d;--soft:#54635d;--line:#dedfd5}
*{box-sizing:border-box}
body{margin:0;background:#faf9f5;color:var(--ink);font:16px/1.5 system-ui,sans-serif}
header,main,footer{width:min(1120px,90%);margin:auto}
header,footer,.row,.actions,.bar,.logo,.save,.primary,.caption,.pager{display:flex;align-items:center}
header,footer,.row,.bar,.caption,.pager{justify-content:space-between;gap:1rem}
header{padding:24px 0;border-bottom:1px solid var(--line)}
.logo{gap:10px;font-size:21px;letter-spacing:-1px;font-weight:730}
a{color:inherit;text-underline-offset:4px}
small,.tag,footer,.caption{font-size:14px;color:var(--soft)}
.tag{display:inline-flex;align-items:center;gap:8px}
.tag:before{content:'';border-radius:50%;width:8px;height:8px;background:#36826a}
main{padding:clamp(32px,6vw,72px) 0}
h1,h2,p{margin:0}
h1{font:normal clamp(42px,5.4vw,72px)/1.07 Georgia,serif;letter-spacing:-.046em}
p{color:var(--soft);margin-top:12px}
.eyebrow{letter-spacing:.15em;font-size:12px;font-weight:700;color:#577061;margin:0 0 14px}
button,input,.primary{font:inherit}
button,.primary,.save{cursor:pointer;justify-content:center;gap:9px;border-radius:12px;
text-decoration:none;font-weight:630;border:0}
button,.primary{background:var(--pine);color:white;padding:15px 23px;min-height:50px}
button:hover,.primary:hover{background:#12352c}
:focus-visible{outline:3px solid #bf6411;outline-offset:4px}
.entry{margin:12px auto;max-width:460px}
.entry h1{font-size:clamp(44px,5vw,60px)}
label{display:block;font-size:14px;font-weight:650;margin-top:28px}
input{border:1px solid #a7b6ad;padding:14px;width:100%;border-radius:12px;margin:8px 0 16px;
background:white;color:var(--ink);text-align:center;font-size:28px;font-variant-numeric:tabular-nums;
letter-spacing:.55em;text-indent:.55em}
.entry button{width:100%}
[role=alert]{color:#983409;font-weight:600}
.row{margin-bottom:34px;align-items:flex-end;flex-wrap:wrap}
.actions{flex-direction:column;gap:7px}
.actions small{font-size:13px}
.grid{display:grid;gap:28px 20px;grid-template-columns:repeat(3,minmax(0,1fr))}
.grid:has(article:only-child){grid-template-columns:1fr;max-width:720px}
.grid:has(article:nth-child(2):last-child){grid-template-columns:repeat(2,minmax(0,1fr))}
.preview{display:block;overflow:hidden;border-radius:15px;background:#e7e8df}
.preview img{width:100%;aspect-ratio:3/2;object-fit:cover;display:block}
.caption{padding:11px 0 0;gap:.4rem}
.save{padding:8px 11px;background:#ebeee6;color:var(--ink)}
.save:hover{background:#dee6dc}
.save svg{width:16px}
.details{margin-top:30px;border-top:1px solid var(--line);padding-top:18px;font-size:14px}
summary{cursor:pointer;font-weight:600}
footer{border-top:1px solid var(--line);padding:22px 0;flex-wrap:wrap}
.text{font:inherit;text-decoration:underline;text-underline-offset:4px;border-radius:0;padding:4px 0;
min-height:auto;background:none;color:var(--ink)}
.text:hover{background:none;color:#53735e}
dialog{width:min(960px,95vw);border:0;border-radius:18px;padding:14px;color:var(--ink)}
dialog::backdrop{background:#122620dd}
dialog img{width:100%;height:min(64vh,660px);display:block;object-fit:contain;background:#f6f5f1}
.pager{margin-top:14px;flex-wrap:wrap}
.pager button,.pager a{padding:10px 16px;min-height:44px;font-size:14px}
.bar{margin-bottom:12px}
[hidden]{display:none!important}
.demo{display:grid;grid-template-columns:1.18fr 1fr;gap:7%;align-items:center}
.demo>img{width:100%;height:clamp(420px,44vw,560px);object-fit:cover;border-radius:22px}
.hint{background:#e9eee5;padding:12px 16px;border-radius:10px;font-size:15px;margin-top:20px}
.hint b{letter-spacing:3px}
@media(max-width:840px){
.grid{grid-template-columns:repeat(2,minmax(0,1fr))}
.demo{display:block}.demo>img{height:210px;object-position:50% 38%;margin-bottom:20px}
.demo,.entry{max-width:480px;margin:auto}
}
@media(max-width:620px){
header{padding:16px 0}.logo{font-size:18px}.logo svg{width:29px}.tag{font-size:12px}
main{padding:28px 0}.row{gap:22px;margin-bottom:24px}.actions,.primary{width:100%}
.grid,.grid:has(article:nth-child(2):last-child){grid-template-columns:1fr}
.entry h1{font-size:41px}.caption{padding-top:8px}.demo>img{height:160px}
.pager{gap:8px}.pager button,.pager a{padding:10px 12px;width:auto}
}
"""
FORM = """<div class="entry"><div class="eyebrow">PHOTO COLLECTION</div>
<h1>Your photos await</h1><p>Enter the four-digit PIN you received with your gallery link.</p>
<form method="post"><label for="pin">Collection PIN</label>
<input id="pin" name="pin" inputmode="numeric" pattern="[0-9]{4}" maxlength="4"
placeholder="••••" autocomplete="off" required><button>Open gallery</button></form></div>"""


def page(content, demo=False):
    badge = "Interactive demo" if demo else "Private gallery"
    foot = ('<span>Public demo · AI-generated sample photos</span>'
            '<a href="https://github.com/kirouke92/photopickup">View source on GitHub</a>'
            if demo else '<span>PhotoPickup</span><span>Keep your gallery link and PIN private.</span>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>PhotoPickup · {badge}</title><style>{STYLE}</style></head>
<body><header><span class="logo">{MARK}PhotoPickup</span><span class="tag">{badge}</span></header>
<main>{content}</main><footer>{foot}</footer></body></html>""".encode()


def size(n):
    if n < 1024:
        return f"{n} B"
    if n < 1048576:
        return f"{n / 1024:.0f} KB"
    return f"{n / 1048576:.1f} MB"


def album(files, path, expires, now, demo=False):
    """All links and labels are derived from internal identifiers and validated formats."""
    deadline = datetime.fromtimestamp(expires, timezone.utc).strftime("%d %b %Y %H:%M UTC")
    minutes = (expires - now + 59) // 60
    cards = []
    for i, ext, length in files:
        src = f"sample-{i+1}.jpg" if demo else f"{path}/{i}"
        filename = f"photo-{i+1}.{ext}"
        cards.append(f"""<article>
<a class="preview" href="{src}" aria-label="Preview photo {i+1}">
<img loading="lazy" src="{src}" alt="Photo {i+1}"></a>
<div class="caption"><span>Photo {i+1:02d} · {size(length)}</span>
<a class="save" aria-label="Save photo {i+1}" href="{src}" download="{filename}">{DOWNLOAD}Save</a>
</div></article>""")
    total = size(sum(row[2] for row in files))
    count = len(files)
    noun = "photo" if count == 1 else "photos"
    bundle = "samples.zip" if demo else path + "/all"
    notice = ('<span id="clock">Demo timer</span> · Sample photos stay public.' if demo else
              f'<b>{minutes // 60}h {minutes % 60}m left</b> at page load · Expires {deadline}')
    close = ('<button class="text" id="reset">Restart demo</button>' if demo else
             f'<form method="post" action="{path}/close"><button class="text">Lock gallery</button></form>')
    return f"""<div class="row"><div>
<div class="eyebrow">{count} {noun.upper()} · ORIGINAL QUALITY</div>
<h1 tabindex="-1">Your photos</h1><p>{notice}</p></div>
<div class="actions"><a class="primary" href="{bundle}" download="photos.zip">{DOWNLOAD}Save all</a>
<small>ZIP · {total} of originals</small></div></div>
<section class="grid" aria-label="Photo gallery">{''.join(cards)}</section>
<div class="details"><div class="bar"><details><summary>Saving on your phone?</summary>
<p>Tap Save to download a photo. If it opens in a new view, press and hold the image
to see your device’s save options. Find the ZIP in Downloads and unzip it to see all photos.</p>
</details>{close}</div></div>"""


def viewer():
    return f"""<dialog aria-label="Photo preview">
<div class="bar"><strong aria-live="polite"></strong><button class="text">Close</button></div>
<img alt=""><div class="pager"><button>Previous</button>
<a class="primary" download>{DOWNLOAD}Save</a><button>Next</button></div></dialog>"""
