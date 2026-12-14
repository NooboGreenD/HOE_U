"""Build the 42 matching games in the offline atlas (X) from docs/12e."""

import argparse
import json
import re
from pathlib import Path

from export_post import SOURCE as MAIL, correspondence, match, portrait
from export_regions import (ATLAS, DOCS, PROVINCES, RANKS, SECOND, citation, earlier_records,
                            notebooks, province_names, species_ranges)

SOURCE = DOCS / '12e_wind_library.md'
TARGET = ATLAS / 'reader' / 'captions.js'
READER = 'assets/bestiary/index.html#X'
PDF = 'assets/bestiary/okovye-field-atlas-10.pdf'
# Order on the shelf and on pp. 46–66, starting with the resin glider.
ORDER = ['W05'] + [code for code in PROVINCES if code != 'W05']
LETTERS = 'АБВГД'


def local_records():
    _, _, entries = notebooks()
    catalogue = {**earlier_records(), **{e['id']: e for e in entries}}
    ranges = species_ranges(catalogue.values())
    # Choose the first drawing only AFTER combining ranges. This excludes all
    # three bear drawings and keeps 03/11, rather than the later 20/40.
    seen = set()
    result = {}
    for label, item in catalogue.items():
        latin = item['latin'].casefold()
        if len(ranges[latin]) == 1 and latin not in seen:
            result[label] = item
            seen.add(latin)
    return result


def read_game(text, code, side, page, records, mail):
    header, links, table, slips, fold, key, end, *study = text.strip().split('\n\n')
    game, title = header.split(' · ')
    if game != f'X-{code}-{side}' or not title.strip():
        raise ValueError(f'Expected game X-{code}-{side}')
    if links != f'[Играть]({READER}-{code}-{side}) · [Карточки, с. {page}]({PDF}#page={page})':
        raise ValueError(f'{game}: check the reader and PDF links')
    if fold != '<details>\n<summary>Сверить пять пар</summary>' or end != '</details>':
        raise ValueError(f'{game}: expected a folded answer key')
    answers = match(r'\*\*Ключ\.\*\* ' + ' · '.join(f'{l} — ([1-5])' for l in LETTERS), key)
    if len(set(answers)) != 5:
        raise ValueError(f'{game}: each number must be used exactly once')
    if any(int(n) == i for i, n in enumerate(answers, 1)):
        raise ValueError(f'{game}: a slip is already opposite its own drawing')
    columns, divider, *illustrations = table.splitlines()
    if columns != '| Рисунок | В атласе | Примета | Угроза |' or divider != '|:---:|---|---|:---:|':
        raise ValueError(f'{game}: check the drawing table')
    lines = slips.splitlines()
    if len(illustrations) != 5 or len(lines) != 5:
        raise ValueError(f'{game}: expected five illustrations and five notes')
    notes = [match(rf'{n}\. (\S.*)', line)[0] for n, line in enumerate(lines, 1)]
    cards = []
    sources = {}
    for letter, row, number in zip(LETTERS, illustrations, answers):
        source, tag, rank = match(rf'\| {letter} \| ([^|]+) \| (\S[^|]*) \| (I+|IV) \|', row)
        label = source[1:].partition(' ')[0]
        entry = records.get(label)
        if not entry or list(entry['places']) != [code]:
            raise ValueError(f'{game}: {label} is not a local species in this notebook')
        # Links in 12b to its own records become external here.
        link = citation(label, entry).replace('](#', f']({SECOND.name}#')
        if source != link or entry['risk'] != [RANKS.index(rank) + 1]:
            raise ValueError(f'{game}: check source, name and risk of {label}')
        # Use exactly the existing bookmark keys, including filenames from I–V.
        card = dict(key=entry.get('id') or entry['file'], tag=tag,
                    number=int(number), note=notes[int(number) - 1])
        sources[entry['latin']] = entry, card
        cards.append(card)
    if study:
        caption, details, byline = study
        latin, = match(r'.+ · \*([^*]+)\* · .+', caption)
        if latin not in sources:
            raise ValueError(f'{game}: portrait belongs to another game')
        entry, card = sources[latin]
        if card['key'] in mail:
            raise ValueError(f'{game}: choose a different species than in IX')
        card['portrait'] = portrait(entry, caption, details, byline)
    return dict(title=title, cards=cards)


def anchor(title):
    return re.sub(r'[^\w -]', '', title.lower()).replace(' ', '-')


def index_row(code, region, games, page, answer, plate):
    titles = ' | '.join(f'[{g["title"]}](#x-{code.lower()}-{i}--{anchor(g["title"])})'
                        for i, g in enumerate(games, 1))
    return (f'| [{code}]({READER}-{code}) | [{region}](#{code.lower()}--{anchor(region)}) | '
            f'{titles} | {page} · {page + 1} | {answer} | {plate} |')


def endpaper(text, books):
    fold, title, *paragraphs, author, close, links = text.strip().split('\n\n')
    if fold != '<details>\n<summary>После последней тетради</summary>' or close != '</details>':
        raise ValueError('The signature must be hidden until the end')
    signature = ''.join(b['message'][0] for b in books.values())
    phrase, = match(r'\*\*(\w{5} \w{8} \w{8})\*\*', title)
    if signature != phrase.replace(' ', ''):
        raise ValueError('The 21 initials must spell the signature on the endpaper')
    if len(paragraphs) != 3 or author != '> *Переплётчица второго вагона*':
        raise ValueError('Expected three paragraphs and the bookbinder’s signature')
    if not links.startswith(f'[Ещё партия]({READER})'):
        raise ValueError('Missing return link to the library')
    return [match(r'> (\S.*)', paragraph)[0] for paragraph in paragraphs]


def bindery(text):
    regions = province_names()
    records = local_records()
    mail, _ = correspondence(MAIL.read_text(encoding='utf-8'))
    body, end = text.split('\n## Форзац\n')
    intro, *sections = re.split(r'^## (?=[WE]\d\d )', body, flags=re.M)
    if len(sections) != len(ORDER):
        raise ValueError('Expected one notebook per province')
    books = {}
    index = []
    plates = []
    for i, (code, section) in enumerate(zip(ORDER, sections)):
        region, page, answer = regions[code], 4 + 2 * i, 46 + i
        front, margin = section.split('\n\n<details>\n<summary>Пометка на полях</summary>\n\n')
        heading, first, second = front.split('\n### ')
        title, links = heading.strip().split('\n\n')
        if title != f'{code} · {region}' or links != (
                f'[В читальню]({READER}-{code}) · '
                f'[Десять местных видов](assets/bestiary/regions/{code.lower()}-vii.jpg) · '
                f'[Ключ к обеим играм, с. {answer}]({PDF}#page={answer})'):
            raise ValueError(f'Check notebook order, names and links for {code}')
        message, author = match(r'> (.+)\n>\n> \*(.+)\*\n\n</details>', margin.strip())
        games = [read_game(game, code, j + 1, page + j, records, mail)
                 for j, game in enumerate((first, second))]
        books[code] = dict(games=games, message=message, author=author)
        plate = '—'
        for game in games:
            for card in game['cards']:
                if 'portrait' in card:
                    if plate != '—':
                        raise ValueError(f'{code}: the index has room for only one portrait per notebook')
                    file = card['portrait']['file']
                    number = int(file.split('-')[1])
                    plates.append(number)
                    plate = f'[{number}](assets/bestiary/{file})'
        index.append(index_row(code, region, games, page, answer, plate))
    if index != [line for line in intro.splitlines() if line.startswith('| [')]:
        raise ValueError('Check the index, game titles, page numbers and links')
    if plates != list(range(81, 91)):
        raise ValueError('Expected plates 81–90 in figures-10.jpg order')
    games = [game for book in books.values() for game in book['games']]
    if len({g['title'].casefold() for g in games}) != len(games):
        raise ValueError('Each title should find a single game in the reader')
    if len({tuple(c['number'] for c in game['cards']) for game in games}) != len(games):
        raise ValueError('Each game needs a different arrangement')
    for key in ('key', 'tag', 'note'):
        if len({c[key] for game in games for c in game['cards']}) != 210:
            raise ValueError(f'Expected 210 different values for {key}')
    return books, endpaper(end, books)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate without rewriting captions.js')
    args = parser.parse_args()
    books, end = bindery(SOURCE.read_text(encoding='utf-8'))
    output = ('// Выпуск X · Из документа 12д. Обновить: python tools/bestiary/export_bindery.py\n'
              '// Рисунки в порядке А–Д. number — номер записки на той же странице.\n'
              'const bindingBooks = ' + json.dumps(books, indent=2, ensure_ascii=False) + ';\n\n'
              'const bindingEnd = ' + json.dumps(end, indent=2, ensure_ascii=False) + ';\n')
    if not args.check:
        TARGET.write_text(output, encoding='utf-8')
    elif TARGET.read_text(encoding='utf-8') != output:
        raise SystemExit(f'{TARGET.name} is out of date; run {Path(__file__).name} without --check')


if __name__ == '__main__':
    main()
