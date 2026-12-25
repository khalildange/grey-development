// @ts-check
// Behaviour of the project detail pages. Markup: project_page.py. Facts: <script id="projectData">,
// written from src/data/developments.ts. Type-checked with `tsc -p .` (nothing is compiled).
(() => {
  /** @typedef {{label:string, month:number, percent:number}} Stage */
  /** @typedef {{published?: {title:string, stages:Stage[]}|null, outrightDiscountPercent?: number|null, presets:{id:string,label:string,depositPercent:number,months:number}[], milestones:{label:string,weight:number}[], sampleTotalNgn:number, fx:{ngnPerUsd:number,source:string}}} Payment */
  /** @typedef {{name:string, email:string, wa:string, status:string, units:{id:string,name:string,priceNgn?:number|null}[], payment:Payment|null}} Project */

  /** @template {HTMLElement} [T=HTMLElement] @param {string} id @returns {T} */
  const el = (id) => /** @type {T} */ (document.getElementById(id));
  /** @template {HTMLElement} [T=HTMLElement] @param {string} s @param {ParentNode} [root] @returns {T[]} */
  const all = (s, root = document) => /** @type {T[]} */ ([...root.querySelectorAll(s)]);

  /** @type {Project} */
  const project = JSON.parse(el('projectData').textContent || '{}');

  /**
   * POSTs an enquiry as JSON to the form service in site.json (Formspree, Web3Forms or an API
   * route that accepts JSON). Resolves when the service accepts it, rejects otherwise.
   * @param {{endpoint:string, key:string}} cfg @param {Record<string,string>} fields
   */
  const sendEnquiry = (cfg, fields) => {
    const payload = cfg.key ? { access_key: cfg.key, from_name: 'greydevelopmentng.com', ...fields } : { _subject: fields.subject, ...fields };
    const timeout = 'timeout' in AbortSignal ? AbortSignal.timeout(15000) : undefined;
    return fetch(cfg.endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(payload), signal: timeout })
      .then(res => res.json().catch(() => ({})).then(json => {
        if (!res.ok || json.success === false || json.ok === false) throw new Error('Form service refused the enquiry: ' + res.status);
      }));
  };
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  /** @param {HTMLElement} node */
  const scrollToNode = (node) => node.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });

  // ---------- Header: clear over the hero, solid once the page moves ----------
  const header = el('siteHeader');
  const onScroll = () => header.classList.toggle('scrolled', scrollY > 24);
  addEventListener('scroll', onScroll, { passive: true });
  ['load', 'pageshow', 'hashchange'].forEach(n => addEventListener(n, onScroll));
  onScroll();

  // ---------- Section links: mark where the reader is ----------
  (() => {
    const strip = /** @type {HTMLElement} */ (document.querySelector('.pn-links'));
    const links = all('a', strip);
    const sections = links.map(a => el((a.getAttribute('href') || '').slice(1)));
    let now = -1, queued = false;
    const mark = () => {
      queued = false;
      let k = -1;
      sections.forEach((s, i) => { if (s.getBoundingClientRect().top < innerHeight * .35) k = i; });
      if (k === now) return;
      now = k;
      links.forEach((a, i) => { if (i === k) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
      if (k >= 0) strip.scrollTo({ left: links[k].offsetLeft - strip.offsetLeft - 20, behavior: reduce ? 'auto' : 'smooth' });
    };
    addEventListener('scroll', () => { if (!queued) { queued = true; requestAnimationFrame(mark); } }, { passive: true });
    mark();
  })();

  // ---------- Tabs: one implementation for units, floor levels and finishes ----------
  /** @param {HTMLElement} list @param {(index:number) => void} [onChange] */
  const tabs = (list, onChange) => {
    const buttons = all('[role=tab]', list);
    const panels = buttons.map(b => el(b.getAttribute('aria-controls') || ''));
    const ind = /** @type {HTMLElement|null} */ (list.querySelector('.tab-ind'));
    const place = () => {
      const on = buttons.find(b => b.getAttribute('aria-selected') === 'true');
      if (!ind || !on) return;
      ind.style.transform = `translateX(${on.offsetLeft}px) scaleX(${on.offsetWidth})`;
      list.classList.add('ind-ready');
    };
    /** @param {number} i @param {boolean} [quiet] */
    const select = (i, quiet) => {
      buttons.forEach((b, k) => { b.setAttribute('aria-selected', String(k === i)); b.tabIndex = k === i ? 0 : -1; });
      panels.forEach((p, k) => p.classList.toggle('is-on', k === i));
      place();
      if (!quiet && onChange) onChange(i);
    };
    buttons.forEach((b, i) => b.addEventListener('click', () => select(i)));
    list.addEventListener('keydown', (ev) => {
      const at = buttons.indexOf(/** @type {HTMLElement} */ (document.activeElement)), n = buttons.length;
      if (at < 0) return;
      const vertical = list.getAttribute('aria-orientation') === 'vertical';
      const to = { [vertical ? 'ArrowDown' : 'ArrowRight']: at + 1, [vertical ? 'ArrowUp' : 'ArrowLeft']: at - 1, Home: 0, End: n - 1 }[ev.key];
      if (to === undefined) return;
      ev.preventDefault();
      const next = (to + n) % n;
      select(next); buttons[next].focus();
    });
    place();
    addEventListener('resize', place);
    if (document.fonts) document.fonts.ready.then(place);
    return { select, place };
  };

  const phone = () => matchMedia('(max-width:767.98px)').matches;

  // ---------- Floor plans ----------
  all('.fp-unit').forEach(unit => {
    const list = /** @type {HTMLElement|null} */ (unit.querySelector('.fp-levels'));
    const rooms = /** @type {HTMLDetailsElement[]} */ (all('.rooms', unit));
    if (phone()) rooms.forEach(r => { r.open = false; });                 // phones: room lists start closed
    if (!list) return;
    // The drawing and its room schedule move together.
    const levels = tabs(list, (i) => { if (!rooms[i]) return; const show = !phone() || rooms.some(r => r.open); rooms.forEach((r, k) => { r.open = show && k === i; }); });
    rooms.forEach((r, i) => r.addEventListener('click', (ev) => {
      if (!r.open && /** @type {HTMLElement} */ (ev.target).closest('summary')) { levels.select(i, true); rooms.forEach((o, k) => { if (k !== i) o.open = false; }); }
    }));
  });

  /** Set by the calculator. @type {(() => void)|null} */
  let redraw = null;
  const payUnit = /** @type {HTMLSelectElement|null} */ (document.getElementById('payUnit'));
  const formUnit = /** @type {HTMLSelectElement} */ (el('fUnit'));
  const unitList = document.getElementById('unitTabs');
  /** The chosen home is shared by the plans, the calculator and the form. @param {string} id @param {boolean} [fromTabs] */
  const setUnit = (id, fromTabs) => {
    const i = project.units.findIndex(u => u.id === id);
    if (i < 0) return;
    if (!fromTabs && unitTabs) unitTabs.select(i, true);
    if (payUnit) { payUnit.value = id; if (redraw) redraw(); }
    formUnit.value = id;
  };
  const unitTabs = unitList ? tabs(unitList, (i) => setUnit(project.units[i].id, true)) : null;

  // ---------- Finish schedule: tabs on wide screens, accordion on narrow ones ----------
  (() => {
    const box = el('finishSchedule'), wide = matchMedia('(min-width: 1024px)');
    tabs(/** @type {HTMLElement} */ (box.querySelector('.fin-tabs')));
    const panels = all('.fin-panel', box);
    const roles = () => panels.forEach(p => {
      if (wide.matches) { p.setAttribute('role', 'tabpanel'); p.setAttribute('aria-labelledby', p.dataset.tab || ''); }
      else { p.removeAttribute('role'); p.removeAttribute('aria-labelledby'); }
    });
    roles(); wide.addEventListener('change', roles);
    all('.fin-head', box).forEach((h, i) => h.addEventListener('click', () => {
      h.setAttribute('aria-expanded', String(panels[i].classList.toggle('is-open')));
    }));
  })();

  // ---------- Enquiry form ----------
  const form = /** @type {HTMLFormElement} */ (el('projectForm'));
  const message = /** @type {HTMLTextAreaElement} */ (el('fMessage'));
  const added = el('fAdded');
  let auto = '', extra = '';
  /** Writes a message for the visitor, and never over one they typed. @param {string} text */
  const suggest = (text) => {
    if (!message.value.trim() || message.value === auto) { message.value = auto = text; extra = ''; added.textContent = ''; }
    else { extra = text; added.textContent = 'Also included with your message: ' + text; }
  };
  /** @param {{intent?:string, unit?:string, note?:string}} want */
  const ask = (want) => {
    if (want.unit) setUnit(want.unit);
    if (want.intent) all('input[name=intent]', form).forEach(r => { const i = /** @type {HTMLInputElement} */ (r); i.checked = i.value === want.intent; });
    const unit = project.units.find(u => u.id === want.unit);
    if (want.note) suggest(want.note);
    else if (unit) suggest(`I would like to know more about the ${unit.name} at ${project.name}.`);
    scrollToNode(el('enquire'));
    setTimeout(() => el('fName').focus({ preventScroll: true }), reduce ? 0 : 700);
  };
  all('[data-ask]').forEach(a => a.addEventListener('click', (ev) => { ev.preventDefault(); ask(JSON.parse(a.dataset.ask || '{}')); }));

  (() => {
    const error = el('fError'), done = el('fDone'), label = el('fSubmit');
    const submit = /** @type {HTMLButtonElement} */ (form.querySelector('[type=submit]'));
    const must = /** @type {HTMLInputElement[]} */ ([el('fName'), el('fPhone'), el('fEmail')]);
    must.forEach(f => f.addEventListener('input', () => f.removeAttribute('aria-invalid')));
    form.addEventListener('submit', (ev) => {
      ev.preventDefault();
      error.textContent = ''; done.hidden = true;
      const bad = must.filter(f => !f.value.trim());
      const email = must[2];
      if (!bad.length && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim())) bad.push(email);
      must.forEach(f => { if (bad.includes(f)) f.setAttribute('aria-invalid', 'true'); else f.removeAttribute('aria-invalid'); });
      if (bad.length) {
        error.textContent = must.some(f => !f.value.trim()) ? 'Please fill in your name, phone and email.' : 'Please enter a valid email address.';
        bad[0].focus(); return;
      }
      const data = new FormData(form), get = (/** @type {string} */ k) => String(data.get(k) || '').trim();
      const unit = project.units.find(u => u.id === get('unit'));
      const topic = [get('intent'), project.name].filter(Boolean).join(', ');
      const body = ['Name: ' + get('name'), 'Phone: ' + get('phone'), 'Email: ' + get('email'),
        'Interested in: ' + (get('intent') || 'General enquiry'), 'Development: ' + project.name,
        unit ? 'Home: ' + unit.name : '', get('contactPref') ? 'Preferred contact: ' + get('contactPref') : '',
        get('message') ? '\n' + get('message') : '', extra ? '\n' + extra : ''].filter(Boolean).join('\n');
      const subject = 'Enquiry — ' + topic + ' (' + get('name') + ')';
      const busy = (/** @type {boolean} */ on, /** @type {string} */ text) => {
        submit.disabled = on; submit.classList.toggle('is-loading', on); label.textContent = on ? text : 'Send request';
      };
      const doneTitle = el('fDoneTitle'), doneText = el('fDoneText');
      const cfg = project.form || { endpoint: '', key: '' };
      if (get('website')) { form.reset(); doneTitle.textContent = 'Enquiry sent.'; doneText.textContent = 'Thank you.'; done.hidden = false; return; }   // honeypot: a person never fills it
      if (!cfg.endpoint) {
        busy(true, 'Preparing…');
        // No form service configured: hand over to the visitor's email app, as the home page form does.
        setTimeout(() => {
          location.href = 'mailto:' + project.email + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
          busy(false, '');
          done.hidden = false;      // the form keeps its contents, in case no email app opened
        }, reduce ? 150 : 850);
        return;
      }
      /** WhatsApp carries the same message when the form cannot be sent. @param {string} why */
      const fallback = (why) => {
        error.textContent = why + ' Your details are still in the form. Try again, or ';
        const a = document.createElement('a');
        a.href = project.wa + '?text=' + encodeURIComponent('Hello GREY Development.\n\n' + body);
        a.target = '_blank'; a.rel = 'noopener'; a.className = 'tlink'; a.textContent = 'send them on WhatsApp';
        error.append(a, '.');
      };
      if (!navigator.onLine) { fallback('You appear to be offline, so the enquiry was not sent.'); return; }
      busy(true, 'Sending…');
      sendEnquiry(cfg, {
        name: get('name'), phone: get('phone'), email: get('email'), interest: get('intent') || 'General enquiry',
        development: project.name, home: unit ? unit.name : '', contactPreference: get('contactPref'),
        message: [get('message'), extra].filter(Boolean).join('\n\n'), subject, page: location.href,
      }).then(() => {
        form.reset(); auto = ''; extra = ''; added.textContent = '';
        doneTitle.textContent = 'Enquiry sent.';
        doneText.textContent = 'Thank you, ' + get('name').split(' ')[0] + '. Your enquiry has reached the GREY team.';
        done.hidden = false;
      }, () => fallback(navigator.onLine ? 'Your enquiry could not be sent.' : 'You appear to be offline, so the enquiry was not sent.'))
        .finally(() => busy(false, ''));
    });
  })();

  // ---------- Payment calculator ----------
  (() => {
    const pay = project.payment;
    const box = document.getElementById('paymentCalculator');
    if (!pay || !box || !payUnit) return;
    const f = /** @type {HTMLFormElement} */ (box.querySelector('form'));
    const deposit = /** @type {HTMLInputElement} */ (el('payDeposit')), months = /** @type {HTMLInputElement} */ (el('payMonths'));
    const price = /** @type {HTMLInputElement} */ (el('payPrice')), rate = /** @type {HTMLInputElement} */ (el('payRate'));
    const view = /** @type {HTMLElement} */ (box.querySelector('.pay-view')), priceBox = /** @type {HTMLElement} */ (box.querySelector('.pay-price'));
    const freqBox = /** @type {HTMLElement} */ (box.querySelector('.lg-freq')), rateBox = /** @type {HTMLElement} */ (box.querySelector('.rate'));
    /** @param {string} name */
    const picked = (name) => (/** @type {HTMLInputElement|null} */ (box.querySelector(`input[name=${name}]:checked`)) || { value: '' }).value;
    /** @param {HTMLInputElement} i */
    const number = (i) => Number(i.value.replace(/[^\d.]/g, '')) || 0;
    /** @param {number} p */
    const pct = (p) => (Math.round(p * 10) / 10) + '%';
    const plural = (/** @type {number} */ n, /** @type {string} */ w) => n + ' ' + w + (n === 1 ? '' : 's');
    let summary = '', live = 0;

    const draw = () => {
      const unit = project.units.find(u => u.id === payUnit.value) || project.units[0];
      const official = unit.priceNgn || 0;
      const estimate = !!official || picked('figures') === 'estimate';
      view.hidden = !!official; priceBox.hidden = !estimate;
      price.readOnly = !!official; if (official) price.value = official.toLocaleString('en-NG');
      const usd = estimate && picked('currency') === 'USD' && number(rate) > 0;
      rateBox.hidden = !usd;
      const preset = picked('preset'), outright = preset === 'outright';
      const published = preset === 'published' && pay.published ? pay.published : null;
      const d = outright ? 100 : +deposit.value, m = outright ? 0 : +months.value;
      const off = outright && pay.outrightDiscountPercent ? pay.outrightDiscountPercent : 0;
      const total = (official || number(price)) * (1 - off / 100);
      const known = estimate && total > 0;
      /** @param {number} n */
      const money = (n) => usd ? '$' + Math.round(n / number(rate)).toLocaleString('en-US') : '₦' + Math.round(n).toLocaleString('en-NG');
      /** A share of the total: an amount when there is a figure to work from. @param {number} p */
      const part = (p) => known ? money(total * p / 100) : pct(p);

      el('payDepositOut').textContent = d + '%';
      el('payMonthsOut').textContent = m ? m + ' months' : 'None';
      deposit.disabled = months.disabled = outright;
      [deposit, months].forEach(s => s.style.setProperty('--fill', (+s.value - +s.min) / (+s.max - +s.min) * 100 + '%'));

      const step = +picked('freq') || 1, count = Math.max(1, Math.ceil(m / step)), each = (100 - d) / count;
      freqBox.hidden = outright || !!published;
      /** @type {[string, string, string?][]} */
      const rows = [];
      if (off) rows.push(['Outright discount', pct(off)]);
      if (published) published.stages.forEach(s => rows.push([s.label, known ? part(s.percent) : pct(s.percent), known ? pct(s.percent) : undefined]));
      else if (outright) rows.push(['Paid at subscription', part(100)]);
      else rows.push(['Initial deposit', part(d), known ? pct(d) : undefined], ['Remaining balance', part(100 - d), known ? pct(100 - d) : undefined],
        [(step === 3 ? 'Quarterly' : 'Monthly') + ' instalment', part(each), plural(count, 'payment')]);
      const dl = el('lgRows'); dl.textContent = '';
      /** @param {string} k @param {string} v @param {string} [small] @param {boolean} [big] */
      const row = (k, v, small, big) => {
        const div = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd');
        div.className = 'lg-row' + (big ? ' is-total' : ''); dt.textContent = k; dd.textContent = v;
        if (small) { const s = document.createElement('small'); s.textContent = small; dt.append(s); }
        div.append(dt, dd); dl.append(div);
      };
      row('Total price', known ? money(total) : 'On application', known && !official ? 'From a sample figure' : undefined, true);
      rows.forEach(r => row(...r));

      // Where the money falls: the published stages, or the illustrative build stages.
      const weight = pay.milestones.reduce((a, x) => a + x.weight, 0);
      /** @type {{label:string, percent:number}[]} */
      let bar = published ? published.stages.map(s => ({ label: s.month ? 'Month ' + s.month : 'Subscription', percent: s.percent })) : [];
      if (!published && !outright) {
        bar = pay.milestones.map(x => ({ label: x.label, percent: Math.round((100 - d) * x.weight / weight) }));
        bar[bar.length - 1].percent += 100 - d - bar.reduce((a, x) => a + x.percent, 0);      // rounding falls on the last stage
        bar.unshift({ label: 'Allocation', percent: d });
      }
      const strip = el('lgBar'), key = el('lgKey');
      if (strip.children.length !== bar.length) strip.replaceChildren(...bar.map(() => document.createElement('i')));
      bar.forEach((b, i) => { /** @type {HTMLElement} */ (strip.children[i]).style.flex = `${b.percent} 0 0`; });
      strip.setAttribute('aria-label', 'Share of the price at each stage: ' + bar.map(b => `${b.label} ${b.percent}%`).join(', '));
      strip.hidden = !bar.length;
      key.replaceChildren(...bar.map(b => { const li = document.createElement('li'), n = document.createElement('b'); n.textContent = b.percent + '%'; li.append(b.label + ' ', n); return li; }));

      const chosen = pay.presets.find(x => x.id === preset);
      const title = published ? published.title : chosen ? chosen.label : 'Your own plan';
      el('lgKind').textContent = published ? 'Published plan' : 'Illustrative plan';
      el('lgTitle').textContent = title;
      el('lgUnit').textContent = unit.name;
      el('lgNote').textContent = (published ? 'As published in the brochure.' : 'Illustrative, not an offer.') +
        (known && !official ? ' Amounts use the sample figure you entered, not a GREY price.' : '') + ' Terms are confirmed in writing at subscription.';
      const shape = outright ? 'paid outright' : (published || chosen ? title + ', ' : '') + `${d}% deposit, ${m} months`;
      summary = `${unit.name} at ${project.name}. Plan: ${shape}.` +
        (known ? ` Worked from ${official ? 'the published price' : 'a sample figure'} of ${money(total)}.` : ' Please confirm the official price.');
      /** @type {HTMLAnchorElement} */ (el('planWa')).href = project.wa + '?text=' + encodeURIComponent(`Hello GREY Development, I'd like to discuss a payment plan for the ${summary}`);
      // The pinned figure on phones and tablets.
      const freqWord = step === 3 ? 'Quarterly' : 'Monthly';
      el('plWhat').textContent = `${unit.name} · ${title}`;
      /** @type {[string, string]} */
      const main = outright ? ['Paid at subscription', part(100)]
        : published ? ['Then, in ' + plural(published.stages.length - 1, 'stage'), part(100 - d)]
        : [`${count} ${freqWord.toLowerCase()} payments of`, part(each)];
      el('plMainK').textContent = main[0]; el('plMain').textContent = main[1];
      el('plDepBox').hidden = outright; el('plDep').textContent = part(d);
      all('.step', box).forEach(b => {
        const s = /** @type {HTMLInputElement} */ (el(b.dataset.for || '')), dir = +(b.dataset.dir || 0);
        /** @type {HTMLButtonElement} */ (b).disabled = s.disabled || (dir < 0 ? +s.value <= +s.min : +s.value >= +s.max);
      });
      clearTimeout(live);
      live = window.setTimeout(() => { el('lgLive').textContent = `${title}. ` + rows.map(r => `${r[0]} ${r[1]}`).join('. '); }, 600);
    };

    f.addEventListener('submit', ev => ev.preventDefault());
    all('.step', box).forEach(b => b.addEventListener('click', () => {
      const s = /** @type {HTMLInputElement} */ (el(b.dataset.for || ''));
      s.value = String(Math.max(+s.min, Math.min(+s.max, +s.value + (+(b.dataset.dir || 0)) * +s.step)));
      s.dispatchEvent(new Event('input', { bubbles: true }));
    }));
    box.addEventListener('input', (ev) => {
      const t = /** @type {HTMLInputElement} */ (ev.target);
      if (t === deposit || t === months) all('input[name=preset]', box).forEach(r => { /** @type {HTMLInputElement} */ (r).checked = false; });
      if (t.name === 'preset') {
        const p = pay.presets.find(x => x.id === t.value);
        if (t.value === 'published' && pay.published) {
          const s = pay.published.stages; deposit.value = String(s[0].percent); months.value = String(s[s.length - 1].month);
        } else if (p && p.months) { deposit.value = String(p.depositPercent); months.value = String(p.months); }
      }
      if (t.id === 'payUnit') { setUnit(t.value); return; }
      draw();
    });
    price.addEventListener('blur', () => { const n = number(price); price.value = (n || pay.sampleTotalNgn).toLocaleString('en-NG'); draw(); });
    rate.addEventListener('blur', () => { if (!number(rate)) rate.value = pay.fx.ngnPerUsd.toLocaleString('en-NG'); draw(); });
    el('planAsk').addEventListener('click', (ev) => {
      ev.preventDefault();
      ask({ unit: payUnit.value, note: `I would like to discuss a payment plan for the ${summary}` });
    });
    redraw = draw; draw();
  })();

  // ---------- Rendering against delivered (Eden I, once its photograph exists) ----------
  (() => {
    const box = document.getElementById('compare');
    const input = box && box.querySelector('input');
    if (!box || !input) return;
    /** @param {number} to */
    const set = (to) => {
      const v = Math.max(0, Math.min(100, to));
      box.style.setProperty('--pos', v + '%');
      input.value = String(v);
      input.setAttribute('aria-valuetext', `${Math.round(v)}% rendering, ${Math.round(100 - v)}% delivered`);
    };
    /** @param {PointerEvent} e */
    const at = (e) => { const r = box.getBoundingClientRect(); set((e.clientX - r.left) / r.width * 100); };
    box.addEventListener('pointerdown', (e) => { if (e.button) return; box.setPointerCapture(e.pointerId); box.classList.add('is-dragging'); at(e); });
    box.addEventListener('pointermove', (e) => { if (box.classList.contains('is-dragging')) at(e); });
    ['pointerup', 'pointercancel'].forEach(n => box.addEventListener(n, () => box.classList.remove('is-dragging')));
    input.addEventListener('input', () => set(+input.value));
    set(50);
  })();

  // ---------- Viewer: plans, gallery and map, with zoom and pan ----------
  (() => {
    const dlg = /** @type {HTMLDialogElement} */ (el('viewer')), stage = el('vwStage'), img = /** @type {HTMLImageElement} */ (el('vwImg'));
    if (!dlg.showModal) return;
    const tool = (/** @type {string} */ n) => /** @type {HTMLButtonElement} */ (dlg.querySelector(`[data-do=${n}]`));
    /** @type {HTMLAnchorElement[]} */
    let set = [];
    let at = 0, zoom = 1, x = 0, y = 0;
    const apply = () => {
      const limX = Math.max(0, (img.offsetWidth * zoom - stage.clientWidth) / 2 + 40), limY = Math.max(0, (img.offsetHeight * zoom - stage.clientHeight) / 2 + 40);
      if (zoom === 1) x = y = 0; else { x = Math.max(-limX, Math.min(limX, x)); y = Math.max(-limY, Math.min(limY, y)); }
      img.style.transform = `translate(${x}px, ${y}px) scale(${zoom})`;
      stage.classList.toggle('is-zoomed', zoom > 1);
      tool('out').disabled = tool('fit').disabled = zoom === 1; tool('in').disabled = zoom >= 6;
      el('vwZ').textContent = Math.round(zoom * 100) + '%';
    };
    /** Zoom about a point measured from the middle of the stage. @param {number} to @param {number} [px] @param {number} [py] */
    const zoomTo = (to, px = 0, py = 0) => {
      const z = Math.max(1, Math.min(6, to)), k = z / zoom;
      x = px - (px - x) * k; y = py - (py - y) * k; zoom = z; apply();
    };
    /** @param {number} n */
    const go = (n) => {
      at = (n + set.length) % set.length; const a = set[at];
      zoom = 1; img.src = a.href; img.alt = (/** @type {HTMLImageElement} */ (a.querySelector('img'))).alt;
      el('vwCap').textContent = a.dataset.cap || ''; el('vwKind').textContent = a.dataset.kind || '';
      el('vwN').textContent = set.length > 1 ? `${at + 1} / ${set.length}` : '';
      el('vwLive').textContent = `${a.dataset.cap}, ${at + 1} of ${set.length}`;
      tool('prev').hidden = tool('next').hidden = set.length < 2;
      apply();
    };
    const links = /** @type {HTMLAnchorElement[]} */ (all('a[data-view]'));
    links.forEach(a => a.addEventListener('click', (ev) => {
      if (ev.metaKey || ev.ctrlKey || ev.shiftKey) return;            // let "open in new tab" through
      ev.preventDefault();
      const scope = a.closest('.fp-unit') || document;                // plans: only the levels of this home
      set = links.filter(l => l.dataset.view === a.dataset.view && scope.contains(l));
      dlg.showModal(); document.documentElement.classList.add('vw-open'); go(set.indexOf(a)); stage.focus({ preventScroll: true });
    }));
    /** @type {Record<string, () => void>} */
    const act = { prev: () => go(at - 1), next: () => go(at + 1), in: () => zoomTo(zoom * 1.5), out: () => zoomTo(zoom / 1.5), fit: () => zoomTo(1), close: () => dlg.close() };
    all('[data-do]', dlg).forEach(b => b.addEventListener('click', () => act[b.dataset.do || '']()));
    dlg.addEventListener('keydown', (ev) => {
      const pan = { ArrowLeft: [80, 0], ArrowRight: [-80, 0], ArrowUp: [0, 80], ArrowDown: [0, -80] }[ev.key];
      if (pan && zoom > 1) { x += pan[0]; y += pan[1]; apply(); }
      else if (ev.key === 'ArrowLeft' && set.length > 1) act.prev();
      else if (ev.key === 'ArrowRight' && set.length > 1) act.next();
      else if (ev.key === '+' || ev.key === '=') act.in();
      else if (ev.key === '-') act.out();
      else if (ev.key === '0') act.fit();
      else return;
      ev.preventDefault();
    });
    const mid = (/** @type {{clientX:number, clientY:number}} */ p) => { const r = stage.getBoundingClientRect(); return [p.clientX - r.left - r.width / 2, p.clientY - r.top - r.height / 2]; };
    stage.addEventListener('wheel', (ev) => { ev.preventDefault(); const [a, b] = mid(ev); zoomTo(zoom * Math.exp(-ev.deltaY * .002), a, b); }, { passive: false });
    /** @type {Map<number, PointerEvent>} */
    const down = new Map();
    let moved = 0, startX = 0, gap = 0;
    stage.addEventListener('pointerdown', (ev) => { if (ev.button) return; if (!down.size) { moved = 0; startX = ev.clientX; } down.set(ev.pointerId, ev); stage.setPointerCapture(ev.pointerId); gap = 0; });
    stage.addEventListener('pointermove', (ev) => {
      const was = down.get(ev.pointerId); if (!was) return;
      down.set(ev.pointerId, ev); moved += Math.abs(ev.clientX - was.clientX) + Math.abs(ev.clientY - was.clientY);
      if (down.size === 2) {
        const [a, b] = [...down.values()], d = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
        const [cx, cy] = mid({ clientX: (a.clientX + b.clientX) / 2, clientY: (a.clientY + b.clientY) / 2 });
        if (gap) zoomTo(zoom * d / gap, cx, cy);
        gap = d; startX = NaN;
      } else if (zoom > 1) { x += ev.clientX - was.clientX; y += ev.clientY - was.clientY; apply(); startX = NaN; }
    });
    const up = (/** @type {PointerEvent} */ ev) => {
      if (!down.delete(ev.pointerId) || down.size || ev.type === 'pointercancel') return;
      const dx = ev.clientX - startX, [a, b] = mid(ev);
      if (moved < 8) { zoomTo(zoom > 1 ? 1 : 2.5, a, b); }                        // a tap toggles zoom
      else if (zoom === 1 && set.length > 1 && Math.abs(dx) > 60) go(at + (dx < 0 ? 1 : -1));   // a swipe changes image
    };
    stage.addEventListener('pointerup', up); stage.addEventListener('pointercancel', up);
    dlg.addEventListener('close', () => {
      img.removeAttribute('src'); down.clear(); document.documentElement.classList.remove('vw-open');
      const a = set[at], panel = a.closest('.fp-panel');
      // Leave the page on the level that was open in the viewer.
      if (panel && !panel.classList.contains('is-on')) { const t = document.getElementById('tab-' + panel.id); if (t) t.click(); }
      a.focus();
    });
  })();

  // ---------- Phones: the thumb bar, and where you are in the gallery strip ----------
  (() => {
    const bar = document.getElementById('actionBar');
    if (bar) {
      const inView = new Set();
      let typing = false;
      const sync = () => bar.classList.toggle('is-off', scrollY < 280 || inView.size > 0 || typing);
      const io = new IntersectionObserver((ents) => { ents.forEach(x => x.isIntersecting ? inView.add(x.target) : inView.delete(x.target)); sync(); }, { threshold: 0.01 });
      ['enquire'].map(id => document.getElementById(id)).concat([document.querySelector('.nx'), document.querySelector('footer')]).forEach(n => { if (n) io.observe(n); });
      const field = (/** @type {EventTarget|null} */ t) => t instanceof HTMLElement && t.matches('input:not([type=radio]):not([type=checkbox]):not([type=range]), textarea, select');
      document.addEventListener('focusin', (ev) => { if (field(ev.target)) { typing = true; sync(); } });
      document.addEventListener('focusout', (ev) => { if (field(ev.target)) { typing = false; sync(); } });
      addEventListener('scroll', sync, { passive: true });
      sync();
    }
    const strip = /** @type {HTMLElement|null} */ (document.querySelector('.bento-grid')), n = document.querySelector('.gal-n span');
    if (strip && n) {
      const figs = /** @type {HTMLElement[]} */ (all('.bento', strip));
      strip.addEventListener('scroll', () => {
        const k = figs.reduce((best, f, i) => Math.abs(f.offsetLeft - strip.scrollLeft - strip.offsetLeft) < Math.abs(figs[best].offsetLeft - strip.scrollLeft - strip.offsetLeft) ? i : best, 0);
        n.textContent = String(k + 1).padStart(2, '0');
      }, { passive: true });
    }
  })();
})();
