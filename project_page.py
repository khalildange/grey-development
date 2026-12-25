"""The project detail page: one template for all six developments.

Each function below is one component and returns its HTML. They read a
development from src/data/developments.ts (loaded by build_pages.py), so a page
changes by changing the data, not the markup. Styles are in assets/project.css
and behaviour in assets/project.js. Without JavaScript every panel is shown.

  project_hero          hero image, title, docked spec bar
  project_sticky_nav    section links that stay under the main menu
  overview              narrative and fact sheet
  floor_plan_explorer   unit tabs, plan canvas, room schedule
  finish_schedule       tabs on desktop, accordion on phones
  payment_calculator    or delivery_record when the development is complete
  project_gallery       bento grid; viewer() is the lightbox
  neighbourhood         coordinates, map, drive times
  enquiry_band          form bound to the development
  next_development_bar  the next of the six
"""
import html, json, re, struct
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
SITE = 'https://greydevelopmentng.com'
STAGES = ['Slab', 'Superstructure', 'Roofing', 'Finishing', 'Handover']
STATUS = {'selling': 'Now selling', 'completed': 'Completed', 'coming': 'Coming soon'}
AVAILABILITY = {'available': 'Available', 'limited': 'Limited', 'sold-out': 'Sold out', 'coming-soon': 'Coming soon'}
IMAGE_KIND = {'impression': 'Artist’s impression', 'photo': 'Delivered photography', 'drawing': 'Drawing, not to scale'}
PHONE, WA = '+2348078963703', 'https://wa.me/2348078963703'
WA_ICON = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/></svg>'

e = lambda s: html.escape(str(s))


def icon(d, cls=''):
    return (f'<svg class="ico {cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{d}</svg>')


ARROW = icon('<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>', 'ico-14 nudge-r')
ARROW_UR = icon('<path d="M7 7h10v10"/><path d="M7 17 17 7"/>', 'ico-14 nudge-ur')
BACK = icon('<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>', 'ico-14')
FILE = icon('<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/>', 'ico-14')
EXPAND = icon('<path d="M15 3h6v6"/><path d="M9 21H3v-6"/><path d="m21 3-7 7"/><path d="m3 21 7-7"/>')
PLUS = '<svg class="dd-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.25" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>'


# ---------------------------------------------------------------- helpers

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


def article(phrase):
    """"a" or "an" for the sound the phrase starts with: an 8-, 11- or 18-month plan, a 12-month plan."""
    word = phrase.split()[0].lower() if phrase.strip() else ''
    digits = ''.join(ch for ch in word.split('-')[0] if ch.isdigit())
    if digits and word[0].isdigit():
        # eight, eighty, eight hundred...; eleven and eighteen, also as thousands (11,000) and millions
        return 'an' if digits[0] == '8' or (len(digits) % 3 == 2 and digits[:2] in ('11', '18')) else 'a'
    return 'an' if word[:1] in tuple('aeio') else 'a'


def hero_of(d):
    return d.get('hero') or {'src': d['cover']['src'], 'srcLarge': d['cover'].get('srcLarge'), 'alt': d['cover']['alt'], 'kind': d['cover'].get('kind', 'impression')}


def hero_preload(d):
    """A preload for the hero render that matches its <img>, so the fetch starts before the long <style> block is read."""
    hero = hero_of(d)
    src, large = hero['src'], hero.get('srcLarge')
    if not large:
        return f'  <link rel="preload" as="image" href="/{src}" fetchpriority="high" />\n'
    sw, _ = img_size(ROOT / src)
    lw, _ = img_size(ROOT / large)
    return f'  <link rel="preload" as="image" imagesrcset="/{src} {sw}w, /{large} {lw}w" imagesizes="100vw" fetchpriority="high" />\n'


def picture(src, large, alt, sizes, cls='', eager=False, extra=''):
    """An <img> at one or two widths with its real dimensions."""
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    use = large or src
    w, h = img_size(ROOT / use)
    sset = ''
    if large:
        sw, _ = img_size(ROOT / src)
        sset = f'srcset="/{src} {sw}w, /{large} {w}w" sizes="{sizes}" '
    return f'<img src="/{use}" {sset}width="{w}" height="{h}" alt="{e(alt)}" {load} {'' if eager else 'decoding="async" '}class="{cls}" {extra}/>'


def media_path(d, m):
    return f'assets/projects/{d["slug"]}/{m["file"]}.webp'


def stage_label(d):
    st = d['stage']
    return d.get('stageLabel') or ('In planning' if st == 0 else 'Delivered' if st >= 5 else STAGES[st])


def target(d):
    """Delivery target. project.js replaces a month that has passed with "Schedule on request"."""
    st, raw = d['stage'], d['target']
    # In planning or handed over, the stage label already says it; a word target such as
    # PLANNING or COMPLETE would only repeat it (same rule as the home page cards).
    settled = st >= 5 or (st == 0 and not d.get('stageLabel'))
    if settled and not re.search(r'\d{4}$', raw.strip()):
        return ''
    shown = raw.capitalize() if st in (0, 5) else 'Schedule on request'
    return f'<span data-raw="{e(raw)}" data-stage="{st}">{e(shown)}</span>'


def track(d):
    st = d['stage']
    segs = ''.join(f'<span class="tl-seg{" is-done" if st >= 5 or i < st else (" is-current" if i == st else "")}"></span>' for i in range(5))
    names = ''.join(f'<span>{s}</span>' for s in STAGES)
    return (f'<div class="tl-track" role="img" aria-label="Delivery progress: {e(stage_label(d))}">{segs}</div>'
            f'<div class="track-names" aria-hidden="true">{names}</div>')


def ask(label, cls, intent='', unit='', icon_html=ARROW, note=''):
    """A link to the enquiry form that fills part of it in (see [data-ask] in project.js)."""
    data = {k: v for k, v in (('intent', intent), ('unit', unit), ('note', note)) if v}
    return f'<a href="#enquire" class="{cls}" data-ask="{e(json.dumps(data, ensure_ascii=False))}">{e(label)} {icon_html}</a>'


def brochure_link(d, label, cls, ico=FILE):
    if not d.get('brochure'):
        return ''
    return f'<a href="/{d["brochure"]}" download class="{cls}">{e(label)} {ico}</a>'


def head_block(num, eyebrow, title, lede='', tid=''):
    p = f'<p class="lede">{lede}</p>' if lede else ''
    return (f'<div class="sec-head reveal"><div><p class="eyebrow">{num} | {e(eyebrow)}</p>'
            f'<h2 class="display h-sec"{f" id={tid}" if tid else ""}>{e(title)}</h2></div>{p}</div>')


# ------------------------------------------------------------- components

def project_hero(d, index, total):
    hero = hero_of(d)
    focus = hero.get('focus', '50% 50%')
    img = picture(hero['src'], hero.get('srcLarge'), hero['alt'], '100vw', 'ph-img', eager=True, extra=f'style="object-position:{focus}" ')
    quiet = '' if d['status'] == 'selling' else ' is-quiet'
    cta = 'Enquire / Reserve' if d['status'] == 'selling' else 'Enquire'
    cells = [('Location', e(d['location'])), ('Typology', e(d['typology'])),
             ('Floor area', e(d.get('floorArea', 'On request'))),
             ('Delivery', e(stage_label(d)) + (f'<span class="sb-sub">{target(d)}</span>' if target(d) else ''))]
    spec = ''.join(f'<div class="sb-cell"><dt>{k}</dt><dd>{v}</dd></div>' for k, v in cells)
    return f'''
    <section class="ph on-void" id="top" aria-labelledby="projectTitle">
      {img}
      <div class="ph-scrim" aria-hidden="true"></div>
      <div class="wrap ph-top hero-in">
        <a href="/#developments" class="ph-back">{BACK} All developments</a>
        <span class="ph-index" aria-label="Development {index} of {total}">{index:02d} / {total:02d}</span>
      </div>
      <div class="wrap ph-copy">
        <p class="ph-tags hero-in"><span class="status{quiet}"><i aria-hidden="true"></i>{e(STATUS[d['status']])}</span><span class="ph-kind">{IMAGE_KIND[hero['kind']]}</span></p>
        <h1 class="display h-hero hero-in" id="projectTitle" style="animation-delay:.08s">{e(d['name'])}</h1>
        <p class="ph-loc hero-in" style="animation-delay:.16s">{e(d['address'])}</p>
        <p class="ph-intro hero-in" style="animation-delay:.22s">{e(d['intro'])}</p>
      </div>
      <div class="sb hero-in" style="animation-delay:.3s">
        <div class="wrap sb-grid">
          <dl class="sb-cells">{spec}</dl>
          <div class="sb-actions">
            {ask(cta, 'btn btn-primary', intent='Reserve a Unit' if d['status'] == 'selling' else '')}
            {brochure_link(d, 'Download brochure', 'sb-dl')}
          </div>
        </div>
      </div>
    </section>'''


def project_sticky_nav(d):
    done = d['status'] == 'completed'
    items = [('overview', 'Overview'), ('floor-plans', 'Floor Plans'), ('finishes', 'Finish Schedule'),
             ('payment', 'Delivery' if done else 'Payment Plan'), ('gallery', 'Gallery'), ('enquire', 'Enquire')]
    links = ''.join(f'<a href="#{i}">{t}</a>' for i, t in items)
    return f'''
    <nav class="pn" id="projectNav" aria-label="{e(d['name'])} sections">
      <div class="wrap pn-in"><span class="pn-name" aria-hidden="true">{e(d['name'])}</span><div class="pn-links">{links}</div></div>
    </nav>'''


def overview(d):
    paras = ''.join(f'<p>{e(p)}</p>' for p in d['narrative'][1:])
    return f'''
    <section class="sec" id="overview" aria-labelledby="overviewTitle">
      <div class="wrap">
        <div class="ov">
          <div class="reveal">
            <p class="eyebrow">01 | Overview</p>
            <h2 class="display h-sec" id="overviewTitle">{e(d['overviewTitle'])}</h2>
            <p class="ov-lead">{e(d['narrative'][0])}</p>
            <div class="ov-body">{paras}</div>
          </div>
        </div>
        <div class="ov-track reveal">
          <div><h3 class="h3">Delivery stage</h3><p class="mono">{e(stage_label(d))}{f' <span aria-hidden="true">/</span> {target(d)}' if target(d) else ''}</p></div>
          <div>{track(d)}</div>
        </div>
      </div>
    </section>'''


def _level_panel(d, u, lv, i, on, tabbed):
    pid = f'plan-{u["id"]}-{i}'
    role = f'role="tabpanel" aria-labelledby="tab-{pid}" ' if tabbed else ''
    m = lv.get('plan')
    if m:
        src = media_path(d, m)
        w, h = img_size(ROOT / src)
        cap = f'{u["name"]}, {m["caption"]}' if m['caption'].split(',')[0] not in u['name'] else m['caption']
        body = (f'<a href="/{src}" target="_blank" rel="noopener" class="fp-img" data-view="plans" data-cap="{e(m["caption"])}" data-kind="{IMAGE_KIND["drawing"]}" aria-label="{e(m["caption"])}: open full screen">'
                f'<img src="/{src}" width="{w}" height="{h}" alt="{e(d["name"])}, {e(cap)}: floor plan" loading="lazy" decoding="async" />'
                f'<span class="fp-zoom">{EXPAND} Full screen</span></a>')
        tone = m.get('tone', 'paper')
    else:
        body = (f'<div class="fp-blank"><p class="mono">{e(lv["name"])}<br />Drawing not yet published</p>'
                + ask('Request preliminary floor plans', 'btn btn-secondary', unit=u['id'], note='Please send me the preliminary floor plans.') + '</div>')
        tone = 'blank'
    return f'<div class="fp-panel{" is-on" if on else ""}" id="{pid}" {role}data-tone="{tone}">{body}</div>'


def _unit_panel(d, u, n, tabbed):
    levels = list(u['levels']) + ([d['sitePlan']] if d.get('sitePlan') else [])
    many = len(levels) > 1
    tabs = ''
    if many:
        tabs = (f'<div class="fp-levels" role="tablist" aria-label="{e(u["name"])} levels">' + ''.join(
            f'<button type="button" role="tab" id="tab-plan-{u["id"]}-{i}" aria-controls="plan-{u["id"]}-{i}" aria-selected="{str(i == 0).lower()}" tabindex="{0 if i == 0 else -1}">{e(lv["name"])}</button>'
            for i, lv in enumerate(levels)) + '</div>')
    panels = ''.join(_level_panel(d, u, lv, i, i == 0, many) for i, lv in enumerate(levels))

    badge = AVAILABILITY.get(u.get('availability')) or ('Delivered' if d['status'] == 'completed' else STATUS[d['status']])
    c = u['counts']
    none = '<span aria-hidden="true">&mdash;</span><span class="sr-only">not stated</span>'
    counts = ''.join(f'<div><dt>{k}</dt><dd>{c.get(key, none)}</dd></div>' for k, key in
                     (('Beds', 'beds'), ('Baths', 'baths'), ('BQ', 'bq'), ('Parking', 'parking'), ('Living areas', 'living')))
    rooms = ''
    for i, lv in enumerate(u['levels']):
        rows = ''.join(f'<div class="uspec"><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in lv['rooms'])
        rooms += (f'<details class="rooms" data-level="{i}"{" open" if i == 0 else ""}><summary><span>{e(lv["name"])}</span>'
                  f'<small>{e(lv.get("source", ""))}</small>{PLUS}</summary><dl>{rows}</dl></details>')
    hl = ''.join(f'<li>{e(x)}</li>' for x in u['highlights'])
    role = f'role="tabpanel" aria-labelledby="tab-unit-{u["id"]}" ' if tabbed else ''
    return f'''
          <div class="fp-unit{' is-on' if n == 0 else ''}" id="unit-{u['id']}" {role}data-unit="{u['id']}">
            <div class="fp-canvas">{panels}{tabs}</div>
            <div class="fp-card">
              <div class="fp-title"><h3 class="display h-sub">{e(u['name'])}</h3><span class="status is-flat"><i aria-hidden="true"></i>{e(badge)}</span></div>
              <p class="fp-size mono">{e(u['size'])}</p>
              <dl class="counts">{counts}</dl>
              <dl class="fp-gia"><div class="uspec"><dt>Total floor area</dt><dd>{e(u.get('area', 'On request'))}</dd></div><div class="uspec"><dt>Price</dt><dd>{e(f"₦{u['priceNgn']:,}" if u.get('priceNgn') else 'On application')}</dd></div></dl>
              <p class="fp-sum">{e(u['summary'])}</p>
              <ul class="ticks">{hl}</ul>
              <h4 class="h3 fp-rooms-h">Room schedule</h4>
              {rooms}
              <div class="fp-actions">{ask('Enquire about this unit', 'btn btn-primary', unit=u['id'])}</div>
            </div>
          </div>'''


def floor_plan_explorer(d):
    units, tabbed = d['units'], len(d['units']) > 1
    tabs = ''
    if tabbed:
        tabs = ('<div class="tabs fp-tabs" id="unitTabs" role="tablist" aria-label="Unit types">' + ''.join(
            f'<button type="button" class="tab" role="tab" id="tab-unit-{u["id"]}" aria-controls="unit-{u["id"]}" aria-selected="{str(i == 0).lower()}" tabindex="{0 if i == 0 else -1}">{e(u["name"])}</button>'
            for i, u in enumerate(units)) + '<span class="tab-ind" aria-hidden="true"></span></div>')
    has_areas = any('m²' in b for u in units for lv in u['levels'] for _, b in lv['rooms'])
    note = ('Areas are from the brochure room schedule. Plans are for illustration and are not to scale. The final built-up area is slightly higher once wall thickness and circulation are included.'
            if has_areas else 'Plans are for illustration and are not to scale. The brochure does not state room areas.')
    return f'''
    <section class="sec sec-line" id="floor-plans" aria-labelledby="plansTitle">
      <div class="wrap">
        {head_block('02', 'Floor plans', 'Unit types and room schedule.', 'Drawn before it is built. Choose a home, step through its floors and open any plan full screen.', 'plansTitle')}
        {tabs}
        <div class="fp reveal">{''.join(_unit_panel(d, u, i, tabbed) for i, u in enumerate(units))}
        </div>
        <p class="note fp-note">{note} Price on request.</p>
      </div>
    </section>'''


def finish_schedule(d):
    # A group with nothing published would be a tab of "On application" rows, so it is left out;
    # the callout under the schedule says the full schedule comes in writing.
    cats = [c for c in d['finishes'] if any(r.get('standard') for r in c['rows'])]
    assert cats, f'{d["slug"]}: no published finishes'
    # Opens on the group we can say most about.
    first = max(range(len(cats)), key=lambda i: (sum('standard' in r for r in cats[i]['rows']), -i))
    tabs, panels, rendered, tiers, open_rows = '', '', False, False, False
    for i, c in enumerate(cats):
        on = i == first
        tabs += (f'<button type="button" role="tab" id="tab-fin-{c["id"]}" aria-controls="fin-{c["id"]}" aria-selected="{str(on).lower()}" tabindex="{0 if on else -1}">'
                 f'<span class="mono">{i + 1:02d}</span>{e(c["title"])}</button>')
        rows = ''
        for r in c['rows']:
            rendered |= 'rendered' in r.get('source', '')
            tier = {'standard': 'Standard', 'upgrade': 'Optional upgrade'}.get(r.get('tier'), '')
            tiers |= bool(tier)
            open_rows |= not r.get('standard')
            val = (f'<span>{e(r["standard"])}</span>' if r.get('standard') else '<span class="is-open">On application</span>')
            meta = ''.join(f'<small>{e(x)}</small>' for x in (r.get('source'), tier) if x)
            rows += f'<div class="fin-row"><dt>{e(r["component"])}</dt><dd>{val}{meta}</dd></div>'
        panels += (f'<div class="fin-item"><button type="button" class="fin-head" aria-expanded="{str(on).lower()}" aria-controls="fin-{c["id"]}"><span class="mono">{i + 1:02d}</span><span>{e(c["title"])}</span>{PLUS}</button>'
                   f'<div class="fin-panel{" is-on is-open" if on else ""}" id="fin-{c["id"]}" data-tab="tab-fin-{c["id"]}"><h3 class="display h-sub">{e(c["title"])}</h3>'
                   f'<div class="fin-cols mono" aria-hidden="true"><span>Component</span><span>Specified standard</span></div><dl>{rows}</dl></div></div>')
    extra = ' Rows marked “As rendered” describe the artist’s impressions, which the brochure calls illustrative.' if rendered else ''
    open_note = ' “On application” means the sales team confirms the specification and brand in writing.' if open_rows else ''
    return f'''
    <section class="sec on-void slab arcs" id="finishes" aria-labelledby="finTitle">
      <div class="wrap">
        {head_block('03', 'Specifications', 'Materiality & Finish Schedule', 'The finish schedule a buyer signs in the sales office is the one installed at handover. Ask for it before you commit, and compare it on the day you collect the keys.', 'finTitle')}
        <div class="fin reveal" id="finishSchedule">
          <div class="fin-tabs" role="tablist" aria-orientation="vertical" aria-label="Finish schedule">{tabs}</div>
          <div class="fin-panels">{panels}</div>
        </div>
        <div class="fin-foot">
          <p class="fin-callout">Complete structural, flooring and brand-level finish schedules are issued in writing before subscription.</p>
          <p class="note">What is listed here comes from the brochure and its drawings.{open_note}{extra}</p>
          <div class="fin-cta">{brochure_link(d, 'Download brochure', 'btn btn-line')}{ask('Request the full schedule', 'golink', note='Please send me the full finish schedule.')}</div>
        </div>
      </div>
    </section>'''


def payment_calculator(d):
    if d['status'] == 'completed':
        return None
    p, units = d['payment'], d['units']
    pub = p.get('published')
    opts = ''.join(f'<option value="{u["id"]}">{e(u["name"])}</option>' for u in units)
    presets = ''
    if pub:
        presets += f'<label class="choice"><input type="radio" name="preset" value="published" checked /><span>{e(pub["title"])}<small>Published</small></span></label>'
    for x in p['presets']:
        sel = ' checked' if not pub and x['id'] == 'milestone' else ''
        presets += f'<label class="choice"><input type="radio" name="preset" value="{x["id"]}"{sel} /><span>{e(x["label"])}<small>Illustrative</small></span></label>'
    start = {'deposit': pub['stages'][0]['percent'], 'months': pub['stages'][-1]['month']} if pub else {'deposit': 30, 'months': 12}
    rows = (''.join(f'<div class="lg-row"><dt>{e(s["label"])}</dt><dd>{s["percent"]}%</dd></div>' for s in pub['stages']) if pub
            else '<div class="lg-row"><dt>Plan</dt><dd>On request</dd></div>')
    priced = any(u.get('priceNgn') for u in units)
    lede = (f'The brochure sets out {article(pub["title"])} {e(pub["title"][0].lower() + pub["title"][1:])}. Start from it, or try another shape to see how the payments would fall.' if pub
            else 'The brochure does not publish a plan for this development. Try a shape that suits you, then ask us for the official terms.')
    rate = p['fx']['ngnPerUsd']
    return f'''
    <section class="sec" id="payment" aria-labelledby="payTitle">
      <div class="wrap">
        {head_block('04', 'Payment plan', 'See how the payments fall.', lede, 'payTitle')}
        <div class="pay reveal" id="paymentCalculator">
          <form class="pay-controls" autocomplete="off">
            <div class="pay-live" aria-hidden="true"><p class="mono pl-what" id="plWhat"></p>
              <div class="pl-figs"><p><small id="plMainK"></small><b id="plMain"></b></p><p id="plDepBox"><small>Deposit</small><b id="plDep"></b></p></div></div>
            <div class="pay-view segs" role="group" aria-label="Figures"{' hidden' if priced else ''}>
              <label class="choice"><input type="radio" name="figures" value="share" checked /><span>Price on application</span></label>
              <label class="choice"><input type="radio" name="figures" value="estimate" /><span>Indicative estimator</span></label>
            </div>
            <div class="field">
              <label class="label" for="payUnit">Home</label>
              <select class="input" id="payUnit" name="unit">{opts}</select>
            </div>
            <div class="pay-price" hidden>
              <div class="pay-price-row">
                <div class="field">
                  <label class="label" for="payPrice">Price to work from</label>
                  <div class="money"><span aria-hidden="true">₦</span><input class="input mono" id="payPrice" name="price" type="text" inputmode="numeric" value="{p['sampleTotalNgn']:,}" aria-describedby="payPriceNote" /></div>
                </div>
                <fieldset class="field">
                  <legend class="label">Show in</legend>
                  <div class="segs segs-2">
                    <label class="choice"><input type="radio" name="currency" value="NGN" checked /><span>NGN</span></label>
                    <label class="choice"><input type="radio" name="currency" value="USD" /><span>USD</span></label>
                  </div>
                </fieldset>
              </div>
              <p class="note" id="payPriceNote"><strong class="flag">Sample figure</strong> <span>Not a GREY price. Replace it with the figure you were quoted.</span></p>
              <p class="rate mono" hidden><label for="payRate">Reference rate: ₦</label><input id="payRate" name="rate" type="text" inputmode="decimal" value="{rate:,}" /> <span>to $1</span><small>{e(p['fx']['source'])}. Edit it to match your bank.</small></p>
            </div>
            <fieldset class="field">
              <legend class="label">Plan</legend>
              <div class="pay-presets">{presets}</div>
            </fieldset>
            <div class="field slide">
              <label class="label" for="payDeposit">Initial deposit</label><output class="mono" for="payDeposit" id="payDepositOut">{start['deposit']}%</output>
              <div class="slide-row"><button type="button" class="step" data-for="payDeposit" data-dir="-1" aria-label="Deposit 5% lower">&minus;</button>
              <input type="range" id="payDeposit" name="deposit" min="20" max="50" step="5" value="{start['deposit']}" />
              <button type="button" class="step" data-for="payDeposit" data-dir="1" aria-label="Deposit 5% higher">+</button></div>
              <div class="slide-ends mono" aria-hidden="true"><span>20%</span><span>50%</span></div>
            </div>
            <div class="field slide">
              <label class="label" for="payMonths">Duration</label><output class="mono" for="payMonths" id="payMonthsOut">{start['months']} months</output>
              <div class="slide-row"><button type="button" class="step" data-for="payMonths" data-dir="-1" aria-label="Three months shorter">&minus;</button>
              <input type="range" id="payMonths" name="months" min="6" max="24" step="3" value="{start['months']}" />
              <button type="button" class="step" data-for="payMonths" data-dir="1" aria-label="Three months longer">+</button></div>
              <div class="slide-ends mono" aria-hidden="true"><span>6 months</span><span>24 months</span></div>
            </div>
          </form>
          <div class="ledger on-void">
            <div class="lg-head"><div><p class="eyebrow" id="lgKind">{'Published plan' if pub else 'Illustrative plan'}</p><h3 class="display h-sub" id="lgTitle">{e(pub['title'] if pub else '12-month milestone')}</h3></div>
              <p class="mono lg-unit" id="lgUnit">{e(units[0]['name'])}</p></div>
            <div class="lg-freq segs segs-2" role="group" aria-label="Instalments" hidden>
              <label class="choice"><input type="radio" name="freq" value="1" checked /><span>Monthly</span></label>
              <label class="choice"><input type="radio" name="freq" value="3" /><span>Quarterly</span></label>
            </div>
            <dl id="lgRows"><div class="lg-row is-total"><dt>Total price</dt><dd>On application</dd></div>{rows}</dl>
            <div class="lg-bar" id="lgBar" role="img" aria-label="Share of the price at each stage"></div>
            <ol class="lg-key mono" id="lgKey"></ol>
            <p class="note" id="lgNote">{'As published in the brochure. Terms are confirmed in writing at subscription.' if pub else 'Illustrative, not an offer. Terms are confirmed in writing at subscription.'}</p>
            <p class="sr-only" id="lgLive" aria-live="polite"></p>
            <div class="lg-actions">
              <a href="#enquire" class="btn btn-primary" id="planAsk">Discuss this plan {ARROW}</a>
              <a href="{WA}" target="_blank" rel="noopener" class="btn btn-line" id="planWa">Send plan via WhatsApp {ARROW_UR}</a>
              {ask('Request official price sheet', 'golink', intent='Request Price Sheet')}
            </div>
          </div>
        </div>
      </div>
    </section>'''


def delivery_record(d, everyone, compare=''):
    """Shown in place of the calculator once a development is complete."""
    u = d['units'][0]
    facts = [('Programme', 'All five stages complete'), ('Status', 'Completed and delivered'),
             ('Homes', d['typology'][0].upper() + d['typology'][1:]), ('Floor area', d.get('floorArea', 'On request')),
             # TODO: Confirm with GREY sales team - handover month and year, and number of homes occupied.
             ('Handover date', 'On request')]
    rows = ''.join(f'<div class="lg-row"><dt>{k}</dt><dd>{e(v)}</dd></div>' for k, v in facts)
    stages = ''.join(f'<li><span class="mono">{i + 1:02d}</span><span>{s}</span><span class="mono">Complete</span></li>' for i, s in enumerate(STAGES))
    cards = ''
    for slug in ('eden-ii', 'shafas-residences', 'grey-oasis'):
        o = next(x for x in everyone if x['slug'] == slug)
        cards += (f'<a href="/developments/{slug}/" class="dl-card"><span class="dl-img">{picture(o["cover"]["src"], None, "", "", "")}</span>'
                  f'<span class="display h-item">{e(o["name"])}</span><span class="mono">{e(STATUS[o["status"]])} / {e(o["location"])}</span></a>')
    side = f'<div class="dl-compare">{compare}</div>' if compare else ''
    return f'''
    <section class="sec" id="payment" aria-labelledby="payTitle">
      <div class="wrap">
        {head_block('04', 'Delivery', 'Delivered and handed over.', f'{e(d["name"])} is finished, so there is no payment plan to show. This is its record, and where to look next in the collection.', 'payTitle')}
        {side}
        <div class="dl reveal">
          <ol class="dl-stages">{stages}</ol>
          <div class="ledger on-void">
            <div class="lg-head"><div><p class="eyebrow">Delivery record</p><h3 class="display h-sub">{e(u['name'])}</h3></div></div>
            <dl>{rows}</dl>
            <div class="lg-actions">{ask('Arrange a visit', 'btn btn-primary', intent='Book Site Visit')}{ask('Ask about ownership', 'golink', note='I would like to know whether any homes at ' + d['name'] + ' are available.')}</div>
          </div>
        </div>
        <h3 class="display h-sub dl-next">Choose a home in the collection now.</h3>
        <div class="dl-cards">{cards}</div>
      </div>
    </section>'''


def project_gallery(d):
    shots = d['gallery']
    figs, n = '', len(shots)
    for i, m in enumerate(shots):
        src = media_path(d, m)
        w, h = img_size(ROOT / src)
        kind = IMAGE_KIND[m.get('kind', 'impression')]
        # One wide image, then pairs that alternate which side is larger; an odd one out runs wide.
        size = 'is-wide' if i == 0 or (i == n - 1 and n % 2 == 0) else ('is-major' if (i % 4) in (1, 0) else 'is-minor')
        figs += (f'<figure class="bento {size} reveal"><a href="/{src}" target="_blank" rel="noopener" class="gal" data-view="gallery" data-cap="{e(m["caption"])}" data-kind="{kind}" aria-label="{e(m["caption"])}: open full screen">'
                 f'<img src="/{src}" width="{w}" height="{h}" alt="{e(d["name"])}: {e(m["caption"].lower())}, {kind.lower()}" loading="lazy" decoding="async" /></a>'
                 f'<figcaption><span>{e(m["caption"])}</span><span class="mono">{kind}</span></figcaption></figure>')
    note = ('All images are artist’s impressions from the brochure. Finishes, furnishings and landscaping may differ from what is delivered.'
            if all(m.get('kind', 'impression') == 'impression' for m in shots) else 'Captions say which images are photographs and which are artist’s impressions.')
    return f'''
    <section class="sec on-void slab arcs arcs--bl" id="gallery" aria-labelledby="galTitle">
      <div class="wrap">
        {head_block('05', 'Gallery', 'Inside and out.', note, 'galTitle')}
        <div class="bento-grid">{figs}</div>
        <p class="gal-n mono" aria-hidden="true"><span>01</span> / {n:02d}</p>
      </div>
    </section>'''


def neighbourhood(d):
    g = d['geo']
    rows = ''
    for place, v in d['travel']:
        mins, _, dist = v.partition(' · ')
        num = mins.split(' ')[0]
        rows += f'<li><span class="near-n"><b class="display">{e(num)}</b> min</span><span>{e(place)}</span><span class="mono">{e(dist)}</span></li>'
    m = d.get('map')
    img = ''
    if m:
        src = media_path(d, m)
        w, h = img_size(ROOT / src)
        img = (f'<a href="/{src}" target="_blank" rel="noopener" class="near-map gal" data-view="map" data-cap="Location" data-kind="Aerial view from the brochure" aria-label="Location map: open full screen">'
               f'<img src="/{src}" width="{w}" height="{h}" alt="{e(d["name"])}: aerial view of the site from the brochure" loading="lazy" decoding="async" /></a>')
    return f'''
    <section class="sec" id="location" aria-labelledby="nearTitle">
      <div class="wrap near{'' if m else ' no-map'}">
        {img}
        <div class="near-body">
          <p class="eyebrow reveal">06 | Neighbourhood</p>
          <h2 class="display h-sec reveal" id="nearTitle">Getting around.</h2>
          <ul class="near-list reveal">{rows}</ul>
          <p class="note">Drive times by car, as given in the brochure.{f' Also nearby: {e(", ".join(d["nearby"]))}.' if d.get('nearby') else ''}</p>
          <div class="near-geo reveal">
            <div><p class="mono near-coord">{e(g['label'])}</p><p class="note">{e(g['note'])}</p></div>
            <a href="https://www.google.com/maps/search/?api=1&amp;query={quote(g['mapsQuery'])}" target="_blank" rel="noopener" class="golink">Open in Google Maps {ARROW_UR}</a>
          </div>
        </div>
      </div>
    </section>'''


def enquiry_band(d):
    name, url = d['name'], f'{SITE}/developments/{d["slug"]}/'
    intents = ['Book Site Visit', 'Request Price Sheet', 'Reserve a Unit', 'Investment Brief']
    if d['status'] == 'completed':
        intents.remove('Reserve a Unit')
    chips = ''.join(f'<label class="choice"><input type="radio" name="intent" value="{x}" /><span>{x}</span></label>' for x in intents)
    opts = '<option value="">Not sure yet</option>' + ''.join(f'<option value="{u["id"]}">{e(u["name"])}</option>' for u in d['units'])
    prefs = ''.join(f'<label class="choice"><input type="radio" name="contactPref" value="{x}" /><span>{x}</span></label>' for x in ('WhatsApp', 'Phone', 'Email'))
    wa = WA + '?text=' + quote(f"Hello GREY Development, I'd like to enquire about {name}.")
    return f'''
    <section class="sec bg-panel" id="enquire" aria-labelledby="enqTitle">
      <div class="wrap enq">
        <div class="enq-side">
          <p class="eyebrow reveal">07 | Enquire</p>
          <h2 class="display h-sec reveal" id="enqTitle">Ask about {e(name)}.</h2>
          <p class="lede reveal">Tell us what you are weighing. Our team responds within one business day.</p>
          <div class="enq-direct reveal">
            <a href="{wa}" target="_blank" rel="noopener" class="btn btn-secondary">WhatsApp {ARROW_UR}</a>
            <a href="tel:{PHONE}" class="btn btn-secondary">Call 0807 896 3703</a>
          </div>
          <div class="share mono reveal">
            <span>Share</span>
            <a href="https://wa.me/?text={quote(f'{name}, {d["location"]}: {url}')}" target="_blank" rel="noopener">WhatsApp</a>
            <a href="mailto:?subject={quote(f'{name} by GREY Development')}&amp;body={quote(f'{name}, {d["location"]}. {url}')}">Email</a>
            <button type="button" data-copy="{url}">Copy link</button>
          </div>
        </div>
        <form id="projectForm" class="reveal" data-delay="1" novalidate>
          <fieldset>
            <legend class="label">I would like to</legend>
            <div class="chips">{chips}</div>
          </fieldset>
          <div class="enq-2">
            <div class="field"><label class="label" for="fDev">Development</label><input class="input" id="fDev" name="project" type="text" value="{e(name)}" readonly /></div>
            <div class="field"><label class="label" for="fUnit">Home</label><select class="input" id="fUnit" name="unit">{opts}</select></div>
            <div class="field"><label class="label" for="fName">Full name <small aria-hidden="true">*</small></label><input class="input" id="fName" name="name" type="text" required autocomplete="name" placeholder="Your name" aria-describedby="fError" /></div>
            <div class="field"><label class="label" for="fPhone">Phone <small aria-hidden="true">*</small></label><input class="input" id="fPhone" name="phone" type="tel" inputmode="tel" required autocomplete="tel" placeholder="080..." aria-describedby="fError" /></div>
          </div>
          <div class="field"><label class="label" for="fEmail">Email <small aria-hidden="true">*</small></label><input class="input" id="fEmail" name="email" type="email" inputmode="email" required autocomplete="email" placeholder="you@example.com" aria-describedby="fError" /></div>
          <fieldset class="field"><legend class="label">Preferred contact <small>(optional)</small></legend><div class="segs">{prefs}</div></fieldset>
          <div class="field"><label class="label" for="fMessage">Message <small>(optional)</small></label><textarea class="input" id="fMessage" name="message" rows="5" placeholder="What would you like to know?"></textarea>
            <p class="note enq-added" id="fAdded" role="status"></p></div>
          <p id="fError" class="enq-error" role="alert"></p>
          <div class="hp" aria-hidden="true"><label for="fWebsite">Leave this empty</label><input id="fWebsite" name="website" type="text" tabindex="-1" autocomplete="off" /></div>
          <button type="submit" class="btn btn-primary btn-submit"><span id="fSubmit">Send request</span></button>
          <div id="fDone" class="form-ok" role="status" hidden><p class="h3" id="fDoneTitle">Enquiry ready to send.</p>
            <p><span id="fDoneText">Your email app is opening with the details filled in.</span> Prefer to chat? <a href="{wa}" target="_blank" rel="noopener" class="tlink">Message us on WhatsApp</a>. We respond within one business day.</p></div>
          <p class="note">We use your details only to answer your enquiry. See our <a href="/privacy/" class="tlink">privacy notice</a>.</p>
        </form>
      </div>
    </section>'''


def next_development_bar(d, everyone):
    i = next(k for k, x in enumerate(everyone) if x['slug'] == d['slug'])
    o = everyone[(i + 1) % len(everyone)]
    im = o.get('hero') or o['cover']
    return f'''
    <a href="/developments/{o['slug']}/" class="nx on-void" aria-label="Next development: {e(o['name'])}, {e(o['location'])}">
      {picture(im['src'], im.get('srcLarge'), '', '100vw', 'nx-img')}
      <span class="wrap nx-in"><span class="nx-label mono">Next development {ARROW}</span>
        <span class="display h-page">{e(o['name'])}</span><span class="mono nx-meta">{e(o['location'])} / {e(STATUS[o['status']])}</span></span>
    </a>'''


def viewer():
    """ProjectGalleryLightbox: plans, gallery and map, with zoom and pan."""
    b = lambda cls, act, label, d: f'<button type="button" class="{cls}" data-do="{act}" aria-label="{label}">{icon(d)}</button>'
    return ('<dialog id="viewer" class="vw on-void" aria-label="Image viewer"><div class="vw-bar"><p><span id="vwCap"></span> <span class="mono" id="vwKind"></span></p><p class="mono" id="vwN"></p><div class="vw-tools">'
            + b('', 'out', 'Zoom out', '<path d="M5 12h14"/>') + '<span class="mono vw-z" id="vwZ" aria-hidden="true">100%</span>' + b('', 'in', 'Zoom in', '<path d="M12 5v14M5 12h14"/>')
            + b('', 'fit', 'Fit to screen', '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>') + b('', 'close', 'Close viewer', '<path d="M6 6l12 12M18 6 6 18"/>')
            + '</div></div><div class="vw-stage" id="vwStage" tabindex="0" aria-label="Image. Plus and minus zoom; arrow keys pan when zoomed, and change image otherwise."><img id="vwImg" alt="" draggable="false" /></div>'
            + b('vw-prev', 'prev', 'Previous image', '<path d="M19 12H5M11 6l-6 6 6 6"/>') + b('vw-next', 'next', 'Next image', '<path d="M5 12h14M13 6l6 6-6 6"/>')
            + '<p class="sr-only" id="vwLive" aria-live="polite"></p></dialog>')


def client_data(d, email, form=None):
    """What project.js needs to know, as JSON in the page."""
    p = d['payment']
    data = {'name': d['name'], 'email': email, 'wa': WA, 'status': d['status'], 'form': form or {'endpoint': '', 'key': ''},
            'units': [{'id': u['id'], 'name': u['name'], 'priceNgn': u.get('priceNgn')} for u in d['units']],
            'payment': None if d['status'] == 'completed' else {k: p.get(k) for k in ('published', 'outrightDiscountPercent', 'presets', 'milestones', 'sampleTotalNgn', 'fx')}}
    return json.dumps(data, ensure_ascii=False).replace('</', '<\\/')


def project_page(d, everyone, email, compare='', form=None):
    """The whole <main> and what follows the footer: (main, after_footer)."""
    index = next(k for k, x in enumerate(everyone) if x['slug'] == d['slug']) + 1
    main = ''.join((
        project_hero(d, index, len(everyone)), project_sticky_nav(d), overview(d), floor_plan_explorer(d), finish_schedule(d),
        payment_calculator(d) or delivery_record(d, everyone, compare), project_gallery(d), neighbourhood(d), enquiry_band(d),
        next_development_bar(d, everyone)))
    hello = quote(f"Hello GREY Development, I'm interested in {d['name']}.")
    bar = (f'\n  <nav id="actionBar" class="actionbar on-void is-off" aria-label="Quick contact">'
           f'<a href="{WA}?text={hello}" target="_blank" rel="noopener">{WA_ICON} WhatsApp</a><a href="#enquire">Enquire</a></nav>')
    after = viewer() + bar + f'\n  <script type="application/json" id="projectData">{client_data(d, email, form)}</script>'
    return re.sub(r'[ \t]+\n', '\n', main), after
