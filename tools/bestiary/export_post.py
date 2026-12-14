"""Build the offline correspondence (IX) from docs/12d and the provincial notebooks."""

import argparse
import json
import re
from pathlib import Path

from export_regions import ATLAS, DOCS, FIRST, PROVINCES, RANKS, SECOND, notebooks, province_names

SOURCE = DOCS / '12d_return_post.md'
TARGET = ATLAS / 'reader' / 'letters.js'
# Same order as postmarks.jpg and the printed letters (pp. 4–24), starting with the tutorial.
ORDER = ['E10'] + [code for code in PROVINCES if code != 'E10']
DRAFTS = 'АБВ'


def match(pattern, text):
    result = re.fullmatch(pattern, text)
    if not result:
        raise ValueError(f'Unexpected field: {text[:100]}')
    return result.groups()


def portrait(entry, caption, details, byline):
    if 'file' in entry:
        raise ValueError('This species already has a portrait in VI or VII')
    number, file, subtitle, latin, order, family = match(
        r'\*\*\[Лист (\d+)\]\(assets/bestiary/(bt-\1-[a-z-]+\.jpg)\) · (.+)\*\*'
        r' · \*(.+)\* · (.+) · (.+)', caption)
    if latin != entry['latin'] or not (ATLAS / file).is_file():
        raise ValueError(f'{file}: wrong species or missing illustration')
    first, second = [match(r'- \*\*(.+)\.\*\* (.+)', line) for line in details.splitlines()]
    quote, speaker = match(r'> «(.+)»\. — \*(.+)\*', byline)
    return dict(file=file, subtitle=subtitle, taxonomy=' · '.join((entry['taxonomy'], order, family)),
                traits=[first, second], quote=[quote + '.', speaker])


def telegrams(tapes, answers):
    one, two = tapes.splitlines()
    result = []
    for i, line in enumerate((one, two), 1):
        text, = match(rf'- \*\*Лента {i}\.\*\* (.+)', line)
        pick, proof = match(rf'\*\*{i} · ([{DRAFTS}])\.\*\* (.+)', answers[2 * i - 2])
        reply, = match(r'> (.+)', answers[2 * i - 1])
        result.append(dict(text=text, correct=DRAFTS.index(pick), proof=proof, reply=reply))
    # One draft comes from the rumour. Each of the other two must work for exactly one tape.
    for key in result[0]:
        if result[0][key] == result[1][key]:
            raise ValueError(f'The two telegrams need different {key}')
    return result


def letter(section, code, region, entries):
    heading, caption, advice, postmark, tavern, note, tapes, choices, rest = section.strip().split('\n\n', 8)
    area, title = heading.split(' · ')
    record_id, = match(r'.+? · \[([WE]\d\d-\d) .+', caption)
    entry = entries.get(record_id)
    if area != code or not entry or list(entry['places']) != [code]:
        raise ValueError(f'{heading}: expected one notebook entry from {code}')
    source = FIRST if entry['issue'] == 'VI' else SECOND
    anchor = record_id.lower() + '--' + entry['name'].lower().replace(' ', '-')
    link = f'[{record_id} {entry["name"]}]({source.name}#{anchor})'
    risk = RANKS[entry['risk'][0] - 1]
    if caption != f'**{region} · {risk}** · {link} · {entry["places"][code]}':
        raise ValueError('Check source, region, risk and habitat')
    if advice != '**Как пройти.** ' + entry['advice']:
        raise ValueError('The advice and exits must match the field record')

    url = f'assets/bestiary/index.html#IX-{code}'
    station, image = match(r'\*\*Штемпель\.\*\* \[([^\]]+)\]\((assets/[^)]+)\)'
                           rf' · \[Лента 1\]\({re.escape(url)}-1\) · \[Лента 2\]\({re.escape(url)}-2\)',
                           postmark)
    station_file = (r'assets/references/ref-103-e09-pomorskaya-strelka-junction\.jpg' if code == 'E09'
                    else rf'assets/buildings/st-{code.lower()}-rail-[ab]-[a-z-]+\.jpg')
    if not re.fullmatch(station_file, image) or not (DOCS / image).is_file():
        raise ValueError(f'Wrong or missing station: {image}')
    rumour, = match(r'\*\*В таверне\.\*\* «(.+)»\.', tavern)
    message, sender = match(r'> (.+)\n>\n> \*(.+)\*', note)
    drafts = [match(r'- \*\*' + key + r'\.\*\* (.+)', line)[0]
              for key, line in zip(DRAFTS, choices.splitlines())]
    if len(set(drafts)) != len(DRAFTS) or len(choices.splitlines()) != len(DRAFTS):
        raise ValueError('Expected three different drafts')
    answers, study = rest.split('\n\n</details>')
    summary, margin, *outcomes = answers.split('\n\n')
    if not re.fullmatch(r'<details>\n<summary>[^<]+</summary>', summary) or len(outcomes) != 4:
        raise ValueError('Expected two signed replies in one folded section')
    correction, = match(r'\*\*О слухе\.\*\* (.+)', margin)
    case = dict(title=title, station=station, sender=sender, rumour=rumour, message=message,
                drafts=drafts, correction=correction, tapes=telegrams(tapes, outcomes))
    if study:
        case['portrait'] = portrait(entry, *study.strip().split('\n\n'))
    return record_id, link, case


def correspondence(text):
    provinces = province_names()
    _, _, observations = notebooks()
    entries = {entry['id']: entry for entry in observations}
    book, reverse = text.split('\n## Оборот карты\n')
    intro, *sections = book.split('\n### ')
    if len(sections) != len(ORDER):
        raise ValueError('Expected one letter per province')
    cases = {}
    rows = []
    plates = []
    for i, (section, code) in enumerate(zip(sections, ORDER)):
        try:
            record_id, source, case = letter(section, code, provinces[code], entries)
        except (ValueError, TypeError) as error:
            raise ValueError(f'{code}: {error}') from error
        cases[record_id] = case
        study = '—'
        if 'portrait' in case:
            file = case['portrait']['file']
            number = file.split('-')[1]
            plates.append(int(number))
            study = f'[{number}](assets/bestiary/{file})'
        tag = re.sub(r'[^\w -]', '', case['title'].lower()).replace(' ', '-')
        title = f'[{case["title"]}](#{code.lower()}--{tag})'
        rows.append(f'| [{code}](assets/bestiary/index.html#IX-{code}) | {title} | {source} | '
                    f'{study} | {i + 4} | {35 + i // 3} · {42 + i // 3} |')
    if rows != [line for line in intro.splitlines() if line.startswith('| [')]:
        raise ValueError('Check the correspondence index, page numbers and links')
    if plates != list(range(71, 81)):
        raise ValueError('Expected plates 71–80 in figures-9.jpg order')
    # The reader unlocks the notes in this order, even if the second tape was read first.
    notes = re.findall(r'^\*\*(.+?) · (.+?)\*\*\n\n> (.+)$', reverse, re.M)
    thresholds = ['После первого письма', 'Когда ответили все края', 'Когда собраны все 42']
    if [when for when, _, _ in notes] != thresholds:
        raise ValueError('Expected three notes in order: first envelope, all provinces, both versions')
    return cases, notes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate without rewriting letters.js')
    args = parser.parse_args()
    cases, notes = correspondence(SOURCE.read_text(encoding='utf-8'))
    output = ('// Выпуск IX · Из документа 12г. Обновить: python tools/bestiary/export_post.py\n'
              '// Ключи — номера в тетрадях VI–VII. Портрет не добавляет запись.\n'
              'const postCases = ' + json.dumps(cases, indent=2, ensure_ascii=False) + ';\n\n'
              'const postNotes = ' + json.dumps(notes, indent=2, ensure_ascii=False) + ';\n')
    if not args.check:
        TARGET.write_text(output, encoding='utf-8')
    elif TARGET.read_text(encoding='utf-8') != output:
        raise SystemExit(f'{TARGET.name} is out of date; run {Path(__file__).name} without --check')


if __name__ == '__main__':
    main()
