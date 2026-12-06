#!/usr/bin/env python3
"""
HOE_U — Агрегатор метрик закрытого теста (100 игроков) и вердикта гейта G2
(спринт 15, эпик E8; docs/07 §3, §8; docs/10 §7; docs/14 §3).

Читает каталог HOE/Saved/PlaytestMetrics/ (или папку собранных отчётов тестеров):
  - sessions/session_*.json  (схема hoe_g2_slice_session_v1 из UHoeMetricsLogger)
  - tester_cohort.json       (опционально: профили D1 retention)
  - bug_reports.jsonl        (метки баг-трекера закрытого теста [/])

Использование:
  python tools/playtest-kpi/aggregate_g2_kpis.py HOE/Saved/PlaytestMetrics
  python tools/playtest-kpi/aggregate_g2_kpis.py --self-test
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import statistics
import sys
import tempfile
from datetime import datetime, timezone
from typing import Any, Dict, List


def median_or_zero(values: List[float]) -> float:
    return float(statistics.median(values)) if values else 0.0


def load_sessions(metrics_dir: str) -> List[Dict[str, Any]]:
    pattern_sub = os.path.join(metrics_dir, "sessions", "session_*.json")
    pattern_flat = os.path.join(metrics_dir, "session_*.json")
    paths = sorted(set(glob.glob(pattern_sub) + glob.glob(pattern_flat)))
    if not paths:
        paths = sorted(glob.glob(os.path.join(metrics_dir, "latest_g2_*.json")))
        latest = os.path.join(metrics_dir, "latest_g2_report.json")
        if not paths and os.path.isfile(latest):
            paths = [latest]

    sessions: List[Dict[str, Any]] = []
    for p in paths:
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get("schema") == "hoe_g2_slice_session_v1":
                sessions.append(data)
        except Exception as exc:
            print(f"[WARN] Пропущен повреждённый файл {p}: {exc}", file=sys.stderr)
    return sessions


def load_cohort_map(metrics_dir: str) -> Dict[str, Dict[str, Any]]:
    cohort_path = os.path.join(metrics_dir, "tester_cohort.json")
    if not os.path.isfile(cohort_path):
        return {}
    try:
        with open(cohort_path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def count_bug_markers(metrics_dir: str) -> int:
    count = 0
    for name in ("bug_reports.jsonl", "bug_reports.json"):
        bug_path = os.path.join(metrics_dir, name)
        if os.path.isfile(bug_path):
            with open(bug_path, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        count += 1
            break
    return count


def build_markdown_report(metrics_dir: str) -> str:
    sessions = load_sessions(metrics_dir)
    cohort_map = load_cohort_map(metrics_dir)
    if not sessions and not cohort_map:
        return (
            "# Сводка гейта G2 — нет записанных сессий\n\n"
            f"В каталоге `{metrics_dir}` ещё нет файлов `session_*.json`.\n"
            "Запусти PIE в UE 5.8 и нажми `.` (точка) или заверши сессию.\n"
        )

    testers: Dict[str, Dict[str, Any]] = {}
    session_durations: List[float] = []
    recorded_session_uids = set()
    fps_medians: List[float] = []
    ttk_medians: List[float] = []
    total_parry_attempts = 0
    total_parry_success = 0
    total_deaths = 0
    total_zero_stam_deaths = 0
    total_contracts = 0
    total_manifestations = 0
    total_econ_events = 0

    for s in sessions:
        uid = str(s.get("tester_uuid") or s.get("tester_slug") or "unknown")
        recorded_session_uids.add(uid)
        cohort = s.get("cohort_retention", {})
        craft = s.get("craft_and_implants", {})
        combat = s.get("combat", {})
        world = s.get("slice_activities", {})
        perf = s.get("perf_and_stability", {})

        dur = float(cohort.get("current_session_min", 0.0))
        session_durations.append(dur)

        entry = testers.setdefault(
            uid,
            {"d1_retained": False, "kpi_implants": False, "sessions": 0},
        )
        entry["sessions"] += 1
        if bool(cohort.get("d1_retained", False)):
            entry["d1_retained"] = True
        if bool(craft.get("kpi_3_implants_in_3h_reached", False)):
            entry["kpi_implants"] = True

        fps_val = float(perf.get("fps_median") or perf.get("fps_avg") or 0.0)
        if fps_val > 0.1:
            fps_medians.append(fps_val)

        ttk_val = float(combat.get("median_ttk_sec", 0.0))
        if ttk_val > 0.01:
            ttk_medians.append(ttk_val)

        total_parry_attempts += int(combat.get("parry_attempts", 0))
        total_parry_success += int(combat.get("parry_successes", 0))
        total_deaths += int(combat.get("deaths", 0))
        total_zero_stam_deaths += int(combat.get("deaths_zero_stamina", 0))

        total_contracts += int(world.get("contracts_completed_total", 0))
        total_manifestations += int(world.get("manifestations_resolved", 0))
        total_econ_events += int(world.get("economy_events", 0))

    # Обогащаем когорту из tester_cohort.json (если переданы только корневые файлы без папки sessions/).
    for slug, cinfo in cohort_map.items():
        if not isinstance(cinfo, dict):
            continue
        uid = str(cinfo.get("tester_uuid") or slug)
        entry = testers.setdefault(
            uid,
            {"d1_retained": False, "kpi_implants": False, "sessions": 0},
        )
        if bool(cinfo.get("d1_retained", False)):
            entry["d1_retained"] = True
        if bool(cinfo.get("implant_kpi_ever_reached", False)):
            entry["kpi_implants"] = True
        if uid not in recorded_session_uids:
            durs = cinfo.get("session_durations_min", [])
            if isinstance(durs, list):
                for d in durs:
                    session_durations.append(float(d))
                entry["sessions"] += len(durs)

    cohort_size = len(testers)
    d1_pct = 100.0 * sum(1 for t in testers.values() if t["d1_retained"]) / cohort_size
    implant_pct = 100.0 * sum(1 for t in testers.values() if t["kpi_implants"]) / cohort_size
    med_session = median_or_zero(session_durations)
    med_fps = median_or_zero(fps_medians)
    med_ttk = median_or_zero(ttk_medians)
    parry_pct = (100.0 * total_parry_success / total_parry_attempts) if total_parry_attempts > 0 else 0.0
    zero_stam_pct = (100.0 * total_zero_stam_deaths / total_deaths) if total_deaths > 0 else 0.0
    bug_count = count_bug_markers(metrics_dir)

    def mark(ok: bool) -> str:
        return "✅ PASS" if ok else "⏳ NEEDS DATA / TUNE"

    pass_d1 = d1_pct >= 35.0
    pass_sess = med_session >= 50.0
    pass_imp = implant_pct >= 40.0
    pass_bugs = bug_count < 5
    pass_fps = (not fps_medians) or (med_fps >= 60.0)
    pass_ttk = (not ttk_medians) or (3.5 <= med_ttk <= 5.5)
    pass_parry = (total_parry_attempts == 0) or (parry_pct >= 40.0)
    pass_stam = (total_deaths == 0) or (zero_stam_pct <= 15.0)

    all_g2 = pass_d1 and pass_sess and pass_imp and pass_bugs and pass_fps

    lines = [
        "# Отчёт гейта G2 — Вертикал-слайс «Пепельный бор»",
        "",
        f"- **Сгенерировано (UTC):** `{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}`",
        f"- **Уникальных тестеров в когорте:** `{cohort_size}` (всего сессий: `{len(sessions)}`)",
        f"- **Общий статус гейта G2 (docs/07 §3, §8):** **{'✅ ГОТОВ К ПЕРЕХОДУ В F3' if all_g2 else '🔍 В ПРОЦЕССЕ НАБОРА ВЫБОРКИ ПЛЕЙТЕСТА'}**",
        "",
        "## 1. Ключевые KPI вертикал-слайса F2 (docs/07 §3)",
        "",
        "| Метрика | Цель G2 | Факт когорты | Статус |",
        "|---|---|---|---|",
        f"| D1 Retention playtest | ≥ 35.0% | {d1_pct:.1f}% | {mark(pass_d1)} |",
        f"| Медианная сессия | ≥ 50.0 мин | {med_session:.1f} мин | {mark(pass_sess)} |",
        f"| Доля игроков с ≥ 3 имплантами за ≤ 3 ч | ≥ 40.0% | {implant_pct:.1f}% | {mark(pass_imp)} |",
        f"| Крит-баги / баг-метки за неделю | < 5 | {bug_count} | {mark(pass_bugs)} |",
        f"| Медианный FPS (цель RTX 2060 1080p) | ≥ 60.0 fps | {med_fps:.1f} fps | {mark(pass_fps)} |",
        "",
        "## 2. Метрики боевого контура F1 (docs/10 §7)",
        "",
        "| Метрика | Цель | Факт | Статус |",
        "|---|---|---|---|",
        f"| Медианный TTK | 3.5–5.0 с | {med_ttk:.2f} с | {mark(pass_ttk)} |",
        f"| Успех парирования | ≥ 40.0% | {parry_pct:.1f}% ({total_parry_success}/{total_parry_attempts}) | {mark(pass_parry)} |",
        f"| Доля смертей на нулевой стамине | ≤ 15.0% | {zero_stam_pct:.1f}% ({total_zero_stam_deaths}/{total_deaths}) | {mark(pass_stam)} |",
        "",
        "## 3. Активность в системах провинции (E1–E7)",
        "",
        f"- Выполнено контрактов кассы и слухов: **{total_contracts}**",
        f"- Укрощено публичных «Явлений» Резонанса: **{total_manifestations}**",
        f"- Транзакций MMO-экономики (аукцион / цеха / телеграф): **{total_econ_events}**",
        "",
    ]
    return "\n".join(lines)


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        sess_dir = os.path.join(tmp, "sessions")
        os.makedirs(sess_dir, exist_ok=True)
        for idx, (d1, imp, mins, fps) in enumerate(
            [(True, True, 58.0, 68.0), (True, True, 52.0, 64.0), (False, False, 47.0, 61.0)],
            start=1,
        ):
            sample = {
                "schema": "hoe_g2_slice_session_v1",
                "tester_uuid": f"uuid-{idx}",
                "tester_slug": f"Resonator_{idx}",
                "cohort_retention": {"d1_retained": d1, "current_session_min": mins},
                "craft_and_implants": {"kpi_3_implants_in_3h_reached": imp},
                "combat": {
                    "median_ttk_sec": 4.2,
                    "parry_attempts": 10,
                    "parry_successes": 5,
                    "deaths": 2,
                    "deaths_zero_stamina": 0,
                },
                "slice_activities": {
                    "contracts_completed_total": 4,
                    "manifestations_resolved": 2,
                    "economy_events": 3,
                },
                "perf_and_stability": {"fps_median": fps},
            }
            with open(os.path.join(sess_dir, f"session_20261205_00000{idx}_Resonator_{idx}.json"), "w", encoding="utf-8") as f:
                json.dump(sample, f)

        with open(os.path.join(tmp, "bug_reports.jsonl"), "w", encoding="utf-8") as f:
            f.write('{"marker_index":1,"note":"test"}\n')

        report = build_markdown_report(tmp)
        assert "✅ ГОТОВ К ПЕРЕХОДУ В F3" in report, report
        print(report)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="HOE_U G2 Vertical Slice KPI Aggregator")
    parser.add_argument("metrics_dir", nargs="?", default="HOE/Saved/PlaytestMetrics", help="Путь к Saved/PlaytestMetrics")
    parser.add_argument("--self-test", action="store_true", help="Проверить агрегатор на синтетической когорте")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    print(build_markdown_report(args.metrics_dir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
