"""Build the offline atlas catalogues for issues VI and VII from docs/12a and 12b (Python 3)."""

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

DOCS = Path(__file__).resolve().parents[2] / 'docs'
FIRST = DOCS / '12a_provincial_fauna.md'
SECOND = DOCS / '12b_second_trail.md'
ATLAS = DOCS / 'assets' / 'bestiary'
TARGET = ATLAS / 'reader' / 'provincial.js'
RANKS = ('I', 'II', 'III', 'IV')
TRAITS = {'Тлен Жил': 'Сращение', 'Споры': 'Грибница', 'Отклик': 'Повадки'}
# This is also the order of the 21 landscapes in reader/landscapes.jpg.
PROVINCES = [f'{side}{i:02}' for side, n in [('W', 6), ('E', 15)] for i in range(1, n + 1)]


def province_names():
    catalog = (TARGET.parent / 'catalog.js').read_text(encoding='utf-8')
    names = re.findall(r'([WE]\d\d):\s*\{\s*name: "([^"]+)"', catalog)
    if [code for code, _ in names] != PROVINCES:
        raise ValueError('Check province codes and order in catalog.js')
    return dict(names)


def earlier_records():
    # Only the fields at the start of each literal in catalog.js are needed.
    # Read the original ranges instead of maintaining a second list of exceptions.
    catalog = (TARGET.parent / 'catalog.js').read_text(encoding='utf-8')
    header = (r'^\s*file:\s*"([^"]+)",\s*name:\s*"([^"]+)",\s*'
              r'latin:\s*"([^"]+)",[^{}]*?risk:\s*(\[[^\]]+\]),\s*places:\s*\{([^}]+)\}')
    records = {}
    for file, name, latin, risk, places in re.findall(header, catalog, re.M):
        series, number, _ = file.split('-', 2)
        label = ('Р' if series == 'ref' else '') + number
        # Keep the place names and per-drawing risk for the journal (VIII).
        sites = re.findall(r'(\w+)\s*:\s*"([^"]+)"', places)
        locations = dict(sites)
        if not locations or len(locations) != len(sites) or set(locations).difference(PROVINCES):
            raise ValueError(f'{file}: invalid range {places}')
        levels = json.loads(risk)
        if not levels or any(type(n) is not int or not 1 <= n <= len(RANKS) for n in levels):
            raise ValueError(f'{file}: invalid risk {risk}')
        if not (ATLAS / file).is_file():
            raise FileNotFoundError(file)
        records[label] = dict(file=file, name=name.split(' · ')[0], latin=latin,
                              places=locations, risk=levels)
    if len(records) != 60:
        raise ValueError('Expected 50 plates and 10 original drawings with ranges in catalog.js')
    return records


def parse_entry(text, expected_id, issue, previous):
    title, details, body, *portrait = text.strip().split('\n\n')
    record_id, name = title.split(' · ')
    if record_id != expected_id:
        raise ValueError(f'Expected {expected_id}, got {record_id}')
    latin, group, size, rank, role, cause, site, *plate = details.replace('*', '').split(' · ')
    risk = RANKS.index(rank) + 1
    if role != ('монстр' if risk > 2 else 'животное'):
        raise ValueError(f'{record_id}: role does not match risk')
    habitat, reference = re.fullmatch(r'\[(.+?)\]\((.+?)\)', site).groups()
    if not (DOCS / reference).is_file():
        raise FileNotFoundError(reference)
    area = re.search(r'ref-\d+-([we]\d{2})-', reference)
    if area and area[1].upper() != record_id[:3]:
        raise ValueError(f'{record_id}: landscape is from another province: {reference}')
    fields = re.findall(r'^- \*\*(.+?)\.\*\* (.+)$', body, re.M)
    labels = ['Примета', TRAITS[cause], 'Резонанс', 'Как пройти']
    if issue == 'VII':
        labels.insert(0, 'Первый след')
    if len(body.splitlines()) != len(labels) or [label for label, _ in fields] != labels:
        raise ValueError(f'{record_id}: missing or mislabelled field')
    sign, trait, phase, advice = [copy for _, copy in fields[-4:]]
    if cause == 'Тлен Жил' and 'Жил' not in trait:
        raise ValueError(f'{record_id}: missing fusion with a living vein')
    if risk > 2 and not re.search(' или | либо ', advice):
        raise ValueError(f'{record_id}: high risk needs two exits')
    item = dict(id=record_id, issue=issue, name=name, latin=latin, size=size, risk=[risk], cause=cause,
                places={record_id[:3]: habitat}, taxonomy=group, sign=sign, advice=advice,
                notes=[[cause, trait], ['Резонанс', phase]], traits=[])
    if (len(plate), len(portrait)) not in ((0, 0), (1, 3)):
        raise ValueError(f'{record_id}: expected a plate link, taxonomy, details and quote together')
    if plate:
        subtitle, order, family = portrait[0].replace('*', '').split(' · ')
        number, file = re.fullmatch(r'\[Лист (\d+)\]\(assets/bestiary/(bt-.*\.jpg)\)', plate[0]).groups()
        if not file.startswith(f'bt-{number}-') or not (ATLAS / file).is_file():
            raise ValueError(f'{record_id}: bad plate link {file}')
        first, second = re.findall(r'^- \*\*(.+?)\.\*\* (.+)$', portrait[1], re.M)
        quote, author = re.fullmatch(r'> «(.+)»\. — \*(.+)\*', portrait[2]).groups()
        item.update(file=file, subtitle=subtitle, taxonomy=' · '.join((group, order, family)),
                    traits=[first, second], quote=[quote + '.', author])
    if issue == 'VII':
        attach_trail(item, fields[0][1], previous)
    return item


def species_ranges(items):
    # The three bear drawings and the repeat observations on plates 20 and
    # 40 must contribute to ranges before deciding which species are local.
    ranges = defaultdict(set)
    for item in items:
        ranges[item['latin'].casefold()].update(item['places'])
    return ranges


def citation(label, item):
    if 'id' in item:
        slug = item['name'].lower().replace(' ', '-')
        source = FIRST.name if item['issue'] == 'VI' else ''
        href = f'{source}#{label.lower()}--{slug}'
    else:
        href = 'assets/bestiary/' + item['file']
    return f'[{label} {item["name"]}]({href})'


def attach_trail(item, text, previous):
    label = text[1:].partition(' ')[0]  # First word of the inline link, without '['.
    other = previous.get(label)
    code = item['id'][:3]
    if not other or code not in other['places']:
        raise ValueError(f'{item["id"]}: {label} is not an earlier observation in {code}')
    prefix = citation(label, other) + '. '
    if not text.startswith(prefix) or len(text) == len(prefix):
        raise ValueError(f'{item["id"]}: expected {prefix}followed by a description')
    item.update(after=other.get('id') or other['file'], trail=text[len(prefix):])


def check_roster(intro, previous, ranges, additions):
    # Compare the published table in 12b to the same ten species as the
    # reader's unfiltered local view, retaining the first sighting of each.
    code = intro[:3]
    local = {}
    for label, item in previous.items():
        latin = item['latin'].casefold()
        if ranges[latin] == {code}:
            local.setdefault(latin, citation(label, item))
    expected = list(local.values()) + [citation(e['id'], e) for e in additions]
    table = '\n'.join(line for line in intro.splitlines() if line.startswith('|'))
    actual = re.findall(r'\[[^\]]+\]\([^)]+\)', table)
    if len(expected) != 10 or sorted(actual) != sorted(expected):
        raise ValueError(f'{code}: expected ten local species, missing {set(expected) - set(actual)}')


def load_issue(source, issue, previous=None):
    journals = {}
    entries = []
    first = issue == 'VI'
    ranges = None if first else species_ranges(previous.values())
    counts = (5,) if first else (1, 2, 3, 4)
    for block in re.split(r'^## (?=[WE]\d{2} )', source.read_text(encoding='utf-8'), flags=re.M)[1:]:
        intro, *species = block.split('\n### ')
        code = intro[:3]
        filename = code.lower() + ('.jpg' if first else '-vii.jpg')
        if not (ATLAS / 'regions' / filename).is_file():
            raise FileNotFoundError(filename)
        if len(species) not in counts or code in journals:
            raise ValueError(f'{issue} · {code}: unexpected number of observations')
        journals[code] = re.search(r'^> (.+)$', intro, re.M)[1].replace('*', '')
        for n, text in enumerate(species, 1 if first else 6):
            item = parse_entry(text, f'{code}-{n}', issue, previous)
            if not first:
                # tracks.jpg is packed in document order, six cells across.
                item['tile'] = len(entries)
            entries.append(item)
        if not first:
            check_roster(intro, previous, ranges, entries[-len(species):])
    if list(journals) != PROVINCES or len(entries) != (105 if first else 66):
        raise ValueError(f'{issue}: expected W01–W06 and E01–E15, in sprite order')
    plates = sorted(int(e['file'].split('-')[1]) for e in entries if 'file' in e)
    start = 51 if first else 61
    if plates != list(range(start, start + 10)):
        raise ValueError(f'{issue}: expected ten consecutive portraits starting at {start}')
    return journals, entries


def validate(earlier, entries):
    ranges = species_ranges(earlier.values())
    names = {item['name'].casefold() for item in earlier.values()}
    for item in entries:
        latin, name = item['latin'].casefold(), item['name'].casefold()
        if latin in ranges or name in names:
            raise ValueError(f'{item["id"]}: duplicate species {name} ({latin})')
        ranges[latin].update(item['places'])
        names.add(name)
    local = Counter(next(iter(area)) for area in ranges.values() if len(area) == 1)
    if len(ranges) != 227 or local != {code: 10 for code in PROVINCES}:
        raise ValueError(f'Expected ten exclusive species per province and 17 shared: {local}')
    by_key = {e.get('id') or e['file']: e for e in [*earlier.values(), *entries]}
    partners = {by_key[e['after']]['latin'].casefold() for e in entries if 'after' in e}
    if len(partners) != 66:
        raise ValueError('Each second trail must have its own first species')


def notebooks():
    """Return the checked VI–VII sources, including the stable IDs used by the mail desk."""
    earlier = earlier_records()
    journals, first = load_issue(FIRST, 'VI')
    previous = {**earlier, **{e['id']: e for e in first}}
    stories, second = load_issue(SECOND, 'VII', previous)
    entries = first + second
    validate(earlier, entries)
    return journals, stories, entries


def build():
    journals, stories, entries = notebooks()
    lines = ['// Выпуски VI–VII · Из документов 12а и 12б. Обновить: python tools/bestiary/export_regions.py',
             '// Отдельный JPG есть только у портретов. Остальные записи делят лист провинции.',
             'const fieldJournals = ' + json.dumps(journals, ensure_ascii=False, indent=2) + ';',
             'const trailJournals = ' + json.dumps(stories, ensure_ascii=False, indent=2) + ';',
             '', 'const provincialObservations = [']
    for item in entries:
        lines.append('  {')
        for key, value in item.items():
            lines.append(f'    {key}: {json.dumps(value, ensure_ascii=False)},')
        lines.append('  },')
    return '\n'.join([*lines, '];', ''])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check the published catalogue without rewriting it')
    args = parser.parse_args()
    data = build()
    if not args.check:
        TARGET.write_text(data, encoding='utf-8')
    elif TARGET.read_text(encoding='utf-8') != data:
        raise SystemExit(f'{TARGET.name} is out of date; run {Path(__file__).name} without --check')


if __name__ == '__main__':
    main()
