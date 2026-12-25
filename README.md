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

All six pages at `developments/<slug>/` come from one template. They are **generated**: do not edit them by hand.

| File | Holds |
|---|---|
| `src/data/developments.ts` | Every fact about the six developments, typed. **Change facts here.** |
| `project_page.py` | The template, one function per component: `project_hero`, `project_sticky_nav`, `overview`, `floor_plan_explorer`, `finish_schedule`, `payment_calculator` (or `delivery_record` once completed), `project_gallery`, `neighbourhood`, `enquiry_band`, `next_development_bar`, `viewer` |
| `assets/project.css`, `assets/project.js` | Styles and behaviour of those pages only |
| `build_pages.py` | Reads the data, writes the pages, the home page cards, About, Invest, Privacy, 404 and the sitemap |

The order in the data file is the order on the home page and of the next-development links. After any change:

```bash
./build.sh
```

The build needs Node 22.18 or newer, which reads TypeScript directly, plus Python 3. There is no `package.json`. To type-check the data and the script, run any TypeScript 5 compiler with `tsc -p .`.

### What is missing on purpose

Optional fields that are absent print an honest fallback, never a guess. Search the data file for `TODO: Confirm with GREY sales team`.

- **Price**: set `priceNgn` on a home. Until then the page says "On application", and the estimator is marked as a sample figure. Once set, the calculator locks to the official price.
- **Finishes**: give a row a `standard`, and a `tier` of `standard` or `upgrade` where GREY offers both. Rows without one say "On application".
- **Floor plan**: a level without a drawing shows a blueprint placeholder.
- **Payment plan**: `payment.published` is the brochure's plan. The other plans are always labelled illustrative.
- **Exchange rate**: `fx` holds a reference rate and its date. Visitors can edit it on the page; refresh it now and then.

### Replacing a brochure

Copy the new PDF over the old one in `assets/brochures/` (same filename, so links keep working), then:

```bash
./build.sh render
```

Add a slug (`./build.sh render eden-ii`) to do one development. `render` re-exports the renders, floor plans, gallery images and maps from the PDFs, and needs the Xcode command line tools for `swiftc`. The page and crop of each image are set in the data file, so update them there if the page order changes. Then re-read the room areas, drive times and payment plan against the data file: those are typed in, not extracted.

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
| `/` | `index.html` (hero, 01 Developments, 02 The GREY standard, 03 Get in touch) | edited by hand, except the cards between `CARDS:start` and `CARDS:end` |
| `/about/` | `src/about.html` | `build_pages.py` |
| `/invest/` | `src/invest.html` | `build_pages.py` |
| `/privacy/` | `src/privacy.html` | `build_pages.py` |
| `/404.html` | `src/404.html` | `build_pages.py` |
| `/developments/<slug>/` | `src/data/developments.ts` and `project_page.py` | `build_pages.py` |

Generated pages share the home page's head, styles, header and footer, so edit those in `index.html`. The menu link for the current page is underlined automatically. On `/invest/` the delivery-horizons table and payment plans are filled from `src/data/developments.ts`, so they never disagree with the home page. Link to pages with a trailing slash (`/about/`), which GitHub Pages serves without a redirect.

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
| `--sand` / `--sage` | `#EDE3D3` / `#E2E5D8` | soft washes outside the brand manual: the enquiry form and the panel sections. Grounds only, never text. Every text colour above keeps 4.5:1 on them |
| `--sage-deep` | `#4E5B47` | the low green glow in dark panels |

Components do not use those directly. They read roles (`--fg`, `--fg-2`, `--fg-3`, `--bg`, `--card`, `--line`, `--accent`, `--accent-text`), and adding `class="on-void"` to a section re-points every role for a dark ground.

Type: Cormorant Garamond for headlines (`.display` with `.h-hero`, `.h-page`, `.h-sec`, `.h-sub` or `.h-item`), Plus Jakarta Sans for body, IBM Plex Mono for specs, dates and section numbers (`.mono`, `.eyebrow`). Hairlines are 1px.

Shape: nothing on the site is a sharp box, on any page. Use the radius tokens, never a raw number:

| Token | Size | Use |
|---|---|---|
| `--r-pill` | 999px | buttons (the menu's Enquire and the hero buttons included), chips, badges, status tags, segmented controls; `50%` for round icon buttons, the hero arrows, slider knobs and dots |
| `--r` | 20px | small surfaces: payment presets, the coordinates strip, the finish-schedule tab |
| `--r-lg` | 28px | cards, images, the floor-plan canvas, the comparison slider |
| `--r-xl` | 28–52px, fluid | section-scale curves: the ledger, inset panels, the enquiry form, the footer top |

Section shapes (section 12 of the styles in `index.html`):
- A dark section between light ones gets `slab` (the home page's `#standard` has it built in). It floats as an inset panel, `--inset` from the edges. `#standard` closes 48–64px under its last rule.
- A dark section that opens a page and is followed by light content gets `slab-foot` (square bottom, like every page hero).
- The last dark section in `<main>` curves in at the top and runs into the footer, which then drops its own curve. This is automatic.
- `bg-panel` sections become inset panels with the sand-to-sage wash. The home enquiry form is a curved sand-to-sage panel with a faint hairline; placeholders are 38% ink.
- `arcs` adds the concentric-arc mark in the top-right corner; `arcs arcs--bl` puts it bottom-left. Use one per section at most.
- The about photo is an arch (`.ab-photo`).

The main menu is a full-width bar: a hairline over the hero, frosted obsidian once you scroll; its buttons are pills like everywhere else. The project section links are a floating pill under it; its side offset and inner padding add up to the page gutter, so its links line up with the content. If you change `.wrap` padding, change `--hx`/`--hp` on `.pn` to match.

Shadows are used only on the floating pills (section links) and the comparison knob.

Phones and tablets (under 1024px) have their own layer at the end of the shared styles in `index.html`, all inside max-width queries so desktop is untouched: a slim solid menu bar and a full-screen menu (page locked behind it, Escape closes, Tab stays inside, call and WhatsApp at the foot); a hero that fits one 667px-tall screen, with swipe between slides; and on phones (under 768px) three progress segments in place of the slide index, a docked WhatsApp / Enquire bar that hides over the form, the footer and while typing, pillars as compact rows, a two-column intent grid and footer, and tap buttons under the Eden I comparison. Form fields stay at 16px or more so iOS never zooms. Loading: each hero render has a matching `<link rel="preload">` at the top of `<head>` (home in index.html, development pages from `hero_preload` in project_page.py); home slide 2 is fetched only after the page has loaded and the browser is idle, and never on Data Saver. About, Invest, Privacy and the 404 page use the same WhatsApp / Enquire phone bar (from build_pages.py, SUB_BAR) and the same header, which slims as you scroll on every page. The development pages add, on phones: the render on top (42svh) with the words and specs below it on obsidian, room lists closed until opened, a swipeable gallery strip with a counter, and a WhatsApp / Enquire bar that names the development. Under 1024px the calculator pins its key figure under the section links and puts −/+ steppers beside each slider, and the image viewer locks the page behind it and shows the zoom level.

Home cards end with one link, Explore development. Brochure downloads live on each project page.

### Home hero

A split canvas (section 5 of the styles, markup under `HERO` in `index.html`). From 1024px, an obsidian column (44%) holds the eyebrow, headline, CTAs and the slide index; the render fills the other 56% with nothing over the building except a caption strip at its foot. Below 1024px the render sits on top and the words follow.

Each featured development is three matching pieces, in the same order: a `.hero-slide` image, a `.rail-item` in the index and a `.hero-cap` caption (status, title, brochure spec and its page link). To add or swap one, edit all three and the `0N / 03` counters. The index's progress line is the slideshow clock; the arrows, the index and the arrow keys all stop autoplay on the chosen slide.

## Site settings

- **Contact email** lives in `site.json`. Change it there (to `enquiries@greydevelopment.ng` once that mailbox is active) and run `./build.sh`; the build writes it into `CONTACT_EMAIL` in the page script, the contact section, the privacy notice and the search-engine data.
- **Eden I comparison slider**: save the handover photograph as `assets/projects/eden-i/delivered.jpg` (landscape, about 2000px wide, taken from the same viewpoint as the rendering) and run `./build.sh`. The photograph fills the home page slider, and the same slider appears on the Eden I page. Until then the home page shows Eden I's delivery record and an Inspect Eden I link in the slider's place.
- **Delivery stage**: `stage` in the data file (0 = In planning … 5 = Delivered). `stageLabel` overrides the wording.
- **Photo or render**: `kind` on each image is `'impression'` or `'photo'`, which sets the label printed beside it. When a real photograph replaces a render, change `kind` and the alt text.

## Images

Covers are sized for their render box (~410px CSS, 820px at 2x DPR) and carry
intrinsic `width`/`height` so the browser reserves space before they load.
Re-export at 1000px wide. The hero slides are 2000px, with 1100px copies for phones.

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

Fonts are self-hosted in `assets/fonts` (Plus Jakarta Sans, Cormorant Garamond, IBM Plex Mono; latin and latin-ext only, OFL licences alongside). The `@font-face` rules live in the FONTS block of `index.html`, which the build copies to every page. Its `<style id="fonts">` tag must keep the id, or the build would lift it as the page stylesheet.

Enquiry forms post JSON to `form_endpoint` in `site.json` (Formspree, Web3Forms with `form_access_key`, or any route that accepts JSON), with sending, sent and error states. If sending fails or the visitor is offline, the error offers the same message on WhatsApp. With no endpoint set, submitting opens the visitor's email app as before. Setting an endpoint also needs `form_service`, which the privacy page names.

The finish schedule leaves out any group with nothing published from the brochure, and a callout under it says the full schedules come in writing before subscription. Each development's Overview heading is `overviewTitle` in the data file.
