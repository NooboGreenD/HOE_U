"""Export the 37 field exercises in docs/12c to the offline reader (Python 3)."""

import argparse
import json
import re
from pathlib import Path

from export_regions import ATLAS, DOCS, RANKS, earlier_records, province_names, species_ranges

SOURCE = DOCS / '12c_field_journal.md'
TARGET = ATLAS / 'reader' / 'encounters.js'
FIELDS = ('След.', 'Где встать.', 'Что проверить?', 'Сверка.', 'Встреча.',
          'Наблюдать.', 'После ухода.', 'В журнал.')


def read_scene(text, plates, provinces):
    title, links, body = text.strip().split('\n\n', 2)
    number, code, site = title.split(' · ')
    local = [s for s in plates.values() if code in s['places']]
    if not local or any(s['places'][code] != site for s in local):
        raise ValueError(f'{title}: not in the original range')

    # Р01 and Р02 depict the same bear in W05. Its W06 relative (Р03)
    # must not change either the class or the instructions here.
    risks = sorted({level for s in local for level in s['risk']})
    rank = ' → '.join(RANKS[n - 1] for n in risks)
    prefix = (f'**{provinces[code]} · {rank}** · '
              f'[Журнал](assets/bestiary/index.html#VIII-{number}) · ')
    match = re.fullmatch(r'\[Местность\]\((assets/(?:buildings|references)/[^/]+\.jpg)\)'
                         r'(?: · \[Вклейка\]\(assets/bestiary/([^/]+\.jpg)\))?',
                         links[len(prefix):])
    if not links.startswith(prefix) or not match:
        raise ValueError(f'{title}: check province, risk, journal link and artwork')
    reference, picture = match.groups()
    if not (DOCS / reference).is_file():
        raise FileNotFoundError(reference)
    area = re.search(r'-([we]\d\d)-', reference)
    if area and area[1].upper() != code:
        raise ValueError(f'{title}: landscape is from another province')

    fields = re.findall(r'^- \*\*(.+?)\*\* (.+)$', body, re.M)
    if tuple(k for k, _ in fields) != FIELDS or len(body.splitlines()) != len(FIELDS):
        raise ValueError(f'{title}: missing or mislabelled field')
    trace, safety, choices, check, meet, watch, after, entry = [v for _, v in fields]
    if max(risks) >= 3 and not re.search(' или | либо ', safety):
        raise ValueError(f'{title}: expected two exits before revealing the animal')
    options = re.fullmatch(r'А\. ([^·]+) · Б\. ([^·]+)', choices)
    answer = re.fullmatch(r'([АБ])\. (.+)', check)
    if not options or not answer or options[1] == options[2] or watch == after:
        raise ValueError(f'{title}: expected two choices, one answer and two observations')

    scene = dict(id=number, code=code, trace=trace, safety=safety, options=options.groups(),
                 correct='АБ'.index(answer[1]), hint=answer[2], meet=meet,
                 watch=watch, after=after, entry=entry)
    if picture:
        if picture != f'sc-{next(iter(plates))}-{code.lower()}.jpg' or not (ATLAS / picture).is_file():
            raise ValueError(f'{title}: wrong or missing illustration: {picture}')
        scene['art'] = picture
    return scene


def index_link(label, heading):
    anchor = re.sub(r'[^\w -]', '', heading.lower()).replace(' ', '-')
    return f'[{label}](#{anchor})'


def profiles(text):
    records = earlier_records()
    ranges = species_ranges(records.values())
    shared = {s['latin'] for s in records.values() if len(ranges[s['latin'].casefold()]) > 1}
    provinces = province_names()
    # The closing navigation line is outside the last scene.
    intro, *chapters = text.split('\n### ')
    if not chapters:
        raise ValueError('Missing species profiles')
    chapters[-1] = chapters[-1].split('\n[К указателю видов]')[0]
    index = []
    result = {}
    for chapter in chapters:
        head, *sections = chapter.split('\n#### ')
        name, caption, margin, comparison, byline = head.strip().split('\n\n')
        latin = caption.split(' · ')[0].strip('*')
        if latin not in shared or latin in result:
            raise ValueError(f'{name}: duplicate or not a shared species')
        plates = {key: s for key, s in records.items() if s['latin'] == latin}
        links = re.findall(r'\[(?:Лист|Рисунок) (.+?)\]\(assets/bestiary/(.+?)\)', caption)
        if name != next(iter(plates.values()))['name'] or links != [(k, v['file']) for k, v in plates.items()]:
            raise ValueError(f'{name}: check name and original drawings')
        pencil = re.fullmatch(r'\*\*На полях\.\*\* (.+)', margin)
        summary = re.fullmatch(r'\*\*Для сравнения\.\*\* (.+)', comparison)
        quote = re.fullmatch(r'> «(.+)»\. — \*(.+)\*', byline)
        if not pencil or not summary or not quote:
            raise ValueError(f'{name}: missing note, comparison or quote')
        scenes = [read_scene(section, plates, provinces) for section in sections]
        if sorted(s['code'] for s in scenes) != sorted(ranges[latin.casefold()]):
            raise ValueError(f'{name}: expected one scene per province')
        result[latin] = dict(pencil=pencil[1], summary=summary[1], quote=quote.groups(), scenes=scenes)
        places = [index_link(f'{scene["code"]} · {scene["id"]}', section.partition('\n')[0])
                  for scene, section in zip(scenes, sections)]
        index.append((index_link(name, name), caption.partition(' · ')[2], ', '.join(places)))

    # The ledger uses the index order. A swapped number would otherwise point a
    # saved mark at the wrong place even if every number still occurred once.
    rows = re.findall(r'^\| (\[.+?) \| (\[.+?) \| (\[.+?) \| [\d–]+ \|$', intro, re.M)
    if index != rows:
        raise ValueError('Species, original drawings or scenes disagree with the journal index')

    # The printed numbers are also deep links and cell numbers in field-sites.jpg.
    all_scenes = [s for profile in result.values() for s in profile['scenes']]
    if set(result) != shared or len(result) != 17 or len({s['code'] for s in all_scenes}) != 18:
        raise ValueError('Expected 17 shared species in 18 provinces')
    if sorted(s['id'] for s in all_scenes) != [f'{n:02}' for n in range(1, 38)]:
        raise ValueError('Expected scene numbers 01–37, once each')
    if sum('art' in s for s in all_scenes) != 10:
        raise ValueError('Expected ten colour plates')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate without rewriting encounters.js')
    args = parser.parse_args()
    data = profiles(SOURCE.read_text(encoding='utf-8'))
    output = ('// Выпуск VIII · Из документа 12в. Обновить: python tools/bestiary/export_journal.py\n'
              '// Это сцены для существующих видов, не дополнительные записи каталога.\n'
              'const journalCases = ' + json.dumps(data, ensure_ascii=False, indent=2) + ';\n')
    if not args.check:
        TARGET.write_text(output, encoding='utf-8')
    elif TARGET.read_text(encoding='utf-8') != output:
        raise SystemExit(f'{TARGET.name} is out of date; run {Path(__file__).name} without --check')


if __name__ == '__main__':
    main()
