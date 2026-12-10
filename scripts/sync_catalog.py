#!/usr/bin/env python3
"""Read public Oceanic product pages and store exact product descriptions."""
import concurrent.futures
import datetime
import json
import html
import pathlib
import re
import sys
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://oceanicrocks.cl/"
OUT = ROOT / "catalog-official.json"
SLUGS = [
    "lost-atlantis-ring",
    "deep-atlantis-ring",
    "butterfly-atlantis",
    "dream-ocean-necklace",
    "atlantis-inside-rings",
    "dusty-abundance-ring-1",
    "dusty-sky-ring",
    "mini-dusty-contact-ring",
    "saturn-love-ring",
    "saturn-yoga-rings",
    "alderaan-cianita-moon-ring",
    "triple-ring-mystic-tide",
    "triple-ring-sky-pearl",
    "aqua-green-ring",
    "trinity-gold-ring",
    "trinity-orange",
    "trinity-green-ring",
    "lagoon-sea-ring",
    "rose-nebula-ring",
    "stellar-halo-ring",
    "selene-orbit-ring",
    "galaxy-rings",
    "galaxy-midnight-ring",
    "galaxy-velvet-rings",
    "dusty-abundance-ring",
    "moksha-caribe-ring",
    "moksha-mirror-ring",
    "moksha-purple-ring",
    "moksha-ring-cuarzo-haeven",
    "moksha-ring-amatista",
    "moksha-ring-labradorita",
    "moksha-ring-moon",
    "moksha-ring-cianita-1",
    "moksha-ring-cianita",
    "mini-moksha-eyes-ring-amatista",
    "mini-moksha-eyes-citrino-rings",
    "mini-moksha-eyes-rings",
    "galaxy-bella-ring",
    "eyes-moksha-lapiz",
    "mini-moksha-eyes-ring-topacio"
]
HEADERS = {"User-Agent": "OceanicRocksShowroomCatalog/1.0 (store catalog synchronization)"}

def clean(node):
    # Decode embedded HTML in Jumpseller's JSON-LD without flattening paragraph boundaries.
    for _ in range(2):
        raw = str(node)
        decoded = html.unescape(raw)
        if decoded == raw:
            break
        node = BeautifulSoup(decoded, "html.parser")
    for tag in node.select("script, style, noscript, button"):
        tag.decompose()
    for tag in node.select("br"):
        tag.replace_with("\n")
    for tag in node.select("p, div, li, h1, h2, h3, h4, h5, tr, section, article"):
        tag.insert_before("\n")
        tag.append("\n")
    raw = html.unescape(node.get_text())
    return "\n".join(re.sub(r"[ \\t\\u00a0]+", " ", x).strip() for x in raw.splitlines() if x.strip())


def json_products(obj):
    if isinstance(obj, list):
        for x in obj:
            yield from json_products(x)
    elif isinstance(obj, dict):
        types = obj.get("@type", [])
        if types == "Product" or isinstance(types, list) and "Product" in types:
            yield obj
        if "@graph" in obj:
            yield from json_products(obj["@graph"])

def product_photos(soup, structured, source):
    # Only accept the store's own image IDs; strip resize variants for identity.
    def add(out, val):
        if isinstance(val, dict):
            val = val.get("contentUrl") or val.get("url") or val.get("image")
        if not isinstance(val, str):
            return
        url = urljoin(source, html.unescape(val))
        m = re.search(r"^https?://[^/]+/oceanic-rocks/image/(\d+)(?:/|\?|$)", url, re.I)
        if not m or m.group(1) in out:
            return
        out[m.group(1)] = re.sub(r"/resize/\d+/\d+(?=/|\?|$)", "", url)
    structured_urls = {}
    for p in structured:
        images = p.get("image") or []
        if not isinstance(images, list):
            images = [images]
        for image in images:
            add(structured_urls, image)
    # Jumpseller gallery links appear before the product description / related products.
    heading = soup.find("h1")
    title = heading.get_text(" ", strip=True).casefold() if heading else ""
    before = {}
    if heading:
        for a in heading.find_all_previous("a", href=True)[::-1]:
            img = a.find("img")
            alt = (img.get("alt") or "").strip().casefold() if img else ""
            if title and alt == title:
                add(before, a["href"])
    # Some themes place a gallery in a dedicated container after the heading.
    groups = []
    for node in soup.select("#product-gallery, .product-gallery, .product__gallery, .product-images, #product-images, .product-image-gallery, .product-slider, .product-page__gallery, .product-page__images"):
        out = {}
        for a in node.select("a[href]"):
            add(out, a["href"])
        for img in node.select("img"):
            for attr in ("data-zoom-image", "data-src", "src"):
                add(out, img.get(attr))
        if out:
            groups.append(out)
    # Prefer visible ordered gallery if corroborated by structured product images.
    eligible = [g for g in groups if not structured_urls or set(g) & set(structured_urls)]
    if before:
        eligible.insert(0, before)
    chosen = max(eligible, key=len) if eligible else {}
    if structured_urls and not set(chosen) & set(structured_urls):
        chosen = {}
    if chosen:
        # Include structured images missing from a theme's visible markup, in source order.
        chosen = {**chosen, **{k:v for k,v in structured_urls.items() if k not in chosen}}
    else:
        chosen = structured_urls
    if not chosen:
        raise ValueError("No verified product-gallery images")
    return list(chosen.values())

def read(slug):
    response = requests.get(BASE + slug, headers=HEADERS, timeout=25)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    structured = []
    for tag in soup.select('script[type="application/ld+json"]'):
        try:
            structured.extend(json_products(json.loads(tag.string or tag.get_text())))
        except (ValueError, TypeError):
            pass
    # Prefer visible full description over potentially truncated SEO metadata.
    candidates = []
    for selector in ['[itemprop="description"]', '#product-description', '.product-description', '.product__description', '.product-description-content', '#description', '#product_description', '.product_description', '[id*="description"]']:
        for node in soup.select(selector):
            if node.name not in ("meta", "script", "input", "a", "button"):
                value = clean(BeautifulSoup(str(node), "html.parser"))
                if 30 <= len(value) <= 25000:
                    candidates.append(value)
    # Theme-independent fallback: find a Description tab/heading and read its panel.
    for label in soup.find_all(string=re.compile(r"^\s*Descripci[oó]n\s*$", re.I)):
        parent = label.parent
        target = parent.get("aria-controls") or parent.get("data-bs-target") or parent.get("data-target") or parent.get("href")
        if target:
            panel = soup.find(id=target.lstrip("#"))
            if panel:
                candidates.append(clean(BeautifulSoup(str(panel), "html.parser")))
        for sib in parent.next_siblings:
            if getattr(sib, "name", None) in ("div", "section", "article"):
                value = clean(BeautifulSoup(str(sib), "html.parser"))
                if len(value) >= 40:
                    candidates.append(value)
                    break
    for p in structured:
        if p.get("description"):
            candidates.append(clean(BeautifulSoup(html.unescape(str(p["description"])), "html.parser")))
    valid = []
    for value in candidates:
        value = re.sub(r"^Descripci[oó]n\s*\n", "", value, flags=re.I)
        value = re.split(r"\n(?:Si quieres más información sobre este producto|También te puede interesar|Sobre OCEANIC ROCKS)", value, maxsplit=1, flags=re.I)[0].strip()
        if 25 <= len(value) <= 25000 and not re.search(r"Seguir comprando|Filtrar por|Política de Privacidad", value, re.I):
            valid.append(value)
    if not valid:
        raise ValueError("No reliable product description")
    return {"description": max(valid, key=len), "source": response.url, "photos": product_photos(soup, structured, response.url)}

def main():
    old = json.loads(OUT.read_text()) if OUT.exists() else {"products": {}}
    rows = dict(old.get("products", {}))
    errors = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {pool.submit(read, slug): slug for slug in SLUGS}
        for task in concurrent.futures.as_completed(jobs):
            slug = jobs[task]
            try:
                rows[slug] = task.result()
                print(slug, len(rows[slug]["description"]), "photos", len(rows[slug]["photos"]), "ids", [re.search(r"/image/(\d+)", u).group(1) for u in rows[slug]["photos"]])
            except Exception as e:
                errors[slug] = str(e)
                print("ERROR", slug, e, file=sys.stderr)
    result = {"updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "expected": len(SLUGS), "verified_this_run": len(SLUGS)-len(errors), "errors": errors, "products": rows}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    if not rows:
        raise SystemExit("No descriptions retrieved; check store connectivity and theme.")

if __name__ == "__main__":
    main()
