# donlucio.it

Sito della Tenuta Don Lucio, olio extravergine di Cisternino (Valle d'Itria).

The previous teaser page has been replaced by a bilingual Italian / English brand site. It is static HTML, CSS, and JavaScript: no build step is required.

## What is in the repo

- `index.html`, `css/site.css`, `js/site.js` — the public site
- `brand/logo/` — evolved SVG logo for the website and bottle labels
- `tenuta-don-lucio-logo.png` — original raster logo, preserved
- `icon-fb.png`, `icon-ig.png` — original social icons
- `assets/photos/` — temporary place photography until the estate shoot arrives
- `CNAME` — custom domain `donlucio.it`

## Preview locally

```bash
python3 -m http.server 4173
```

Then open `http://127.0.0.1:4173`.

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
- Address: C.da Pozzo Palombo 1/B, 72014 Cisternino (BR), Italy
- Maps: https://maps.app.goo.gl/V1RwNQotBxVMccs56?g_st=ic
- Phone: +39 347 620 3127
- P.IVA: 02311260745

No public email address was confirmed. When one exists, add it to the contact list and to the README.

## Cultivar and harvest notes

The family has confirmed that the oil is a **field blend** of Ogliarola, Cellina, and Leccino from the grove in Contrada Pozzo Palombo. Those names appear in the hero, the blend section, the tasting profile, and the vintage card.

The harvest is usually in **November**. Squeeze and bottling follow in **January**. The latest batch is **January 2026**. The next batch is due in **January 2027**.

Still editable, in `index.html` and in both language dictionaries in `js/site.js`:

- mill notes

Do not add acidity percentages, polyphenol mg/kg figures, DOP, organic certification, or awards unless they are documented for this oil.

## Logo for the bottle

See `brand/logo/README.md`. Hand the printer:

- cream paper: `brand/logo/lockup-bottle-ink.svg`
- dark glass: `brand/logo/lockup-bottle-cream.svg` or `lockup-bottle-gold.svg`
- seal / neck: `brand/logo/seal-ink.svg`
