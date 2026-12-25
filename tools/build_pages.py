#!/usr/bin/env python3
"""Bake Italian copy into index.html and write the English page at en/index.html."""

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


def english_page(html: str) -> str:
    html = re.sub(r'\s*<script id="lang-redirect">.*?</script>', "", html, count=1, flags=re.S)
    html = html.replace('<html lang="it">', '<html lang="en">', 1)
    html = html.replace(
        'content="Riserva di Contrada e Selezione Valle d\'Itria sul muretto a secco, con burrata e la Valle d\'Itria"',
        'content="Riserva di Contrada and Selezione Valle d\'Itria on a dry-stone wall, with burrata and the Valle d\'Itria"',
    )
    html = html.replace(
        '<link rel="canonical" href="https://donlucio.it/" />',
        '<link rel="canonical" href="https://donlucio.it/en/" />',
        1,
    )
    html = html.replace(
        '<meta property="og:url" content="https://donlucio.it/" />',
        '<meta property="og:url" content="https://donlucio.it/en/" />',
        1,
    )
    html = re.sub(r'(<meta property="og:locale" content=")[^"]+(")', r"\1en_GB\2", html, count=1)
    html = re.sub(r'(<meta property="og:locale:alternate" content=")[^"]+(")', r"\1it_IT\2", html, count=1)
    html = html.replace('"url": "https://donlucio.it/",\n            "name": "Riserva di Contrada"', '"url": "https://donlucio.it/en/",\n            "name": "Riserva di Contrada"')
    html = html.replace('"url": "https://donlucio.it/",\n            "name": "Selezione Valle d\'Itria"', '"url": "https://donlucio.it/en/",\n            "name": "Selezione Valle d\'Itria"')
    html = html.replace('"url": "https://donlucio.it/",\n            "name": "Latta 5 L"', '"url": "https://donlucio.it/en/",\n            "name": "5 L Tin"')
    html = html.replace('"url": "https://donlucio.it/#linee"', '"url": "https://donlucio.it/en/#linee"')
    html = html.replace(
        '"description": "Olio di un solo appezzamento a Contrada Pozzo Palombo, Cisternino. Ogliarola, Cellina e Leccino raccolte a mano direttamente dall\'albero, mai da terra. Uliveto coltivato in modo naturale, senza pesticidi di sintesi. Raccolto novembre 2026, già imbottigliato in vetro UVAG scuro. Bottiglia da 500 ml. Si usa a crudo."',
        '"description": "Oil from one family parcel in Cisternino, Itria Valley (Puglia), at Contrada Pozzo Palombo. Ogliarola, Cellina and Leccino picked by hand straight from the tree, never from the ground. Grove tended naturally, without synthetic pesticides. November 2026 harvest, bottled in dark UVAG glass. 500 ml bottle. Used raw at the table."',
    )
    html = html.replace(
        '"description": "Olio extravergine di oliva certificato della Valle d\'Itria, con codice di tracciabilità del lotto in etichetta. Bottiglia da 750 ml in vetro scuro. Per la cucina di tutti i giorni."',
        '"description": "Certified extra virgin olive oil from the Itria Valley in Puglia, Italy, with a traceable batch code on the label. 750 ml dark-glass bottle. For everyday cooking."',
    )
    html = html.replace(
        '"description": "Selezione Valle d\'Itria in latta da 5 litri: zero luce, non si rompe in spedizione e il miglior prezzo al litro. Comoda per ricaricare la bottiglia di casa."',
        '"description": "Selezione Valle d\'Itria from the Itria Valley in a 5-litre tin: lightproof, unbreakable in transit, and our best price per litre. Ideal for refilling your everyday kitchen bottle."',
    )
    html = html.replace('"name": "Contenitore"', '"name": "Container"')
    html = html.replace('"value": "Banda stagnata opaca"', '"value": "Matte tinplate"')
    html = html.replace('"name": "Formato"', '"name": "Size"')
    html = html.replace('"category": "Olio extravergine di oliva"', '"category": "Extra virgin olive oil"')
    html = html.replace('"name": "Linea"', '"name": "Line"')
    html = html.replace('"name": "Uso"', '"name": "Use"')
    html = html.replace('"value": "Condimento a crudo"', '"value": "Dressing at the table"')
    html = html.replace('"value": "Cucina di tutti i giorni"', '"value": "Everyday cooking"')
    html = html.replace('"name": "Olive"', '"name": "Olives"')
    html = html.replace('"name": "Origine"', '"name": "Origin"')
    html = html.replace('"name": "Appezzamento"', '"name": "Parcel"')
    html = html.replace('"value": "Un solo campo di famiglia"', '"value": "One family field"')
    html = html.replace('"name": "Raccolta"', '"name": "Harvest"')
    html = html.replace('"value": "Novembre 2026, a mano dall\'albero"', '"value": "November 2026, picked by hand from the tree"')
    html = html.replace('"name": "Coltivazione"', '"name": "Cultivation"')
    html = html.replace('"value": "Naturale, senza pesticidi di sintesi"', '"value": "Natural, without synthetic pesticides"')
    html = html.replace('"name": "Bottiglia"', '"name": "Bottle"')
    html = html.replace('"value": "Vetro UVAG scuro"', '"value": "Dark UVAG glass"')
    html = html.replace('"name": "Annata"', '"name": "Batch"')
    html = html.replace('"value": "Novembre 2026"', '"value": "November 2026"')
    html = html.replace('"name": "Territorio"', '"name": "Territory"')
    html = html.replace('"name": "Certificazione"', '"name": "Certification"')
    html = html.replace('"value": "Olio extravergine di oliva certificato"', '"value": "Certified extra virgin olive oil"')
    html = html.replace('"name": "Tracciabilità"', '"name": "Traceability"')
    html = html.replace('"value": "Codice di lotto in etichetta"', '"value": "Batch code on the label"')

    html = html.replace(
        '''<nav class="lang" aria-label="Lingua / Language">
            <a href="./" hreflang="it" lang="it" aria-current="page">IT</a>
            <a href="en/" hreflang="en" lang="en">EN</a>
          </nav>''',
        '''<nav class="lang" aria-label="Lingua / Language">
            <a href="../" hreflang="it" lang="it">IT</a>
            <a href="./" hreflang="en" lang="en" aria-current="page">EN</a>
          </nav>''',
    )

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
        "€75",
        "€15/L",
        "−41%",
        "2027-01-15",
        "hero-trio-tavola.jpg",
        "hero-mobile.jpg",
        "tenuta-riserva-notte.jpg",
        "latta-5l.jpg",
        'media="(max-width: 768px)"',
        "qty-latta",
        "api.whatsapp.com/send?phone=393476203127",
        "maps.app.goo.gl/V1RwNQotBxVMccs56",
        "UVAG",
        "2026",
    ):
        if required not in html:
            raise SystemExit(f"{label} missing {required}")


def main() -> None:
    italian = apply_copy(TEMPLATE, "it")
    english = english_page(apply_copy(TEMPLATE, "en"))
    assert_clean(italian, "index.html")
    assert_clean(english, "en/index.html")
    for phrase in (
        "dall'albero",
        "mai da terra",
        "pesticidi di sintesi",
        "un solo appezzamento",
        "trattamenti chimici",
    ):
        if phrase not in italian.lower():
            raise SystemExit(f"index.html missing {phrase}")
    for phrase in (
        "from the tree",
        "from the ground",
        "synthetic pesticides",
        "one parcel",
        "chemical treatments",
    ):
        if phrase not in english.lower():
            raise SystemExit(f"en/index.html missing {phrase}")
    if 'id="lang-redirect"' not in italian or "donlucio_lang" not in italian:
        raise SystemExit("index.html missing the language redirect")
    if 'id="lang-redirect"' in english or "navigator.languages" in english:
        raise SystemExit("en/index.html must not redirect visitors away from English")
    if "Dalla nostra collina in Puglia, dritto in tavola." not in italian:
        raise SystemExit("index.html missing the hillside hero headline")
    if "From our hillside in Puglia, straight to your table." not in english:
        raise SystemExit("en/index.html missing the hillside hero headline")
    if "Olive raccolte a mano direttamente dall'albero a Cisternino, in Puglia" not in italian:
        raise SystemExit("index.html missing the Puglia hero lead")
    if "Hand-picked straight from the tree in Cisternino, Puglia, Italy" not in english:
        raise SystemExit("en/index.html missing the Puglia hero lead")
    if "Olio extravergine dalla Puglia" not in italian or "Puglia, Italy" not in english:
        raise SystemExit("titles must anchor the site in Puglia")
    if english.count("Itria Valley") < 3:
        raise SystemExit("en/index.html product copy must mention Itria Valley")
    if "Selezione Valle d'Itria" not in english:
        raise SystemExit("en/index.html must keep the Italian product name")
    for label, html in (("index.html", italian), ("en/index.html", english)):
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
    if "Latta 5 L" not in italian or "Prenota la latta" not in italian:
        raise SystemExit("index.html missing the 5 L tin")
    if "5 L Tin" not in english or "Pre-order 5 L tin" not in english:
        raise SystemExit("en/index.html missing the 5 L tin")
    if "−41% · fino al 15 gennaio" not in italian or "Offerta di lancio fino al 15 gennaio 2027" not in italian:
        raise SystemExit("index.html missing the tin launch offer")
    if "−41% · until 15 Jan" not in english or "Launch offer until 15 January 2027" not in english:
        raise SystemExit("en/index.html missing the tin launch offer")
    if '"price": "75"' not in italian or '"priceValidUntil": "2027-01-15"' not in italian:
        raise SystemExit("index.html missing the tin offer price")
    if '"price": "75"' not in english or '"priceValidUntil": "2027-01-15"' not in english:
        raise SystemExit("en/index.html missing the tin offer price")
    for label, html in (("index.html", italian), ("en/index.html", english)):
        for banned in (
            "3 L",
            "€48",
            "latta-3l",
            "Il Duo",
            "€44",
            "qty-duo",
            "duo-tavola.jpg",
            "hero-cisternino.webp",
            "hero-bottles",
            "Wikimedia Commons",
            "assets/photos/",
        ):
            if banned in html:
                raise SystemExit(f"{label} still mentions {banned}")
        cards = re.findall(r'<article class="line-card shop-card" id="([^"]+)"', html)
        if cards != ["riserva", "selezione", "latta"]:
            raise SystemExit(f"{label} shop cards are {cards}")
    if "Raccolto novembre 2026, già imbottigliato in vetro UVAG scuro." not in italian:
        raise SystemExit("index.html missing the November 2026 harvest")
    if "November 2026 harvest, bottled in dark UVAG glass." not in english:
        raise SystemExit("en/index.html missing the November 2026 harvest")
    if "factNextLabel" in italian or "factNextLabel" in english:
        raise SystemExit("next-batch fact is still on the page")
    for label, html in (("index.html", italian), ("en/index.html", english)):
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
    (ROOT / "index.html").write_text(italian, encoding="utf-8")
    out = ROOT / "en"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(english, encoding="utf-8")
    print("wrote index.html and en/index.html")


if __name__ == "__main__":
    main()
