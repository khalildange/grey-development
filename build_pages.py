#!/usr/bin/env python3
"""Generate one page per development at developments/<slug>/index.html.

index.html stays the single source of truth: the cards in #projectGrid supply
name, location, status, stage, target, cover and brochure; UNIT_DATA supplies
the unit types and room schedules; the <style> block, header and footer are
lifted from it verbatim so the pages cannot drift from the home page.

A development without a UNIT_DATA entry (Grey Altura, whose brochure is image-only)
gets a short page with only what its card says. Nothing here is estimated.

Run ./build.sh rather than this file directly - the Tailwind stylesheet has to
be rebuilt afterwards, because it only contains classes it finds in the HTML.
"""
import html, json, re, struct, subprocess, sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
SITE = 'https://greydevelopmentng.com'
STAGES = ['Slab', 'Superstructure', 'Roofing', 'Finishing', 'Handover']
STATUS = {'selling': 'Now selling', 'completed': 'Completed', 'coming': 'Coming soon'}
SLUGS = {
    "Shafa's Residences": 'shafas-residences', "Amrah's Villas": 'amrahs-villas',
    'Eden I': 'eden-i', 'The Eden II': 'eden-ii',
    'Grey Oasis': 'grey-oasis', 'Grey Altura': 'grey-altura',
}
# The enquiry form's <option> text, where it differs from the card name.
FORM_OPTION = {}   # card name -> enquiry form option, only where the two differ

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

# Brochure pages shown on each development page, as (page, caption). `./build.sh render`
# re-exports them from the PDFs into assets/projects/<slug>/; a normal build only reads them.
MEDIA = {
    'shafas-residences': {
        'views': [(13, 'view-shafas'), (12, 'hero-shafas')],
        'map': [(4, 'Location')],
        'pdf': 'shafas-residences-brochure.pdf',
        'plans': [(6, 'Site plan'), (8, 'Terrace \u2014 ground floor'), (9, 'Terrace \u2014 first floor'),
                  (10, 'Terrace \u2014 second floor'), (11, 'Flats \u2014 ground to second floor')],
        'gallery': [(12, 'The estate'), (13, 'The terraces'), (14, 'Living room'), (15, 'Living room'),
                    (16, 'Lounge and kitchen'), (17, 'Bedroom'), (18, 'Living room')]},
    'amrahs-villas': {
        'views': [(10, 'view-amrahs-villas')],
        'map': [(4, 'Location')],
        'pdf': 'amrahs-villas-brochure.pdf',
        'plans': [(7, 'Ground floor'), (8, 'First floor'), (9, 'Pent floor')],
        'gallery': [(10, 'Front elevation'), (11, 'The villas'), (12, 'Corner view'), (13, 'The balconies')]},
    'eden-ii': {
        'views': [(12, 'view-eden-ii'), (13, 'hero-eden-ii')],
        'map': [(4, 'Location')],
        'pdf': 'eden-ii-brochure.pdf',
        'plans': [(8, 'Terrace \u2014 ground floor'), (9, 'Terrace \u2014 first floor'),
                  (10, 'Terrace \u2014 second floor'), (11, 'Block of flats')],
        'gallery': [(12, 'The terraces'), (13, 'The courtyard'), (14, 'Block of flats'), (15, 'Living room'),
                    (16, 'Kitchen and dining area'), (17, 'Bedroom')]},
    'eden-i': {
        'views': [(11, 'view-eden-i')],
        'map': [(4, 'Location')],
        'pdf': 'eden-i-brochure.pdf',
        'plans': [(8, 'Ground floor'), (9, 'First floor'), (10, 'Second floor')],
        'gallery': [(11, 'The terraces'), (12, 'The estate'), (13, 'Front elevation'), (14, 'Living room'),
                    (15, 'Kitchen'), (16, 'Dining area'), (17, 'Bedroom')]},
    'grey-oasis': {
        'views': [(1, 'hero-grey-oasis', (0.18, 0.70))],
        'map': [(3, 'Location')],
        'pdf': 'grey-oasis-brochure.pdf',
        'plans': [(7, 'Ground floor'), (8, 'First floor')],
        'gallery': [(5, 'Exterior'), (6, 'Exterior'), (9, 'Living room'), (10, 'Family living room'),
                    (11, 'Kitchen'), (12, 'Master bedroom'), (13, 'Master bathroom')]},
}

e = html.escape
# One icon system with the home page: thin stroke, round joins; internal links get a
# right arrow that nudges 4px, external files and maps the diagonal arrow.
_ICO = ('<svg class="ico ico-14 {cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{d}</svg>')
ARROW = _ICO.format(cls='nudge-r', d='<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>')
ARROW_UR = _ICO.format(cls='nudge-ur', d='<path d="M7 7h10v10"/><path d="M7 17 17 7"/>')


PAGE_SCRIPT = r'''  <script>
    (() => {
      const header = document.getElementById('siteHeader');
      const menuBtn = document.getElementById('menuBtn'), menu = document.getElementById('mobileMenu');
      const setMenu = (open) => {
        menu.classList.toggle('hidden', !open);
        menuBtn.setAttribute('aria-expanded', String(open));
        menuBtn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
        menuBtn.querySelector('path').setAttribute('d', open ? 'M6 6l12 12M18 6 6 18' : 'M4 8h16M4 16h16');
      };
      menuBtn.addEventListener('click', () => setMenu(menu.classList.contains('hidden')));
      document.addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && !menu.classList.contains('hidden')) { setMenu(false); menuBtn.focus(); } });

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

      // Image viewer: plans, gallery and map open in a dialog with previous / next.
      const lb = document.getElementById('lb'), links = [...document.querySelectorAll('a[data-lb]')];
      if (lb && lb.showModal && links.length) {
        const img = document.getElementById('lbImg'), cap = document.getElementById('lbCap'), cnt = document.getElementById('lbN');
        let at = 0;
        const go = (n) => {
          at = (n + links.length) % links.length; const a = links[at];
          img.src = a.href; img.alt = a.querySelector('img').alt;
          cap.textContent = a.dataset.cap; cnt.textContent = (at + 1) + ' / ' + links.length;
        };
        links.forEach((a, n) => a.addEventListener('click', (ev) => {
          if (ev.metaKey || ev.ctrlKey || ev.shiftKey) return;   // let "open in new tab" through
          ev.preventDefault(); go(n); lb.showModal();
        }));
        lb.querySelectorAll('[data-lb-step]').forEach(b => b.addEventListener('click', () => go(at + (+b.dataset.lbStep))));
        lb.querySelector('[data-lb-close]').addEventListener('click', () => lb.close());
        lb.addEventListener('click', (ev) => { if (ev.target === lb || ev.target.tagName === 'FIGURE') lb.close(); });
        lb.addEventListener('keydown', (ev) => { if (ev.key === 'ArrowRight') go(at + 1); if (ev.key === 'ArrowLeft') go(at - 1); });
        let x0 = null;
        lb.addEventListener('touchstart', (ev) => { x0 = ev.touches[0].clientX; }, { passive: true });
        lb.addEventListener('touchend', (ev) => {
          if (x0 === null) return; const dx = ev.changedTouches[0].clientX - x0; x0 = null;
          if (Math.abs(dx) > 50) go(at + (dx < 0 ? 1 : -1));
        });
        lb.addEventListener('close', () => { img.removeAttribute('src'); links[at].focus(); });
      }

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


def jpeg_size(path):
    """Width and height of a JPEG, read from its frame header."""
    with open(path, 'rb') as f:
        f.read(2)
        while True:
            marker, = struct.unpack('>H', f.read(2))
            size, = struct.unpack('>H', f.read(2))
            if 0xFFC0 <= marker <= 0xFFCF and marker not in (0xFFC4, 0xFFC8, 0xFFCC):
                f.read(1)
                h, w = struct.unpack('>HH', f.read(4))
                return w, h
            f.read(size - 2)


def img_size(path):
    """Width and height of a site image. WebP files are encoded from a JPEG of the same
    size kept beside them, so the JPEG header answers for both."""
    path = Path(path)
    return jpeg_size(path.with_suffix('.jpg') if path.suffix == '.webp' else path)


def webp(jpg):
    """Encode a WebP beside a JPEG. Pages use the WebP; the JPEG stays as the source
    and for link previews (og:image), which some apps still expect as JPEG."""
    subprocess.run(['cwebp', '-quiet', '-q', '78', '-m', '6', '-metadata', 'none', str(jpg), '-o',
                    str(Path(jpg).with_suffix('.webp'))], check=True)


def render():
    """Re-export clean renders, floor plans, gallery pages and maps from the brochure PDFs."""
    import tempfile
    tool = Path(tempfile.gettempdir()) / 'grey-pdfpage'
    subprocess.run(['swiftc', '-O', str(ROOT / 'tools/pdfpage.swift'), '-o', str(tool)], check=True)
    for slug, m in MEDIA.items():
        pdf = ROOT / 'assets/brochures' / m['pdf']
        # Clean renders for the hero, cards and galleries: a gallery page with its caption
        # strip cut off (or, for a cover, just the band holding the render), at two widths.
        for view in m.get('views', []):
            page_no, name = view[0], view[1]
            # The bottom edge stops above the "Artist's impression" chip printed in the corner of
            # each brochure render; the site adds its own label where one is needed.
            top, bottom = view[2] if len(view) > 2 else (0.0, 0.80)
            tmp = Path(tempfile.gettempdir()) / 'grey-view.jpg'
            subprocess.run([str(tool), str(pdf), str(page_no), '2400', str(tmp), '0.92'], check=True)
            # sips centres the crop when the offset is 0, so the top edge is asked for as row 1.
            _, ph = jpeg_size(tmp)   # fractions are of the page height, which is not the width
            subprocess.run(['sips', '-c', str(round(ph * (bottom - top))), '2400', '--cropOffset',
                            str(max(1, round(ph * top))), '0', str(tmp)], check=True, capture_output=True)
            for w, q in ((2000, '78'), (1100, '76')):
                out_jpg = ROOT / 'assets/projects' / f'{name}-{w}.jpg'
                subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', q, '--resampleWidth', str(w),
                                str(tmp), '--out', str(out_jpg)], check=True, capture_output=True)
                webp(out_jpg)
        out = ROOT / 'assets/projects' / slug
        out.mkdir(exist_ok=True)
        for kind in ('plans', 'gallery', 'map'):
            for page_no, _ in m[kind]:
                jpg = out / f'{kind[:4]}-p{page_no:02d}.jpg'
                subprocess.run([str(tool), str(pdf), str(page_no), '1600', str(jpg), '0.8'], check=True)
                webp(jpg)
        print('rendered', slug)


def media_figs(slug, kind, name):
    figs = ''
    for n, (page_no, cap) in enumerate(MEDIA.get(slug, {}).get(kind, [])):
        rel = f'assets/projects/{slug}/{kind[:4]}-p{page_no:02d}.webp'
        if not (ROOT / rel).exists():
            continue
        w, h = img_size(ROOT / rel)
        what = {'plans': 'floor plan', 'map': 'location map from the brochure'}.get(kind, 'artist\u2019s impression')
        figs += (f'<figure class="reveal"{" data-delay=1" if n % 2 else ""}>'
                 f'<a href="/{rel}" target="_blank" rel="noopener" class="gal" data-lb data-cap="{e(cap)}" aria-label="{e(cap)} \u2014 view larger">'
                 f'<img src="/{rel}" width="{w}" height="{h}" alt="{e(name)} \u2014 {e(cap)}, {what}" loading="lazy" decoding="async" class="w-full h-auto block" /></a>'
                 f'<figcaption class="mono text-xs uppercase tracking-[.04em] text-muted mt-3">{e(cap)}</figcaption></figure>')
    return figs


def between(s, a, b, start=0):
    i = s.index(a, start)
    j = s.index(b, i) + len(b)
    return s[i:j]


def rebase(fragment):
    """Point a fragment lifted from the home page at the site root."""
    fragment = re.sub(r'(href|src)="assets/', r'\1="/assets/', fragment)
    return re.sub(r'href="#([a-z]+)"', r'href="/#\1"', fragment)


def parse_cards(src):
    grid = src[src.index('id="projectGrid"'):src.index('id="projEmpty"') if 'id="projEmpty"' in src else None]
    cards = []
    for m in re.finditer(r'<article class="card [^>]*>.*?</article>', grid, re.S):
        a = m.group(0)
        g = lambda pat: (re.search(pat, a, re.S) or [None, ''])[1].strip()
        name = html.unescape(re.sub(r'<[^>]+>', '', g(r'<h3[^>]*>(.*?)</h3>')))
        cards.append({
            'name': name, 'slug': SLUGS[name],
            'status': g(r'data-status="([^"]*)"'), 'stage': int(g(r'data-stage="([^"]*)"') or 0),
            'updated': g(r'data-updated="([^"]*)"'),
            'stage_label': html.unescape(g(r'data-stage-label="([^"]*)"')),
            'media': g(r'data-media="([^"]*)"'),
            'cover': g(r'<img src="([^"]*)"'), 'alt': html.unescape(g(r'alt="([^"]*)"')),
            # Tags stripped, so markup in the card can never reach a page title.
            'loc': html.unescape(re.sub(r'<[^>]+>', '', g(r'class="card-loc">(.*?)</span>'))).strip(),
            'desc': html.unescape(g(r'<p class="card-desc">(.*?)</p>')),
            'brochure': g(r'href="(assets/brochures/[^"]*)"'),
            'unit': html.unescape(g(r'data-unit="([^"]*)"')),
        })
    assert len(cards) == len(SLUGS), f'expected {len(SLUGS)} cards, found {len(cards)}'
    return cards


def parse_units(src):
    i = src.index('const UNIT_DATA = ') + len('const UNIT_DATA = ')
    literal = src[i:src.index('\n    };', i) + len('\n    }')]
    out = subprocess.run(['node', '-e', 'process.stdout.write(JSON.stringify((' + literal + ')))'],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


MEDIA_CAPTION = {
    'impression': '<figcaption class="mono text-xs uppercase tracking-[.04em] text-muted mt-4">Artist&rsquo;s impression</figcaption>',
    'photo': '<figcaption class="mono text-xs uppercase tracking-[.04em] text-muted mt-4">Site photograph</figcaption>',
}


def stage_label(st, override=''):
    if override:
        return override
    return 'In planning' if st == 0 else ('Delivered' if st >= 5 else STAGES[st])


def type_block(t):
    hl = ''.join(f'<li>{e(x)}</li>'
                 for x in t['highlights'])
    if t['floors']:
        floors = ''
        for f in t['floors']:
            note = f.get('note', '')
            rows = ''.join(f'<div class="uspec"><dt>{e(r[0])}</dt><dd>{e(r[1])}</dd></div>' for r in f['rooms'])
            floors += (f'<div class="mb-8 last:mb-0"><div class="floor-head">'
                       f'<h4 class="h3">{e(f["name"])}</h4>'
                       f'<span class="mono text-xs text-muted">{e(note)}</span></div><dl>{rows}</dl></div>')
        right = f'<p class="eyebrow mb-4">Room schedule</p>{floors}'
    else:
        right = ('<p class="eyebrow mb-4">Floor plans</p>'
                 '<p class="text-body text-[.9375rem]">Dimensioned floor plans for this unit type are published in the brochure.</p>')
    return f'''
        <div class="reveal grid lg:grid-cols-[minmax(0,24rem)_minmax(0,1fr)] gap-10 lg:gap-20 py-12 border-t border-line first:border-t-0 first:pt-0">
          <div>
            <h3 class="display h-sub">{e(t['name'])}</h3>
            <p class="mono text-sm text-porcelain mt-2">{e(t['size'])}</p>
            <p class="text-body text-[.9375rem] mt-4">{e(t['summary'])}</p>
            <ul class="ticks space-y-1.5 mt-5">{hl}</ul>
          </div>
          <div>{right}</div>
        </div>'''


def page(card, cards, units, head, header, footer):
    name, slug = card['name'], card['slug']
    data = units.get(card['unit']) or {}
    types = data.get('types', [])
    features = data.get('features', [])
    travel = data.get('travel', [])
    plan = data.get('plan')
    address = data.get('meta') or data.get('address') or card['loc']
    url = f'{SITE}/developments/{slug}/'
    cover = '/' + card['cover']
    lg = re.sub(r'-1100\.(jpg|webp)$', r'-2000.\1', card['cover']) if re.search(r'-1100\.(jpg|webp)$', card['cover']) else ''
    cw, ch = img_size(ROOT / card['cover'])
    if lg and (ROOT / lg).exists():
        lw, lh = img_size(ROOT / lg)
        img = (f'<img src="/{lg}" width="{lw}" height="{lh}" srcset="{cover} {cw}w, /{lg} {lw}w" '
               f'sizes="(min-width:1024px) 46vw, 92vw" alt="{e(card["alt"])}" fetchpriority="high" decoding="async" class="w-full h-auto block" />')
    else:
        img = (f'<img src="{cover}" width="{cw}" height="{ch}" alt="{e(card["alt"])}" fetchpriority="high" '
               f'decoding="async" class="w-full h-auto block" />')
    st = max(0, min(5, card['stage']))
    # Cumulative, as on the cards: ink for stages complete, bronze for the stage under way.
    track = ''.join(f'<span class="tl-seg{" is-done" if st >= 5 or i < st else (" is-current" if i == st else "")}"></span>'
                    for i in range(5))
    enquire = f'/?interest={quote(FORM_OPTION.get(name, name))}#contact'
    wa = 'https://wa.me/2348078963703?text=' + quote(f"Hello GREY Development, I'd like to enquire about {name}.")
    brochure = '/' + card['brochure'] if card['brochure'] else ''
    title = f'{name} — {card["loc"]} | GREY Development Limited'
    desc = card['desc']                                   # visible intro
    status = STATUS[card['status']] + (f', {card["stage_label"].lower()}' if card['stage_label'] else '')
    sdesc = f'{SEARCH_DESC[slug]} {status}.'               # search and link previews
    assert len(sdesc) <= 160, (slug, len(sdesc))
    og_w, og_h = img_size(ROOT / re.sub(r'\.webp$', '.jpg', cover).lstrip('/'))
    n = [0]
    def num(label):
        n[0] += 1
        return f'{n[0]:02d} | {label}'

    glance = num('At a glance')   # numbered first: it is the first section on the page
    sections = ''
    if types:
        sections += f'''
    <section class="sec border-t border-line">
      <div class="wrap">
        <p class="reveal eyebrow mb-4">{num('The homes')}</p>
        <h2 class="reveal display h-sec mb-12">Unit types <span class="gradword">and room schedule.</span></h2>
        {''.join(type_block(t) for t in types)}
        <p class="reveal note mt-8 max-w-2xl">{e(data.get('price', 'Price on request'))}. Areas are from the brochure room schedule; final built-up area is slightly higher once wall thickness and circulation are included.</p>
      </div>
    </section>'''

    plans = media_figs(slug, 'plans', name)
    if plans:
        sections += f'''
    <section class="sec bg-panel">
      <div class="wrap">
        <p class="reveal eyebrow mb-4">{num('Floor plans')}</p>
        <h2 class="reveal display h-sec mb-12">Drawn before <span class="gradword">it is built.</span></h2>
        <div class="grid md:grid-cols-2 gap-x-8 gap-y-10">{plans}</div>
        <p class="reveal note mt-8 max-w-2xl">Room areas as stated on the architect\u2019s drawings. Plans are for illustration and are not to scale. Select a plan to view it larger.</p>
      </div>
    </section>'''
    gallery = media_figs(slug, 'gallery', name)
    if gallery:
        sections += f'''
    <section class="on-void sec">
      <div class="wrap">
        <p class="reveal eyebrow mb-4">{num('Gallery')}</p>
        <h2 class="reveal display h-sec mb-12">Inside <span class="gradword">and out.</span></h2>
        <div class="grid md:grid-cols-2 gap-x-8 gap-y-10">{gallery}</div>
        <p class="reveal note mt-8 max-w-2xl">All images are artist\u2019s impressions from the brochure.</p>
      </div>
    </section>'''

    cols = []
    if features:
        items = ''.join(f'<li class="py-2.5 border-b border-line">{e(x)}</li>' for x in features)
        cols.append(f'<div class="reveal"><h3 class="display h-item mb-5">Estate features</h3><ul class="ticks">{items}</ul></div>')
    if travel:
        rows = ''.join(f'<div class="uspec"><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in travel)
        cols.append(f'<div class="reveal" data-delay="1"><h3 class="display h-item mb-5">Getting around</h3><dl>{rows}</dl>'
                    f'<p class="note mt-4">Drive times by car, as given in the brochure.</p></div>')
    if plan and card['status'] != 'completed':
        rows = ''.join(f'<div class="uspec"><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in plan[1])
        cols.append(f'<div class="reveal" data-delay="2"><h3 class="display h-item mb-5">{e(plan[0])}</h3><dl>{rows}</dl>'
                    f'<p class="note mt-4">As published in the brochure. Terms are confirmed in writing at subscription.</p></div>')
    loc_map = media_figs(slug, 'map', name)
    if cols:
        sections += f'''
    <section class="sec">
      <div class="wrap">
        <p class="reveal eyebrow mb-4">{num('The estate')}</p>
        <h2 class="reveal display h-sec mb-12">What comes <span class="gradword">with the address.</span></h2>
        <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-x-12 gap-y-12">{''.join(cols)}</div>
        {f'<div class="max-w-4xl mt-14">{loc_map}</div>' if loc_map else ''}
      </div>
    </section>'''

    others = ''.join(
        f'<a href="/developments/{c["slug"]}/" class="group flex flex-col sm:flex-row sm:items-baseline sm:justify-between gap-1 sm:gap-6 py-5 border-b border-line t-std">'
        f'<span class="display h-item t-std group-hover:text-gold-ink">{e(c["name"])}</span>'
        f'<span class="mono text-xs uppercase tracking-[.04em] text-muted sm:shrink-0">{e(c["loc"])} &middot; {e(STATUS[c["status"]])}</span></a>'
        for c in cards if c['slug'] != slug)

    brochure_btn = (f'<a href="{brochure}" target="_blank" rel="noopener" class="btn btn-line">Brochure (PDF) {ARROW_UR}</a>'
                    if brochure else '')
    ld = json.dumps({
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'WebPage', '@id': url, 'url': url, 'name': title, 'description': sdesc,
             'primaryImageOfPage': SITE + re.sub(r'\.webp$', '.jpg', cover), 'isPartOf': {'@id': SITE + '/#org'}},
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'},
                {'@type': 'ListItem', 'position': 2, 'name': 'Developments', 'item': SITE + '/#developments'},
                {'@type': 'ListItem', 'position': 3, 'name': name, 'item': url}]},
        ]}, ensure_ascii=False, indent=2)

    return f'''<!DOCTYPE html>
<html lang="en" class="scroll-smooth">
<head>
  <!-- GENERATED by build_pages.py from index.html - edit that, then run ./build.sh -->
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{e(title)}</title>
  <meta name="description" content="{e(sdesc)}" />
  <meta property="og:title" content="{e(name)} — {e(card['loc'])}" />
  <meta property="og:description" content="{e(sdesc)}" />
  <meta property="og:image" content="{SITE}{re.sub(r'\.webp$', '.jpg', cover)}" />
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

  <main id="main">
    <section class="on-void bg-void pt-28 sm:pt-36 pb-16 sm:pb-24">
      <div class="wrap">
        <nav aria-label="Breadcrumb" class="crumb hero-in mono text-xs uppercase tracking-[.04em] text-muted mb-10">
          <a href="/#developments" class="inline-block py-1.5 t-micro">Developments</a> <span aria-hidden="true">/</span> <span class="text-offwhite">{e(name)}</span>
        </nav>
        <div class="grid lg:grid-cols-2 gap-10 lg:gap-16 items-end">
          <div>
            <span class="hero-in eyebrow" style="animation-delay:.08s">{e(STATUS[card['status']])}</span>
            <h1 class="hero-in display h-page mt-6" style="animation-delay:.16s">{e(name)}</h1>
            <p class="hero-in mono text-xs uppercase tracking-[.04em] text-muted mt-5" style="animation-delay:.24s">{e(address)}</p>
            <p class="hero-in text-body mt-6 max-w-xl leading-relaxed" style="animation-delay:.32s">{e(desc)}</p>
            <div class="hero-in flex flex-wrap items-center gap-3 mt-9" style="animation-delay:.4s">
              <a href="{enquire}" class="btn btn-invert">Enquire {ARROW}</a>
              <a href="{wa}" target="_blank" rel="noopener" class="btn btn-line">WhatsApp</a>
              {brochure_btn}
            </div>
            <div class="hero-in share flex flex-wrap items-center gap-x-5 gap-y-2 mt-6 mono text-xs uppercase tracking-[.04em]" style="animation-delay:.46s">
              <span class="text-muted">Share</span>
              <a href="https://wa.me/?text={quote(f'{name}, {card["loc"]}: {url}')}" target="_blank" rel="noopener">WhatsApp</a>
              <a href="mailto:?subject={quote(f'{name} by GREY Development')}&amp;body={quote(f'{name}, {card["loc"]}. {url}')}">Email</a>
              <button type="button" data-copy="{url}">Copy link</button>
            </div>
          </div>
          <figure class="hero-in" style="animation-delay:.3s">
            <div class="gal">{img}</div>
            {MEDIA_CAPTION.get(card['media'], '')}
          </figure>
        </div>
      </div>
    </section>

    <section class="sec">
      <div class="wrap">
        <p class="reveal eyebrow mb-4">{glance}</p>
        <dl class="reveal grid grid-cols-2 lg:grid-cols-4 gap-x-8 gap-y-10 border-t border-line pt-10" data-delay="1">
          <div><dt class="eyebrow mb-2">Status</dt><dd class="display h-item">{e(STATUS[card['status']])}</dd></div>
          <div><dt class="eyebrow mb-2">Location</dt><dd class="display h-item">{e(card['loc'])}</dd></div>
          <div><dt class="eyebrow mb-2">Delivery stage</dt><dd class="display h-item">{e(stage_label(st, card['stage_label']))}</dd></div>
          <div><dt class="eyebrow mb-2">Target</dt><dd class="display h-item" id="target" data-raw="{e(card['updated'])}" data-stage="{st}">{e(card['updated'].capitalize() if st in (0, 5) else 'Schedule on request')}</dd></div>
        </dl>
        <div class="reveal max-w-xl mt-12" data-delay="2">
          <div class="tl-track" role="img" aria-label="Delivery progress: {e(stage_label(st, card['stage_label']))}">{track}</div>
          <div class="hidden sm:flex justify-between mono text-xs uppercase tracking-[.04em] text-muted mt-3" aria-hidden="true">{''.join(f'<span>{s}</span>' for s in STAGES)}</div>
        </div>
      </div>
    </section>
{sections}

    <section class="on-void sec">
      <div class="wrap">
        <div class="grid lg:grid-cols-[minmax(0,24rem)_minmax(0,1fr)] gap-12 lg:gap-20">
          <div class="reveal">
            <p class="eyebrow mb-4">{num('Next step')}</p>
            <h2 class="display h-sec">Ask about <span class="gradword">{e(name)}.</span></h2>
            <p class="text-body mt-5 leading-relaxed">Tell us what you are weighing. Our team responds within one business day.</p>
            <div class="flex flex-wrap gap-3 mt-8">
              <a href="{enquire}" class="btn btn-invert">Start an enquiry {ARROW}</a>
              <a href="tel:+2348078963703" class="btn btn-line">Call 0807 896 3703</a>
            </div>
          </div>
          <div class="reveal" data-delay="1">
            <p class="eyebrow mb-2">Other developments</p>
            <div class="border-t border-line">{others}</div>
          </div>
        </div>
      </div>
    </section>
  </main>

{footer}

  <dialog id="lb" class="lb on-void" aria-label="Image viewer">
    <button type="button" class="x" data-lb-close aria-label="Close viewer"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg></button>
    <button type="button" class="prev" data-lb-step="-1" aria-label="Previous image"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg></button>
    <button type="button" class="next" data-lb-step="1" aria-label="Next image"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg></button>
    <figure><img id="lbImg" alt="" /><figcaption><span id="lbCap"></span><span class="n" id="lbN"></span></figcaption></figure>
  </dialog>

{PAGE_SCRIPT}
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

{PAGE_SCRIPT}
</body>
</html>
"""


def page_ld(url, title, desc, crumb):
    return json.dumps({'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url, 'url': url, 'name': title, 'description': desc, 'isPartOf': {'@id': SITE + '/#org'}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': crumb, 'item': url}]}]}, ensure_ascii=False, indent=2)


def about_photo(cards):
    """Lead image for /about/: the Eden I card's image, uncropped, captioned like documentation.
    The caption follows the card's data-media flag, so a real photograph reads 'Site photograph'."""
    c = next(x for x in cards if x['slug'] == 'eden-i')
    src = c['cover']
    lg = re.sub(r'-1100\.(jpg|webp)$', r'-2000.\1', src)
    w, h = img_size(ROOT / lg)
    kind = {'photo': 'Site photograph', 'impression': 'Artist’s impression'}.get(c['media'], '')
    cap = ' · '.join(x for x in (c['name'], c['loc'], STATUS[c['status']], kind) if x)
    return (f'<figure><img src="/{lg}" srcset="/{src} 1100w, /{lg} 2000w" sizes="(min-width:1024px) 52vw, 92vw" '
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


def compare_block(cfg):
    """The Eden I comparison slider: the brochure rendering against the delivered building.
    Save the handover photograph as assets/projects/eden-i/delivered.jpg (landscape, about
    2000px wide, taken from the same viewpoint as view-eden-i) and run ./build.sh: the WebP
    copy, the image and the caption follow. Until then the delivered side is a marked slot.
    "show_empty_slot": false in site.json hides the slider and shows the rendering alone."""
    base = 'assets/projects/view-eden-i'
    img = (f'<img src="{base}-1100.webp" srcset="{base}-1100.webp 1100w, {base}-2000.webp 2000w" sizes="(min-width:1024px) 52vw, 92vw" '
           'width="1100" height="622" alt="Eden I, Katampe: the terrace homes from the estate road, as rendered." loading="lazy" decoding="async" />')
    photo = ROOT / 'assets/projects/eden-i/delivered.jpg'
    if photo.exists():
        if not photo.with_suffix('.webp').exists() or photo.with_suffix('.webp').stat().st_mtime < photo.stat().st_mtime:
            webp(photo)
        w, h = img_size(photo)
        side = (f'<img src="assets/projects/eden-i/delivered.webp" width="{w}" height="{h}" '
                'alt="Eden I, Katampe: the completed terrace homes, photographed." loading="lazy" decoding="async" />')
        cap = 'Eden I, Katampe. Left, the brochure rendering. Right, the completed homes.'
    elif cfg.get('eden_i_compare', {}).get('show_empty_slot', True):
        side = '<div class="compare-slot"><p>Eden I, Katampe<br />Handover photograph to follow</p></div>'
        cap = 'Eden I, Katampe. Left, the brochure rendering. Right, reserved for the handover photograph.'
    else:
        return (f'<figure class="reveal" data-delay="1"><div class="compare" style="cursor:default">{img}</div>'
                '<figcaption class="figcap">Eden I, Katampe. Artist\u2019s impression.</figcaption></figure>')
    knob = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m8 7-5 5 5 5M16 7l5 5-5 5"/></svg>'
    return (f'<figure class="reveal" data-delay="1">\n            <div class="compare" id="compare">\n'
            f'              <div class="compare-b">{side}<span class="compare-tag">Delivered</span></div>\n'
            f'              <div class="compare-a">{img}<span class="compare-tag">Rendering</span></div>\n'
            f'              <div class="compare-line" aria-hidden="true"><span class="compare-knob">{knob}</span></div>\n'
            '              <input type="range" min="0" max="100" value="50" step="5" aria-label="Compare the Eden I rendering with the delivered homes" />\n'
            f'            </div>\n            <figcaption class="figcap">{cap}</figcaption>\n          </figure>')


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


def apply_site_config(src):
    """Write the contact email from site.json into index.html wherever it appears."""
    email = json.loads((ROOT / 'site.json').read_text())['email']
    src = re.sub(r'(<a data-site-email href="mailto:)[^"]*("[^>]*>)[^<]*(</a>)', lambda m: m[1] + email + m[2] + email + m[3], src)
    src = re.sub(r'("email": ")[^"]*(")', lambda m: m[1] + email + m[2], src, count=1)
    src = re.sub(r"(const CONTACT_EMAIL = ')[^']*(')", lambda m: m[1] + email + m[2], src, count=1)
    return src


def main():
    src = (ROOT / 'index.html').read_text()
    cfg = json.loads((ROOT / 'site.json').read_text())
    new = apply_site_config(src)
    new = re.sub(r'<!-- PROOF:start -->.*?<!-- PROOF:end -->', lambda m: '<!-- PROOF:start -->' + proof_block(cfg) + '<!-- PROOF:end -->', new, flags=re.S)
    new = re.sub(r'<!-- COMPARE:start -->.*?<!-- COMPARE:end -->', lambda m: '<!-- COMPARE:start -->' + compare_block(cfg) + '<!-- COMPARE:end -->', new, flags=re.S)
    new = fix_img_sizes(new)
    if new != src:
        (ROOT / 'index.html').write_text(new)
        print('updated index.html (site.json, image sizes)')
    src = new
    cards, units = parse_cards(src), parse_units(src)

    icon = re.search(r'(?:  <link rel="(?:icon|apple-touch-icon)"[^\n]*\n)+', src).group(0)
    style = between(src, '  <style>', '</style>')
    assert 'url(assets' not in style
    css = re.search(r'<link rel="stylesheet" href="assets/tailwind\.css[^"]*" />', src).group(0)
    fonts = between(src, '  <!-- FONTS:start -->', '<!-- FONTS:end -->') + '\n'
    head = (icon + fonts + "  <script>document.documentElement.classList.add('js');addEventListener('pagereveal',function(e){var v=e.viewTransition;if(v){v.ready.catch(function(){});v.finished.catch(function(){});}});</script>\n" + style + '\n  ' + rebase(css))

    header = rebase(between(src, '  <header id="siteHeader"', '</header>'))
    # No hero to sit over here, so the bar starts in its scrolled (glass) state.
    header = header.replace('class="fixed top-0 inset-x-0 z-50"', 'class="scrolled fixed top-0 inset-x-0 z-50"', 1)
    header = header.replace('href="/#home"', 'href="/"')
    footer = rebase(between(src, '  <footer class="on-void', '</footer>'))

    for c in cards:
        out = ROOT / 'developments' / c['slug'] / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(c, cards, units, head, mark_active(header, '/#developments'), footer))
        print('wrote', out.relative_to(ROOT))

    fill = {'{{PHOTO}}': about_photo(cards)}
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

    urls = [(SITE + '/', '1.0'), (SITE + '/about/', '0.7'), (SITE + '/invest/', '0.8'), (SITE + '/privacy/', '0.3')] + [(f'{SITE}/developments/{c["slug"]}/', '0.8') for c in cards]
    from datetime import date
    today = date.today().isoformat()
    (ROOT / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        ''.join(f'  <url>\n    <loc>{u}</loc>\n    <lastmod>{today}</lastmod>\n    <changefreq>monthly</changefreq>\n'
                f'    <priority>{p}</priority>\n  </url>\n' for u, p in urls) + '</urlset>\n')
    print('wrote sitemap.xml')


if __name__ == '__main__':
    if 'render' in sys.argv[1:]:
        render()
    sys.exit(main())
