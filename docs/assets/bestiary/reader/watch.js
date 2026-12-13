/* global $, all, icon, sheets, illustrate, setRisk, setView, openSequence */
'use strict';

// These are ten independent field notes, not a train timetable. Keep the order
// fixed even if the user filters or reorders the library while looking at a plate.
const nightSheets = sheets.filter(sheet => sheet.watch);
const hours = $('#hours');
const nights = all('#nights button');
const phases = all('#resonance > div');
const sample = $('#sample');
const listen = $('#listen');
const foxIndex = nightSheets.findIndex(sheet => sheet.number === '50');
let watchIndex = nightSheets.findIndex(sheet => sheet.watch.time === '23:00');
let tide = false;

// AHoeWorldClock: 23:00–03:00 straddles midnight. The tide lasts until
// 06:00 on the following day. Local exceptions are noted beside the animal.
function phaseAt({ time }) {
  const hour = Number(time.slice(0, 2));
  return Number(hour >= 23 || hour < 3) + Number(tide);
}

// The print key and this view use the same 96 amplitude samples per clip.
// No download, permission or running audio context is needed to read a trace.
function drawSignal({ sound, bars }) {
  const trace = bars.map((height, i) => {
    const y = Math.max(1, Math.round(height / 4));
    return `M${i * 4 + 2} ${26 - y}v${2 * y}`;
  });
  $('#amplitude').setAttribute('d', trace.join(''));
  $('#sound-name').textContent = sound;
  $('#sound-error').hidden = true;
  showPlayback(false);
}

let frame;
function progressLine() {
  const duration = Number.isFinite(sample.duration) ? sample.duration : 3.2;
  const remaining = Math.max(0, 1 - sample.currentTime / duration);
  $('#heard').style.clipPath = `inset(0 ${remaining * 100}% 0 0)`;
  if (!sample.paused) frame = requestAnimationFrame(progressLine);
}

function showPlayback(active) {
  cancelAnimationFrame(frame);
  $('.disc', listen).replaceChildren(icon(active ? 'stop' : 'play'));
  listen.setAttribute('aria-pressed', active);
  listen.title = active ? 'Остановить звук' : 'Слушать примету';
  listen.setAttribute('aria-label', `${listen.title}: ${$('#sound-name').textContent}`);
  if (active) progressLine();
  else $('#heard').style.clipPath = 'inset(0 100% 0 0)';
}

listen.onclick = async () => {
  if (!sample.paused) {
    sample.pause();
    return;
  }
  const sheet = nightSheets[watchIndex];
  const src = `reader/sounds/${sheet.number}.mp3`;
  $('#sound-error').hidden = true;
  if (sample.getAttribute('src') !== src || sample.error) sample.src = src;
  else sample.currentTime = 0;
  try {
    await sample.play();
  } catch (error) {
    // A change of hour may cancel play() while the file is still loading.
    if (error.name !== 'AbortError' && sheet === nightSheets[watchIndex]) {
      showPlayback(false);
      $('#sound-error').hidden = false;
    }
  }
};
sample.onplay = sample.onpause = () => showPlayback(!sample.paused);
document.addEventListener('visibilitychange', () => { if (document.hidden) sample.pause(); });
window.addEventListener('pagehide', () => sample.pause());

const hourButtons = nightSheets.map((sheet, i) => {
  const button = $('#watch-hour').content.firstElementChild.cloneNode(true);
  const clock = $('time', button);
  clock.dateTime = clock.textContent = sheet.watch.time;
  button.onclick = () => chooseHour(i);
  return button;
});
hours.append(...hourButtons);

function chooseHour(index) {
  sample.pause();
  watchIndex = index;
  const sheet = nightSheets[index];
  const place = sheet.codes[0];
  const plate = $('#watch-sheet');
  // The clock is global. The chapels protect Valt even on the night of the tide.
  const local = sheet.watch.sheltered ? 0 : phaseAt(sheet.watch);
  $('#fox-case').hidden = index !== foxIndex;
  $('#to-fox').hidden = index === foxIndex;
  hourButtons.forEach((button, i) => {
    button.setAttribute('aria-pressed', i === index);
    button.tabIndex = i === index ? 0 : -1;
  });
  $('.number', plate).textContent = sheet.label;
  $('em', plate).textContent = sheet.latin;
  setRisk($('.risk', plate), sheet, true);
  illustrate($('.drawing', plate), sheet);
  plate.setAttribute('aria-label', `Открыть лист ${sheet.number} · ${sheet.name}`);
  $('#watch-place').textContent = `${place} · ${sheet.places[place]}`;
  $('#watch-name').textContent = sheet.name;
  $('#watch-sign').textContent = sheet.sign;
  drawSignal(sheet.watch);
  phases.forEach((row, i) => {
    $('dd', row).textContent = sheet.watch.states[i];
    row.setAttribute('aria-current', i === local);
  });
}

function chooseNight(isTide) {
  tide = isTide;
  hours.classList.toggle('mill-tide', tide);
  nights.forEach((button, i) => button.setAttribute('aria-pressed', Boolean(i) === tide));
  hourButtons.forEach((button, i) => {
    const { name, watch } = nightSheets[i];
    const state = $('dt', phases[phaseAt(watch)]).textContent;
    $('span', button).textContent = state;
    button.title = `${watch.time} · ${name}`;
    const exception = watch.sheltered && tide ? ', в Валте Покой' : '';
    button.setAttribute('aria-label', `${watch.time} · ${state}${exception} · ${name}`);
  });
  $('#sky-note').textContent = tide
    ? 'Прилив с 18:00 одиннадцатого дня до 06:00. С 23:00 до 03:00 — Явь.'
    : 'От заката до рассвета — 50 минут. С 23:00 до 03:00 — Тревога.';
  chooseHour(watchIndex);
}

hours.onkeydown = event => {
  if (event.altKey || event.ctrlKey || event.metaKey) return;
  const last = nightSheets.length - 1;
  const keys = { ArrowLeft: watchIndex - 1, ArrowRight: watchIndex + 1, Home: 0, End: last };
  if (matchMedia('(max-width: 760px)').matches) {
    keys.ArrowDown = watchIndex + 5;
    keys.ArrowUp = watchIndex - 5;
  }
  if (!Object.hasOwn(keys, event.key)) return;
  event.preventDefault();
  const n = nightSheets.length;
  chooseHour((keys[event.key] + n) % n);
  hourButtons[watchIndex].focus();
};

function openWatch(sheet) {
  setView('watch');
  chooseHour(nightSheets.indexOf(sheet));
  hourButtons[watchIndex].focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

$('#watch-sheet').onclick = () => {
  sample.pause();
  openSequence(nightSheets, watchIndex);
};
nights.forEach((button, i) => { button.onclick = () => chooseNight(i === 1); });

// «Без билета». Waiting is a choice, not a timer. A correct guess before
// seeing the second portrait is still only a guess. Revisit without losing it.
const foxChoices = $('#fox-choices');
const waitFox = $('#wait-fox');
const replayFox = $('#fox-replay');
const foxReport = $('#fox-report');
const [tailOnly, secondFox] = all('.fox-studies figure:last-child img');

function foxStep(revealed, solved, message) {
  tailOnly.hidden = waitFox.hidden = revealed;
  secondFox.hidden = !revealed;
  foxChoices.hidden = solved;
  replayFox.hidden = !solved;
  $('.fox-studies').classList.toggle('portraits', revealed);
  $('.fox-studies').classList.toggle('confirmed', solved);
  foxReport.textContent = message;
  // The two actions that disappear must leave keyboard focus in the case.
  if (solved) foxReport.focus({ preventScroll: true });
  else if (!message) $('#fox-title').focus({ preventScroll: true });
  else if (revealed) $('#one-fox').focus({ preventScroll: true });
  $(message ? '.fox-response' : '#fox-case').scrollIntoView({ block: 'nearest' });
}

function reportFox(two) {
  if (secondFox.hidden) {
    foxStep(false, false, 'По хвосту не узнать. Два таких кольца есть у каждой путевой лисицы.');
  } else if (two) {
    foxStep(true, true, 'Две лисицы. У той, что бежала до моста, оба уха целы. У местной на ухе выемка. Проводница подписала оба рисунка: «У каждой свой луг».');
  } else {
    foxStep(true, false, 'Посмотрите на края ушей. У лисицы на рисунке проводницы оба целы.');
  }
}

$('#one-fox').onclick = () => reportFox(false);
$('#two-foxes').onclick = () => reportFox(true);
waitFox.onclick = () => foxStep(true, false, 'Лисица обернулась. Теперь с перрона видны оба уха.');
replayFox.onclick = () => foxStep(false, false, '');
$('#to-fox').onclick = () => {
  chooseHour(foxIndex);
  $('#fox-title').focus({ preventScroll: true });
  $('#fox-case').scrollIntoView({ block: 'center' });
};

if (location.hash === '#fox-case') watchIndex = foxIndex;
chooseNight(false);
