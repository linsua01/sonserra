"""Build the project landing page from the stage folders.

    python3 build.py            -> writes dist/index.html and dist/img/
    python3 build.py --open     -> same, then opens it in the browser

Layout of the content (see README.md):
    proyecto.txt                       site title, subtitle and intro
    etapas/<NN-name>/etapa.txt         stage title, date and description
    etapas/<NN-name>/*.jpg|png|heic    photos, in name order
    etapas/<NN-name>/<photo>.txt       optional: photo title (1st line) and description

Images are resized with macOS `sips` (no dependencies): 2000 px for the
lightbox, 1000 px for the page. HEIC photos from an iPhone become JPEG.
"""
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGES = ROOT / "etapas"
DIST = ROOT / "dist"
IMG_EXT = {".jpg", ".jpeg", ".png", ".heic", ".webp"}
SIZES = {"full": 2000, "web": 1000}


def read_text(path):
    """Header 'key: value' lines, then '---', then free text (paragraphs)."""
    meta, body = {}, ""
    if not path.exists():
        return meta, body
    text = path.read_text(encoding="utf-8").strip()
    if "\n---" in text or text.startswith("---"):
        head, _, body = text.partition("---")
    else:
        head, body = text, ""
        # A file without '---' and without 'key:' lines is all description.
        if not re.match(r"^\w+\s*:", text):
            head, body = "", text
    for line in head.splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            meta[k.strip().lower()] = v.strip()
    return meta, body.strip()


def paragraphs(text):
    parts = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    return "".join(f"<p>{html.escape(p).replace(chr(10), '<br>')}</p>" for p in parts)


def resize(src, dest, size):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_mtime >= src.stat().st_mtime:
        return
    cmd = ["sips", "-Z", str(size), "-s", "format", "jpeg", "-s", "formatOptions", "82",
           str(src), "--out", str(dest)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def dimensions(path):
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)],
                         capture_output=True, text=True).stdout
    w = re.search(r"pixelWidth: (\d+)", out)
    h = re.search(r"pixelHeight: (\d+)", out)
    return (int(w.group(1)), int(h.group(1))) if w and h else (4, 3)


MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
          "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def date_range(folder):
    """'Abril – julio 2026' from photo names like IMG_20260423_152614.jpg."""
    days = sorted(m.group(1) for p in folder.iterdir()
                  for m in [re.search(r"(20\d{2}[01]\d[0-3]\d)", p.name)] if m and p.suffix.lower() in IMG_EXT)
    if not days:
        return ""
    (y1, m1), (y2, m2) = [(d[:4], int(d[4:6])) for d in (days[0], days[-1])]
    first, last = MONTHS[m1 - 1], MONTHS[m2 - 1]
    if (y1, m1) == (y2, m2):
        return f"{first.capitalize()} {y1}"
    if y1 == y2:
        return f"{first.capitalize()} – {last} {y1}"
    return f"{first.capitalize()} {y1} – {last} {y2}"


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "img"


def build():
    site, intro = read_text(ROOT / "proyecto.txt")
    stages = []
    for folder in sorted(p for p in STAGES.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))):
        meta, desc = read_text(folder / "etapa.txt")
        number = re.match(r"^(\d+)", folder.name)
        photos = []
        for f in sorted(p for p in folder.iterdir() if p.suffix.lower() in IMG_EXT):
            base = f"{slug(folder.name)}/{slug(f.stem)}"
            web, full = DIST / "img" / f"{base}-web.jpg", DIST / "img" / f"{base}.jpg"
            resize(f, web, SIZES["web"])
            resize(f, full, SIZES["full"])
            pmeta, pdesc = read_text(f.with_suffix(".txt"))
            title = pmeta.get("titulo") or pmeta.get("título") or ""
            if not title and pdesc and "\n" not in pdesc and not pmeta:
                title, pdesc = pdesc, ""
            w, h = dimensions(web)
            photos.append({"web": web.relative_to(DIST).as_posix(), "full": full.relative_to(DIST).as_posix(),
                           "w": w, "h": h, "title": title, "desc": pdesc})
        if not photos:
            print(f"  (sin fotos, no sale: {folder.name})")
            continue
        stages.append({
            "id": slug(folder.name),
            "num": number.group(1).zfill(2) if number else "",
            "title": meta.get("titulo") or meta.get("título") or re.sub(r"^\d+[-_ ]*", "", folder.name).replace("-", " ").capitalize(),
            "date": meta.get("fecha") or date_range(folder),
            "desc": desc,
            "photos": photos,
        })

    DIST.mkdir(exist_ok=True)
    shutil.copy(ROOT / "assets" / "style.css", DIST / "style.css")
    (DIST / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    for name in ("lightbox.js",):
        shutil.copy(ROOT / "assets" / name, DIST / name)
    (DIST / "index.html").write_text(render(site, intro, stages), encoding="utf-8")
    total = sum(len(s["photos"]) for s in stages)
    print(f"{len(stages)} etapas, {total} fotos -> {DIST / 'index.html'}")


def row_sizes(n):
    """Rows of 3 and 2 photos, never a photo alone (unless there is only one).
    7 -> 3+2+2, 5 -> 3+2, 4 -> 2+2, 8 -> 3+3+2."""
    sizes = []
    while n > 4:
        sizes.append(3)
        n -= 3
    if n == 4:
        sizes += [2, 2]
    elif n:
        sizes.append(n)
    return sizes


def preview_tags(site, intro, stages, title, subtitle):
    """Open Graph tags for link previews (WhatsApp, Telegram, LinkedIn…).
    proyecto.txt: 'url:' the public address; 'portada:' optional photo for the
    preview, as <stage folder>/<photo file>. Default: first photo of the last stage."""
    e = html.escape
    url = site.get("url", "").rstrip("/") + "/"
    desc = subtitle or re.split(r"(?<=\.)\s", intro.strip())[0]
    image = ""
    cover = site.get("portada", "")
    if cover and "/" in cover:
        folder, name = cover.split("/", 1)
        image = f"img/{slug(folder)}/{slug(Path(name).stem)}-web.jpg"
    elif stages and stages[-1]["photos"]:
        image = stages[-1]["photos"][0]["web"]
    tags = [f'<meta property="og:type" content="website">',
            f'<meta property="og:title" content="{e(title)}">',
            f'<meta property="og:description" content="{e(desc)}">',
            f'<meta name="description" content="{e(desc)}">']
    if url != "/":
        tags.append(f'<meta property="og:url" content="{e(url)}">')
        if image:
            tags += [f'<meta property="og:image" content="{e(url + image)}">',
                     '<meta name="twitter:card" content="summary_large_image">']
    return "\n".join(tags)


def render(site, intro, stages):
    e = html.escape
    title = site.get("titulo") or site.get("título") or "Proyecto"
    subtitle = site.get("subtitulo") or site.get("subtítulo") or ""
    index = "".join(
        f'<li><a href="#{s["id"]}"><span class="num">{s["num"]}</span>{e(s["title"])}</a></li>' for s in stages)
    sections = []
    for s in stages:
        figs = []
        for i, p in enumerate(s["photos"]):
            cap = ""
            if p["title"] or p["desc"]:
                cap = (f'<figcaption>{"<strong>" + e(p["title"]) + "</strong>" if p["title"] else ""}'
                       f'{"<span>" + e(p["desc"]) + "</span>" if p["desc"] else ""}</figcaption>')
            alt = e(p["title"] or f'{s["title"]}, foto {i + 1}')
            ratio = p["w"] / p["h"]
            figs.append(
                f'<figure style="flex:{ratio:.4f} 1 0%"><a href="{p["full"]}" class="lb" data-caption="{e(p["title"])}{" — " + e(p["desc"]) if p["desc"] else ""}">'
                f'<img src="{p["web"]}" width="{p["w"]}" height="{p["h"]}" alt="{alt}" loading="lazy"></a>{cap}</figure>')
        rows, start = [], 0
        for size in row_sizes(len(figs)):
            rows.append('<div class="row">' + "".join(figs[start:start + size]) + "</div>")
            start += size
        sections.append(f"""
<section class="stage" id="{s['id']}">
  <div class="stage-text">
    <p class="num">{s['num']}</p>
    <h2>{e(s['title'])}</h2>
    {f'<p class="date">{e(s["date"])}</p>' if s['date'] else ''}
    <div class="desc">{paragraphs(s['desc'])}</div>
    <p class="count">{len(s['photos'])} {'foto' if len(s['photos']) == 1 else 'fotos'}</p>
  </div>
  <div class="gallery">{''.join(rows) or '<p class="empty">Sin fotos todavía.</p>'}</div>
</section>""")
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow, noimageindex">
<title>{e(title)}</title>
{preview_tags(site, intro, stages, title, subtitle)}
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="top">
  <div class="site">
    <h1><a href="#">{e(title)}</a></h1>
    {f'<p>{e(subtitle)}</p>' if subtitle else ''}
  </div>
  <nav><ol>{index}</ol></nav>
</header>
{f'<div class="intro">{paragraphs(intro)}</div>' if intro else ''}
<main>{''.join(sections)}</main>
<footer><a href="#">Volver arriba ↑</a></footer>
<div id="lightbox" hidden><button class="close" aria-label="Cerrar">Cerrar</button><button class="prev" aria-label="Anterior">←</button><img alt=""><p class="caption"></p><button class="next" aria-label="Siguiente">→</button></div>
<script src="lightbox.js"></script>
</body>
</html>
"""


if __name__ == "__main__":
    build()
    if "--open" in sys.argv:
        subprocess.run(["open", str(DIST / "index.html")])
