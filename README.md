# donlucio.it

Sito della Tenuta Don Lucio, olio extravergine di Cisternino (Valle d'Itria). Due linee: Riserva di Contrada e Selezione Valle d'Itria.

The previous teaser page has been replaced by a bilingual Italian / English brand site. Public pages are static HTML, CSS, and JavaScript. After editing `js/copy.json`, run `python3 tools/build_pages.py` so Italian and English stay in sync.

## What is in the repo

- `index.html`, `en/index.html`, `css/site.css`, `js/site.js` — the public site
- `js/copy.json` — Italian and English copy
- `tools/build_pages.py` — writes both language pages from that copy
- `llms.txt` — short factual summary for AI crawlers
- `brand/logo/` — evolved SVG logo for the website and bottle labels
- `tenuta-don-lucio-logo.png` — original raster logo, preserved
- `icon-fb.png`, `icon-ig.png` — original social icons
- `assets/photos/` — temporary place photography until the estate shoot arrives
- `CNAME` — custom domain `donlucio.it`

## Preview locally

```bash
python3 -m http.server 4173
```

Then open `http://127.0.0.1:4173` for Italian and `http://127.0.0.1:4173/en/` for English.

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
| Hero | `assets/photos/hero-cisternino.webp` | Estate, grove, or bottle in landscape |
| La terra | `assets/photos/land-valle.webp` | Contrada Pozzo Palombo / the land |
| Il raccolto | `assets/photos/grove-puglia.webp` | Harvest or olive trees of the tenuta |
| A tavola | `assets/photos/table-cisternino.webp` | Bread, friselle, oil at the table |
| La famiglia | `assets/photos/town-cisternino.webp` | Family, tenuta, or bottle |

Also update `assets/og.jpg` (1200×630) if the share image should change.

Until then, the current photographs are licensed views of Cisternino and Puglia. They are labelled on the site as place photography, not as pictures of the estate.

## Update contact details

The live contact block is in `index.html`, section `#contatti`, and in the footer. Current verified details:

- Facebook: https://www.facebook.com/tenutadonlucio
- Instagram: https://www.instagram.com/tenutadonlucio/
- Address: Contrada Pozzo Palombo 1/B, 72014 Cisternino (BR), Puglia
- Maps: https://maps.app.goo.gl/V1RwNQotBxVMccs56?g_st=ic
- Phone: +39 347 620 3127
- P.IVA: 02311260745

No public email address was confirmed. When one exists, add it to the contact list and to the README.

## Two lines

The house presents two oils, with no public prices on the site.

- **Riserva di Contrada** — finishing oil, limited edition. 100% from the family grove at Contrada Pozzo Palombo, Cisternino: Ogliarola, Cellina, and Leccino. Small annual allocation. Poured raw, at the end of a dish. Harvest is usually **November**. Milling and bottling follow in **January**. Latest batch: **January 2026**. Next batch: **January 2027**.
- **Selezione Valle d'Itria** — everyday line. Certified extra virgin olive oil, crafted and bottled in partnership with the Fasano farmers' cooperative. Same Valle d'Itria territory. For everyday cooking and the daily table.

Mill notes stay off the public Riserva vintage card until the family supplies them. When they exist, add them to `js/copy.json` and the vintage card, then rebuild both pages.

Do not add prices, acidity percentages, polyphenol mg/kg figures, DOP, organic certification, or awards unless they are documented. Do not assign the family-grove varieties or vintage dates to Selezione unless the family confirms them.

## Logo for the bottle

See `brand/logo/README.md`. Hand the printer:

- cream paper: `brand/logo/lockup-bottle-ink.svg`
- dark glass: `brand/logo/lockup-bottle-cream.svg` or `lockup-bottle-gold.svg`
- seal / neck: `brand/logo/seal-ink.svg`
