/* global $, sheets, icon, illustrate, setRisk, openSequence */
'use strict';

// Each visit supplies one of the two observations. Returning to the same places
// shows the other five, independently of the order of the answer buttons.
const stations = [
  {
    site: 'E10 · Глотка', sign: 'Красная бахрома',
    pair: [
      {
        number: '31', decision: 'Отметить чистый приток',
        sighting: 'Ручей уходит в воронку. Две красные кисти плывут ему навстречу. На белом камне одна за другой проступают мокрые звёздочки.',
        reason: 'Звёздочки оставили растопыренные пальцы. Кисти на шее плывут вместе со зверьком, а бахрома жилососа держится на месте.',
      },
      {
        number: '32', decision: 'Сверить пульс на развилке',
        sighting: 'Струя ушла в сторону, а красная бахрома всё ещё качается на чёрном корне. На соседней ветви свет пробежал дважды. Здесь — один раз.',
        reason: 'Под присоской пропал один удар Жилы. Протей ушёл бы за свежей струёй, не нарушив такта.',
      },
    ],
  },
  {
    site: 'W06 · Западный мыс', sign: 'Две бороздки',
    pair: [
      {
        number: '33', decision: 'Оставить просвет под аркой',
        sighting: 'Вода в развалинах подёрнулась рябью. Две бороздки дошли до арки и пропали. Отлив обнажил плиты: зелень на них цела. Тень уже за второй аркой.',
        reason: 'Коготки задели только воду. От тяжёлого кувшина на дне остался бы двойной след в водорослях.',
      },
      {
        number: '34', decision: 'Уступить ступень у воды',
        sighting: 'Вода из-под арки ушла, а две бороздки всё ещё видны. Зелень содрана до камня. На повороте рыжий черепок с половиной зелёного зубца.',
        reason: 'Сколотый край кувшина чертит камень на каждом повороте. След ушана исчез бы вместе с рябью.',
      },
    ],
  },
  {
    site: 'E09 · Мглицкий Мост', sign: 'Узел у сваи',
    pair: [
      {
        number: '35', decision: 'Отметить занятую сваю',
        sighting: 'От борта баржи к настилу дошла волна. Белые нити под водой разметало в разные стороны. Узел так и остался у медного кольца.',
        reason: 'Нити обвили кольцо. Чем сильнее тянет течение, тем туже петля. Узел на усе сома уходит вместе с рыбой.',
      },
      {
        number: '36', decision: 'Уйти с нижних мостков',
        sighting: 'Под мостом тянется светлый шнур. Узел обогнул сваю против течения. Ещё один показался из тени. На воде между ними поднимается муть.',
        reason: 'Два утолщения на усах сходятся перед разворотом рыбы. У перловицы течение треплет прядь, но сам узел не сдвигается.',
      },
    ],
  },
  {
    site: 'W01 · Стужень', sign: 'Пузыри во льду',
    pair: [
      {
        number: '37', decision: 'Оставить лунку свободной',
        sighting: 'В просвете под пирсом лопнул пузырь. Не успел круг дойти до кромки льда, как ровно в его центре возник второй. По краю лунки короткие дуги.',
        reason: 'Зверь дышит в одном месте и подрезает кромку когтями. Перед пилорылом круги вытянулись бы в дорожку.',
      },
      {
        number: '38', decision: 'Вывести людей с пирса',
        sighting: 'Дорожка пузырей от пирса тянется к морю. Над цепочкой торчат белые щепки, то справа, то слева. Подо льдом разом повернула сеть белых полос.',
        reason: 'Зубцы снизу крошат припай. Движутся и пузыри, и белые пятна на спине. У нерпы все круги расходятся из одной лунки.',
      },
    ],
  },
  {
    site: 'E05 · Китовая Губа', sign: 'Огни под маяком',
    pair: [
      {
        number: '39', decision: 'Освободить прибойную полку',
        sighting: 'Маяк горит ровно. Два огня у подножия утёса сближаются. В провале между волнами видны две нити бус. Крайние бусины уже погасли.',
        reason: 'Точки на щупальцах гаснут от кончиков к голове. На спине жилокита двигались бы целые кольца света.',
      },
      {
        number: '40', decision: 'Задержать лодки за молом',
        sighting: 'Дважды над водой вставали фонтаны. Теперь под маяком в один такт качаются кольца света. У одного ободок разомкнут. Из выемки на хвосте стекает струйка.',
        reason: 'Скол на латунной чаше и полукруглая выемка на хвосте выдают старую самку жилокита. Огни на щупальцах кальмара сошлись бы в одной точке.',
      },
    ],
  },
];

const fieldSheets = new Map(sheets.filter(s => s.issue === 'IV').map(s => [s.number, s]));
const logbook = [];
const variants = stations.map(() => Math.random() < .5 ? 0 : 1);

function progress(turn) {
  const total = stations.length;
  $('#progress').textContent = turn === total ? 'Полевой журнал' : `Встреча ${turn + 1} из ${total}`;
  const ticks = $('#ticks');
  ticks.replaceChildren();
  stations.forEach((_, i) => {
    const mark = document.createElement('span');
    if (i < logbook.length) {
      const right = logbook[i].correct;
      mark.className = right ? 'right-answer' : 'wrong-answer';
      mark.append(icon(right ? 'tick' : 'close'));
    } else if (i === turn) mark.setAttribute('aria-current', 'step');
    if (i) ticks.append(document.createElement('i'));
    ticks.append(mark);
  });
}

function verdict(node, { correct }) {
  node.dataset.correct = correct;
  node.replaceChildren(icon(correct ? 'tick' : 'close'), correct ? 'Верно' : 'Ошибка');
}

function compare(stop) {
  const pair = stop.station.pair.map(candidate => fieldSheets.get(candidate.number));
  openSequence(pair, pair.indexOf(stop.sheet));
}

function identify(turn, choice) {
  if (turn !== logbook.length) return;
  const station = stations[turn];
  const answer = station.pair[variants[turn]];
  const sheet = fieldSheets.get(answer.number);
  const stop = { station, sheet, reason: answer.reason, correct: choice === answer, choice: fieldSheets.get(choice.number).name };
  logbook.push(stop);
  progress(turn);
  $('#identify').hidden = true;
  $('#finding').hidden = false;
  verdict($('#verdict'), stop);
  if (!stop.correct) $('#verdict').append('. Верный ответ:');
  $('#identity').textContent = sheet.name;
  setRisk($('#specimen .risk'), sheet, true);
  illustrate($('#detail'), sheet);
  $('#explanation').textContent = stop.reason;
  $('#action').textContent = sheet.advice;
  $('#compare span').textContent = `Сравнить листы ${station.pair.map(s => s.number).join(' и ')}`;
  $('#compare').onclick = () => compare(stop);
  $('#continue span').textContent = logbook.length === stations.length ? 'К итогам' : 'Дальше';
  $('#identity').focus({ preventScroll: true });
  $('#finding').scrollIntoView({ block: 'nearest' });
}

function visit(turn, focus = true) {
  const station = stations[turn];
  progress(turn);
  $('#spread').hidden = $('#identify').hidden = false;
  $('#finding').hidden = $('#results').hidden = true;
  $('#site').textContent = station.site;
  $('#sign').textContent = station.sign;
  $('#sighting').textContent = station.pair[variants[turn]].sighting;
  $('#scenery').style.backgroundPositionY = `${turn * 25}%`;
  const options = [...station.pair];
  if (Math.random() < .5) options.reverse();
  $('#choices').replaceChildren(...options.map(choice => {
    const sheet = fieldSheets.get(choice.number);
    const button = $('#candidate').content.firstElementChild.cloneNode(true);
    illustrate($('.drawing', button), sheet);
    $('strong', button).textContent = sheet.name;
    $('.decision', button).textContent = choice.decision;
    button.onclick = () => identify(turn, choice);
    return button;
  }));
  if (focus) $('#sign').focus({ preventScroll: true });
}

function finish() {
  progress(stations.length);
  $('#spread').hidden = true;
  $('#results').hidden = false;
  const score = logbook.filter(stop => stop.correct).length;
  $('#score').textContent = `Верных ответов: ${score} из ${stations.length}`;
  $('#logbook').replaceChildren(...logbook.map(stop => {
    const row = $('#outcome').content.firstElementChild.cloneNode(true);
    illustrate($('.drawing', row), stop.sheet);
    $('.location', row).textContent = stop.station.site;
    $('strong', row).textContent = stop.sheet.name;
    $('.reason', row).textContent = stop.reason;
    verdict($('.verdict', row), stop);
    if (!stop.correct) {
      const correction = document.createElement('em');
      correction.textContent = `Ваш ответ: ${stop.choice}`;
      $('.reason', row).append(correction);
    }
    row.title = 'Открыть оба полевых листа';
    row.onclick = () => compare(stop);
    return row;
  }));
  $('#score').focus({ preventScroll: true });
}

$('#continue').onclick = () => {
  if (logbook.length === stations.length) finish();
  else visit(logbook.length);
  window.scrollTo(0, 0);
};
$('#return-trip').onclick = () => {
  logbook.length = 0;
  for (let i = 0; i < variants.length; i++) variants[i] = 1 - variants[i];
  visit(0);
  window.scrollTo(0, 0);
};
visit(0, false);
