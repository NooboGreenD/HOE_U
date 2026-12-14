/* global $, all, postCases, postNotes, byKey, provinces, icon, setRisk, illustrate, viewer, openSequence, setView, address */
'use strict';

// IX · Two counterfactual telegrams share a single eyewitness account and
// notebook entry. Only an opened return envelope earns a mark on the map.
const returnPost = (() => {
  const letters = Object.entries(postCases).map(([id, item], index) => {
    const sheet = byKey.get(id);
    const code = sheet.codes[0];
    const tapes = item.tapes.map((t, i) => ({ ...t, code, number: i + 1, id: `${code}-${i + 1}` }));
    return { ...item, sheet, code, index, tapes, region: provinces[code].name };
  });
  const route = letters.flatMap(l => l.tapes);
  const byCode = new Map(letters.map(l => [l.code, l]));
  const pages = new Map(route.map(t => [t.id, t]));
  const originals = letters.map(l => l.sheet);
  const picker = $('#post-picker');
  const tabs = all('#post-tapes button');
  const options = all('#post-options button');
  const ledger = $('#post-ledger');
  const switcher = $('#post-switch');
  const storage = 'okovye.bestiary.post.v1';
  const marks = new Map();
  const opened = t => marks.get(t.id) === 'read';
  const heardFrom = l => l.tapes.some(opened);
  const name = l => `${l.code} · ${l.region}`;
  let tape = route[0];

  function restore() {
    const saved = JSON.parse(localStorage.getItem(storage));
    marks.clear();
    for (const { id } of route) {
      const mark = saved?.marks?.[id];
      if (mark === 'sent' || mark === 'read') marks.set(id, mark);
    }
    return pages.get(saved?.last);
  }

  try { tape = restore() || tape; } catch { /* Unreadable or empty: start with the starling. */ }
  let letter = byCode.get(tape.code);

  function save() {
    try {
      localStorage.setItem(storage, JSON.stringify({ last: tape.id, marks: Object.fromEntries(marks) }));
    } catch {
      $('#post-storage').hidden = false;
    }
  }

  // Each threshold depends only on distinct opened envelopes, not on attempts.
  function milestones() {
    const regions = letters.filter(heardFrom).length;
    const count = route.filter(opened).length;
    const unlocked = [count > 0, regions === letters.length, count === route.length];
    return { regions, count, unlocked };
  }

  for (const l of letters) picker.append(new Option('', l.code));

  function markButton(button, t, label) {
    const state = marks.get(t.id);
    button.dataset.marking = state || 'blank';
    const status = !state ? 'нет ответа' : opened(t) ? 'прочитано' : 'ответ в конверте';
    button.title = `${label} · Лента ${t.number} · ${status}`;
    button.setAttribute('aria-label', button.title);
    button.replaceChildren(`Лента ${t.number}`);
    if (state) button.append(icon(opened(t) ? 'tick' : 'mail'));
  }

  function totals() {
    const { regions, count, unlocked } = milestones();
    $('#post-regions').textContent = `${regions} / ${letters.length}`;
    $('#post-count').textContent = `${count} / ${route.length}`;
    $('#post-note-link span').textContent = `Оборот карты · Записки Дара: ${unlocked.filter(Boolean).length} из ${postNotes.length}`;
    for (const l of letters) {
      picker.options[l.index].text = `${name(l)} · ${l.title} · ${l.tapes.filter(opened).length}/2`;
    }
    tabs.forEach((button, i) => {
      const t = letter.tapes[i];
      markButton(button, t, letter.title);
      button.setAttribute('aria-pressed', t === tape);
    });
  }

  function nextUnread() {
    // Offer the other version first, even if the reader started with tape 2.
    const other = letter.tapes.find(t => !opened(t));
    if (other) return other;
    const start = route.indexOf(tape) + 1;
    return route.slice(start).concat(route.slice(0, start)).find(t => !opened(t));
  }

  // Underline what changed, omitting any identical opening or closing words.
  function contrast(parent, t) {
    const words = t.text.split(' ');
    const other = letter.tapes.find(item => item !== t).text.split(' ');
    let start = 0;
    let end = 0;
    while (start < words.length && words[start] === other[start]) start++;
    while (end < words.length - start && words.at(-1 - end) === other.at(-1 - end)) end++;
    const mark = document.createElement('mark');
    mark.textContent = words.slice(start, words.length - end).join(' ');
    if (!mark.textContent) return parent.replaceChildren(t.text);
    parent.replaceChildren(start ? words.slice(0, start).join(' ') + ' ' : '',
      mark, end ? ' ' + words.slice(-end).join(' ') : '');
  }

  function compare() {
    $('#post-correction').textContent = letter.correction;
    $('#post-both').replaceChildren(...letter.tapes.map(t => {
      const panel = document.createElement('div');
      const heading = document.createElement('h3');
      heading.textContent = `Лента ${t.number} · ${letter.drafts[t.correct]}`;
      const passage = document.createElement('p');
      contrast(passage, t);
      const reply = document.createElement('p');
      reply.textContent = t.reply;
      panel.append(heading, passage, reply);
      return panel;
    }));
  }

  function present(stage) {
    const read = stage === 'read';
    $('#post-draft').hidden = Boolean(stage);
    $('#post-delivery').hidden = !stage;
    $('#post-open').hidden = read;
    $('#post-response').hidden = $('#post-note-link').hidden = $('#post-continue').hidden = !read;
    $('#post-compare').hidden = !read || !letter.tapes.every(opened);
    $('#post-tape').textContent = tape.text;
    $('#post-hint').textContent = '';
    if (!stage) {
      options.forEach((button, i) => {
        button.classList.remove('miss');
        $('span', button).textContent = letter.drafts[i];
      });
      return;
    }
    $('#post-sent').replaceChildren(icon('tick'), `Передано: ${letter.drafts[tape.correct]}`);
    $('#post-proof').textContent = tape.proof;
    if (!read) return;
    $('#post-reply').textContent = tape.reply;
    $('#post-signature').textContent = letter.sender;
    const next = nextUnread();
    $('#post-continue span').textContent = !next ? 'К запискам Дара' :
      next.code === tape.code ? `Взять ленту ${next.number}` : `К письму ${next.code}`;
    if (!$('#post-compare').hidden) compare();
  }

  function focusOn(selector, area) {
    $(selector).focus({ preventScroll: true });
    $(area).scrollIntoView({ block: 'nearest' });
  }

  options.forEach((button, i) => {
    button.onclick = () => {
      if (i !== tape.correct) {
        const rumour = !letter.tapes.some(t => t.correct === i);
        const hint = $('#post-hint');
        button.classList.add('miss');
        hint.textContent = `Дар вернул черновик. ${rumour ? letter.correction : tape.proof} Попробуйте ещё раз.`;
        if (!rumour) contrast($('#post-tape'), tape);
        hint.scrollIntoView({ block: 'nearest' });
        return;
      }
      if (!opened(tape)) marks.set(tape.id, 'sent');
      save();
      totals();
      present('sent');
      focusOn('#post-open', '#post-delivery');
    };
  });
  $('#post-open').onclick = () => {
    marks.set(tape.id, 'read');
    save();
    totals();
    present('read');
    focusOn('#post-arrived', '#post-response');
  };
  $('#post-retry').onclick = () => {
    present();
    focusOn('#post-tape', '.post-telegraph');
  };

  function ledgerRow(l) {
    const row = $('#post-line').content.firstElementChild.cloneNode(true);
    $('strong', row).textContent = l.title;
    $('strong + span', row).textContent = name(l);
    illustrate($('.drawing', row), l.sheet);
    $('.post-ref span:last-child', row).textContent = l.sheet.name;
    $('.post-ref', row).onclick = () => openSequence(originals, l.index);
    all('.post-marks button', row).forEach((button, i) => {
      const t = l.tapes[i];
      markButton(button, t, `${l.title} · ${l.code}`);
      button.onclick = () => show(t.id);
    });
    return row;
  }

  // Same chart, province coordinates and compass rose as in the printed epilogue.
  function drawMap() {
    const map = $('#post-map');
    map.replaceChildren();
    function draw(tag, attributes) {
      const el = document.createElementNS(map.namespaceURI, tag);
      for (const [key, value] of Object.entries(attributes)) el.setAttribute(key, value);
      map.append(el);
    }
    const cx = 731, cy = 441;
    const received = letters.filter(heardFrom);
    const ink = code => code.startsWith('W') ? 'var(--pine)' : 'var(--wine)';
    for (const { code } of received) {
      const { x, y } = provinces[code];
      const mid = (x + cx) / 2;
      draw('path', { d: `M${x} ${y} Q${mid} ${(y + cy) / 2 + 34} ${cx} ${cy}`, stroke: ink(code) });
    }
    for (const { code } of received) {
      const { x, y } = provinces[code];
      draw('circle', { cx: x, cy: y, r: 10, fill: ink(code) });
    }
    if (received.length) draw('circle', { cx, cy, r: 16, fill: 'var(--wine)' });
  }

  function fillLedger() {
    $('#post-list').replaceChildren(...letters.map(ledgerRow));
    $('#post-reset').hidden = !marks.size;
    $('#post-confirm').hidden = true;
    drawMap();
    const { unlocked } = milestones();
    $('#post-notes').replaceChildren(...postNotes.map(([when, title, text], i) => {
      const note = document.createElement('div');
      const heading = document.createElement('h3');
      heading.textContent = unlocked[i] ? title : when;
      note.append(heading);
      if (unlocked[i]) {
        const body = document.createElement('p');
        body.textContent = text;
        note.append(body);
      } else heading.prepend(icon('mail'));
      return note;
    }));
  }

  function toggleLedger(open, reverse = false) {
    $('#post-reader').hidden = open;
    ledger.hidden = !open;
    switcher.setAttribute('aria-expanded', open);
    $('span', switcher).textContent = open ? 'К письму' : 'Ведомость';
    if (!open) return;
    fillLedger();
    if (reverse) focusOn('#post-map-title', '#post-reverse');
    else {
      $('#post-ledger-title').focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
  }

  switcher.onclick = () => ledger.hidden ? toggleLedger(true) : show(tape.id);
  $('#post-map-link').onclick = () => focusOn('#post-map-title', '#post-reverse');
  $('#post-return').onclick = () => show(tape.id);
  $('#post-note-link').onclick = () => toggleLedger(true, true);
  $('#post-print').onclick = () => window.print();
  $('#post-reset').onclick = () => {
    $('#post-reset').hidden = true;
    $('#post-confirm').hidden = false;
    $('#post-cancel').focus();
  };
  $('#post-cancel').onclick = () => {
    $('#post-confirm').hidden = true;
    $('#post-reset').hidden = false;
    $('#post-reset').focus();
  };
  $('#post-clear').onclick = () => {
    marks.clear();
    show(route[0].id);
  };

  // #IX resumes the desk, #IX-W04 picks an unread envelope, #IX-W04-2
  // always opens the second version. No catalogue ID changes meaning.
  function show(id, focus = 'letter') {
    const area = byCode.get(id);
    tape = area ? area.tapes.find(t => !opened(t)) || area.tapes[0] : pages.get(id) || tape;
    letter = byCode.get(tape.code);
    address(`#IX-${tape.id}`);
    save();
    totals();
    toggleLedger(false);
    const { code, index, sheet } = letter;
    picker.value = code;
    $('#post-place').textContent = name(letter);
    $('#post-station').textContent = letter.station;
    $('#post-code').textContent = code;
    $('#post-subject').textContent = letter.title;
    $('#post-scene').style.backgroundPosition = `${index % 3 * 50}% ${Math.floor(index / 3) * 100 / 6}%`;
    $('#post-rumour').textContent = `«${letter.rumour}».`;
    $('#post-message').textContent = letter.message;
    $('#post-sender').textContent = letter.sender;
    $('#post-sheet strong').textContent = sheet.name;
    $('#post-source').textContent = sheet.notebook ? `Тетрадь ${sheet.issue} · ${sheet.id}` : `${sheet.label} · ${sheet.id}`;
    illustrate($('#post-sheet .drawing'), sheet);
    setRisk($('#post-risk'), sheet, true);
    $('#post-safety').textContent = sheet.advice;
    present(marks.get(tape.id));
    if (focus === 'letter') {
      $('#post-subject').focus({ preventScroll: true });
      window.scrollTo(0, 0);
    } else if (focus === 'tape') focusOn('#post-tape', '.post-telegraph');
  }

  // Other tabs may add marks or clear them, but cannot move this reader.
  window.addEventListener('storage', event => {
    if (event.key !== storage && event.key !== null) return;
    if (!$('#post-storage').hidden) return;
    const before = new Map(marks);
    try { restore(); } catch { return; }
    if ($('#post').hidden || route.every(t => before.get(t.id) === marks.get(t.id))) return;
    totals();
    if (!ledger.hidden) fillLedger();
    else if (before.get(tape.id) !== marks.get(tape.id) || !$('#post-response').hidden) present(marks.get(tape.id));
  });

  function linkSheet(sheet) {
    $('#post-links').hidden = !sheet.letter;
    if (!sheet.letter) return;
    const link = $('#post-links button');
    const code = sheet.codes[0];
    link.textContent = `${code} · ${sheet.letter.title}`;
    link.onclick = () => { viewer.close(); setView('post', code); };
  }

  function linkProvince(code) {
    $('#province-post span').textContent = `Почта IX · ${byCode.get(code).title}`;
    $('#province-post').onclick = () => setView('post', code);
  }

  $('#post-sheet').onclick = () => openSequence(originals, letter.index);
  $('#post-start').onclick = () => setView('post');
  picker.onchange = () => show(picker.value, 'keep');
  $('#post-prev').onclick = () => show(letters.at(letter.index - 1).code, 'keep');
  $('#post-next').onclick = () => show(letters[(letter.index + 1) % letters.length].code, 'keep');
  tabs.forEach((button, i) => { button.onclick = () => show(letter.tapes[i].id, 'keep'); });
  $('#post-continue').onclick = () => {
    const next = nextUnread();
    if (next) show(next.id, next.code === tape.code ? 'tape' : 'letter');
    else toggleLedger(true, true);
  };

  return { show, linkSheet, linkProvince };
})();
