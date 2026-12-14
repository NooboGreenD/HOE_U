/* global $, all, journalCases, sheets, provinces, icon, setRisk, illustrate, viewer, openSequence, setView, place, address */
'use strict';

// A scene belongs to one species in one province, not necessarily to one
// picture. In W05 the bear has two drawings; the third is only for W06.
const fieldJournal = (() => {
  const species = new Map();
  for (const [latin, profile] of Object.entries(journalCases)) {
    const plates = sheets.filter(s => s.latin === latin);
    const name = plates[0].name.split(' · ')[0];
    const scenes = profile.scenes.map(scene => {
      const local = plates.filter(s => s.codes.includes(scene.code));
      const risk = [...new Set(local.flatMap(s => s.risk))].sort();
      const site = local[0].places[scene.code];
      return { ...scene, latin, local, site, risk, region: provinces[scene.code].name };
    });
    species.set(latin, { ...profile, plates, scenes, name });
  }
  const profiles = [...species.values()];
  const route = profiles.flatMap(p => p.scenes).sort((a, b) => a.id.localeCompare(b.id));
  const byId = new Map(route.map(s => [s.id, s]));
  const steps = all('#field-steps button');
  const options = all('#field-options button');
  const ways = all('#field-ways button');
  const picker = $('#field-site');
  const ledger = $('#field-ledger');
  const switcher = $('#field-switch');
  const storage = 'okovye.bestiary.field.v1';
  const marks = new Map();
  let scene = route[0];

  // Store only the furthest observation for each scene. Derive both totals
  // from those observations; revisiting or reading the other path is free.
  function restore() {
    const saved = JSON.parse(localStorage.getItem(storage));
    marks.clear();
    for (const { id } of route) {
      const mark = saved?.marks?.[id];
      if (['meet', 'watch', 'after'].includes(mark)) marks.set(id, mark);
    }
    return byId.get(saved?.last);
  }

  try { scene = restore() || scene; } catch { /* A missing or unreadable notebook starts blank. */ }

  function save() {
    try {
      localStorage.setItem(storage, JSON.stringify({ last: scene.id, marks: Object.fromEntries(marks) }));
    } catch {
      $('#field-storage').hidden = false;
    }
  }

  function level(s) {
    if (!marks.has(s.id)) return 0;
    return marks.get(s.id) === 'meet' ? 1 : 2;
  }
  const complete = s => level(s) === 2;
  const stages = ['След', 'Встреча', 'Записано'];

  for (const code of new Set(route.map(s => s.code))) {
    const group = document.createElement('optgroup');
    group.label = `${code} · ${provinces[code].name}`;
    for (const s of route.filter(s => s.code === code)) group.append(new Option('', s.id));
    picker.append(group);
  }

  function totals() {
    const counts = [profiles.filter(p => p.scenes.some(complete)).length, route.filter(complete).length];
    all('.field-counts progress').forEach((bar, i) => {
      bar.value = counts[i];
      $('b', bar.parentElement).textContent = `${counts[i]} / ${bar.max}`;
    });
    for (const option of picker.options) {
      const s = byId.get(option.value);
      option.text = `${s.id} · ${s.site} · ${stages[level(s)]}`;
    }
  }

  // field-sites.jpg has one 16:9 cell per scene, in printed number order.
  function landscape(el, s) {
    const index = Number(s.id) - 1;
    el.className = 'field-land';
    el.style.backgroundPosition = `${index % 6 * 20}% ${Math.floor(index / 6) * 100 / 6}%`;
  }

  function original(plate, picture) {
    const button = document.createElement('button');
    const sequence = species.get(plate.latin).plates;
    button.setAttribute('aria-haspopup', 'dialog');
    button.title = `Открыть: ${plate.label} · ${plate.name}`;
    button.setAttribute('aria-label', button.title);
    button.onclick = () => openSequence(sequence, sequence.indexOf(plate));
    if (picture) {
      const drawing = document.createElement('span');
      drawing.className = 'drawing';
      illustrate(drawing, plate);
      button.append(drawing);
    } else {
      const form = plate.name.split(' · ')[1];
      button.append(icon('book'), form ? `Р${plate.number} · ${form}` : `Открыть ${plate.label.toLowerCase()}`);
    }
    return button;
  }

  function showArt(revealed) {
    const location = $('#field-illustration .field-land');
    const painting = $('#field-painting');
    const studies = $('#field-studies');
    const originals = $('#field-originals');
    location.hidden = revealed;
    painting.hidden = !revealed || !scene.art;
    studies.hidden = !revealed || Boolean(scene.art);
    originals.hidden = !revealed;
    if (!revealed) {
      landscape(location, scene);
      return;
    }
    if (scene.art) {
      painting.href = scene.art;
      const img = $('img', painting);
      img.src = scene.art;
      img.alt = `${scene.site}. ${scene.meet}`;
    } else {
      studies.replaceChildren(...scene.local.map(plate => original(plate, true)));
    }
    originals.replaceChildren(...scene.local.map(plate => original(plate, false)));
  }

  function stop(s) {
    const button = $('#field-stop').content.firstElementChild.cloneNode(true);
    button.dataset.scene = s.id;
    const state = level(s);
    button.dataset.stage = state;
    $('.stop-number', button).textContent = s.id;
    $('.stop-region', button).textContent = `${s.code} · ${s.region}`;
    $('strong', button).textContent = s.site;
    button.title = `Сцена ${s.id} · ${s.region} · ${s.site} · ${stages[state]}`;
    button.setAttribute('aria-label', button.title);
    button.append(icon(['pin', 'eye', 'tick'][state]));
    button.onclick = () => show(s.id);
    return button;
  }

  function compare(profile) {
    const known = profile.scenes.some(complete);
    $('#field-summary').textContent = known ? profile.summary : 'Выберите другое место, чтобы сравнить приметы. Вернуться можно по номеру сцены.';
    const quote = $('#field-compare blockquote');
    quote.hidden = !known;
    $('p', quote).textContent = `«${profile.quote[0]}».`;
    $('cite', quote).textContent = profile.quote[1];
    $('#field-others').replaceChildren(...profile.scenes.filter(s => s !== scene).map(s => {
      const button = stop(s);
      const note = document.createElement('span');
      note.id = `stop-note-${s.id}`;
      note.className = 'stop-note';
      note.textContent = s[marks.get(s.id) || 'trace'];
      button.setAttribute('aria-describedby', note.id);
      button.append(note);
      return button;
    }));
  }

  function nextUnfinished() {
    const start = route.indexOf(scene) + 1;
    return route.slice(start).concat(route.slice(0, start)).find(s => !complete(s));
  }

  function read(step) {
    const profile = species.get(scene.latin);
    const seen = step > 0;
    const done = step === 2;
    steps.forEach((button, i) => {
      button.disabled = i > level(scene);
      if (step === i) button.setAttribute('aria-current', 'step');
      else button.removeAttribute('aria-current');
    });
    showArt(seen);
    $('#field-trace').hidden = seen;
    $('#field-reveal').hidden = $('#field-compare').hidden = !seen;
    $('#field-help').textContent = seen
      ? 'Номер сцены и номер листа разные. К примете можно вернуться по кнопке «След».'
      : 'Пейзаж показывает место. Всё, что нужно для ответа, есть в рассказе.';
    if (!seen) {
      $('#field-pencil').textContent = profile.pencil;
      $('#field-sign').textContent = scene.trace;
      $('#field-hint').hidden = true;
      options.forEach((button, i) => {
        button.classList.remove('miss');
        $('span', button).textContent = scene.options[i];
      });
      return;
    }
    $('#field-name').textContent = profile.name;
    $('#field-size').textContent = `${scene.latin} · ${scene.local.map(s => s.size).join(' / ')}`;
    $('#field-meeting').hidden = done;
    $('#field-behaviour').hidden = !done;
    $('#field-encounter').textContent = scene.meet;
    $('#field-proof').replaceChildren(icon('tick'), scene.hint);
    for (const button of ways) button.setAttribute('aria-pressed', done && marks.get(scene.id) === button.dataset.way);
    if (done) {
      $('#field-reading').textContent = scene[marks.get(scene.id)];
      $('#field-entry').textContent = scene.entry;
      const count = profile.scenes.filter(complete).length;
      $('#field-stamp').replaceChildren(icon('tick'), `Мест в записи: ${count} из ${profile.scenes.length}`);
      const next = nextUnfinished();
      $('#field-continue span').textContent = next ? `К сцене ${next.id}` : 'К своду';
    }
    compare(profile);
  }

  function study(step) {
    read(step);
    const target = $(['#field-pencil', '#field-name', '#field-reading'][step]);
    target.focus({ preventScroll: true });
    // On a phone the new illustration is above the controls just tapped.
    if (step < 2 && matchMedia('(max-width: 780px)').matches) $('#field-illustration').scrollIntoView();
    else $('.field-right').scrollIntoView({ block: 'nearest' });
  }

  steps.forEach((button, i) => { button.onclick = () => study(i); });
  options.forEach((button, i) => {
    button.onclick = () => {
      if (i !== scene.correct) {
        button.classList.add('miss');
        const hint = $('#field-hint');
        hint.hidden = false;
        hint.textContent = `${scene.hint} Посмотрите ещё раз.`;
        hint.scrollIntoView({ block: 'nearest' });
        return;
      }
      if (!marks.has(scene.id)) marks.set(scene.id, 'meet');
      save();
      totals();
      study(1);
    };
  });
  for (const button of ways) {
    button.onclick = () => {
      marks.set(scene.id, button.dataset.way);
      save();
      totals();
      study(2);
    };
  }

  function ledgerRow(profile) {
    const row = $('#ledger-row').content.firstElementChild.cloneNode(true);
    const portrait = $('.field-species span', row);
    const found = profile.scenes.find(s => level(s) > 0);
    if (found) {
      portrait.className = 'drawing';
      illustrate(portrait, found.local[0]);
    } else {
      landscape(portrait, profile.scenes[0]);
    }
    $('strong', row).textContent = found ? profile.name : profile.pencil;
    $('em', row).textContent = found ? found.latin : 'До встречи';
    $('.ledger-places', row).append(...profile.scenes.map(stop));
    return row;
  }

  function fillLedger() {
    $('#ledger-help').textContent = route.every(complete)
      ? 'Все 37 мест отмечены. В своде семнадцать имён. Откройте любую сцену, чтобы перечитать её другим способом.'
      : 'До встречи вместо имени стоит примета. Глаз — зверя видели, галочка — повадка записана. Выберите место, чтобы продолжить.';
    $('#ledger-lines').replaceChildren(...profiles.map(ledgerRow));
    $('#ledger-reset').hidden = !marks.size;
    $('#ledger-confirm').hidden = true;
  }

  // A reader may open two scene links in different tabs. Share observations
  // (including a confirmed reset), but never move the other tab to our page.
  window.addEventListener('storage', event => {
    if (event.key !== storage && event.key !== null) return;
    if (!$('#field-storage').hidden) return;
    const before = new Map(marks);
    try { restore(); } catch { return; }
    if ($('#field').hidden || route.every(s => before.get(s.id) === marks.get(s.id))) return;
    totals();
    if (!ledger.hidden) fillLedger();
    else {
      const step = [...steps].findIndex(button => button.hasAttribute('aria-current'));
      if (step > 0 || before.get(scene.id) !== marks.get(scene.id)) read(Math.min(step, level(scene)));
    }
  });

  function toggleLedger(open) {
    $('#field-reader').hidden = open;
    ledger.hidden = !open;
    switcher.setAttribute('aria-expanded', open);
    $('span', switcher).textContent = open ? 'К сцене' : 'Свод';
    if (!open) return;
    fillLedger();
    $('#field-help').textContent = 'В своде только общие виды. Закладки и результаты практикума ведутся отдельно.';
    $('#ledger-title').focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }

  switcher.onclick = () => ledger.hidden ? toggleLedger(true) : show(scene.id);
  $('#ledger-print').onclick = () => window.print();
  $('#ledger-reset').onclick = () => {
    $('#ledger-reset').hidden = true;
    $('#ledger-confirm').hidden = false;
    $('#ledger-cancel').focus();
  };
  $('#ledger-cancel').onclick = () => {
    $('#ledger-confirm').hidden = true;
    $('#ledger-reset').hidden = false;
    $('#ledger-reset').focus();
  };
  $('#ledger-clear').onclick = () => {
    marks.clear();
    show(route[0].id);
  };

  function show(id, keepFocus = false) {
    scene = byId.get(id) || scene;
    address(`#VIII-${scene.id}`);
    save();
    totals();
    toggleLedger(false);
    picker.value = scene.id;
    $('#field-region').textContent = `Сцена ${scene.id} · ${scene.code} · ${scene.region}`;
    $('#field-place').textContent = scene.site;
    setRisk($('#field-risk'), scene, true);
    $('#field-safety').textContent = scene.safety;
    read(level(scene));
    if (!keepFocus) {
      $('#field-place').focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
  }

  function linkSheet(sheet) {
    const profile = species.get(sheet.latin);
    $('#field-links').hidden = !profile;
    if (!profile) return;
    $('#field-links div').replaceChildren(...profile.scenes.map(s => {
      const button = document.createElement('button');
      button.textContent = `${s.id} · ${s.region}`;
      button.title = `Сцена ${s.id} · ${s.site} · ${stages[level(s)]}`;
      button.setAttribute('aria-label', `${button.textContent} · ${s.site} · ${stages[level(s)]}`);
      if (complete(s)) button.append(icon('tick'));
      button.onclick = () => { viewer.close(); setView('field', s.id); };
      return button;
    }));
  }

  picker.onchange = () => show(picker.value, true);
  $('#field-prev').onclick = () => show(route.at(route.indexOf(scene) - 1).id, true);
  $('#field-next').onclick = () => show(route[(route.indexOf(scene) + 1) % route.length].id, true);
  $('#field-continue').onclick = () => {
    const next = nextUnfinished();
    if (next) show(next.id);
    else toggleLedger(true);
  };
  $('#field-start').onclick = () => setView('field');
  $('#province-field').onclick = () => {
    const area = route.filter(s => s.code === place.value);
    setView('field', (area.find(s => !complete(s)) || area[0]).id);
  };
  return { show, linkSheet };
})();
