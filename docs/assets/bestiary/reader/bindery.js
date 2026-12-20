/* global $, all, bindingBooks, bindingEnd, bindingPages, captions, byKey, provinces, icon, illustrate, viewer, openSequence, setView, address */
'use strict';

// X · The printed letters and numbers stay with the cards, even on a replay.
// A single saved observation key is enough to reconstruct both ends of a stitch.
const bindery = (() => {
  const letters = 'АБВГД';
  const books = Object.keys(bindingBooks).map((code, index) => ({
    code, index, region: provinces[code].name, pages: bindingPages.filter(p => p.code === code),
    message: bindingBooks[code].message, author: bindingBooks[code].author,
  }));
  const pages = new Map(bindingPages.map(p => [p.id, p]));
  const byCode = new Map(books.map(b => [b.code, b]));
  const bySpecies = new Map([...captions].map(([key, card]) => [byKey.get(key).latin, card]));
  const board = $('#bind-board');
  const threads = $('#bind-threads');
  const picker = $('#bind-picker');
  const clues = $('#bind-clues');
  const shelf = $('#bind-shelf');
  const switcher = $('#bind-switch');
  const warning = $('#bind-storage');
  const storage = 'okovye.bestiary.bindery.v1';
  let page = bindingPages[0];
  let marks = new Set();
  let replay = null;
  let pieces = [];
  let selected = null;

  const count = p => p.cards.filter(c => marks.has(c.key)).length;
  const complete = p => count(p) === p.cards.length;
  const bound = b => b.pages.every(complete);
  const joined = card => (replay || marks).has(card.key);
  const name = b => `${b.code} · ${b.region}`;
  const firstOpen = b => b.pages.find(p => !complete(p)) || b.pages[0];
  const stamp = card => `${letters[page.cards.indexOf(card)]} — ${card.number}`;

  function restore() {
    const data = JSON.parse(localStorage.getItem(storage));
    const keys = Array.isArray(data?.paired) ? data.paired : [];
    marks = new Set(keys.filter(key => captions.has(key)));
    return pages.get(data?.last);
  }

  try { page = restore() || page; } catch { /* Start with the pine trees. */ }

  function save() {
    try {
      localStorage.setItem(storage, JSON.stringify({ last: page.id, paired: [...marks] }));
      warning.hidden = true;
    } catch {
      warning.hidden = false;
    }
  }

  for (const p of bindingPages) picker.append(new Option('', p.id));

  function totals() {
    $('#bind-total').textContent = `${marks.size} / ${captions.size}`;
    $('#bind-books').textContent = `${books.filter(bound).length} / ${books.length}`;
    bindingPages.forEach((p, i) => {
      picker.options[i].text = `${name(byCode.get(p.code))} · ${p.title} · ${count(p)}/5`;
    });
  }

  // Offer the other half of this notebook first, even when starting on page 2.
  function nextGame() {
    const other = byCode.get(page.code).pages.find(p => !complete(p));
    if (other) return other;
    const start = bindingPages.indexOf(page) + 1;
    return bindingPages.slice(start).concat(bindingPages.slice(0, start)).find(p => !complete(p));
  }

  // The wide table has two rows; on a phone they become columns. Line ends
  // follow the actual buttons, including after font loading or changing clues.
  function sew() {
    if (!board.offsetWidth || !pieces.length) return;
    const vertical = pieces[0].button.offsetTop !== pieces[5].button.offsetTop;
    const path = (a, b) => {
      const x = a.offsetLeft + a.offsetWidth;
      const y = a.offsetTop + a.offsetHeight;
      const u = b.offsetLeft, v = b.offsetTop;
      const ax = x - a.offsetWidth / 2, ay = y - a.offsetHeight / 2;
      const bx = u + b.offsetWidth / 2, by = v + b.offsetHeight / 2;
      const dx = (u - x) * .64, dy = (v - y) * .64;
      return vertical ? `M${ax} ${y} C${ax} ${y + dy} ${bx} ${v - dy} ${bx} ${v}` :
        `M${x} ${ay} C${x + dx} ${ay} ${u - dx} ${by} ${u} ${by}`;
    };
    threads.replaceChildren();
    for (const { card, button, figure } of pieces) {
      if (!figure || !joined(card)) continue;
      const slip = pieces.find(piece => !piece.figure && piece.card === card);
      const line = document.createElementNS(threads.namespaceURI, 'path');
      line.setAttribute('d', path(button, slip.button));
      line.setAttribute('stroke', `var(--thread-${card.number})`);
      threads.append(line);
    }
  }
  new ResizeObserver(sew).observe(board);

  function piece(card, figure, index) {
    const template = $(figure ? '#bind-figure' : '#bind-slip');
    const button = template.content.firstElementChild.cloneNode(true);
    const label = figure ? letters[index] : card.number;
    const sheet = byKey.get(card.key);
    button.dataset.set = `X-${page.id}`;
    button.style.setProperty('--row', index + 1);
    $('.bind-corner b', button).textContent = label;
    if (figure) {
      illustrate($('.drawing', button), sheet);
      $('strong', button).textContent = sheet.name;
      $('em', button).textContent = card.tag;
    } else $('.bind-quote', button).textContent = card.note;
    const item = { button, card, figure, label, sheet };
    button.onclick = () => pick(item);
    return item;
  }

  function labelPiece(item, miss) {
    const { button, card, figure, sheet, label } = item;
    const paired = joined(card);
    button.classList.toggle('miss', item === miss);
    button.classList.toggle('joined', paired);
    const mark = $('.bind-corner span', button);
    const caption = figure ? `Рисунок ${label}. ${sheet.name}${clues.checked ? '. ' + card.tag : ''}` :
      `Записка ${label}. ${card.note}`;
    if (paired) {
      button.style.setProperty('--thread', `var(--thread-${card.number})`);
      mark.replaceChildren(icon('tick'), figure ? card.number : letters[page.cards.indexOf(card)]);
      button.removeAttribute('aria-pressed');
      button.setAttribute('aria-haspopup', 'dialog');
      button.title = `${stamp(card)} · Открыть в атласе: ${sheet.name}`;
      button.setAttribute('aria-label', `${caption}. ${button.title}`);
    } else {
      mark.replaceChildren();
      button.removeAttribute('aria-haspopup');
      button.removeAttribute('title');
      button.setAttribute('aria-pressed', item === selected);
      button.setAttribute('aria-label', caption);
    }
  }

  function guide(text, miss) {
    const done = page.cards.filter(joined).length;
    const status = $('#bind-feedback');
    status.classList.toggle('mistake', Boolean(miss));
    status.textContent = text || (done === 5 ? 'Все пять подписей на месте. Выберите пару, чтобы рассмотреть зверя.' :
      'Сквозняк перепутал подписи. Нажмите на рисунок и записку в любом порядке.');
    $('#bind-count').textContent = `${done} / 5`;
    $('#bind-undo').hidden = !selected;
    for (const item of pieces) labelPiece(item, miss);
  }

  function finish() {
    const done = page.cards.every(joined);
    $('#bind-finish').hidden = !done;
    if (!done) return;
    const book = byCode.get(page.code);
    const next = nextGame();
    $('#bind-result').textContent = bound(book) ? `На корешке «${book.message[0]}» · ${book.region}` : 'Одна страница готова';
    $('#bind-message').textContent = bound(book) ? book.message :
      'Соберите ещё пять пар в этом крае. На полях тетради кто-то оставил пометку.';
    $('#bind-author').textContent = bound(book) ? book.author : '';
    $('#bind-continue span').textContent = !next ? 'Открыть форзац' :
      next.code === page.code ? `К игре «${next.title}»` : `В тетрадь ${next.code}`;
  }

  function pick(item) {
    const { card, figure, sheet, label } = item;
    if (joined(card)) {
      openSequence(page.cards.map(c => byKey.get(c.key)), page.cards.indexOf(card));
      return;
    }
    if (item === selected) {
      selected = null;
      guide();
    } else if (!selected || selected.figure === figure) {
      selected = item;
      guide(figure ? `${label} · ${sheet.name}. Какая записка подходит к рисунку?` :
        `Записка ${label}. Найдите рисунок по словам очевидца.`);
    } else if (selected.card !== card) {
      const animal = figure ? item : selected;
      const note = figure ? selected : item;
      guide(`${animal.label} и ${note.label} не сходятся. ${animal.sheet.name}: ${animal.sheet.sign}`, item);
    } else {
      selected = null;
      if (replay) replay.add(card.key);
      else {
        marks.add(card.key);
        save();
      }
      totals();
      guide(`${stamp(card)} · ${sheet.name}. ${sheet.sign}`);
      sew();
      finish();
      if (!$('#bind-finish').hidden) {
        $('#bind-result').focus({ preventScroll: true });
        $('#bind-finish').scrollIntoView({ block: 'nearest' });
      }
    }
  }

  function deal(again = false) {
    selected = null;
    replay = again ? new Set() : null;
    const notes = [...page.cards].sort((a, b) => a.number - b.number);
    if (again) {
      // Shuffle the physical slips, not their labels or the saved solution.
      const previous = pieces.filter(p => !p.figure);
      for (let i = notes.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [notes[i], notes[j]] = [notes[j], notes[i]];
      }
      if (notes.every((note, i) => note === previous[i].card)) notes.push(notes.shift());
    }
    pieces = page.cards.map((c, i) => piece(c, true, i)).concat(notes.map((c, i) => piece(c, false, i)));
    board.replaceChildren(threads, ...pieces.map(p => p.button));
    guide(again ? 'Записки перемешаны. Прежние отметки останутся на корешке.' : '');
    sew();
    finish();
  }

  $('#bind-undo').onclick = () => {
    selected.button.focus({ preventScroll: true });
    selected = null;
    guide();
  };
  clues.onchange = () => {
    for (const item of pieces) labelPiece(item);
  };
  board.onkeydown = event => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) return;
    if (event.key === 'Escape' && selected) $('#bind-undo').click();
    const key = event.key.toUpperCase();
    const item = pieces.find(p => String(p.label) === key);
    if (item) {
      event.preventDefault();
      item.button.focus();
      pick(item);
    }
  };

  function spine(book) {
    const done = bound(book);
    const total = book.pages.reduce((sum, p) => sum + count(p), 0);
    const button = document.createElement('button');
    const letter = document.createElement('b');
    letter.textContent = done ? book.message[0] : '·';
    const progress = document.createElement('small');
    progress.textContent = `${total}/10`;
    button.append(book.code, letter, progress);
    button.classList.toggle('bound', done);
    button.title = `${name(book)} · ${total} из 10${done ? ' · ' + book.message[0] : ''}`;
    button.setAttribute('aria-label', button.title);
    button.onclick = () => show(book.code);
    return button;
  }

  function row(book) {
    const line = $('#bind-row').content.firstElementChild.cloneNode(true);
    $('.bind-name span', line).textContent = book.code;
    $('h3', line).textContent = book.region;
    all('button', line).forEach((button, i) => {
      const p = book.pages[i];
      $('span', button).textContent = p.title;
      $('b', button).textContent = `${count(p)}/5`;
      if (complete(p)) $('b', button).prepend(icon('tick'));
      if (p === page) button.setAttribute('aria-current', 'page');
      button.onclick = () => show(p.id);
    });
    const note = $('.bind-pencil', line);
    note.hidden = !bound(book);
    if (!note.hidden) {
      $('p', note).textContent = book.message;
      $('span', note).textContent = book.author;
    }
    return line;
  }

  function fillShelf() {
    // The gaps on the shelf give the lengths of the three missing words.
    const words = [books.slice(0, 5), books.slice(5, 13), books.slice(13)];
    $('#bind-spines').replaceChildren(...words.map(group => {
      const stack = document.createElement('div');
      stack.append(...group.map(spine));
      return stack;
    }));
    $('#bind-index').replaceChildren(...books.map(row));
    $('#bind-reset').hidden = !marks.size;
    $('#bind-confirm').hidden = true;
    const end = $('#bind-end');
    end.hidden = !books.every(bound);
    if (!end.hidden) {
      $('h3', end).textContent = words.map(group => group.map(b => b.message[0]).join('')).join(' ');
      $('div', end).replaceChildren(...bindingEnd.map(text => {
        const line = document.createElement('p');
        line.textContent = text;
        return line;
      }));
    }
  }

  function openShelf(end = false) {
    $('#bind-game').hidden = true;
    shelf.hidden = false;
    switcher.setAttribute('aria-expanded', true);
    $('span', switcher).textContent = 'К игре';
    fillShelf();
    $(end ? '#bind-end h3' : '#bind-heading').focus({ preventScroll: true });
    window.scrollTo(0, 0);
    if (end) $('#bind-end').scrollIntoView({ block: 'nearest' });
  }

  function show(id, focus = true) {
    if (byCode.has(id)) page = firstOpen(byCode.get(id));
    else page = pages.get(id) || page;
    address(`#X-${page.id}`);
    save();
    totals();
    shelf.hidden = true;
    $('#bind-game').hidden = false;
    switcher.setAttribute('aria-expanded', false);
    $('span', switcher).textContent = 'Корешки';
    const book = byCode.get(page.code);
    const number = bindingPages.indexOf(page) + 4;
    picker.value = page.id;
    $('#bind-region').textContent = `${name(book)} · ${book.pages.indexOf(page) + 1} из 2`;
    $('#bind-subject').textContent = page.title;
    $('#bind-paper').href = `okovye-field-atlas-10.pdf#page=${number}`;
    $('#bind-paper span').textContent = `В книге · с. ${number}`;
    $('#bind-cut').textContent = `X-${page.id} · Разрежьте по пунктиру или впишите номера записок. Ключ в выпуске X, с. ${book.index + 46}.`;
    deal();
    if (focus) {
      $('#bind-subject').focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
  }

  $('#bind-start').onclick = () => setView('bindery');
  picker.onchange = () => show(picker.value, false);
  $('#bind-prev').onclick = () => show(bindingPages.at(bindingPages.indexOf(page) - 1).id, false);
  $('#bind-next').onclick = () => show(bindingPages[(bindingPages.indexOf(page) + 1) % bindingPages.length].id, false);
  $('#bind-print').onclick = () => window.print();
  $('#bind-again').onclick = () => {
    deal(true);
    $('#bind-subject').focus({ preventScroll: true });
    window.scrollTo(0, 0);
  };
  $('#bind-continue').onclick = () => {
    const next = nextGame();
    if (next) show(next.id);
    else openShelf(true);
  };
  switcher.onclick = () => shelf.hidden ? openShelf() : show(page.id);
  $('#bind-return').onclick = () => show(page.id);
  $('#bind-reset').onclick = () => {
    $('#bind-reset').hidden = true;
    $('#bind-confirm').hidden = false;
    $('#bind-cancel').focus();
  };
  $('#bind-cancel').onclick = () => {
    $('#bind-confirm').hidden = true;
    $('#bind-reset').hidden = false;
    $('#bind-reset').focus();
  };
  $('#bind-clear').onclick = () => {
    marks.clear();
    show(bindingPages[0].id);
  };

  // A second tab may finish a page or clear the shelf. Don't change the
  // current page, spoil a replay or drop an unrelated half-picked pair.
  window.addEventListener('storage', event => {
    if ((event.key !== storage && event.key !== null) || !warning.hidden) return;
    const before = marks;
    try { restore(); } catch { return; }
    if ($('#bindery').hidden || (before.size === marks.size && [...before].every(key => marks.has(key)))) return;
    totals();
    if (!shelf.hidden) fillShelf();
    else if (replay && !complete(page)) deal();
    else {
      if (selected && joined(selected.card)) selected = null;
      guide(selected ? $('#bind-feedback').textContent : '');
      sew();
      finish();
    }
  });

  // Alternate portraits 20 and 40 lead to the same species' games without
  // counting as additional cards or sharing bookmarks with 03 and 11.
  function linkSheet(sheet) {
    const card = bySpecies.get(sheet.latin);
    $('#bind-links').hidden = !card;
    if (!card) return;
    const link = $('#bind-links button');
    link.textContent = `${card.page.slice(0, 3)} · ${card.title}`;
    link.onclick = () => { viewer.close(); setView('bindery', card.page); };
  }

  return { show, linkSheet };
})();
