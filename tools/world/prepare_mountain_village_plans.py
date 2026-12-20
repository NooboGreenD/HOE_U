"""Prepare measured, compact inhabited terraces for the three mountain halts."""
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / 'HOE/Saved'
CODES = ('EF_E01B', 'EF_E02B', 'EF_E03B')
CONTROLS = [(-20.0, 34.0), (-4.0, 34.0), (14.0, 38.0), (30.0, 40.0), (42.0, 40.0)]
ITEMS = [
    ('Cabin', 47.0, 27.0, 90.0), ('House', 63.0, 27.0, 90.0),
    ('Izba', 47.0, 52.0, -90.0), ('House', 61.0, 53.0, -90.0),
    ('Barn', 74.0, 53.0, 90.0), ('Store', 74.0, 28.0, 90.0),
    ('Well', 58.0, 44.0, 0.0), ('Cart', 56.0, 34.0, 0.0),
    ('LampPost', 42.0, 36.0, 0.0), ('LampPost', 68.0, 44.0, 90.0),
]
source = json.loads((SAVED / 'HoeEastSettlementPlan.json').read_text(encoding='utf-8'))
survey = json.loads((SAVED / 'HoeMountainVillageSurvey.json').read_text(encoding='utf-8'))
if survey.get('pad_size_m') != [40, 40]:
    raise RuntimeError('The compact 40 x 40 m survey is required')
backup = SAVED / 'HoeEastSettlementPlan.before_village_terraces.json'
if not backup.exists():
    backup.write_text(json.dumps(source, ensure_ascii=False, indent=2), encoding='utf-8')
for row in source['plans']:
    if row['code'] not in CODES:
        continue
    report = next(r for r in survey['plans'] if r['code'] == row['code'])
    candidate = next(c for c in report['candidates'] if c['local_center'] == [60, 40])
    if candidate['pad_range_cm'] > 500 or abs(candidate['delta_cm']) > 250:
        raise RuntimeError('Selected terrace no longer meets relief limits: ' + row['code'])
    previous_items = row.get('engineering', {}).get('village', {}).get('items', [])
    eng = row['engineering']
    eng['approach_controls'] = CONTROLS
    eng['village_level_cm'] = candidate['level_cm']
    eng['village_center'] = [60.0, 40.0]
    eng['village'] = {
        'pad_size_m': [40.0, 40.0], 'level_cm': candidate['level_cm'],
        'survey_pad_range_cm': candidate['pad_range_cm'],
        'station_distance_m': candidate['station_distance_m'],
        'items': ITEMS, 'streets': [[[[40.0, 40.0], [78.0, 40.0]], 2.6]],
        'slope_m': 10.0,
    }
    eng['stair_v'] = [34.0, 40.0]
    # Idempotently retain one canonical copy of every village item in the main plan.
    row['items'] = [i for i in row['items'] if list(i) not in [list(v) for v in previous_items + ITEMS]] + [list(i) for i in ITEMS]
    row['streets'] = [s for s in row['streets'] if s[0] != [[-22.5, 94.0], [-22.5, 108.0]]]
    street = [[40.0, 40.0], [78.0, 40.0]]
    if all(s[0] != street for s in row['streets']):
        row['streets'].append([street, 2.6])
    row['counts'] = dict(Counter(i[0] for i in row['items']))
result = {'status': 'prepared_from_measured_survey', 'codes': list(CODES),
          'max_approach_grade': 0.25, 'villages': [
              {'code': r['code'], 'center': r['engineering']['village_center'],
               'level_cm': r['engineering']['village_level_cm'],
               'pad_range_cm': r['engineering']['village']['survey_pad_range_cm'],
               'station_distance_m': r['engineering']['village']['station_distance_m']}
              for r in source['plans'] if r['code'] in CODES]}
(SAVED / 'HoeEastSettlementPlan.json').write_text(json.dumps(source, ensure_ascii=False, indent=2), encoding='utf-8')
(SAVED / 'HoeMountainVillagePlan.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
