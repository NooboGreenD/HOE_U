#!/usr/bin/env python3
"""Offline faucet/sink simulator for HOE "wheels" (Sprint 27 / F4.2, docs/16 §3.5).

Monte-Carlo cohort over a season: every simulated player-hour draws Poisson events for each
faucet (contracts, manifestations, bosses, season supply, caravans, perishable courier sales)
and each sink (guild fees/upgrades/treasury, postage, insurance, tithe, season bond, VWS styles,
auction tax / station lots). Sinks are only paid when the wallet can afford them.

The knob defaults mirror UHoeCombatSettings (HOE/Source/HOE/Public/Settings/HoeCombatSettings.h)
and the hard-coded rewards in C++; the BEHAVIOUR rates (events per player-hour) are assumptions
to be re-fitted from real ledgers (aggregate_econ_ledger.py prints faucet/sink per player-hour).

Usage:
  python3 tools/economy/economy_sim.py                          # default cohort, verdict
  python3 tools/economy/economy_sim.py --set auction_tax_pct=15 --set contract_reward_mult=0.7
  python3 tools/economy/economy_sim.py --config my_knobs.json --json sim.json
  python3 tools/economy/economy_sim.py --sweep                  # ratio table: contract mult x tax
  python3 tools/economy/economy_sim.py --suggest                # contract mult that hits sink/faucet 1.0
  python3 tools/economy/economy_sim.py --housing                # player housing: share of the sink gap closed
  python3 tools/economy/economy_sim.py --emit-ledger out.jsonl [--inject-dupe] [--inject-drift]
  python3 tools/economy/economy_sim.py --self-test

Verdict: sink/faucet over the season in [0.90, 1.10] (inflation proxy +-10%, docs/04 §9).
Exit code: 0 = PASS, 1 = FAIL.
"""
import argparse
import copy
import json
import math
import os
import random
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SETTINGS_H = os.path.join(ROOT, "HOE", "Source", "HOE", "Public", "Settings", "HoeCombatSettings.h")
RATIO_MIN, RATIO_MAX = 0.90, 1.10

# RewardWheels of the 30 "Ash Pine" contracts (HoeContractLibrary.cpp).
CONTRACT_REWARDS = [25, 30, 35, 40, 35, 35, 45, 50, 45, 55, 35, 45, 45, 35, 50,
                    45, 60, 55, 65, 30, 35, 35, 40, 30, 45, 65, 35, 50, 45, 45]

DEFAULT_KNOBS = {
    # --- mirrored from UHoeCombatSettings (checked by --self-test) ---
    "starting_wheels": 40,
    "auction_tax_pct": 10,
    "guild_creation_cost": 20,
    "guild_treasury_contribution": 10,
    "guild_platform_upgrade_per_tier": 25,
    "postage": 2,
    # --- mirrored from C++ constants ---
    "expedition_insurance": 15,      # UHoePvpTerritoryComponent::InsurancePolicyCostWheels
    "vws_style_unlock": 20,          # UHoeVwsCompartmentComponent::StyleUnlockCostWheels
    "season_bond": 18,               # HoeSeasonCampaignManager SeasonS1BondContribution
    "boss_reward": 90,
    "pilgrim_mercy_reward": 15,
    "manifestation_primary": [35, 35, 45, 40, 40, 35],
    "manifestation_assist": 15,
    "season_vein_supply": 30,
    "season_brass_supply": 22,
    "season_finale_bonus": 60,
    "caravan_escort": 35,
    "caravan_sabotage": 40,
    "perishable_sale": 24,           # EstimateMarketPriceWheels(vein) ~ 12 + grade bonus
    "synod_tithe": 20,
    "blood_bounty": 30,
    # --- player housing (docs/19 §1.9) [proposal, off by default: housing_enabled=0] ---
    # Prices are per Mill cycle (11 world days ~ 22 real hours, docs/06 §5); billed in real time,
    # so a cohort week (7 real days, hours_per_week of play) pays 168/22 ~ 7.6 cycles.
    "housing_enabled": 0,
    "housing_cycle_real_hours": 22,
    "housing_night": 10,              # tier 0: tavern room, per night
    "housing_rent_1": 24,           # tier I rent: corner in Podmostki
    "housing_rent_2": 42,           # tier I+ rent: canal flat with boat shed
    "housing_buy_own1": 800,         # ownership I: lineman hut, stilt hut, vein den
    "housing_tax_own1": 16,
    "housing_buy_own2": 2000,        # ownership II: homestead, workshop, wintering, dune cellar
    "housing_tax_own2": 32,
    "housing_buy_fort": 3500,        # III: barony tower house
    "housing_tax_fort": 40,
    "housing_fort_repair": 120,       # per raid
    "housing_buy_mansion": 6000,     # IV: Podvorye mansion
    "housing_tax_mansion": 92,      # tax + servants per cycle
    "housing_seal_small": 200,       # Synod seal on the door (I/II)
    "housing_seal_large": 400,       # (III/IV)
    "housing_cell_tithe": 8,        # Oko cell: extra tithe per cycle
    # --- tuning multipliers (1.0 = current build) ---
    "contract_reward_mult": 1.0,
    "faucet_mult": 1.0,              # all non-contract faucets
}

# Behaviour: expected events per player-hour (assumptions; refit from real ledgers).
DEFAULT_RATES = {
    "contract_payout": 1.5,
    "manifestation_primary": 0.25,
    "manifestation_assist": 0.5,
    "boss_node_guardian": 0.03,
    "echo_pilgrim_mercy": 0.1,
    "season_vein_supply": 0.2,
    "season_brass_supply": 0.2,
    "caravan_escort": 0.15,
    "caravan_sabotage": 0.05,
    "blood_bounty": 0.02,
    "perishable_sale": 0.3,
    "guild_treasury": 0.2,
    "postage": 0.4,
    "season_bond": 0.15,
    "synod_tithe": 0.05,
    "expedition_insurance": 0.2,
    "vws_style_unlock": 0.05,
    "auction_buy": 0.5,
    "housing_nights": 0.3,           # tavern nights per player-hour (players without a home)
    "housing_fort_raid": 0.4,        # raids on a barony tower per real week
}

# Housing path a player aims for (docs/19 §1.9); shares are assumptions.
HOUSING_PATHS = [
    ("night", 0.15), ("rent1", 0.15), ("rent2", 0.15), ("own1", 0.20), ("own2", 0.20),
    ("fort", 0.06), ("mansion", 0.03), ("cell", 0.06),
]

DEFAULT_COHORT = {
    "players": 200,
    "weeks": 8,
    "hours_per_week": 10,
    "players_per_guild": 8,
    "station_lot_share": 0.4,        # share of auction buys that are station-supply lots (100% sink)
    "auction_price_min": 12,
    "auction_price_max": 30,
    "vws_styles_max": 4,
    "seed": 42,
}


def read_cpp_defaults(path=SETTINGS_H):
    """Parse the Economy knob defaults from HoeCombatSettings.h."""
    names = {
        "StartingWheels": "starting_wheels",
        "AuctionTaxPct": "auction_tax_pct",
        "GuildCreationCostWheels": "guild_creation_cost",
        "GuildTreasuryContributionWheels": "guild_treasury_contribution",
        "GuildPlatformUpgradeCostPerTier": "guild_platform_upgrade_per_tier",
        "TelegraphPostageWheels": "postage",
    }
    out = {}
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    for cpp, key in names.items():
        m = re.search(r"\bint32\s+%s\s*=\s*(\d+)\s*;" % cpp, text)
        if m:
            out[key] = int(m.group(1))
    return out


def _poisson(rng, lam):
    if lam <= 0:
        return 0
    if lam > 30:
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def simulate(knobs=None, rates=None, cohort=None):
    k = copy.deepcopy(DEFAULT_KNOBS)
    k.update(knobs or {})
    r = dict(DEFAULT_RATES)
    r.update(rates or {})
    c = dict(DEFAULT_COHORT)
    c.update(cohort or {})
    rng = random.Random(c["seed"])

    players = int(c["players"])
    wallets = [int(k["starting_wheels"])] * players
    styles = [0] * players
    guilds = max(1, int(math.ceil(players / float(max(1, c["players_per_guild"])))))
    guild_tier = [0] * guilds          # 0 = not founded, 1..3 = platform tier
    housing_on = bool(k.get("housing_enabled"))
    path_names = [p for p, _ in HOUSING_PATHS]
    path_w = [w for _, w in HOUSING_PATHS]
    house_goal = [rng.choices(path_names, path_w)[0] for _ in range(players)] if housing_on else ["night"] * players
    house_owned = [False] * players    # bought / rented and paid up
    house_sealed = [False] * players
    faucets, sinks = {}, {}
    weekly = []
    hours_total = int(c["weeks"] * c["hours_per_week"])
    cmult, fmult = float(k["contract_reward_mult"]), float(k["faucet_mult"])

    def earn(i, source, amount):
        amount = int(round(amount))
        if amount <= 0:
            return
        wallets[i] += amount
        faucets[source] = faucets.get(source, 0) + amount

    def spend(i, source, amount):
        amount = int(round(amount))
        if amount <= 0 or wallets[i] < amount:
            return False
        wallets[i] -= amount
        sinks[source] = sinks.get(source, 0) + amount
        return True

    for hour in range(hours_total):
        for i in range(players):
            g = i % guilds
            for _ in range(_poisson(rng, r["contract_payout"])):
                earn(i, "contract_payout", rng.choice(CONTRACT_REWARDS) * cmult)
            for _ in range(_poisson(rng, r["manifestation_primary"])):
                earn(i, "manifestation_primary", rng.choice(k["manifestation_primary"]) * fmult)
            for _ in range(_poisson(rng, r["manifestation_assist"])):
                earn(i, "manifestation_assist", k["manifestation_assist"] * fmult)
            for _ in range(_poisson(rng, r["boss_node_guardian"])):
                earn(i, "boss_node_guardian", k["boss_reward"] * fmult)
            for _ in range(_poisson(rng, r["echo_pilgrim_mercy"])):
                earn(i, "echo_pilgrim_mercy", k["pilgrim_mercy_reward"] * fmult)
            for _ in range(_poisson(rng, r["season_vein_supply"])):
                earn(i, "season_vein_supply", k["season_vein_supply"] * fmult)
            for _ in range(_poisson(rng, r["season_brass_supply"])):
                earn(i, "season_brass_supply", k["season_brass_supply"] * fmult)
            for _ in range(_poisson(rng, r["caravan_escort"])):
                earn(i, "caravan_escort", k["caravan_escort"] * fmult)
            for _ in range(_poisson(rng, r["caravan_sabotage"])):
                earn(i, "caravan_sabotage", k["caravan_sabotage"] * fmult)
            for _ in range(_poisson(rng, r["blood_bounty"])):
                earn(i, "blood_bounty", k["blood_bounty"] * fmult)
            for _ in range(_poisson(rng, r["perishable_sale"])):
                if spend(i, "postage", k["postage"]):
                    earn(i, "tx:mail_parcel_rail", k["perishable_sale"] * fmult)

            # Guild lifecycle: first member founds, then members chip in for platform tiers.
            if guild_tier[g] == 0 and spend(i, "guild_found_fee", k["guild_creation_cost"]):
                guild_tier[g] = 1
            elif 0 < guild_tier[g] < 3 and rng.random() < 0.02:
                if spend(i, "guild_platform_upgrade", k["guild_platform_upgrade_per_tier"] * guild_tier[g]):
                    guild_tier[g] += 1
            for _ in range(_poisson(rng, r["guild_treasury"])):
                spend(i, "guild_treasury", k["guild_treasury_contribution"])
            for _ in range(_poisson(rng, r["postage"])):
                spend(i, "postage", k["postage"])
            for _ in range(_poisson(rng, r["season_bond"])):
                spend(i, "season_bond", k["season_bond"])
            for _ in range(_poisson(rng, r["synod_tithe"])):
                spend(i, "synod_tithe", k["synod_tithe"])
            for _ in range(_poisson(rng, r["expedition_insurance"])):
                spend(i, "expedition_insurance", k["expedition_insurance"])
            if styles[i] < c["vws_styles_max"] and _poisson(rng, r["vws_style_unlock"]) > 0:
                if spend(i, "vws_style_unlock", k["vws_style_unlock"]):
                    styles[i] += 1

            # Auction: buyer pays price; station lot burns it, player lot burns the tax and pays the seller.
            for _ in range(_poisson(rng, r["auction_buy"])):
                price = rng.randint(int(c["auction_price_min"]), int(c["auction_price_max"]))
                if wallets[i] < price:
                    continue
                wallets[i] -= price
                if rng.random() < c["station_lot_share"]:
                    sinks["tx:auction_station_lot"] = sinks.get("tx:auction_station_lot", 0) + price
                else:
                    tax = max(1, int(round(price * k["auction_tax_pct"] / 100.0)))
                    sinks["tx:auction_tax"] = sinks.get("tx:auction_tax", 0) + tax
                    seller = rng.randrange(players)
                    wallets[seller] += price - tax

            if housing_on:
                goal = house_goal[i]
                if not house_owned[i]:
                    for _ in range(_poisson(rng, r["housing_nights"])):
                        spend(i, "housing_night", k["housing_night"])
                    buy = {"own1": k["housing_buy_own1"], "own2": k["housing_buy_own2"],
                           "fort": k["housing_buy_fort"], "mansion": k["housing_buy_mansion"]}.get(goal)
                    if goal in ("rent1", "rent2", "cell"):
                        house_owned[i] = True       # first cycle is billed at the week boundary
                    elif buy is not None and wallets[i] >= buy * 1.2 and spend(i, "housing_purchase", buy):
                        house_owned[i] = True
                if house_owned[i] and not house_sealed[i] and goal in ("own1", "own2", "fort", "mansion"):
                    seal = k["housing_seal_large"] if goal in ("fort", "mansion") else k["housing_seal_small"]
                    if wallets[i] >= seal * 2 and spend(i, "housing_seal", seal):
                        house_sealed[i] = True

        if housing_on and (hour + 1) % int(c["hours_per_week"]) == 0:
            # Mill-cycle billing: rent, Synod tax, tithe, fort repairs. Unpaid -> sealed home (back to tavern nights).
            cycles = 168.0 / float(k["housing_cycle_real_hours"])
            for i in range(players):
                if not house_owned[i]:
                    continue
                goal = house_goal[i]
                if goal in ("rent1", "rent2"):
                    ok = spend(i, "housing_rent", cycles * k["housing_rent_1" if goal == "rent1" else "housing_rent_2"])
                elif goal == "cell":
                    ok = spend(i, "synod_tithe", cycles * k["housing_cell_tithe"])
                else:
                    ok = spend(i, "housing_tax", cycles * k["housing_tax_" + goal])
                    if goal == "fort":
                        for _ in range(_poisson(rng, r["housing_fort_raid"])):
                            spend(i, "housing_fort_repair", k["housing_fort_repair"])
                if not ok and goal in ("rent1", "rent2", "cell"):
                    house_owned[i] = False

        if (hour + 1) % int(c["hours_per_week"]) == 0:
            weekly.append(round(sum(wallets) / float(players), 1))

    # Season finale bonus once per player.
    for i in range(players):
        earn(i, "season_finale_bonus", k["season_finale_bonus"] * fmult)
    if weekly:
        weekly[-1] = round(sum(wallets) / float(players), 1)

    faucet_total = sum(faucets.values())
    sink_total = sum(sinks.values())
    ratio = (sink_total / float(faucet_total)) if faucet_total else None
    player_hours = players * hours_total
    sorted_w = sorted(wallets)
    result = {
        "schema": "hoe-econ-sim/1",
        "players": players,
        "weeks": c["weeks"],
        "player_hours": player_hours,
        "faucet_total": faucet_total,
        "sink_total": sink_total,
        "sink_to_faucet_ratio": None if ratio is None else round(ratio, 3),
        "inflation_proxy_pct": None if ratio is None else round((1.0 - ratio) * 100.0, 1),
        "faucet_per_player_hour": round(faucet_total / float(player_hours), 2) if player_hours else None,
        "sink_per_player_hour": round(sink_total / float(player_hours), 2) if player_hours else None,
        "gap_per_player_hour": round((faucet_total - sink_total) / float(player_hours), 2) if player_hours else None,
        "avg_wallet_by_week": weekly,
        "median_wallet_end": sorted_w[len(sorted_w) // 2] if sorted_w else 0,
        "min_wallet_end": sorted_w[0] if sorted_w else 0,
        "guilds_founded": sum(1 for t in guild_tier if t > 0),
        "housing": None if not housing_on else {
            "homes_by_path": {p: sum(1 for i in range(players) if house_goal[i] == p and house_owned[i]) for p in path_names},
            "sink_per_player_hour": round(sum(v for key, v in sinks.items() if key.startswith("housing_")) / float(player_hours), 2)
            if player_hours else None,
        },
        "faucets": dict(sorted(faucets.items(), key=lambda kv: -kv[1])),
        "sinks": dict(sorted(sinks.items(), key=lambda kv: -kv[1])),
        "knobs": {key: k[key] for key in ("starting_wheels", "auction_tax_pct", "guild_creation_cost",
                                           "guild_treasury_contribution", "guild_platform_upgrade_per_tier",
                                           "postage", "contract_reward_mult", "faucet_mult")},
    }
    result["verdict"] = "PASS" if ratio is not None and RATIO_MIN <= ratio <= RATIO_MAX else "FAIL"
    return result


def print_result(res):
    print("HOE economy sim: %d players x %d weeks (%d player-hours)" % (res["players"], res["weeks"], res["player_hours"]))
    print("  knobs: " + ", ".join("%s=%s" % kv for kv in res["knobs"].items()))
    print("  faucet %d, sink %d -> sink/faucet %s, inflation proxy %s%%"
          % (res["faucet_total"], res["sink_total"], res["sink_to_faucet_ratio"], res["inflation_proxy_pct"]))
    print("  per player-hour: faucet %s, sink %s, gap %s" % (res["faucet_per_player_hour"], res["sink_per_player_hour"],
                                                             res["gap_per_player_hour"]))
    print("  avg wallet by week: %s" % res["avg_wallet_by_week"])
    print("  wallet end: median %d, min %d; guilds founded %d" % (res["median_wallet_end"], res["min_wallet_end"], res["guilds_founded"]))
    print("  faucets: " + ", ".join("%s=%d" % kv for kv in res["faucets"].items()))
    print("  sinks:   " + ", ".join("%s=%d" % kv for kv in res["sinks"].items()))
    if res.get("housing"):
        print("  housing: %s wheels/player-hour; homes held at season end: %s"
              % (res["housing"]["sink_per_player_hour"], res["housing"]["homes_by_path"]))
    print("VERDICT: %s (target sink/faucet %.2f..%.2f)" % (res["verdict"], RATIO_MIN, RATIO_MAX))


def sweep(base_knobs, cohort):
    mults = [1.0, 0.8, 0.6, 0.5, 0.4]
    taxes = [10, 15, 20, 30]
    print("sink/faucet by contract_reward_mult (rows) x auction_tax_pct (cols); cohort %d players"
          % cohort.get("players", DEFAULT_COHORT["players"]))
    print("  mult  " + "".join("%8d%%" % t for t in taxes))
    for m in mults:
        cells = []
        for t in taxes:
            kn = dict(base_knobs)
            kn.update({"contract_reward_mult": m, "auction_tax_pct": t})
            cells.append("%9.3f" % (simulate(kn, cohort=cohort)["sink_to_faucet_ratio"] or 0.0))
        print("  %.2f  %s" % (m, "".join(cells)))


def suggest(base_knobs, cohort, target=1.0):
    gap = simulate(base_knobs, cohort=cohort)["gap_per_player_hour"]
    floor_knobs = dict(base_knobs)
    floor_knobs["contract_reward_mult"] = 0.0
    floor_ratio = simulate(floor_knobs, cohort=cohort)["sink_to_faucet_ratio"] or 0.0
    if floor_ratio < target:
        print("suggest: unreachable by contract rewards alone - even contract_reward_mult=0 gives sink/faucet %.3f" % floor_ratio)
        print("         the build needs ~%s more wheels of sinks per player-hour (repair, licences, storage rent, docs/04 §9)" % gap)
        return None
    lo, hi = 0.0, 1.5
    for _ in range(18):
        mid = (lo + hi) / 2.0
        kn = dict(base_knobs)
        kn["contract_reward_mult"] = mid
        ratio = simulate(kn, cohort=cohort)["sink_to_faucet_ratio"] or 0.0
        if ratio > target:
            lo = mid
        else:
            hi = mid
    mult = round((lo + hi) / 2.0, 3)
    kn = dict(base_knobs)
    kn["contract_reward_mult"] = mult
    res = simulate(kn, cohort=cohort)
    print("suggest: contract_reward_mult=%.3f -> sink/faucet %s (all else equal)" % (mult, res["sink_to_faucet_ratio"]))
    print("         or add ~%s wheels of sinks per player-hour at the current rewards" % gap)
    return mult


def housing_report(base_knobs, cohort, target=(0.25, 0.35)):
    """Compare the build with and without player housing (docs/19 §1.9): share of the sink gap closed."""
    off = dict(base_knobs)
    off["housing_enabled"] = 0
    on = dict(base_knobs)
    on["housing_enabled"] = 1
    a, b = simulate(off, cohort=cohort), simulate(on, cohort=cohort)
    gap = a["gap_per_player_hour"] or 0.0
    hs = b["housing"]["sink_per_player_hour"] or 0.0
    share = hs / gap if gap else 0.0
    print("housing report (docs/19 §1.9): cohort %d players x %d weeks" % (a["players"], a["weeks"]))
    print("  without housing: sink/faucet %s, gap %s wheels/player-hour" % (a["sink_to_faucet_ratio"], gap))
    print("  with housing:    sink/faucet %s, gap %s; housing sinks %s wheels/player-hour"
          % (b["sink_to_faucet_ratio"], b["gap_per_player_hour"], hs))
    print("  homes held at season end: %s" % b["housing"]["homes_by_path"])
    print("  housing sinks by key: " + ", ".join("%s=%d" % kv for kv in b["sinks"].items() if kv[0].startswith("housing_")))
    ok = target[0] <= share <= target[1]
    print("HOUSING: %s (closes %.0f%% of the gap; target %.0f..%.0f%%)" % ("PASS" if ok else "FAIL", share * 100, target[0] * 100, target[1] * 100))
    return 0 if ok else 1


# ---------------------------------------------------------------------------- synthetic ledger

def emit_ledger(path, players=4, hours=1.0, seed=7, inject_dupe=False, inject_drift=False):
    """Write a hoe-econ-ledger/1 JSONL shaped like UHoeEconomyLedgerSubsystem output."""
    rng = random.Random(seed)
    session = "20261205_120000_51a1ed9e"
    lines = [{"kind": "session_start", "entry": 0, "schema": "hoe-econ-ledger/1", "session": session,
              "started_utc": "2026-12-05T12:00:00Z", "map": "BorPassazh", "region": "AshPine",
              "knobs": {"starting_wheels": 40, "auction_tax_pct": 10}}]
    state = {"entry": 0, "tx": 1000, "mail": 1}
    names = ["Сверчок-%d" % (i + 1) for i in range(players)]
    wallet = {n: 40 for n in names}
    expected = dict(wallet)

    def add(kind, t, **fields):
        state["entry"] += 1
        line = {"kind": kind, "entry": state["entry"], "session": session, "t": round(t, 3)}
        line.update(fields)
        lines.append(line)

    def wdelta(t, who, delta, reason, flow, source):
        wallet[who] += delta
        expected[who] += delta
        add("wallet", t, wallet=who, delta=delta, reason=reason, flow=flow, source=source,
            balance=wallet[who], expected=expected[who])

    def tx(t, ttype, actor, **fields):
        state["tx"] += 1
        base = {"tx_id": state["tx"], "type": ttype, "actor": actor, "gross": 0, "faucet": 0, "sink": 0, "debug": 0, "escrow": 0}
        base.update(fields)
        add("tx", t, **base)
        return state["tx"]

    for n in names:
        add("baseline", 0.0, wallet=n, reason="start", flow="baseline", wheels=40, mail_wheels=0, delta=40)

    t, end = 0.0, hours * 3600.0
    while t < end:
        t += rng.uniform(20.0, 90.0)
        who = rng.choice(names)
        roll = rng.random()
        if roll < 0.45:
            wdelta(t, who, rng.choice(CONTRACT_REWARDS), "Сдача контракта кассы", "faucet", "contract_payout")
        elif roll < 0.60 and wallet[who] >= 15:
            wdelta(t, who, -15, "ExpeditionInsurance", "sink", "expedition_insurance")
        elif roll < 0.75 and wallet[who] >= 2:
            wdelta(t, who, -2, "Тариф почты-телеграфа", "sink", "postage")
            tx(t, "MAIL_PARCEL_RAIL", who, gross=2, mail_id=state["mail"])
            state["mail"] += 1
        elif roll < 0.95 and wallet[who] >= 30:
            price = rng.randint(12, 30)
            seller = rng.choice([x for x in names if x != who] or names)
            tax = max(1, int(round(price * 0.10)))
            wdelta(t, who, -price, "Покупка лота аукциона", "transfer", "auction_buy")
            mail_id = state["mail"]
            state["mail"] += 1
            add("mail_enqueue", t, wallet=seller, mail_id=mail_id, wheels=price - tax, item="None", count=0)
            tx(t, "AUCTION_BUY", who, counterparty=seller, gross=price, sink=tax, escrow=price - tax, mail_id=mail_id)
            add("mail_claim", t + 5.0, wallet=seller, mail_id=mail_id, wheels=price - tax, item="None", count=0)
            wdelta(t + 5.0, seller, price - tax, "Почта-телеграф", "transfer", "mail_claim")
            tx(t + 5.0, "MAIL_CLAIM", seller, gross=price - tax, note="messages=1")
        elif wallet[who] >= 10:
            wdelta(t, who, -10, "Взнос в казну цеха", "sink", "guild_treasury")
            tx(t, "GUILD_DEPOSIT_WHEELS", who, gross=10)

    if inject_dupe:
        last = [ln for ln in lines if ln.get("kind") == "tx"][-1]
        dup = dict(last)
        state["entry"] += 1
        dup["entry"] = state["entry"]
        lines.append(dup)
    if inject_drift:
        who = names[0]
        wallet[who] += 500  # money appears outside AddWheels -> next line shows balance != expected
        wdelta(end - 1.0, who, 1, "Сдача контракта кассы", "faucet", "contract_payout")
        add("audit", end - 0.5, reason="console", wallets=players, drift_count=1, drifts=[{"wallet": who}])

    add("audit", end, reason="session_end", wallets=players, drift_count=0 if not inject_drift else 1, drifts=[])
    add("session_end", end, duration_sec=end, tx_count=sum(1 for ln in lines if ln.get("kind") == "tx"), last_audit_drift=0)
    parent = os.path.dirname(os.path.abspath(path))
    if not os.path.isdir(parent):
        os.makedirs(parent)
    with open(path, "w", encoding="utf-8") as handle:
        for line in lines:
            handle.write(json.dumps(line, ensure_ascii=False) + "\n")
    return path


# ---------------------------------------------------------------------------- self-test

def self_test():
    sys.path.insert(0, HERE)
    import aggregate_econ_ledger as agg  # noqa: E402 (same folder)

    failures = []

    def case(name, cond):
        print("  [%s] %s" % ("ok" if cond else "FAIL", name))
        if not cond:
            failures.append(name)

    small = {"players": 40, "weeks": 2, "hours_per_week": 6, "seed": 3}
    a, b = simulate(cohort=small), simulate(cohort=small)
    case("deterministic for a fixed seed", a == b)
    case("wallets never negative", a["min_wallet_end"] >= 0)
    case("faucet and sink both positive", a["faucet_total"] > 0 and a["sink_total"] > 0)

    zero_rates = {key: 0.0 for key in DEFAULT_RATES}
    z = simulate(knobs={"season_finale_bonus": 0}, rates=zero_rates, cohort=small)
    case("no activity -> ratio None, verdict FAIL", z["sink_to_faucet_ratio"] is None and z["verdict"] == "FAIL")

    lo_tax = simulate(knobs={"auction_tax_pct": 5}, cohort=small)["sink_total"]
    hi_tax = simulate(knobs={"auction_tax_pct": 40}, cohort=small)["sink_total"]
    case("higher auction tax -> more sink", hi_tax > lo_tax)

    cheap = simulate(knobs={"contract_reward_mult": 0.3}, cohort=small)["sink_to_faucet_ratio"]
    rich = simulate(knobs={"contract_reward_mult": 1.0}, cohort=small)["sink_to_faucet_ratio"]
    case("lower contract rewards -> higher sink/faucet", cheap > rich)

    h_off = simulate(cohort=small)
    h_on = simulate(knobs={"housing_enabled": 1}, cohort=small)
    case("housing off by default (baseline unchanged)", h_off["housing"] is None)
    case("housing on -> more sink, wallets never negative",
         h_on["sink_total"] > h_off["sink_total"] and h_on["min_wallet_end"] >= 0)

    cpp = read_cpp_defaults()
    mismatch = {key: (DEFAULT_KNOBS[key], val) for key, val in cpp.items() if DEFAULT_KNOBS.get(key) != val}
    case("knob defaults mirror HoeCombatSettings.h (%d parsed)" % len(cpp), len(cpp) == 6 and not mismatch)
    if mismatch:
        print("      mismatch: %s" % mismatch)

    with tempfile.TemporaryDirectory() as root:
        clean = emit_ledger(os.path.join(root, "20261205_120000_51a1ed9e.jsonl"))
        s = agg.summarize(agg.collect([clean]))
        case("emitted clean ledger -> aggregator integrity PASS", s["integrity"] == "PASS" and s["tx_count"] > 0)

        d2 = os.path.join(root, "dupe")
        os.makedirs(d2)
        s = agg.summarize(agg.collect([emit_ledger(os.path.join(d2, "20261205_120000_51a1ed9e.jsonl"), inject_dupe=True)]))
        case("emitted ledger + injected dupe -> FAIL", s["integrity"] == "FAIL")

        d3 = os.path.join(root, "drift")
        os.makedirs(d3)
        s = agg.summarize(agg.collect([emit_ledger(os.path.join(d3, "20261205_120000_51a1ed9e.jsonl"), inject_drift=True)]))
        case("emitted ledger + injected drift -> FAIL", s["integrity"] == "FAIL")

    print("self-test: %s" % ("PASS" if not failures else "FAIL (%s)" % ", ".join(failures)))
    return 0 if not failures else 1


def _parse_value(text):
    try:
        return json.loads(text)
    except ValueError:
        return text


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", help="JSON file: {\"knobs\": {...}, \"rates\": {...}, \"cohort\": {...}}")
    parser.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                        help="override a knob, rate or cohort value (auction_tax_pct=15, players=500, rate.contract_payout=0.8)")
    parser.add_argument("--json", dest="json_out", help="write the result as JSON")
    parser.add_argument("--sweep", action="store_true", help="print sink/faucet over contract mult x auction tax")
    parser.add_argument("--suggest", action="store_true", help="find contract_reward_mult that hits sink/faucet 1.0")
    parser.add_argument("--emit-ledger", metavar="PATH", help="write a synthetic hoe-econ-ledger/1 JSONL")
    parser.add_argument("--inject-dupe", action="store_true", help="with --emit-ledger: repeat the last tx")
    parser.add_argument("--inject-drift", action="store_true", help="with --emit-ledger: wallet change outside the API")
    parser.add_argument("--housing", action="store_true", help="player housing report: share of the sink gap closed (docs/19 §1.9)")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.emit_ledger:
        path = emit_ledger(args.emit_ledger, inject_dupe=args.inject_dupe, inject_drift=args.inject_drift)
        print("synthetic ledger written: %s" % path)
        return 0

    knobs, rates, cohort = {}, {}, {}
    if args.config:
        with open(args.config, encoding="utf-8") as handle:
            cfg = json.load(handle)
        knobs.update(cfg.get("knobs", {}))
        rates.update(cfg.get("rates", {}))
        cohort.update(cfg.get("cohort", {}))
    for item in args.set:
        if "=" not in item:
            parser.error("--set expects KEY=VALUE, got %r" % item)
        key, value = item.split("=", 1)
        value = _parse_value(value)
        scope = None
        if "." in key:
            scope, key = key.split(".", 1)
        tables = (("knob", DEFAULT_KNOBS, knobs), ("rate", DEFAULT_RATES, rates), ("cohort", DEFAULT_COHORT, cohort))
        matches = [(name, dst) for name, src, dst in tables if key in src and scope in (None, name)]
        if len(matches) > 1:
            parser.error("ambiguous key %r: prefix it with knob./rate./cohort. (e.g. rate.%s=0.2)" % (key, key))
        if matches:
            matches[0][1][key] = value
        else:
            parser.error("unknown key %r (knob.: %s; rate.: %s; cohort.: %s)"
                         % (key, ", ".join(DEFAULT_KNOBS), ", ".join(DEFAULT_RATES), ", ".join(DEFAULT_COHORT)))

    if args.sweep:
        sweep(knobs, cohort)
        return 0
    if args.suggest:
        suggest(knobs, cohort)
        return 0
    if args.housing:
        return housing_report(knobs, cohort)

    res = simulate(knobs, rates, cohort)
    print_result(res)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            json.dump(res, handle, ensure_ascii=False, indent=2)
        print("result written: %s" % args.json_out)
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
