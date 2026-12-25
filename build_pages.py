#!/usr/bin/env python3
"""Generate one page per development at developments/<slug>/index.html, plus the subpages.

src/data/developments.ts holds the facts about the six developments. This script reads it
with Node, writes the cards into #projectGrid on the home page, and builds the detail pages
from the template in project_page.py. The <style> block, header and footer are lifted from
index.html verbatim, so the pages cannot drift from the home page.

Run ./build.sh rather than this file directly - the Tailwind stylesheet has to
be rebuilt afterwards, because it only contains classes it finds in the HTML.
"""
import html, json, re, subprocess, sys, tempfile
from pathlib import Path

from project_page import ARROW, ROOT, SITE, STATUS, e, hero_preload, img_size, jpeg_size, project_page

# Search and link-preview descriptions for the development pages: plain facts from the
# cards' spec lines (index.html), under 160 characters with the status appended. The
# card blurb is still the visible intro on each page.
SEARCH_DESC = {
    'shafas-residences': "Shafa's Residences: four-bedroom terraces of about 267 m\u00b2 and three-bedroom flats of about 169 m\u00b2 in Katampe, Abuja, by GREY Development Limited.",
    'amrahs-villas': "Amrah's Villas: four-bedroom semi-detached duplexes in Katampe, Abuja, with power, water, gas and home automation, by GREY Development Limited.",
    'eden-i': 'Eden I: four-bedroom townhomes of 360 m\u00b2 in Katampe, Abuja, built by GREY Development Limited.',
    'eden-ii': 'The Eden II: four-bedroom terraces of 280 m\u00b2 and flats in Katampe, Abuja, by GREY Development Limited.',
    'grey-oasis': 'Grey Oasis: four-bedroom townhouses in Kaduna by GREY Development Limited.',
    'grey-altura': 'Grey Altura: a residential development in Mabushi, Abuja, by GREY Development Limited.',
}

# Images used at two widths (heroes, cards, link previews): name -> (slug, brochure page, crop).
# The bottom edge stops above the "Artist's impression" chip printed on each render; the site
# adds its own label. Plans and gallery images are listed in src/data/developments.ts.
CLEAN = (0, 0, 1, 0.80)
VIEWS = {
    'view-eden-ii': ('eden-ii', 12, CLEAN), 'hero-eden-ii': ('eden-ii', 13, CLEAN),
    'view-shafas': ('shafas-residences', 13, CLEAN), 'hero-shafas': ('shafas-residences', 12, CLEAN),
    'view-amrahs-villas': ('amrahs-villas', 10, CLEAN),
    'hero-grey-oasis': ('grey-oasis', 1, (0, 0.18, 1, 0.70)),
    'hero-grey-altura': ('grey-altura', 8, (0.275, 0.14, 0.97, 0.80)),
    'view-eden-i': ('eden-i', 11, CLEAN),
}


SUB_BAR = ('  <nav id="actionBar" class="actionbar on-void is-off" aria-label="Quick contact">'
           '<a href="https://wa.me/2348078963703?text=Hello%20GREY%20Development%2C%20I%27d%20like%20to%20enquire%20about%20your%20developments." target="_blank" rel="noopener">'
           '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/></svg> WhatsApp</a><a href="/#contact">Enquire</a></nav>')
# Same rules as the home page: after 300px, never over the footer, never while typing.
SUB_BAR_SCRIPT = r'''  <script>
    (() => {
      const bar = document.getElementById('actionBar'), foot = document.querySelector('footer');
      let over = false, typing = false;
      const sync = () => bar.classList.toggle('is-off', scrollY < 300 || over || typing);
      new IntersectionObserver((ents) => { over = ents[0].isIntersecting; sync(); }, { threshold: 0.01 }).observe(foot);
      const field = (t) => t instanceof HTMLElement && t.matches('input:not([type=radio]):not([type=checkbox]):not([type=range]), textarea, select');
      document.addEventListener('focusin', (ev) => { if (field(ev.target)) { typing = true; sync(); } });
      document.addEventListener('focusout', (ev) => { if (field(ev.target)) { typing = false; sync(); } });
      addEventListener('scroll', sync, { passive: true });
      sync();
    })();
  </script>'''

PAGE_SCRIPT = r'''  <script>
    (() => {
      const header = document.getElementById('siteHeader');
      // The bar is a touch taller at the top of the page and slims once it moves, on every page.
      const onScroll = () => header.classList.toggle('scrolled', scrollY > 24);
      onScroll(); addEventListener('scroll', onScroll, { passive: true });
      const menuBtn = document.getElementById('menuBtn'), menu = document.getElementById('mobileMenu');
      // Same full-screen menu as the home page: page locked behind it, Escape closes, Tab stays inside.
      const setMenu = (open) => {
        menu.classList.toggle('hidden', !open);
        document.documentElement.classList.toggle('menu-open', open);
        menuBtn.setAttribute('aria-expanded', String(open));
        menuBtn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
        menuBtn.querySelector('path').setAttribute('d', open ? 'M6 6l12 12M18 6 6 18' : 'M4 8h16M4 16h16');
      };
      menuBtn.addEventListener('click', () => setMenu(menu.classList.contains('hidden')));
      menu.querySelectorAll('a').forEach(a => a.addEventListener('click', () => setMenu(false)));
      document.addEventListener('keydown', (ev) => {
        if (menu.classList.contains('hidden')) return;
        if (ev.key === 'Escape') { setMenu(false); menuBtn.focus(); return; }
        if (ev.key !== 'Tab') return;
        const f = [...header.querySelectorAll('a[href], button')].filter(el => el.getClientRects().length);
        if (ev.shiftKey && document.activeElement === f[0]) { ev.preventDefault(); f[f.length - 1].focus(); }
        else if (!ev.shiftKey && document.activeElement === f[f.length - 1]) { ev.preventDefault(); f[0].focus(); }
      });
      matchMedia('(min-width:1024px)').addEventListener('change', (ev) => { if (ev.matches) setMenu(false); });

      // Delivery target: never show a date that has already passed (same rule as the home page)
      const MONTHS = ['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];
      document.querySelectorAll('[data-raw]').forEach(t => {
        const m = /^([A-Z]{3})\s+(\d{4})$/i.exec((t.dataset.raw || '').trim());
        if (!m || +t.dataset.stage >= 5) return;
        const now = new Date(), mi = MONTHS.indexOf(m[1].toUpperCase());
        const past = mi >= 0 && new Date(+m[2], mi, 1) < new Date(now.getFullYear(), now.getMonth(), 1);
        t.textContent = past ? 'Schedule on request' : m[1].charAt(0) + m[1].slice(1).toLowerCase() + ' ' + m[2];
      });

      // Accordions (due diligence, questions)
      document.querySelectorAll('.dd').forEach(item => {
        const head = item.querySelector('.dd-head'), body = item.querySelector('.dd-body');
        if (!head || !body) return;
        const inner = document.createElement('div');
        while (body.firstChild) inner.appendChild(body.firstChild);
        body.appendChild(inner);
        head.addEventListener('click', () => { head.setAttribute('aria-expanded', String(item.classList.toggle('is-open'))); });
      });

      // Share: copy the page link
      document.querySelectorAll('[data-copy]').forEach(btn => btn.addEventListener('click', async () => {
        const label = btn.textContent;
        try { await navigator.clipboard.writeText(btn.dataset.copy); btn.textContent = 'Link copied'; }
        catch (_) { window.prompt('Copy this link', btn.dataset.copy); }
        setTimeout(() => { btn.textContent = label; }, 2000);
      }));

      // Table rows that link somewhere: the whole row is the target, the name link stays the keyboard path.
      document.querySelectorAll('tr[data-href]').forEach(tr => tr.addEventListener('click', (ev) => {
        if (ev.target.closest('a')) return;
        location.href = tr.dataset.href;
      }));

      const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      const els = document.querySelectorAll('.reveal');
      if (!reduce && 'IntersectionObserver' in window) {
        const io = new IntersectionObserver((entries) => {
          let k = 0;
          entries.forEach(en => {
            if (!en.isIntersecting) return;
            const el = en.target;
            if (!el.dataset.delay) el.style.transitionDelay = (Math.min(k++, 5) * 70) + 'ms';
            el.classList.add('is-visible'); io.unobserve(el);
            // once it has arrived, hover and state changes run without the reveal delay
            setTimeout(() => { el.style.transitionDelay = '0ms'; }, 1500);
          });
        }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
        els.forEach(el => io.observe(el));
      } else {
        els.forEach(el => el.classList.add('is-visible'));
      }
    })();
  </script>'''


def webp(jpg):
    """Encode a WebP beside a JPEG. Pages use the WebP; the JPEG stays as the source
    and for link previews (og:image), which some apps still expect as JPEG."""
    subprocess.run(['cwebp', '-quiet', '-q', '78', '-m', '6', '-metadata', 'none', str(jpg), '-o',
                    str(Path(jpg).with_suffix('.webp'))], check=True)


def load_developments():
    """The data file is TypeScript; Node 22.18 and later run it as it is."""
    js = "import(process.argv[1]).then(m => process.stdout.write(JSON.stringify(m.DEVELOPMENTS)))"
    out = subprocess.run(['node', '-e', js, str(ROOT / 'src/data/developments.ts')], capture_output=True, text=True)
    if out.returncode:
        sys.exit('could not read src/data/developments.ts (needs Node 22.18 or later)\n' + out.stderr)
    devs = json.loads(out.stdout)
    for d in devs:
        plan = d['payment'].get('published')
        assert not plan or sum(x['percent'] for x in plan['stages']) == 100, f'{d["slug"]}: the payment plan does not add up to 100%'
    return devs


def render(only=()):
    """Export renders, floor plans, gallery images and maps from the brochure PDFs, for every
    development or only the slugs given."""
    devs = load_developments()
    tmp = Path(tempfile.gettempdir())
    tool = tmp / 'grey-pdfpage'
    subprocess.run(['swiftc', '-O', str(ROOT / 'tools/pdfpage.swift'), '-o', str(tool)], check=True)

    def export(d, page_no, width, out, quality, crop=None, trim=False):
        cmd = [str(tool), str(ROOT / d['brochure']), str(page_no), str(width), str(out), quality]
        cmd += [','.join(map(str, crop or (0, 0, 1, 1)))] + (['trim'] if trim else [])
        subprocess.run(cmd, check=True, capture_output=True)

    for d in devs:
        if only and d['slug'] not in only:
            continue
        for name, (slug, page_no, crop) in VIEWS.items():
            if slug != d['slug']:
                continue
            for w, q in ((2000, '0.78'), (1100, '0.76')):
                jpg = ROOT / 'assets/projects' / f'{name}-{w}.jpg'
                export(d, page_no, w, jpg, q, crop)
                webp(jpg)
        out = ROOT / 'assets/projects' / d['slug']
        out.mkdir(exist_ok=True)
        levels = [lv for u in d['units'] for lv in u['levels']] + ([d['sitePlan']] if d.get('sitePlan') else [])
        images = [lv['plan'] for lv in levels if lv.get('plan')] + d['gallery'] + ([d['map']] if d.get('map') else [])
        for m in images:
            jpg = out / f'{m["file"]}.jpg'
            export(d, m['page'], m.get('width', 1600), jpg, '0.82', m.get('crop'), m.get('trim', False))
            webp(jpg)
        print('rendered', d['slug'], len(images), 'images')


def card_html(d, wide):
    """A home page card. The filter and delivery bar scripts read its attributes."""
    c, kind = d['cover'], d['cover'].get('kind')
    w, h = img_size(ROOT / c['src'])
    sset = f' srcset="{c["src"]} 1100w, {c["srcLarge"]} 2000w" sizes="(min-width:768px) {58 if wide else 46}vw, 92vw"' if c.get('srcLarge') else ''
    label = f' data-stage-label="{e(d["stageLabel"])}"' if d.get('stageLabel') else ''
    name = html.escape(d['name'], quote=False)
    spec = ''.join(f' &middot; {e(x)}' for x in d['cardSpec'])
    svg = lambda cls, path: f'<svg class="ico{cls}" viewBox="0 0 24 24" aria-hidden="true">{path}</svg>'
    segs = '<span class="tl-seg"></span>' * 5
    return f'''
          <!-- {d['name']} -->
          <article class="card reveal{' is-wide' if wide else ''}" data-status="{d['status']}" data-location="{d['district']}" data-stage="{d['stage']}"{label} data-updated="{d['target']}">
            <div class="card-media"{f' data-media="{kind}"' if kind else ''}>
              <img src="{c['src']}"{sset} width="{w}" height="{h}" alt="{html.escape(c['alt'], quote=False)}" loading="lazy" decoding="async"{f' style="object-position:{c["focus"]}"' if c.get('focus') else ''} />
              <span class="badge{'' if d['status'] == 'selling' else ' badge--quiet'}"><i aria-hidden="true"></i>{STATUS[d['status']].title()}</span>
            </div>
            <div class="card-body">
              <div>
                <h3 class="card-title display h-item">{name}</h3>
                <p class="card-spec"><span class="card-loc">{e(d['location'])}</span>{spec}</p>
              </div>
              <p class="card-desc">{html.escape(d['intro'], quote=False)}</p>
              <div class="tl">
                <p class="tl-row"><span><span class="tl-kind">Delivery</span> &middot; <span class="tl-stage">&mdash;</span></span><span class="tl-updated">&mdash;</span></p>
                <div class="tl-track">{segs}</div>
              </div>
              <div class="card-foot">
                <a href="developments/{d['slug']}/" class="card-go">Explore development<span class="sr-only">: {name}</span> {svg(' nudge-r', '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>')}</a>
              </div>
            </div>
          </article>
'''


def between(s, a, b, start=0):
    i = s.index(a, start)
    j = s.index(b, i) + len(b)
    return s[i:j]


def rebase(fragment):
    """Point a fragment lifted from the home page at the site root."""
    fragment = re.sub(r'(href|src)="assets/', r'\1="/assets/', fragment)
    return re.sub(r'href="#([a-z]+)"', r'href="/#\1"', fragment)


def page(d, devs, head, header, footer, cfg):
    """A development page: document head, shared header and footer around project_page.py."""
    name, slug, loc = d['name'], d['slug'], d['location']
    url = f'{SITE}/developments/{slug}/'
    cover = '/' + re.sub(r'\.webp$', '.jpg', d['cover']['src'])   # link previews need a JPEG
    title = f'{name} — {loc} | GREY Development Limited'
    status = STATUS[d['status']] + (f', {d["stageLabel"].lower()}' if d.get('stageLabel') else '')
    sdesc = f'{SEARCH_DESC[slug]} {status}.'               # search and link previews
    assert len(sdesc) <= 160, (slug, len(sdesc))
    og_w, og_h = img_size(ROOT / cover.lstrip('/'))
    compare = rebase(compare_block(cfg)) if slug == 'eden-i' and DELIVERED.exists() else ''
    main, after = project_page(d, devs, cfg['email'], compare, form_config(cfg))
    ld = json.dumps({
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'WebPage', '@id': url, 'url': url, 'name': title, 'description': sdesc,
             'primaryImageOfPage': SITE + cover, 'isPartOf': {'@id': SITE + '/#org'}},
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'},
                {'@type': 'ListItem', 'position': 2, 'name': 'Developments', 'item': SITE + '/#developments'},
                {'@type': 'ListItem', 'position': 3, 'name': name, 'item': url}]},
        ]}, ensure_ascii=False, indent=2)
    head = hero_preload(d) + head   # first in <head>, ahead of the inline styles
    # The page's own stylesheet sits between the shared styles and Tailwind, whose utilities win ties.
    head = head.replace('  <link rel="stylesheet" href="/assets/tailwind.css', '  <link rel="stylesheet" href="/assets/project.css" />\n  <link rel="stylesheet" href="/assets/tailwind.css', 1)

    return f'''<!DOCTYPE html>
<html lang="en" class="scroll-smooth">
<head>
  <!-- GENERATED by build_pages.py from src/data/developments.ts and project_page.py - edit those, then run ./build.sh -->
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{e(title)}</title>
  <meta name="description" content="{e(sdesc)}" />
  <meta property="og:title" content="{e(name)} — {e(loc)}" />
  <meta property="og:description" content="{e(sdesc)}" />
  <meta property="og:image" content="{SITE}{cover}" />
  <meta property="og:image:width" content="{og_w}" />
  <meta property="og:image:height" content="{og_h}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:locale" content="en_NG" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="GREY Development Limited" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="theme-color" content="#111211" />
  <link rel="canonical" href="{url}" />
  <script type="application/ld+json">
{ld}
  </script>
{head}
</head>

<body>
  <a href="#main" class="sr-only focus:not-sr-only focus:fixed focus:z-[100] focus:top-4 focus:left-4 focus:bg-void focus:text-offwhite focus:px-4 focus:py-2">Skip to content</a>

{header}

  <main id="main">{main}
  </main>

{footer}

  {after}
{PAGE_SCRIPT}
  <script src="/assets/project.js" defer></script>
</body>
</html>
'''


def mark_active(header, href):
    """Underline the menu link for the current page and tell assistive tech it is the page."""
    def mark(m):
        cls = re.search(r'class="([^"]*)"', m[1])
        cls = f'{cls[1]} nav-active' if cls else 'nav-active'
        return f'<a href="{href}" class="{cls}" aria-current="page">'
    return re.sub(r'<a href="' + re.escape(href) + r'"([^>]*)>', mark, header)


def shell(title, desc, url, body, head, header, footer, ld, body_class='', noindex=False):
    header = header.replace('class="scrolled ', 'class="solid scrolled ', 1)
    return f"""<!DOCTYPE html>
<html lang="en" class="scroll-smooth">
<head>
  <!-- GENERATED by build_pages.py from index.html and src/ - edit those, then run ./build.sh -->
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}" />
  <meta property="og:title" content="{e(title)}" />
  <meta property="og:description" content="{e(desc)}" />
  <meta property="og:image" content="{SITE}/assets/og-home.jpg" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:url" content="{url}" />
  <meta property="og:locale" content="en_NG" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="GREY Development Limited" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="theme-color" content="#111211" />
  {'<meta name="robots" content="noindex" />' if noindex else f'<link rel="canonical" href="{url}" />'}
  <script type="application/ld+json">
{ld}
  </script>
{head}
</head>

<body class="{body_class}">
  <a href="#main" class="sr-only focus:not-sr-only focus:fixed focus:z-[100] focus:top-4 focus:left-4 focus:bg-void focus:text-offwhite focus:px-4 focus:py-2">Skip to content</a>

{header}

  <main id="main">
{body}
  </main>

{footer}
{SUB_BAR}
{PAGE_SCRIPT}
{SUB_BAR_SCRIPT}
</body>
</html>
"""


def page_ld(url, title, desc, crumb):
    return json.dumps({'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url, 'url': url, 'name': title, 'description': desc, 'isPartOf': {'@id': SITE + '/#org'}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': crumb, 'item': url}]}]}, ensure_ascii=False, indent=2)


def about_photo(devs):
    """Lead image for /about/: the Eden I card's image, uncropped, captioned like documentation.
    The caption follows the cover's kind, so a real photograph reads 'Site photograph'."""
    d = next(x for x in devs if x['slug'] == 'eden-i')
    c = d['cover']
    w, h = img_size(ROOT / c['srcLarge'])
    kind = {'photo': 'Site photograph', 'impression': 'Artist’s impression'}.get(c.get('kind'), '')
    cap = ' · '.join(x for x in (d['name'], d['location'], STATUS[d['status']], kind) if x)
    return (f'<figure><img src="/{c["srcLarge"]}" srcset="/{c["src"]} 1100w, /{c["srcLarge"]} 2000w" sizes="(min-width:1024px) 52vw, 92vw" '
            f'width="{w}" height="{h}" alt="{e(c["alt"])}" fetchpriority="high" decoding="async" class="ab-photo" />'
            f'<figcaption class="ab-cap">{e(cap)}</figcaption></figure>')


def proof_block(cfg):
    """Eden I delivery proof under the developments grid. Empty until site.json has real content."""
    pr = cfg.get('eden_i_proof', {})
    quotes = [q for q in pr.get('quotes', []) if q.get('quote')]
    facts = [f for f in pr.get('facts', []) if f.get('value')]
    if not quotes and not facts:
        return ''
    fx = ''.join(f'<div><dt class="eyebrow mb-2">{e(f["label"])}</dt><dd class="display h-item">{e(f["value"])}</dd></div>' for f in facts)
    qs = ''.join(f'<figure class="border-l border-gold pl-6"><blockquote class="display h-item">&ldquo;{e(q["quote"])}&rdquo;</blockquote>'
                 f'<figcaption class="mono text-xs uppercase tracking-[.04em] text-muted mt-4">{e(q.get("who", ""))}</figcaption></figure>' for q in quotes)
    return (f'<div class="reveal mt-16 border-y border-line py-10"><p class="eyebrow mb-6">Delivered &middot; Eden I, Katampe</p>'
            + (f'<dl class="grid grid-cols-2 lg:grid-cols-4 gap-8 mb-10">{fx}</dl>' if fx else '')
            + (f'<div class="grid md:grid-cols-2 gap-10">{qs}</div>' if qs else '')
            + '<a href="developments/eden-i/" class="golink mt-8">See Eden I ' + ARROW + '</a></div>')


# Handover photograph of Eden I. Saving this file switches on the render / delivered comparison.
DELIVERED = ROOT / 'assets/projects/eden-i/delivered.jpg'


def compare_block(cfg, eden=None):
    """The Eden I comparison slider: the brochure rendering against the delivered building.
    It appears only once the handover photograph exists: save it as
    assets/projects/eden-i/delivered.jpg (landscape, about 2000px wide, taken from the same
    viewpoint as view-eden-i) and run ./build.sh; the WebP copy, image and caption follow.
    Until then the home page shows Eden I's delivery record (delivery_card) in its place."""
    photo = DELIVERED
    if not photo.exists():
        return delivery_card(eden) if eden else ''
    base = 'assets/projects/view-eden-i'
    img = (f'<img src="{base}-1100.webp" srcset="{base}-1100.webp 1100w, {base}-2000.webp 2000w" sizes="(min-width:1024px) 52vw, 92vw" '
           'width="1100" height="622" alt="Eden I, Katampe: the terrace homes from the estate road, as rendered." loading="lazy" decoding="async" />')
    if not photo.with_suffix('.webp').exists() or photo.with_suffix('.webp').stat().st_mtime < photo.stat().st_mtime:
        webp(photo)
    w, h = img_size(photo)
    side = (f'<img src="assets/projects/eden-i/delivered.webp" width="{w}" height="{h}" '
            'alt="Eden I, Katampe: the completed terrace homes, photographed." loading="lazy" decoding="async" />')
    cap = 'Eden I, Katampe. Left, the brochure rendering. Right, the completed homes.'
    knob = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m8 7-5 5 5 5M16 7l5 5-5 5"/></svg>'
    return (f'<figure class="reveal" data-delay="1">\n            <div class="compare" id="compare">\n'
            f'              <div class="compare-b">{side}<span class="compare-tag">Delivered</span></div>\n'
            f'              <div class="compare-a">{img}<span class="compare-tag">Rendering</span></div>\n'
            f'              <div class="compare-line" aria-hidden="true"><span class="compare-knob">{knob}</span></div>\n'
            '              <input type="range" min="0" max="100" value="50" step="5" aria-label="Compare the Eden I rendering with the delivered homes" />\n'
            '            </div>\n'
            '            <div class="compare-jump"><button type="button" data-pos="100" aria-pressed="false">View rendering</button>'
            '<button type="button" data-pos="0" aria-pressed="false">View delivered</button></div>\n'
            f'            <figcaption class="figcap">{cap}</figcaption>\n          </figure>')


def delivery_card(d):
    """Eden I's delivery record, in the slider's place until the handover photograph exists.
    Every line comes from the development data."""
    rows = [('Programme', 'All five stages complete'), ('Status', STATUS[d['status']].capitalize() + ' and delivered'),
            ('Homes', d['typology'][0].upper() + d['typology'][1:])] + ([('Floor area', d['floorArea'])] if d.get('floorArea') else [])
    dl = ''.join(f'<div><dt>{k}</dt><dd>{e(v)}</dd></div>' for k, v in rows)
    arrow = '<svg class="ico ico-14 nudge-r" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>'
    return (f'<div class="reveal rec-card" data-delay="1">\n'
            f'            <p class="eyebrow">Delivery record &middot; {e(d["name"])}, {e(d["location"].split(",")[0])}</p>\n'
            '            <p class="display h-sub rec-title">Built, finished and handed over.</p>\n'
            f'            <dl class="rec-rows">{dl}</dl>\n'
            f'            <p class="rec-note">{e(d["name"])} is where the standard can be checked. Ask us to arrange a visit before you choose a home elsewhere in the collection.</p>\n'
            f'            <a href="developments/{d["slug"]}/" class="btn btn-line rec-go">Inspect {e(d["name"])} {arrow}</a>\n'
            '          </div>')


def fix_img_sizes(src):
    """Keep width/height on home-page images in step with the files (renders get re-cropped)."""
    def fix(m):
        tag = m.group(0)
        f = re.search(r'\s(?:data-)?src="(assets/[^"]+\.(?:jpe?g|webp))"', tag)
        if not f or not (ROOT / f.group(1)).exists():
            return tag
        w, h = img_size(ROOT / f.group(1))
        tag = re.sub(r'\swidth="\d+"', f' width="{w}"', tag, count=1)
        return re.sub(r'\sheight="\d+"', f' height="{h}"', tag, count=1)
    return re.sub(r'<img\s[^>]*>', fix, src)


def form_config(cfg):
    """Where the enquiry forms send. An empty endpoint keeps the email-app hand-off."""
    endpoint = cfg.get('form_endpoint', '').strip()
    if endpoint:
        assert endpoint.startswith('https://'), 'site.json: form_endpoint must be an https:// URL'
        assert cfg.get('form_service', '').strip(), 'site.json: name the form service in form_service, for the privacy page'
    return {'endpoint': endpoint, 'key': cfg.get('form_access_key', '').strip()}


def apply_site_config(src):
    """Write the contact email and form endpoint from site.json into index.html."""
    cfg = json.loads((ROOT / 'site.json').read_text())
    email = cfg['email']
    form = json.dumps(form_config(cfg))
    src = re.sub(r"(const FORM = )\{[^\n]*\}(;)", lambda m: m[1] + form + m[2], src, count=1)
    src = re.sub(r'(<a data-site-email href="mailto:)[^"]*("[^>]*>)[^<]*(</a>)', lambda m: m[1] + email + m[2] + email + m[3], src)
    src = re.sub(r'("email": ")[^"]*(")', lambda m: m[1] + email + m[2], src, count=1)
    src = re.sub(r"(const CONTACT_EMAIL = ')[^']*(')", lambda m: m[1] + email + m[2], src, count=1)
    return src


def main():
    src = (ROOT / 'index.html').read_text()
    cfg = json.loads((ROOT / 'site.json').read_text())
    form_config(cfg)
    devs = load_developments()
    eden = next(x for x in devs if x['slug'] == 'eden-i')
    new = apply_site_config(src)
    new = re.sub(r'<!-- PROOF:start -->.*?<!-- PROOF:end -->', lambda m: '<!-- PROOF:start -->' + proof_block(cfg) + '<!-- PROOF:end -->', new, flags=re.S)
    new = re.sub(r'<!-- COMPARE:start -->.*?<!-- COMPARE:end -->', lambda m: '<!-- COMPARE:start -->' + compare_block(cfg, eden) + '<!-- COMPARE:end -->', new, flags=re.S)
    cards = ''.join(card_html(d, d is devs[0] or d is devs[-1]) for d in devs)   # first and last run the full width
    new = re.sub(r'<!-- CARDS:start.*?<!-- CARDS:end -->', lambda m: '<!-- CARDS:start (written by build_pages.py from src/data/developments.ts) -->' + cards + '          <!-- CARDS:end -->', new, flags=re.S)
    new = fix_img_sizes(new)
    if new != src:
        (ROOT / 'index.html').write_text(new)
        print('updated index.html')
    src = new

    icon = re.search(r'(?:  <link rel="(?:icon|apple-touch-icon)"[^\n]*\n)+', src).group(0)
    style = between(src, '  <style>', '</style>')
    assert 'url(assets' not in style
    css = re.search(r'<link rel="stylesheet" href="assets/tailwind\.css[^"]*" />', src).group(0)
    fonts = between(src, '  <!-- FONTS:start -->', '<!-- FONTS:end -->') + '\n'
    head = (icon + fonts + "  <script>document.documentElement.classList.add('js');addEventListener('pagereveal',function(e){var v=e.viewTransition;if(v){v.ready.catch(function(){});v.finished.catch(function(){});v.updateCallbackDone.catch(function(){});}});</script>\n" + style + '\n  ' + rebase(css))

    header = rebase(between(src, '  <header id="siteHeader"', '</header>'))
    # No hero to sit over here, so the bar starts in its scrolled (glass) state. Pages without a hero
    # also get "solid" (shell), which keeps the glass while the height follows the scroll like everywhere else.
    header = header.replace('class="fixed top-0 inset-x-0 z-50"', 'class="scrolled fixed top-0 inset-x-0 z-50"', 1)
    header = header.replace('href="/#home"', 'href="/"')
    footer = rebase(between(src, '  <footer class="on-void', '</footer>'))

    for d in devs:
        out = ROOT / 'developments' / d['slug'] / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(d, devs, head, mark_active(header, '/#developments'), footer, cfg))
        print('wrote', out.relative_to(ROOT))

    fill = {'{{PHOTO}}': about_photo(devs)}
    pages = {
        'about': ('About GREY | GREY Development Limited',
                  'GREY Development Limited is a property developer and building contractor in Abuja and Kaduna. One team designs, builds, sells and manages each development.',
                  'About'),
        'privacy': ('Privacy notice | GREY Development Limited',
                    'How GREY Development Limited handles the personal information you send through this website.',
                    'Privacy'),
        '404': ('Page not found | GREY Development Limited',
                'The page you were looking for is not here. Find GREY developments, About, Invest or Enquire.',
                'Page not found'),
        'invest': ('Invest with GREY | GREY Development Limited',
                   'Investing with GREY Development Limited: why we keep an interest in what we build, the checks to make before you commit, and answers on pricing and payment.',
                   'Invest'),
    }
    for slug, (title, desc, crumb) in pages.items():
        body = (ROOT / 'src' / f'{slug}.html').read_text()
        body = body[body.index('-->') + 3:].lstrip('\n')          # drop the source note
        for k, v in fill.items():
            body = body.replace(k, v)
        if slug == 'privacy' and form_config(cfg)['endpoint']:
            old = re.search(r'<p data-form-privacy>.*?</p>', body, re.S)
            assert old, 'src/privacy.html: the form paragraph lost its data-form-privacy marker'
            body = body.replace(old.group(0), f'<p data-form-privacy>When you send the form, your details go to {e(cfg["form_service"])}, the service we use to receive enquiries, which passes them on to us. If the form cannot be sent, it offers WhatsApp instead.</p>')
        assert '{{' not in body, f'unfilled placeholder in src/{slug}.html'
        # contact email from site.json, as on the home page
        body = re.sub(r'(<a data-site-email href="mailto:)[^"]*("[^>]*>)[^<]*(</a>)',
                      lambda m: m[1] + cfg['email'] + m[2] + cfg['email'] + m[3], body)
        if slug == '404':      # served by GitHub Pages for any missing path
            url, out = f'{SITE}/404.html', ROOT / '404.html'
        else:
            url, out = f'{SITE}/{slug}/', ROOT / slug / 'index.html'
            out.parent.mkdir(exist_ok=True)
        hdr = mark_active(header, f'/{slug}/')
        out.write_text(shell(title, desc, url, rebase(body), head, hdr, footer,
                             page_ld(url, title, desc, crumb),
                             body_class=f'page-{slug}',
                             noindex=(slug == '404')))
        print('wrote', out.relative_to(ROOT))

    urls = [(SITE + '/', '1.0'), (SITE + '/about/', '0.7'), (SITE + '/invest/', '0.8'), (SITE + '/privacy/', '0.3')] + [(f'{SITE}/developments/{d["slug"]}/', '0.8') for d in devs]
    from datetime import date
    today = date.today().isoformat()
    (ROOT / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        ''.join(f'  <url>\n    <loc>{u}</loc>\n    <lastmod>{today}</lastmod>\n    <changefreq>monthly</changefreq>\n'
                f'    <priority>{p}</priority>\n  </url>\n' for u, p in urls) + '</urlset>\n')
    print('wrote sitemap.xml')


if __name__ == '__main__':
    if 'render' in sys.argv[1:]:
        render(sys.argv[sys.argv.index('render') + 1:])
    sys.exit(main())
