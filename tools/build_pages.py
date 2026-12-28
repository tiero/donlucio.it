#!/usr/bin/env python3
"""Bake English copy into index.html, write Italian at it/index.html, and keep /en/ redirecting home."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COPY = json.loads((ROOT / "js" / "copy.json").read_text(encoding="utf-8"))
TEMPLATE = (ROOT / "index.html").read_text(encoding="utf-8")

I18N_RE = re.compile(
    r'(<([a-zA-Z0-9]+)([^>]*\sdata-i18n="([^"]+)"[^>]*)>)(.*?)(</\2>)',
    re.S,
)
ARIA_RE = re.compile(r'(data-i18n-aria="([^"]+)"[^>]*aria-label=")([^"]*)(")')
ALT_RE = re.compile(r'(data-i18n-alt="([^"]+)"[^>]*\salt=")([^"]*)(")')
ALT_RE_FLIPPED = re.compile(r'(\salt=")([^"]*)("[^>]*data-i18n-alt="([^"]+)")')

EN_NAV = """<nav class="lang" aria-label="Lingua / Language">
            <a href="./" hreflang="en" lang="en" aria-current="page">EN</a>
            <a href="it/" hreflang="it" lang="it">IT</a>
          </nav>"""

IT_NAV = """<nav class="lang" aria-label="Lingua / Language">
            <a href="../" hreflang="en" lang="en">EN</a>
            <a href="./" hreflang="it" lang="it" aria-current="page">IT</a>
          </nav>"""

EN_REDIRECT = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <title>Tenuta Don Lucio | Extra virgin olive oil from Puglia, Italy</title>
    <link rel="canonical" href="https://donlucio.it/" />
    <meta name="robots" content="noindex" />
    <meta http-equiv="refresh" content="0; url=../?lang=en" />
    <script>
      try {
        localStorage.setItem("donlucio_lang", "en");
      } catch (e) {}
      var dest = new URL("../", window.location.href);
      var params = new URLSearchParams(window.location.search);
      params.set("lang", "en");
      dest.search = params.toString();
      dest.hash = window.location.hash;
      window.location.replace(dest.href);
    </script>
  </head>
  <body>
    <p><a href="../?lang=en">Tenuta Don Lucio</a></p>
  </body>
</html>
"""


def apply_copy(html: str, lang: str) -> str:
    strings = COPY[lang]
    missing: list[str] = []

    def replace_text(match: re.Match[str]) -> str:
        key = match.group(4)
        if key not in strings:
            missing.append(key)
            return match.group(0)
        return f"{match.group(1)}{strings[key]}{match.group(6)}"

    html = I18N_RE.sub(replace_text, html)

    def replace_aria(match: re.Match[str]) -> str:
        key = match.group(2)
        if key not in strings:
            missing.append(key)
            return match.group(0)
        return f"{match.group(1)}{strings[key]}{match.group(4)}"

    html = ARIA_RE.sub(replace_aria, html)

    def replace_alt(match: re.Match[str]) -> str:
        key = match.group(2)
        if key not in strings:
            missing.append(key)
            return match.group(0)
        return f"{match.group(1)}{strings[key]}{match.group(4)}"

    html = ALT_RE.sub(replace_alt, html)

    def replace_alt_flipped(match: re.Match[str]) -> str:
        key = match.group(4)
        if key not in strings:
            missing.append(key)
            return match.group(0)
        return f"{match.group(1)}{strings[key]}{match.group(3)}"

    html = ALT_RE_FLIPPED.sub(replace_alt_flipped, html)

    html = re.sub(r"<title>.*?</title>", f"<title>{strings['title']}</title>", html, count=1, flags=re.S)
    html = re.sub(
        r'(<meta\s+name="description"\s+content=")(.*?)(")',
        rf"\1{strings['description']}\3",
        html,
        count=1,
        flags=re.S,
    )
    html = re.sub(
        r'(<meta property="og:title" content=")(.*?)(")',
        rf"\1{strings['ogTitle']}\3",
        html,
        count=1,
    )
    html = re.sub(
        r'(<meta\s+property="og:description"\s+content=")(.*?)(")',
        rf"\1{strings['ogDescription']}\3",
        html,
        count=1,
        flags=re.S,
    )
    html = re.sub(
        r'(<meta property="og:image:alt" content=")(.*?)(")',
        rf"\1{strings['ogImageAlt']}\3",
        html,
        count=1,
    )
    html = re.sub(
        r'(<meta name="twitter:title" content=")(.*?)(")',
        rf"\1{strings['ogTitle']}\3",
        html,
        count=1,
    )
    html = re.sub(
        r'(<meta\s+name="twitter:description"\s+content=")(.*?)(")',
        rf"\1{strings['ogDescription']}\3",
        html,
        count=1,
        flags=re.S,
    )

    if missing:
        raise SystemExit(f"missing copy keys for {lang}: {sorted(set(missing))}")
    return html


def replace_nav(html: str, nav: str) -> str:
    updated, count = re.subn(
        r'<nav class="lang" aria-label="Lingua / Language">.*?</nav>',
        nav,
        html,
        count=1,
        flags=re.S,
    )
    if count != 1:
        raise SystemExit("language switcher missing")
    return updated


def english_page(html: str) -> str:
    html = html.replace('<html lang="it">', '<html lang="en">', 1)
    html = html.replace(
        'content="Riserva di Contrada e Selezione Valle d\'Itria sul muretto a secco, con burrata e la Valle d\'Itria"',
        'content="Riserva di Contrada and Selezione Valle d\'Itria on a dry-stone wall, with burrata and the Valle d\'Itria"',
    )
    html = html.replace(
        '<link rel="canonical" href="https://donlucio.it/it/" />',
        '<link rel="canonical" href="https://donlucio.it/" />',
        1,
    )
    html = html.replace(
        '<meta property="og:url" content="https://donlucio.it/it/" />',
        '<meta property="og:url" content="https://donlucio.it/" />',
        1,
    )
    html = re.sub(r'(<meta property="og:locale" content=")[^"]+(")', r"\1en_GB\2", html, count=1)
    html = re.sub(r'(<meta property="og:locale:alternate" content=")[^"]+(")', r"\1it_IT\2", html, count=1)
    return replace_nav(html, EN_NAV)


def italian_page(html: str) -> str:
    html = re.sub(r'\s*<script id="lang-redirect">.*?</script>', "", html, count=1, flags=re.S)
    html = html.replace('<html lang="en">', '<html lang="it">', 1)
    html = html.replace(
        'content="Riserva di Contrada and Selezione Valle d\'Itria on a dry-stone wall, with burrata and the Valle d\'Itria"',
        'content="Riserva di Contrada e Selezione Valle d\'Itria sul muretto a secco, con burrata e la Valle d\'Itria"',
    )
    html = html.replace(
        '<link rel="canonical" href="https://donlucio.it/" />',
        '<link rel="canonical" href="https://donlucio.it/it/" />',
        1,
    )
    html = html.replace(
        '<link rel="alternate" hreflang="en" href="https://donlucio.it/" />\n    <link rel="alternate" hreflang="it" href="https://donlucio.it/it/" />\n    <link rel="alternate" hreflang="x-default" href="https://donlucio.it/" />',
        '<link rel="alternate" hreflang="it" href="https://donlucio.it/it/" />\n    <link rel="alternate" hreflang="en" href="https://donlucio.it/" />\n    <link rel="alternate" hreflang="x-default" href="https://donlucio.it/" />',
        1,
    )
    html = html.replace(
        '<meta property="og:url" content="https://donlucio.it/" />',
        '<meta property="og:url" content="https://donlucio.it/it/" />',
        1,
    )
    html = re.sub(r'(<meta property="og:locale" content=")[^"]+(")', r"\1it_IT\2", html, count=1)
    html = re.sub(r'(<meta property="og:locale:alternate" content=")[^"]+(")', r"\1en_GB\2", html, count=1)
    html = html.replace('"url": "https://donlucio.it/riserva/"', '"url": "https://donlucio.it/it/riserva/"')
    html = html.replace('"url": "https://donlucio.it/selezione/"', '"url": "https://donlucio.it/it/selezione/"')
    html = html.replace(
        '"description": "Oil from one family parcel in Cisternino, Itria Valley (Puglia), at Contrada Pozzo Palombo. Ogliarola, Cellina and Leccino picked by hand straight from the tree, never from the ground. Grove tended naturally, without synthetic pesticides. November 2026 harvest, bottled in dark UVAG glass. 500 ml bottle. Used raw at the table."',
        '"description": "Olio di un solo appezzamento a Contrada Pozzo Palombo, Cisternino. Ogliarola, Cellina e Leccino raccolte a mano direttamente dall\'albero, mai da terra. Uliveto coltivato in modo naturale, senza pesticidi di sintesi. Raccolto novembre 2026, già imbottigliato in vetro UVAG scuro. Bottiglia da 500 ml. Si usa a crudo."',
    )
    html = html.replace(
        '"description": "Certified extra virgin olive oil from the Itria Valley in Puglia, Italy, with a traceable batch code on the label. 750 ml dark-glass bottle. For everyday cooking."',
        '"description": "Olio extravergine di oliva certificato della Valle d\'Itria, con codice di tracciabilità del lotto in etichetta. Bottiglia da 750 ml in vetro scuro. Per la cucina di tutti i giorni."',
    )
    html = html.replace(
        '"description": "Our Selezione Valle d\'Itria from the Itria Valley in a 5-litre Bag-in-Box: the vacuum pouch keeps air and light out even after opening, and ships without breaking. Pour straight from the tap to refill your kitchen bottle."',
        '"description": "La nostra Selezione Valle d\'Itria in Bag-in-Box da 5 litri: la sacca sottovuoto tiene fuori aria e luce anche dopo l\'apertura e viaggia senza rompersi. Comodo col rubinetto per ricaricare la bottiglia di casa."',
    )
    html = html.replace('"name": "Container"', '"name": "Contenitore"')
    html = html.replace('"value": "Natural kraft Bag-in-Box"', '"value": "Bag-in-Box in cartone naturale"')
    html = html.replace('"name": "Size"', '"name": "Formato"')
    html = html.replace('"category": "Extra virgin olive oil"', '"category": "Olio extravergine di oliva"')
    html = html.replace('"name": "Line"', '"name": "Linea"')
    html = html.replace('"name": "Use"', '"name": "Uso"')
    html = html.replace('"value": "Dressing at the table"', '"value": "Condimento a crudo"')
    html = html.replace('"value": "Everyday cooking"', '"value": "Cucina di tutti i giorni"')
    html = html.replace('"name": "Olives"', '"name": "Olive"')
    html = html.replace('"name": "Origin"', '"name": "Origine"')
    html = html.replace('"name": "Parcel"', '"name": "Appezzamento"')
    html = html.replace('"value": "One family field"', '"value": "Un solo campo di famiglia"')
    html = html.replace('"name": "Harvest"', '"name": "Raccolta"')
    html = html.replace('"value": "November 2026, picked by hand from the tree"', '"value": "Novembre 2026, a mano dall\'albero"')
    html = html.replace('"name": "Cultivation"', '"name": "Coltivazione"')
    html = html.replace('"value": "Natural, without synthetic pesticides"', '"value": "Naturale, senza pesticidi di sintesi"')
    html = html.replace('"name": "Bottle"', '"name": "Bottiglia"')
    html = html.replace('"value": "Dark UVAG glass"', '"value": "Vetro UVAG scuro"')
    html = html.replace('"name": "Batch"', '"name": "Annata"')
    html = html.replace('"value": "November 2026"', '"value": "Novembre 2026"')
    html = html.replace('"name": "Territory"', '"name": "Territorio"')
    html = html.replace('"name": "Certification"', '"name": "Certificazione"')
    html = html.replace('"value": "Certified extra virgin olive oil"', '"value": "Olio extravergine di oliva certificato"')
    html = html.replace('"name": "Traceability"', '"name": "Tracciabilità"')
    html = html.replace('"value": "Batch code on the label"', '"value": "Codice di lotto in etichetta"')
    html = replace_nav(html, IT_NAV)

    prefixes = (
        "brand/",
        "assets/",
        "css/",
        "js/",
        "icon-fb.png",
        "icon-ig.png",
        "apple-touch-icon.png",
    )
    for prefix in prefixes:
        html = html.replace(f'href="{prefix}', f'href="../{prefix}')
        html = html.replace(f'src="{prefix}', f'src="../{prefix}')
        html = html.replace(f'srcset="{prefix}', f'srcset="../{prefix}')
    return html


def assert_clean(html: str, label: str) -> None:
    lowered = html.lower()
    for banned in (
        "coratina",
        "monocultivar",
        "due oli. una tavola",
        "two oils. one table",
        "veduta di luogo",
        "a view of the area",
        "a small yearly allocation",
        "sul morbido",
        "profumo, equilibrio",
        "fragrance, balance",
        "verde chiaro",
        "erbe, mandorla",
        "fasano",
        "cooperativa",
        "cooperative",
        "biologico",
        "organic",
        "biodinamico",
        "biodynamic",
        "prossimo lotto",
        "next batch",
    ):
        if banned in lowered:
            raise SystemExit(f"{label} still mentions {banned}")
    for required in (
        "Ogliarola",
        "Cellina",
        "Leccino",
        "Riserva di Contrada",
        "Selezione Valle d'Itria",
        "€28",
        "€19",
        "€69",
        "2027-01-15",
        "hero-trio-tavola.jpg",
        "hero-ultrawide.jpg",
        "hero-mobile.jpg",
        "tenuta-riserva-notte.jpg",
        "bag-in-box-5l.jpg",
        'media="(max-width: 768px)"',
        'media="(min-width: 1440px), (min-aspect-ratio: 18/10)"',
        "qty-latta",
        "api.whatsapp.com/send?phone=393476203127",
        "maps.app.goo.gl/V1RwNQotBxVMccs56",
        "UVAG",
        "2026",
    ):
        if required not in html:
            raise SystemExit(f"{label} missing {required}")


def main() -> None:
    english = english_page(apply_copy(TEMPLATE, "en"))
    italian = italian_page(apply_copy(TEMPLATE, "it"))
    assert_clean(english, "index.html")
    assert_clean(italian, "it/index.html")
    for phrase in (
        "from the tree",
        "from the ground",
        "synthetic pesticides",
        "family parcel",
        "chemical treatments",
    ):
        if phrase not in english.lower():
            raise SystemExit(f"index.html missing {phrase}")
    for phrase in (
        "dall'albero",
        "mai da terra",
        "pesticidi di sintesi",
        "un solo appezzamento",
        "trattamenti chimici",
    ):
        if phrase not in italian.lower():
            raise SystemExit(f"it/index.html missing {phrase}")
    if 'id="lang-redirect"' not in english or "donlucio_lang" not in english or "donlucio_auto_redir" not in english:
        raise SystemExit("index.html missing the language redirect")
    if 'get("lang") === "en"' not in english:
        raise SystemExit("index.html must keep ?lang=en on the English page")
    if 'id="lang-redirect"' in italian or "navigator.languages" in italian:
        raise SystemExit("it/index.html must not redirect visitors away from Italian")
    if '<html lang="en">' not in english or '<html lang="it">' not in italian:
        raise SystemExit("language pages have the wrong html lang")
    if 'hreflang="it" href="https://donlucio.it/it/"' not in english or 'hreflang="en" href="https://donlucio.it/"' not in english:
        raise SystemExit("index.html hreflang is wrong")
    if 'hreflang="it" href="https://donlucio.it/it/"' not in italian or 'canonical" href="https://donlucio.it/it/"' not in italian:
        raise SystemExit("it/index.html canonical or hreflang is wrong")
    if 'href="it/" hreflang="it"' not in english or 'href="../" hreflang="en"' not in italian:
        raise SystemExit("language switcher links are wrong")
    if "From our hillside in Puglia, straight to your table." not in english:
        raise SystemExit("index.html missing the hillside hero headline")
    if "Dalla nostra collina in Puglia, dritto in tavola." not in italian:
        raise SystemExit("it/index.html missing the hillside hero headline")
    if "Hand-picked straight from the tree in Cisternino, Puglia, Italy" not in english:
        raise SystemExit("index.html missing the Puglia hero lead")
    if "Olive raccolte a mano direttamente dall'albero a Cisternino, in Puglia" not in italian:
        raise SystemExit("it/index.html missing the Puglia hero lead")
    if "Puglia, Italy" not in english or "Olio extravergine dalla Puglia" not in italian:
        raise SystemExit("titles must anchor the site in Puglia")
    if english.count("Itria Valley") < 3:
        raise SystemExit("index.html product copy must mention Itria Valley")
    if "Selezione Valle d'Itria" not in english:
        raise SystemExit("index.html must keep the Italian product name")
    if 'src="../' in english or 'href="../assets/' in english or 'href="css/' not in english:
        raise SystemExit("index.html asset paths must stay at the site root")
    if 'src="../assets/' not in italian or 'href="../css/site.css"' not in italian:
        raise SystemExit("it/index.html asset paths must be relative to /it/")
    for label, html in (("index.html", english), ("it/index.html", italian)):
        hero = re.search(r'<section class="hero".*?</section>', html, re.S)
        if not hero or "Contrada Pozzo Palombo" in hero.group(0):
            raise SystemExit(f"{label} hero still names Contrada Pozzo Palombo")
        for attr in (
            r"<title>(.*?)</title>",
            r'name="description"\s+content="(.*?)"',
            r'property="og:title"\s+content="(.*?)"',
            r'property="og:description"\s+content="(.*?)"',
            r'name="twitter:title"\s+content="(.*?)"',
            r'name="twitter:description"\s+content="(.*?)"',
        ):
            match = re.search(attr, html, re.S)
            if not match or "Contrada Pozzo Palombo" in match.group(1) or "Valle d'Itria" in match.group(1):
                raise SystemExit(f"{label} title or description still uses a local place name")
            if "Puglia" not in match.group(1):
                raise SystemExit(f"{label} title or description missing Puglia")
    if 'href="riserva/"' not in english or english.count('data-i18n="learnMore"') != 3:
        raise SystemExit("index.html missing Learn more links to the landing pages")
    if 'href="selezione/"' not in english or 'data-i18n="exploreRiserva"' not in english:
        raise SystemExit("index.html missing the Riserva story link")
    if "Learn more" not in english:
        raise SystemExit("index.html missing English landing-page link copy")
    if 'href="riserva/"' not in italian or 'href="selezione/"' not in italian:
        raise SystemExit("it/index.html missing landing-page links")
    if "Scopri di più" not in italian:
        raise SystemExit("it/index.html missing Italian landing-page link copy")
    if "Bag-in-Box 5 L" not in english or "Pre-order 5 L box" not in english:
        raise SystemExit("index.html missing the 5 L Bag-in-Box")
    if "Bag-in-Box 5 L" not in italian or "Pre-ordina Bag-in-Box" not in italian:
        raise SystemExit("it/index.html missing the 5 L Bag-in-Box")
    if "shop-regular" not in english or "€79" not in english or "shop-regular" not in italian:
        raise SystemExit("home Bag-in-Box card missing the struck-through regular price")
    if "Launch offer" not in english or "Until 15 January 2027" not in english or "€13.80/L" not in english:
        raise SystemExit("index.html missing the Bag-in-Box launch offer")
    if "Offerta di lancio" not in italian or "Fino al 15 gennaio 2027" not in italian or "€13,80/L" not in italian:
        raise SystemExit("it/index.html missing the Bag-in-Box launch offer")
    for label, html in (("index.html", english), ("it/index.html", italian)):
        if "https://www.facebook.com/tenutadonlucio" not in html or "https://www.instagram.com/tenutadonlucio/" not in html:
            raise SystemExit(f"{label} missing Facebook or Instagram")
        if "https://x.com/tenutadonlucio" not in html or 'name="twitter:site" content="@tenutadonlucio"' not in html:
            raise SystemExit(f"{label} missing the official X profile")
        if 'property="og:image" content="https://donlucio.it/assets/og-donlucio.jpg"' not in html:
            raise SystemExit(f"{label} missing the Open Graph image")
        if 'name="twitter:image" content="https://donlucio.it/assets/og-donlucio.jpg"' not in html:
            raise SystemExit(f"{label} missing the Twitter image")
        if 'property="og:image:width" content="1200"' not in html or 'property="og:image:height" content="630"' not in html:
            raise SystemExit(f"{label} Open Graph image size is not 1200x630")
    if '"price": "69"' not in english or '"priceValidUntil": "2027-01-15"' not in english:
        raise SystemExit("index.html missing the Bag-in-Box offer price")
    if '"price": "69"' not in italian or '"priceValidUntil": "2027-01-15"' not in italian:
        raise SystemExit("it/index.html missing the Bag-in-Box offer price")
    for label, html in (("index.html", english), ("it/index.html", italian)):
        for banned in (
            "3 L",
            "€48",
            "latta-3l",
            "latta-5l",
            "Latta 5 L",
            "5 L Tin",
            "€75",
            "€15/L",
            "Il Duo",
            "€44",
            "qty-duo",
            "duo-tavola.jpg",
            "hero-cisternino.webp",
            "hero-bottles",
            "Wikimedia Commons",
            "assets/photos/",
            "https://donlucio.it/en/",
        ):
            if banned in html:
                raise SystemExit(f"{label} still mentions {banned}")
        cards = re.findall(r'<article class="line-card shop-card" id="([^"]+)"', html)
        if cards != ["riserva", "selezione", "latta"]:
            raise SystemExit(f"{label} shop cards are {cards}")
    if "November 2026 harvest, bottled in dark UVAG glass." not in english:
        raise SystemExit("index.html missing the November 2026 harvest")
    if "Raccolto novembre 2026, già imbottigliato in vetro UVAG scuro." not in italian:
        raise SystemExit("it/index.html missing the November 2026 harvest")
    if "factNextLabel" in english or "factNextLabel" in italian:
        raise SystemExit("next-batch fact is still on the page")
    for label, html in (("index.html", english), ("it/index.html", italian)):
        hero = re.search(r'<section class="hero".*?</section>', html, re.S)
        if not hero:
            raise SystemExit(f"{label} missing hero")
        hero_html = hero.group(0)
        for banned in ("€", "500 ml", "750 ml", "novembre", "november", "gennaio", "january"):
            if banned in hero_html.lower():
                raise SystemExit(f"{label} hero still mentions {banned}")
        for attr in (
            r'name="description"\s+content="(.*?)"',
            r'property="og:description"\s+content="(.*?)"',
            r'name="twitter:description"\s+content="(.*?)"',
        ):
            match = re.search(attr, html, re.S)
            if not match:
                raise SystemExit(f"{label} missing a description meta tag")
            meta = match.group(1)
            for banned in ("€", "500 ml", "750 ml"):
                if banned in meta:
                    raise SystemExit(f"{label} meta still mentions {banned}")
    if (
        'content="noindex"' not in EN_REDIRECT
        or "https://donlucio.it/" not in EN_REDIRECT
        or 'localStorage.setItem("donlucio_lang", "en")' not in EN_REDIRECT
        or 'params.set("lang", "en")' not in EN_REDIRECT
        or 'url=../?lang=en' not in EN_REDIRECT
    ):
        raise SystemExit("en/index.html redirect is incomplete")
    (ROOT / "index.html").write_text(english, encoding="utf-8")
    italian_dir = ROOT / "it"
    italian_dir.mkdir(exist_ok=True)
    (italian_dir / "index.html").write_text(italian, encoding="utf-8")
    english_dir = ROOT / "en"
    english_dir.mkdir(exist_ok=True)
    (english_dir / "index.html").write_text(EN_REDIRECT, encoding="utf-8")
    print("wrote index.html, it/index.html, and en/index.html")


if __name__ == "__main__":
    main()
