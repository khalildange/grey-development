# GREY Development Limited — Website

Static marketing site for **GREY Development Limited** (Realty · Construction · Investment, Abuja, Nigeria).

- Home page: `index.html` — markup, custom CSS and JS all inline
- `developments/<slug>/` — one generated page per development (see below)
- `assets/tailwind.css` — Tailwind, compiled ahead of time (see below)
- `assets/` — brand images, development renders/covers, downloadable brochures
- The published site loads **no third-party scripts**. Its three typefaces come from Google Fonts (the `<!-- FONTS -->` block in `index.html`), which the privacy notice discloses

## Run locally
Open `index.html` in a browser, or serve the folder:

```bash
python3 -m http.server 4599
```

## Development pages

Each development has its own page at `developments/<slug>/index.html`. These
are **generated** by `build_pages.py` - do not edit them by hand. The home page
is the source: the cards in `#projectGrid` supply name, location, status, stage
and brochure; `UNIT_DATA` supplies unit types and room schedules; the styles,
header and footer are copied from `index.html`. Facts for developments without
a `UNIT_DATA` entry live in the `BROCHURE` table in the script, each with the
brochure page it was read from.

After changing `index.html`, run one command to regenerate the pages, the
stylesheet and the sitemap:

```bash
./build.sh
```

### Replacing a brochure

Copy the new PDF over the old one in `assets/brochures/` (same filename, so
links keep working), then:

```bash
./build.sh render
```

`render` re-exports the clean renders (hero, cards, galleries), floor plans, gallery pages and maps from the PDFs
(it needs the Xcode command line tools for `swiftc`). Which pages become plans
and gallery images is set in the `MEDIA` table in `build_pages.py`; if the page
order of a brochure changes, update it there. Then re-read the room schedules,
features, drive times and payment plan against `UNIT_DATA` in `index.html` and
the `BROCHURE` table in the script - those are typed in, not extracted.

## Rebuilding the CSS

`assets/tailwind.css` is generated. Editing it by hand will be overwritten.
`./build.sh` does this for you. To rebuild only the stylesheet:

```bash
npx tailwindcss@3.4.17 -c tailwind.config.js -i in.css -o assets/tailwind.css --minify
```

`tailwind.config.js` maps Tailwind's colour and font names to the tokens in
`index.html`. Do not put an opacity on a token colour (`border-line/60`): only
`gold` supports it. Tailwind only emits classes it can find in `index.html`,
so a class that only ever appears inside a JS string must also appear somewhere
in the markup, or it will not be generated.

**The `<link>` to `assets/tailwind.css` must stay *after* the inline `<style>`
blocks.** The utilities are expected to win ties against the component classes
above them.

## Pages

| URL | Source | Built by |
|---|---|---|
| `/` | `index.html` (hero, 01 Developments, 02 The GREY standard, 03 Get in touch) | edited by hand |
| `/about/` | `src/about.html` | `build_pages.py` |
| `/invest/` | `src/invest.html` | `build_pages.py` |
| `/privacy/` | `src/privacy.html` | `build_pages.py` |
| `/404.html` | `src/404.html` | `build_pages.py` |
| `/developments/<slug>/` | cards and `UNIT_DATA` in `index.html` | `build_pages.py` |

Generated pages share the home page's head, styles, header and footer, so edit those in `index.html`. The menu link for the current page is underlined automatically. On `/invest/` the delivery-horizons table and payment plans are filled from the development cards and `UNIT_DATA`, so they never disagree with the home page. Link to pages with a trailing slash (`/about/`), which GitHub Pages serves without a redirect.

**Eden I proof** is empty in `site.json` and stays off the site until filled in:

```json
"eden_i_proof": {
  "facts": [{"label": "Handover", "value": "2024"}],
  "quotes": [{"quote": "Exact words, used with permission.", "who": "A. B., Eden I owner"}]
}
```

It appears under the developments grid on the home page. Only use quotes that are real and approved.

**Other generated pages:** `/privacy/` (from `src/privacy.html`; update it if the site ever adds a form service, analytics or chat) and `/404.html` (from `src/404.html`; GitHub Pages serves it for any missing URL). Old links to `/#about`, `/#invest` and `/#faq` are forwarded to the new pages by a script on the home page.

**Images:** pages use WebP; each WebP sits beside a JPEG of the same size, which stays as the source and as the link-preview image. `./build.sh render` writes both.

### Design system: Warm Stone and Obsidian

All tokens are CSS variables in `:root` at the top of `index.html`'s `<style>` (every page copies that block). Tailwind's colour names point at the same variables.

| Token | Colour | Use |
|---|---|---|
| `--stone` | `#F4F1EA` | page background |
| `--stone-2` | `#EAE5DB` | cards, raised bands |
| `--obsidian` / `--obsidian-2` | `#111211` / `#1A1B19` | dark sections / raised dark |
| `--bronze` | `#B89B72` | rules, fills, progress on light. Never text: 2.3:1 |
| `--bronze-ink` | `#755C3D` | bronze text on light (5.5:1) |
| `--bronze-lt` | `#C8A97E` | accent text, fills and hover on dark |

Components do not use those directly. They read roles (`--fg`, `--fg-2`, `--fg-3`, `--bg`, `--card`, `--line`, `--accent`, `--accent-text`), and adding `class="on-void"` to a section re-points every role for a dark ground.

Type: Cormorant Garamond for headlines (`.display` with `.h-hero`, `.h-page`, `.h-sec`, `.h-sub` or `.h-item`), Plus Jakarta Sans for body, IBM Plex Mono for specs, dates and section numbers (`.mono`, `.eyebrow`). Corners are 2px, hairlines 1px, and there are no shadows.

## Site settings

- **Contact email** lives in `site.json`. Change it there (to `enquiries@greydevelopment.ng` once that mailbox is active) and run `./build.sh`; the build writes it into `CONTACT_EMAIL` in the page script, the contact section, the privacy notice and the search-engine data.
- **Eden I comparison slider**: save the handover photograph as `assets/projects/eden-i/delivered.jpg` (landscape, about 2000px wide, taken from the same viewpoint as the rendering) and run `./build.sh`. The image, its WebP copy and the caption follow. Until then the right-hand side says the photograph is to follow; set `show_empty_slot` to `false` in `site.json` to show the rendering alone.
- **Delivery stage label**: a card's stage comes from `data-stage` (0 = In planning … 5 = Delivered). Add `data-stage-label="Off-plan"` (or any text) to a card's `<article>` to override the label on the card, the Invest table and the development page.
- **Photo or render**: each card image wrapper carries `data-media="impression"`, which prints an "Artist's impression" tag on the image and caption on the development page. When a real site photograph replaces the image, change it to `data-media="photo"` (shows "Site photograph"), update the alt text, and rebuild. Leave the attribute off for artwork such as a brochure cover.

## Images

Covers are sized for their render box (~410px CSS, 820px at 2x DPR) and carry
intrinsic `width`/`height` so the browser reserves space before they load.
Re-export at 1000px wide. The hero slides are 2000px, with 1100px copies for phones.

The gallery band renders two covers at ~615px, so those two also have `-lg`
variants at 1400px, offered through `srcset` (phones still take the 1000px
file). Both sizes are rendered from the brochure PDF, which holds the
full-resolution artwork:

```bash
sips -s format jpeg -s formatOptions 82 --resampleWidth 1400 \
  assets/brochures/<name>-brochure.pdf --out assets/projects/<name>-cover-lg.jpg
```

## Deploy (GitHub Pages)
Publishes from `main`, root folder. `.nojekyll` is included so files are served
as-is. A push is live in roughly a minute.

## Copyright and licences

The website's content — text, photographs, renders, floor plans, brochures, the
GREY logo and wordmark — is © GREY Development Limited. All rights reserved.
This repository is public only so GitHub Pages can publish the site. Being
public does not license anyone to copy or reuse the content or the code.

Third-party software used by the site, with the notices its licences require,
is listed in [`assets/third-party-licenses.txt`](assets/third-party-licenses.txt)
(Tailwind CSS, its Preflight base styles, Heroicons, Lucide). `build.sh` keeps Tailwind's
licence line at the top of the minified stylesheet.
