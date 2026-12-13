/* global provinces, observations, fieldJournals, trailJournals, provincialObservations, coastlines, openWatch */
'use strict';

const $ = (selector, parent = document) => parent.querySelector(selector);
const all = (selector, parent = document) => parent.querySelectorAll(selector);
const form = $('#filters');
const query = $('#query');
const place = $('#place');
const edition = $('#issue');
const localOnly = $('#local');
const trailButtons = all('#trails button');
const viewer = $('#viewer');
const order = $('#order');
const world = $('#world');
const records = $('#records');
const roman = ['', 'I', 'II', 'III', 'IV'];
const issues = ['ref', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII'];
const riskNames = ['', 'Индикатор', 'Умеренная угроза', 'Высокая угроза', 'Особая угроза'];
const continents = { W: 'Дикобережье', E: 'Колыбель' };
const storageKey = 'okovye.bestiary.bookmarks';
let cause = '';
let view = 'sheets';
let matches = [];
let openSheets = [];
let current = 0;
let activeSheet;

function words(text) {
  // Keep notebook references (including Cyrillic Е and non-breaking hyphens) intact.
  return text.toLowerCase().replaceAll('ё', 'е').replace(/е(?=\d)/g, 'e').replace(/[‑–—]/g, '-')
    // «Одним глотком» и «после глотка» — от «глоток», не от названия воронки Глотка.
    .replace(/(после )глотка(?![а-я])|глотком(?![а-я])/g, '$1глоток')
    .match(/[ew]\d{2}-\d+|\d{1,2}:\d{2}|[a-zа-я\d]+/g) || [];
}

// Compare the sign in different cases, e.g. «сухой овал» / «сухих овалов».
function stem(word) {
  if (word.length < 4) return word;
  return word.replace(/(ами|ями|ого|его|ому|ему|ую|юю|ая|ое|ые|ие|яя|ий|ый|ым|ом|ой|ых|их|ов|ев|ам|ям|ах|ях|[аеияуоыь])$/, '');
}

function regionalSheet(code, issue) {
  return `regions/${code.toLowerCase()}${issue === 'VII' ? '-vii' : ''}.jpg`;
}

function provinceStory(code, issue) {
  return (issue === 'VI' ? fieldJournals : trailJournals)[code];
}

// Only the new observations belong to a provincial issue. Reprinting older
// neighbours in the roster and giving a species a portrait add no records.
const sheets = observations.concat(provincialObservations).map(entry => {
  const [type, number] = (entry.file || '').split('-');
  const notebook = !entry.file;
  const archive = type === 'ref';
  const issue = entry.issue || (archive ? 'ref' : issues[Math.ceil(Number(number) / 10)]);
  const codes = Object.keys(entry.places);
  const home = codes[0];
  const regions = codes.map(id => `${id} ${continents[id[0]]} ${provinces[id].name} ${entry.places[id]}`);
  const label = notebook ? entry.id : archive ? `Рисунок Р${number}` : `Лист ${number}`;
  const role = entry.risk[0] < 3 ? 'Животное' : 'Монстр';
  const habitat = entry.habitat || `${provinces[home].name} · ${entry.places[home]}`;
  const terms = words([
    label, entry.name, entry.latin, entry.sign, entry.advice, entry.keywords, ...regions,
    entry.taxonomy, habitat, ...entry.notes.flat(), ...entry.traits.flat(),
    !archive && `выпуск ${issue}`,
    role, entry.id, entry.subtitle, entry.trail,
    issue === 'VI' && 'Звери Жил', issue === 'VII' && 'Второй след',
    entry.cause === 'Тлен Жил' && 'сращение',
    ...(entry.quote || []), ...Object.values(entry.rumour || {}),
    entry.rumour && 'поручение контракт слух заказ',
    ...(entry.watch ? ['ночные охотники ночная вахта', entry.watch.sound, ...entry.watch.states] : []),
    'класс угрозы', ...entry.risk.map(n => riskNames[n]),
  ].filter(Boolean).join(' '));
  const stems = terms.map(stem);
  return {
    ...entry, number, issue, label, codes, terms, role, habitat, notebook,
    file: entry.file || regionalSheet(home, issue), key: entry.id || entry.file,
    roots: new Set(stems), text: ` ${stems.join(' ')} `,
  };
});

// The original may be shared or outside a filter. Each pair links two
// existing records; neither species inherits the other's range or risk.
const byKey = new Map(sheets.map(s => [s.key, s]));
const partners = new Map();
for (const s of sheets) {
  if (!s.after) continue;
  const first = byKey.get(s.after);
  partners.set(first.key, s);
  partners.set(s.key, first);
}

// A bear pictured only in W05 can still have another observation in W06.
// Decide locality from the entire species range, never from the filtered list.
const ranges = new Map();
for (const { latin, codes } of sheets) {
  if (!ranges.has(latin)) ranges.set(latin, new Set());
  for (const code of codes) ranges.get(latin).add(code);
}

function hasWord(sheet, word) {
  if (word === 'монстры' || word === 'животные') return sheet.role === (word === 'монстры' ? 'Монстр' : 'Животное');
  if (word.includes('-')) return sheet.id === word.toUpperCase();
  if (word.includes(':')) return sheet.watch?.time === word.padStart(5, '0');
  if (/^\d+$/.test(word)) return sheet.issue !== 'ref' && sheet.number === word.padStart(2, '0');
  if (/^[рpr]\d+$/.test(word)) return sheet.issue === 'ref' && sheet.number === word.slice(1).padStart(2, '0');
  if (/^[ew]\d+$/.test(word)) return sheet.codes.includes(word[0].toUpperCase() + word.slice(1).padStart(2, '0'));
  const rank = roman.indexOf(word.toUpperCase());
  if (rank > 0) return sheet.risk.includes(rank);
  // A partial word is a prefix; inflected forms must share a whole stem.
  return sheet.roots.has(stem(word)) || (word.length >= 3 && sheet.terms.some(term => term.startsWith(word)));
}

// Prefer the whole sign («три ноты») to incidental mentions in different paragraphs.
function search(tokens, candidates) {
  // «IV» is a risk class, but «выпуск IV» selects the water volume.
  const volume = tokens.indexOf('выпуск');
  const issue = volume < 0 ? null : tokens[volume + 1]?.toUpperCase();
  if (issues.includes(issue)) {
    candidates = candidates.filter(s => s.issue === issue);
    tokens = tokens.slice(0, volume).concat(tokens.slice(volume + 2));
  }
  if (!tokens.length) return candidates;
  // A lone number selects a plate. In a phrase it may name e.g. «вагон 12».
  const found = candidates.filter(s => tokens.every(token => hasWord(s, token) ||
    (tokens.length > 1 && /^\d+$/.test(token) && s.roots.has(token))));
  const title = tokens.join(' ');
  const named = found.filter(s => words(s.name).join(' ') === title ||
    (s.rumour && words(s.rumour.title).join(' ') === title));
  if (named.length) return named;
  if (tokens.length === 1) return found;
  const phrase = ` ${tokens.map(stem).join(' ')} `;
  const exact = found.filter(s => s.text.includes(phrase));
  return exact.length ? exact : found;
}

function getBookmarks() {
  try {
    const keys = JSON.parse(localStorage.getItem(storageKey));
    const saved = new Set(Array.isArray(keys) ? keys : []);
    return new Set(sheets.map(s => s.key).filter(key => saved.has(key)));
  } catch {
    return new Set();
  }
}
const bookmarks = getBookmarks();

function toggleMark(sheet) {
  if (bookmarks.has(sheet.key)) bookmarks.delete(sheet.key);
  else bookmarks.add(sheet.key);
  try {
    localStorage.setItem(storageKey, JSON.stringify([...bookmarks]));
  } catch { /* Private or file: context — keep marks for this session. */ }
  if (viewer.open) updateMark($('.bookmark', viewer), sheet);
  const button = $(`[data-mark="${sheet.key}"]`);
  if (view === 'saved' && !viewer.open) render();
  else if (button) updateMark(button, sheet);
  updateTotal();
}

function updateTotal() {
  $('#saved-count').textContent = bookmarks.size;
  $('#saved-count').hidden = !bookmarks.size;
}

function updateMark(button, sheet) {
  const saved = bookmarks.has(sheet.key);
  const action = saved ? 'Убрать из закладок' : 'Добавить в закладки';
  button.title = action;
  button.setAttribute('aria-label', `${action}: ${sheet.name}`);
  button.setAttribute('aria-pressed', saved);
}

function icon(id) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const use = document.createElementNS(svg.namespaceURI, 'use');
  use.setAttribute('href', `#${id}`);
  svg.append(use);
  return svg;
}

function setRisk(span, sheet, expanded = false) {
  const first = sheet.risk[0];
  const rank = sheet.risk.map(n => roman[n]).join(' → ');
  const label = sheet.risk.length > 1 ? 'Угроза роя' : riskNames[first];
  span.dataset.risk = first;
  span.title = `${rank} · ${label}`;
  span.setAttribute('aria-label', `Класс угрозы: ${span.title}`);
  span.replaceChildren(icon(first === 1 ? 'eye' : 'alert'), expanded ? span.title : rank);
}

function illustrate(drawing, sheet) {
  drawing.dataset.issue = sheet.issue;
  if (sheet.issue === 'VII') {
    delete drawing.dataset.side;
    drawing.style.backgroundPosition = `${sheet.tile % 6 * 20}% ${Math.floor(sheet.tile / 6) * 10}%`;
  } else if (sheet.issue === 'VI') {
    const [code, column] = sheet.id.split('-');
    const rows = code[0] === 'W' ? 6 : 15;
    drawing.dataset.side = code[0];
    drawing.style.backgroundPosition = `${(column - 1) * 25}% ${(code.slice(1) - 1) * 100 / (rows - 1)}%`;
  } else {
    delete drawing.dataset.side;
    const n = (Number(sheet.number) - 1) % 10;
    drawing.style.backgroundPosition = `${(n % 5) * 25}% ${n >= 5 ? 100 : 0}%`;
  }
}

function card(sheet, index, typed) {
  const item = $('#card').content.firstElementChild.cloneNode(true);
  const label = $('.number', item);
  label.textContent = sheet.label;
  if (sheet.cause) {
    const tag = document.createElement('span');
    tag.className = 'cause';
    tag.textContent = sheet.cause;
    label.append(tag);
  }
  $('strong', item).textContent = sheet.name;
  $('em', item).textContent = sheet.latin;
  $('.trace', item).textContent = sheet.sign;
  setRisk($('.risk', item), sheet);
  const named = sheet.codes.find(id => {
    const names = words(`${id} ${provinces[id].name} ${sheet.places[id]}`);
    return typed.some(t => t.length >= 3 && names.some(word => word.startsWith(stem(t))));
  });
  const region = place.value || named || sheet.codes[0];
  const extra = sheet.codes.length - 1;
  const suffix = !place.value && extra ? ` +${extra}` : '';
  $('.region span', item).textContent = provinces[region].name + suffix;
  $('.region', item).title = sheet.codes.map(id => `${provinces[id].name} · ${sheet.places[id]}`).join('\n');
  illustrate($('.drawing', item), sheet);
  $('.entry', item).onclick = () => openSequence(matches, index);
  const mark = $('.bookmark', item);
  updateMark(mark, sheet);
  mark.dataset.mark = sheet.key;
  mark.onclick = () => toggleMark(sheet);
  if (sheet.watch) {
    const link = $('.watch-shortcut', item);
    link.hidden = false;
    link.title = `Ночная вахта · ${sheet.watch.time} · ${sheet.name}`;
    link.setAttribute('aria-label', link.title);
    $('span', link).textContent = sheet.watch.time;
    link.onclick = () => openWatch(sheet);
  }
  return item;
}

// Keep unnumbered entries in notebook order after the numbered plates.
function byNumber(a, b) {
  return Number(a.notebook) - Number(b.notebook) || Number(a.number || 0) - Number(b.number || 0);
}

const sorts = {
  recent: (a, b) => issues.indexOf(b.issue) - issues.indexOf(a.issue) ||
    (place.value && a.id && b.id ? a.id.localeCompare(b.id) : byNumber(a, b)),
  number: (a, b) => (a.issue === 'ref') - (b.issue === 'ref') || byNumber(a, b),
  name: (a, b) => a.name.localeCompare(b.name, 'ru'),
  danger: (a, b) => Math.max(...b.risk) - Math.max(...a.risk) || a.risk[0] - b.risk[0],
};

function showProvince(code) {
  const panel = $('#province-note');
  panel.hidden = !code;
  if (!code) return;
  const species = [...ranges.values()].filter(range => range.has(code));
  const local = species.filter(range => range.size === 1).length;
  $('#province-name').textContent = `${code} · ${provinces[code].name}`;
  const shared = species.length - local;
  $('#province-counts').textContent = `Во всём атласе: ${local} местных · ${shared} ${shared === 1 ? 'общий' : 'общих'}`;
  $('#print-roster').href = regionalSheet(code, 'VII');
  $('#print-province').href = regionalSheet(code, 'VI');
  $('#province-story').textContent = provinceStory(code, edition.value);
  const index = Object.keys(fieldJournals).indexOf(code);
  $('.landscape', panel).style.backgroundPosition = `${index % 3 * 50}% ${Math.floor(index / 3) * 100 / 6}%`;
}

function render() {
  const tokens = words(query.value);
  const issue = edition.value;
  const risk = Number(form.elements.risk.value);
  $('.frontispiece').dataset.cover = issue || 'VII';
  const mapEdition = !issue || issue === 'VII' ? '-7' : issue === 'VI' ? '-6' : '';
  $('#print-map').href = `okovye-observations${mapEdition}.jpg`;
  for (const button of trailButtons) {
    const { volume } = button.dataset;
    button.setAttribute('aria-pressed', volume ? issue === volume : cause === button.dataset.cause);
  }
  const filtered = Boolean(query.value || place.value || issue || cause || risk || localOnly.checked);
  let pool = search(tokens, sheets.filter(s =>
    (view !== 'saved' || bookmarks.has(s.key)) && (!issue || s.issue === issue) &&
    (!cause || s.cause === cause) && (!risk || s.risk.includes(risk)) &&
    (!localOnly.checked || ranges.get(s.latin).size === 1)
  ));
  if (localOnly.checked) {
    // Pick one matching observation per species, after applying risk and search.
    const unique = new Map();
    for (const s of pool) if (!unique.has(s.latin)) unique.set(s.latin, s);
    pool = [...unique.values()];
  }
  matches = pool.filter(s => !place.value || s.codes.includes(place.value)).sort(sorts[order.value]);
  const headings = { saved: 'Закладки', chart: 'Карта', sheets: filtered ? 'Найдено' : 'Все записи' };
  showProvince(place.value);
  $('#section-title').textContent = headings[view];
  $('#count').textContent = matches.length;
  $('#to-records').hidden = !matches.length;
  $('#clear').hidden = !filtered;
  $('#chart').hidden = view !== 'chart';
  if (view === 'chart') updateMap(pool, tokens);
  records.replaceChildren(...matches.map((sheet, i) => card(sheet, i, tokens)));
  const empty = $('#empty');
  empty.hidden = matches.length > 0;
  if (!matches.length) {
    const noneSaved = view === 'saved' && bookmarks.size === 0;
    $('h3', empty).textContent = noneSaved ? 'Здесь будут ваши закладки' : 'Совпадений нет';
    $('p', empty).textContent = noneSaved ? 'Нажмите на ленту в углу полевого листа.' : 'Попробуйте другую примету или снимите ограничения.';
    $('button', empty).textContent = noneSaved ? 'К полевым листам' : 'Сбросить фильтры';
    $('button', empty).onclick = () => {
      form.reset();
      setView(noneSaved ? 'sheets' : view);
    };
  }
}

function setView(next) {
  view = next;
  $('#practice').hidden = view !== 'practice';
  $('#watch').hidden = view !== 'watch';
  $('#library').hidden = view === 'practice' || view === 'watch';
  if (view !== 'watch') $('#sample').pause();
  all('[data-view]').forEach(b => b.setAttribute('aria-pressed', b.dataset.view === view));
  if (!$('#library').hidden) render();
}

// One map for mouse, touch and keyboard. The letters are real buttons;
// the larger province outlines share their actions, not their tab stops.
const mobileMap = matchMedia('(max-width: 900px)');
const markers = new Map();
function setSide(side) {
  world.dataset.side = side;
  all('[data-side]', $('#continents')).forEach(b => b.setAttribute('aria-pressed', b.dataset.side === side));
  for (const [code, { button }] of markers) button.hidden = mobileMap.matches && code[0] !== side;
}

function describePlace(code) {
  $('#map-hint').textContent = code ? `${code} · ${provinces[code].name} — ${markers.get(code).count}` : 'Выберите провинцию на карте';
}

function addProvince(code, area) {
  const group = $(`optgroup[label="${continents[code[0]]}"]`, place);
  group.append(new Option(`${area.name} · ${code}`, code));
  const svg = $('svg', world);
  const path = document.createElementNS(svg.namespaceURI, 'path');
  path.setAttribute('d', coastlines[code]);
  svg.append(path);
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = code;
  const rect = svg.viewBox.baseVal;
  button.style.left = `${(area.x - rect.x) * 100 / rect.width}%`;
  button.style.top = `${(area.y - rect.y) * 100 / rect.height}%`;
  world.append(button);
  markers.set(code, { button, path, count: 0 });
  function hover(active) {
    for (const el of [button, path]) el.classList.toggle('focus', active);
    describePlace(active ? code : place.value);
  }
  for (const el of [button, path]) {
    el.dataset.code = code;
    el.onpointerenter = e => { if (e.pointerType !== 'touch') hover(true); };
    el.onpointerleave = () => hover(false);
    el.onclick = () => {
      place.value = place.value === code ? '' : code;
      render();
    };
  }
  button.onfocus = () => { if (button.matches(':focus-visible')) hover(true); };
  button.onblur = () => hover(false);
}

function updateMap(pool, tokens) {
  const code = place.value || tokens.find(t => /^[ew]\d{1,2}$/.test(t));
  const sides = new Set(pool.flatMap(s => s.codes.map(id => id[0])));
  if (code) setSide(code[0].toUpperCase());
  else if (sides.size === 1) setSide([...sides][0]);
  for (const [id, marker] of markers) {
    const selected = place.value === id;
    marker.count = pool.filter(s => s.codes.includes(id)).length;
    marker.button.title = `${id} · ${provinces[id].name} · ${marker.count}`;
    marker.button.setAttribute('aria-label', marker.button.title);
    marker.button.setAttribute('aria-pressed', selected);
    marker.button.classList.toggle('muted', !marker.count);
    marker.path.classList.toggle('selected', selected);
  }
  describePlace(place.value);
}

// Keep the current sequence stable if a bookmark is removed while reading.
const viewport = $('.viewport', viewer);
const sheetImage = $('#sheet');
const zoomButton = $('#zoom-sheet');
const saveLink = $('#save-sheet');
// Browsers may give file: URLs distinct origins and ignore download links.
if (location.protocol === 'file:') saveLink.removeAttribute('download');

function zoom(enlarged, x = .5, y = .5) {
  viewport.classList.remove('panning');
  viewport.classList.toggle('enlarged', enlarged);
  zoomButton.title = enlarged ? 'Уместить лист' : 'Увеличить лист';
  zoomButton.setAttribute('aria-label', zoomButton.title);
  zoomButton.replaceChildren(icon(enlarged ? 'fit' : 'zoom'));
  viewport.scrollLeft = enlarged ? viewport.scrollWidth * x - viewport.clientWidth / 2 : 0;
  viewport.scrollTop = enlarged ? viewport.scrollHeight * y - viewport.clientHeight / 2 : 0;
}

const journal = $('#journal');
const readButton = $('#read-sheet');
const toRumour = $('#to-rumour');

function typeset(parent, paragraphs) {
  parent.replaceChildren();
  for (const [title, copy] of paragraphs) {
    const heading = document.createElement('h3');
    const p = document.createElement('p');
    heading.textContent = title;
    p.textContent = copy;
    parent.append(heading, p);
  }
}

function showJournal(sheet) {
  illustrate($('.drawing', journal), sheet);
  $('#taxonomy').textContent = [sheet.subtitle, sheet.taxonomy].filter(Boolean).join(' · ');
  const quote = $('blockquote', journal);
  quote.hidden = !sheet.quote;
  if (sheet.quote) {
    const [line, speaker] = sheet.quote;
    $('p', quote).textContent = `«${line.replace(/\.$/, '')}»${line.endsWith('.') ? '.' : ''}`;
    $('cite', quote).textContent = speaker;
  }
  typeset($('#account'), sheet.notes);
  const details = [...sheet.traits, ['Среда обитания', sheet.habitat]];
  if (sheet.notebook) details.push(['Из тетради провинции', provinceStory(sheet.codes[0], sheet.issue)]);
  typeset($('#traits'), details);
  const rumour = $('#rumour');
  rumour.hidden = !sheet.rumour;
  if (sheet.rumour) {
    $('h3', rumour).textContent = sheet.rumour.title;
    $('cite', rumour).textContent = sheet.rumour.from;
    $('p', rumour).textContent = sheet.rumour.message;
  }
}

function reading(enabled) {
  const sheet = activeSheet;
  viewport.hidden = zoomButton.disabled = enabled;
  journal.hidden = !enabled;
  readButton.setAttribute('aria-expanded', enabled);
  toRumour.hidden = enabled || !sheet.rumour;
  if (!toRumour.hidden) $('span', toRumour).textContent = `Слух: «${sheet.rumour.title}»`;
  const paper = sheet.notebook ? 'Тетрадь' : 'Рисунок';
  readButton.title = !enabled ? 'Читать текст' : sheet.notebook ? 'Показать лист провинции' : 'Показать рисунок';
  $('span', readButton).textContent = enabled ? paper : 'Текст';
  if (enabled) showJournal(sheet);
  else sheetImage.src = sheet.file;
  zoom(false);
  viewer.scrollTop = 0;
}

// For a shared illustration, start with the text of the selected observation.
let preferText = false;
readButton.onclick = () => {
  preferText = journal.hidden;
  reading(preferText);
};
toRumour.onclick = () => {
  reading(true);
  $('#rumour').focus({ preventScroll: true });
  viewer.scrollTop = viewer.scrollHeight;
};

// The exercise opens just the two candidates, without clearing catalogue filters.
function openSequence(sequence, index) {
  openSheets = sequence;
  showSheet(index);
  viewer.showModal();
}

// Follow a trail in either direction without replacing the search sequence.
// The arrows always move relative to the starting record, even in a lesson.
const pairButton = $('#trail-pair');
function showPartner(sheet) {
  const other = partners.get(sheet.key);
  pairButton.hidden = !other;
  if (!other) return;
  const second = sheet.after ? sheet : other;
  illustrate($('.drawing', pairButton), other);
  const side = sheet.after ? 'Первый след' : 'Второй след';
  $('.number', pairButton).textContent = `${side} · ${other.id || other.label}`;
  $('strong', pairButton).textContent = other.name;
  $('#trail-story').textContent = second.trail;
  pairButton.title = `Открыть: ${other.name} · ${provinces[second.codes[0]].name}`;
}

pairButton.onclick = () => {
  showSheet(current, partners.get(activeSheet.key));
  readButton.focus({ preventScroll: true });
};

function showSheet(index, partner) {
  current = (index + openSheets.length) % openSheets.length;
  const s = partner || openSheets[current];
  activeSheet = s;
  showPartner(s);
  const archive = s.issue === 'ref';
  $('#folio-id').textContent = archive ? s.label : `${s.issue} · ${s.label}`;
  $('#prev').disabled = $('#next').disabled = openSheets.length < 2;
  const code = s.codes[0];
  const book = $('#to-notebook');
  book.hidden = !s.id || s.notebook;
  const contents = s.issue === 'VII' ? '10 местных видов' : 'Пять встреч';
  if (!book.hidden) {
    book.href = regionalSheet(code, s.issue);
    $('span', book).textContent = `Тетрадь ${code} · ${contents}`;
  }
  sheetImage.alt = s.notebook ? `${provinces[code].name}. ${contents}. ${s.id} — ${s.name}.` : `${s.label}. ${s.name}. ${s.sign}`;
  saveLink.href = s.file;
  const what = s.notebook ? `тетрадь ${code} (JPG)` : 'JPG';
  saveLink.title = saveLink.hasAttribute('download') ? `Скачать ${what}` : `Открыть ${what} в новой вкладке`;
  saveLink.setAttribute('aria-label', saveLink.title);
  const kind = $('#record-kind');
  kind.hidden = !s.id;
  if (s.id) kind.textContent = `${s.id} · ${s.role} · ${s.cause}`;
  $('#folio-title').textContent = s.name;
  $('.latin', viewer).textContent = `${s.latin} · ${s.size}`;
  setRisk($('.risk', viewer), s, true);
  $('#clue').textContent = s.sign;
  $('#advice').textContent = s.advice;
  $('#locations').replaceChildren(...s.codes.map(id => {
    const b = document.createElement('button');
    b.append(icon('pin'), `${provinces[id].name} · ${s.places[id]}`);
    b.title = 'Показать все записи этой провинции';
    b.onclick = () => {
      viewer.close();
      form.reset();
      place.value = id;
      setView('chart');
      window.scrollTo(0, 0);
    };
    return b;
  }));
  const link = $('#to-watch');
  link.hidden = !s.watch;
  if (s.watch) {
    $('span', link).textContent = `Ночная вахта · ${s.watch.time}`;
    link.onclick = () => { viewer.close(); openWatch(s); };
  }
  updateMark($('.bookmark', viewer), s);
  reading(preferText || s.notebook);
}

// Touch screens use native scrolling. Desktop readers can also drag the engraving.
let dragStart = null;
sheetImage.onpointerdown = e => {
  if (e.pointerType !== 'mouse' || !viewport.classList.contains('enlarged') || e.button !== 0) return;
  dragStart = { x: e.clientX, y: e.clientY, left: viewport.scrollLeft, top: viewport.scrollTop };
  sheetImage.setPointerCapture(e.pointerId);
};
sheetImage.onpointermove = e => {
  if (!dragStart) return;
  const dx = dragStart.x - e.clientX;
  const dy = dragStart.y - e.clientY;
  if (Math.hypot(dx, dy) < 5) return;
  viewport.classList.add('panning');
  viewport.scrollTo(dragStart.left + dx, dragStart.top + dy);
};
sheetImage.onlostpointercapture = () => { dragStart = null; };
sheetImage.onclick = event => {
  if (viewport.classList.contains('panning')) {
    viewport.classList.remove('panning');
    return;
  }
  // Account for the letterbox around a wide sheet in small landscape windows.
  const h = sheetImage.height;
  const w = h * 1.5;
  zoom(!viewport.classList.contains('enlarged'), .5 + (event.offsetX - sheetImage.width / 2) / w, event.offsetY / h);
};
zoomButton.onclick = () => zoom(!viewport.classList.contains('enlarged'));
$('#prev').onclick = () => showSheet(current - 1);
$('#next').onclick = () => showSheet(current + 1);
$('#close-viewer').onclick = () => viewer.close();
$('.bookmark', viewer).onclick = () => toggleMark(activeSheet);
viewer.onclick = e => { if (e.target === viewer) viewer.close(); };
viewer.onclose = () => { if (view === 'saved') render(); };

const editions = $('#editions');
document.addEventListener('click', e => {
  if (!editions.contains(e.target) || e.target.closest('a')) editions.open = false;
});
document.addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (viewer.open) {
    if (viewport.classList.contains('enlarged') || openSheets.length < 2) return;
    if (e.key === 'ArrowRight') showSheet(current + 1);
    if (e.key === 'ArrowLeft') showSheet(current - 1);
  } else if (e.key === 'Escape') editions.open = false;
  else if (e.key === '/' && document.activeElement !== query) {
    e.preventDefault();
    if ($('#library').hidden) setView('sheets');
    query.focus();
  }
});

for (const continent of Object.values(continents)) {
  const group = document.createElement('optgroup');
  group.label = continent;
  place.append(group);
}
for (const [id, region] of Object.entries(provinces)) addProvince(id, region);
setSide(world.dataset.side);
mobileMap.onchange = () => setSide(world.dataset.side);
all('[data-side]', $('#continents')).forEach(button => {
  button.onclick = () => {
    if (place.value && place.value[0] !== button.dataset.side) place.value = '';
    render();
    setSide(button.dataset.side);
  };
});
all('[data-view]').forEach(b => { b.onclick = () => setView(b.dataset.view); });
all('[data-format]').forEach(b => {
  b.onclick = () => {
    records.className = b.dataset.format;
    all('[data-format]').forEach(other => other.setAttribute('aria-pressed', b === other));
  };
});
$('#clear').onclick = () => { form.reset(); render(); query.focus(); };
$('#to-records').onclick = () => {
  records.scrollIntoView();
  $('.entry', records)?.focus({ preventScroll: true });
};
for (const button of trailButtons) {
  button.onclick = () => {
    const { volume, cause: filter } = button.dataset;
    if (volume) {
      edition.value = edition.value === volume ? '' : volume;
      cause = '';
    } else {
      // Only the two provincial volumes distinguish fusion from spores.
      if (!['VI', 'VII'].includes(edition.value)) edition.value = '';
      cause = cause === filter ? '' : filter;
    }
    render();
  };
}
form.onreset = () => { cause = ''; };
form.oninput = e => {
  if (e.target === edition) cause = '';
  render();
};
order.onchange = render;
form.onsubmit = e => { e.preventDefault(); query.blur(); };

function openSection() {
  const section = location.hash.slice(1);
  const record = byKey.get(section);
  if (record?.id) {
    place.value = record.codes[0];
    setView('sheets');
    openSequence(matches, matches.indexOf(record));
  } else if (markers.has(section)) {
    place.value = section;
    setView('chart');
  } else {
    if (issues.includes(section)) edition.value = section;
    setView(section === 'practice' ? 'practice' : ['watch', 'fox-case'].includes(section) ? 'watch' : 'sheets');
  }
}

updateTotal();
openSection();
window.addEventListener('hashchange', () => {
  viewer.close();
  form.reset();
  openSection();
  if (location.hash === '#fox-case') $('#to-fox').click();
});
