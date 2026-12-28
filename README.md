# donlucio.it

Sito della Tenuta Don Lucio, olio extravergine di Cisternino (Valle d'Itria). Due linee: Riserva di Contrada e Selezione Valle d'Itria.

The previous teaser page has been replaced by a bilingual Italian / English brand site. Public pages are static HTML, CSS, and JavaScript. After editing `js/copy.json`, run `python3 tools/build_pages.py` so Italian and English stay in sync.

`/` is English, including for crawlers and social previews. Visitors whose browser languages include Italian are sent to `/it/` before the English page paints, unless they chose English. Choosing EN or IT stores `donlucio_lang`, and `?lang=en` keeps the English page. Old `/en/` links redirect to `/`.

## What is in the repo

- `index.html`, `it/index.html`, `en/index.html`, `css/site.css`, `js/site.js`: the public site
- `js/copy.json`: Italian and English copy
- `tools/build_pages.py`: writes both language pages from that copy
- `llms.txt`: short factual summary for AI crawlers
- `brand/logo/`: evolved SVG logo for the website and bottle labels
- `tenuta-don-lucio-logo.png`: original raster logo, preserved
- `icon-fb.png`, `icon-ig.png`: original social icons
- `assets/products/`: product, hero, and estate photographs
- `CNAME`: custom domain `donlucio.it`

## Preview locally

```bash
python3 -m http.server 4173
```

Then open `http://127.0.0.1:4173` for English and `http://127.0.0.1:4173/it/` for Italian.

After editing `js/copy.json`, rebuild both pages:

```bash
python3 tools/build_pages.py
```

## Deploy

This is a plain static site. Every public path is relative, so the same files work at `https://donlucio.it/`.

GitHub Pages:

- `CNAME` at the repository root contains `donlucio.it`
- `.nojekyll` keeps Pages from running Jekyll over the static files
- `.github/workflows/deploy.yml` publishes the site root on push to `master`, including `CNAME`

In the repository Pages settings, set the source to **GitHub Actions**, then set the custom domain to `donlucio.it`. The workflow artifact includes the `CNAME` file so the custom domain stays attached.

## Swap in the real photographs

Replace these files, keeping the same names:

| Slot | File | Intended subject |
| --- | --- | --- |
| Hero, desktop | `assets/products/hero-trio-tavola.jpg` | Riserva and Selezione on a dry-stone wall overlooking the Valle d'Itria |
| Hero, mobile | `assets/products/hero-mobile.jpg` | Same table scene in a 9:16 crop, with open sky above for the headline |
| Riserva card | `assets/products/riserva-500ml.jpg` | 500 ml Riserva di Contrada |
| Selezione card | `assets/products/selezione-750ml.jpg` | 750 ml Selezione Valle d'Itria |
| 5 L Bag-in-Box card | `assets/products/bag-in-box-5l.jpg` | 5 L natural kraft Bag-in-Box of Selezione Valle d'Itria |
| La Riserva | `assets/products/tenuta-riserva-notte.jpg` | Tenuta Don Lucio at dusk: illuminated staircase, dry-stone walls, and olive groves |

Share previews currently use `assets/products/hero-trio-tavola.jpg` (1280×720). Update that file, or point `og:image` at a new crop, if the share image should change.

## Update contact details

The live contact block is in `index.html`, section `#contatti`. The footer keeps the legal line, Maps, and social links. Current verified details:

- Facebook: https://www.facebook.com/tenutadonlucio
- Instagram: https://www.instagram.com/tenutadonlucio/
- X: https://x.com/tenutadonlucio
- Address: Contrada Pozzo Palombo 1/B, 72014 Cisternino (BR), Puglia
- Maps: https://maps.app.goo.gl/V1RwNQotBxVMccs56?g_st=ic
- Phone: +39 347 620 3127
- P.IVA: 02311260745

No public email address was confirmed. When one exists, add it to the contact list and to the README.

## Two lines

The house sells two oils by pre-order. Payment is not taken on the site. Availability and shipping are confirmed on WhatsApp or by phone.

- **Riserva di Contrada**, 500 ml, €28. Oil from one family parcel at Contrada Pozzo Palombo, Cisternino: Ogliarola, Cellina, and Leccino. The grove is tended naturally, without synthetic pesticides. Olives are picked by hand from the tree, never from the ground. Latest harvest: **November 2026**, bottled in dark UVAG glass. Used raw at the table.
- **Selezione Valle d'Itria**, 750 ml, €19. Certified extra virgin olive oil from the Valle d'Itria, with a traceable batch code on the label. For everyday cooking.
- **Bag-in-Box 5 L**, 5 L, €69 until 15 January 2027. Selezione Valle d'Itria in a natural kraft Bag-in-Box, €13.80 per litre.

Product photographs are in `assets/products/`.

Mill notes stay off the public Riserva section until the family supplies them. When they exist, add them to `js/copy.json` and the Riserva fact strip, then rebuild both pages.

Do not add acidity percentages, polyphenol mg/kg figures, DOP, certified farming claims, or awards unless they are documented. Describe natural grove work through the farming practices themselves. Do not assign the family-grove varieties or vintage dates to Selezione unless the family confirms them. Do not name a production partner or a town of origin for Selezione unless the family confirms it.

## Logo for the bottle

See `brand/logo/README.md`. Hand the printer:

- cream paper: `brand/logo/lockup-bottle-ink.svg`
- dark glass: `brand/logo/lockup-bottle-cream.svg` or `lockup-bottle-gold.svg`
- seal / neck: `brand/logo/seal-ink.svg`
