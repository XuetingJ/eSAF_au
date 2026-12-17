"""Sensitivity and comparison tables built on esaf_model (main Tables 3-6, Tables S16-S28).

Each function returns a list of dict rows, one list per table. Nothing here changes the headline model.
"""
from __future__ import annotations
import math
import esaf_model as m
from esaf_model import Settings, HEADLINE, P, F

X = {r["parameter"]: float(r["value"]) for r in m._read("sensitivity_inputs.csv")}
A, B, DISCOUNT = X["paired_wacc_a"], X["paired_wacc_b"], X["paired_discount"]
Q = m.OUTPUT_KG_H * P["operating_hours"]                         # kg eSAF / y at 8,088 h
CREDIT_USD = P["diesel_revenue"] + P["naphtha_revenue"]          # US$ million / y
LOCAL, GLOBAL, CROSS = "GROUP local main effects", "GROUP global-learning main effects", "GROUP cross-scale interactions"


def shares_2050(s: Settings = HEADLINE, prices=None, waccs=None):
    """2050 rows and shares; optional replacement price (A$/MWh) and WACC levels."""
    f = [prices or m.FACTORS[0], waccs or m.FACTORS[1], m.FACTORS[2], m.FACTORS[3]]
    rows = m.run(s, years=[2050], factors=f)
    return rows, m.factorial_shares(rows, f)


def percentiles(rows):
    import numpy as np
    return [float(v) for v in np.percentile([r["net_cost"] for r in rows], [10, 50, 90])]


def _share_cols(sh):
    return {"local_pct": sh[LOCAL], "learning_pct": sh[GLOBAL], "cross_scale_pct": sh[CROSS]}


# ---------------------------------------------------------------- Table S16
def accounting_tests():
    cases = [("Baseline: assumed purchased, process-ready CO2", HEADLINE),
             ("PEM recovery credited (-1.95 MW)", Settings(credit_pem=True)),
             ("Capture/compression-load add-back (+6.095 MW)", Settings(add_supplier_loads=True)),
             ("BOP allowance removed (-US$80 million)", Settings(include_bop=False))]
    out = []
    for name, s in cases:
        rows, sh = shares_2050(s); p10, _, p90 = percentiles(rows)
        out.append({"test": name, "central_2025": m.central(2025, s)["net_cost"], "central_2050": m.central(2050, s)["net_cost"],
                    "p10_2050": p10, "p90_2050": p90, **_share_cols(sh),
                    "n_electricity_largest_2050": sum(r["largest_gross_block"] == "electricity" for r in rows)})
    return out


# ---------------------------------------------------------------- Tables 4 and S17
def operating_hours():
    out = []
    for h in (4000, 5000, 6000, 7000, 8088):
        s = Settings(hours=h); row = {"hours": h}
        for y in (2025, 2050):
            c, ref = m.central(y, s), m.central(y)
            price = ref["electricity_price_AUD_per_MWh"]
            row[f"cost_{y}"] = c["net_cost"]
            row[f"matching_price_{y}"] = price - (c["net_cost"] - ref["net_cost"]) / c["gross_electricity_MWh_per_kg"]
        rows, sh = shares_2050(s)
        row |= _share_cols(sh)
        row["n_power_largest_2050"] = sum(r["largest_gross_block"] == "electricity" for r in rows)
        out.append(row)
    return out


# ---------------------------------------------------------------- Table S18 and Figure 4
def cost_change():
    c = {y: m.central(y) for y in (2025, 2030, 2050)}
    out = []
    for k in ("capital", "fixed_om", "electricity", "co2", "coproduct_credit", "net_cost"):
        v = {y: c[y][k] for y in c}
        out.append({"component": k, "2025": v[2025], "2030": v[2030], "2050": v[2050],
                    "change_2025_2030": v[2030] - v[2025], "change_2030_2050": v[2050] - v[2030],
                    "change_2025_2050": v[2050] - v[2025]})
    return out


# ---------------------------------------------------------------- Table S19
def deployment_tests():
    cases = [("Baseline", 1, 1), ("Lower electrolysis", .5, 1), ("Higher electrolysis", 2, 1),
             ("Lower synthesis", 1, .5), ("Higher synthesis", 1, 2), ("Both lower", .5, .5)]
    out = []
    for name, el, ft in cases:
        s = Settings(electrolysis_factor=el, ft_factor=ft); _, sh = shares_2050(s)
        out.append({"setting": name, "electrolysis_GW": m.ANNUAL[2050]["electrolysis_GW"] * el,
                    "ft_index": m.ANNUAL[2050]["ft_experience_index"] * ft,
                    "central_2050": m.central(2050, s)["net_cost"], **_share_cols(sh)})
    return out


# ---------------------------------------------------------------- Table S20 and Section S8.10
def stack_replacement():
    """Each outlay is discounted at 7% from its date, annualized over 30 years and divided by output."""
    life, r = P["economic_life"], m.CENTRAL[1]
    by_hours = X["stack_life_hours"] / P["operating_hours"]
    ael_2025 = m.installed_capital(2025, *m.CENTRAL[2:])["ael"]
    outlays = [("Cahyono et al. unit cost", X["stack_cost"] * P["load_electrolysis"] * F),
               ("15% of initial AEL capital", X["stack_share_low"] * ael_2025),
               ("20% of initial AEL capital", X["stack_share_high"] * ael_2025)]
    out = []
    for name, cost in outlays:
        for label, interval in (("10 years", X["stack_life_years"]), ("50,000 operating hours", by_hours)):
            dates = [interval * i for i in range(1, math.ceil(life / interval)) if interval * i < life]
            added = cost * sum((1 + r) ** -t for t in dates) * m.crf(r) / Q
            out.append({"outlay_basis": name, "stack_life": label, "events": len(dates), "outlay_MAUD": cost / 1e6,
                        "added_cost": added, "central_2025": m.central(2025)["net_cost"] + added,
                        "central_2050": m.central(2050)["net_cost"] + added})
    return out


# ---------------------------------------------------------------- Table S21
def co2_price_test():
    s = Settings(co2_price_factor=X["co2_price_test_factor"])
    return [{"year": y, "base_price": m.co2_price(y), "higher_price": m.co2_price(y, s),
             "added_cost": m.central(y, s)["net_cost"] - m.central(y)["net_cost"],
             "central_cost": m.central(y, s)["net_cost"]} for y in (2025, 2050)]


# ---------------------------------------------------------------- Tables 5 and S22, draft 2027 IASR test
def range_tests():
    base = [m.electricity_price(2050, p) for p in m.FACTORS[0]]
    off = [m.electricity_price(2025, p) - m.electricity_price(2025, "Central") for p in m.FACTORS[0]]
    kept = [base[1] + d for d in off]
    w, w579 = m.FACTORS[1], [.05, .07, .09]
    cases = [("Baseline", base, w), ("2025 price offsets retained", kept, w),
             ("Symmetric +/-20", [105, 125, 145], w), ("Symmetric +/-10", [115, 125, 135], w),
             ("Symmetric +/-5", [120, 125, 130], w), ("Baseline prices, 5/7/9% WACC", base, w579),
             ("Symmetric +/-5, 5/7/9% WACC", [120, 125, 130], w579),
             ("Baseline prices, draft 2027 IASR 4.5/7.5/10% rates", base, [.045, .075, .10])]
    out = []
    for name, p, wacc in cases:
        _, sh = shares_2050(prices=p, waccs=wacc)
        out.append({"design": name, "price_low": p[0], "price_central": p[1], "price_high": p[2],
                    "wacc_low": wacc[0], "wacc_central": wacc[1], "wacc_high": wacc[2],
                    "central_2050": m.state(2050, p[1], wacc[1], *m.CENTRAL[2:])["net_cost"],
                    "electricity_pct": sh["electricity"], "wacc_pct": sh["wacc"], "ael_pct": sh["ael"], "ft_pct": sh["ft"],
                    **_share_cols(sh), "variance": sh["variance_AUD2_per_kg2"],
                    "marginal_electricity_gap": (p[2] - p[0]) * m.electricity_per_kg(2050)})
    return out


def equal_share_half_widths():
    """Half-width d at which symmetric prices make local and learning main effects equal (Section S5)."""
    e = m.electricity_per_kg(2050); out = []
    for waccs in (m.FACTORS[1], [.05, .07, .09]):
        sh = shares_2050(waccs=waccs)[1]; v = sh["variance_AUD2_per_kg2"] / 100
        out.append({"wacc_levels": "/".join(f"{100 * x:g}" for x in waccs),
                    "half_width_AUD_per_MWh": math.sqrt(3 * v * (sh[GLOBAL] - sh["wacc"]) / 2) / e})
    return out


# ---------------------------------------------------------------- Table S23
def central_inputs():
    out = []
    for y in (2025, 2030, 2040, 2050):
        k, c = m.installed_capital(y, *m.CENTRAL[2:]), m.central(y)
        out.append({"year": y, "ael_MAUD": k["ael"] / 1e6, "synthesis_MAUD": k["synthesis"] / 1e6, "bop_MAUD": k["bop"] / 1e6,
                    "annualized_capital": c["capital"], "ael_kWh_per_kg_stream": c["electrolyzer_kWh_per_kg_H2_rich_stream"],
                    "gross_kWh_per_kg": 1000 * c["gross_electricity_MWh_per_kg"],
                    "electricity_price": c["electricity_price_AUD_per_MWh"], "co2_price": m.co2_price(y), "net_cost": c["net_cost"]})
    return out


# ---------------------------------------------------------------- Table S24
def price_for_2025_cost():
    """Electricity price at which the central 2050 cost equals its 2025 level."""
    c = m.central(2050)
    return c["electricity_price_AUD_per_MWh"] + (m.central(2025)["net_cost"] - c["net_cost"]) / c["gross_electricity_MWh_per_kg"]


def price_levels():
    ref = m.central(2025)["net_cost"]; out = []
    for p in (60, 80, 104, 120, 125, 130, 141, price_for_2025_cost(), 152):
        c = m.central(2050, elec=p)["net_cost"]
        out.append({"price": p, "central_2050": c, "change_from_2025": c - ref})
    return out


# ---------------------------------------------------------------- Table S25
def structural_tests():
    cases = [("Baseline", HEADLINE), ("50% AEL pass-through", Settings(ael_pass_through=.5)),
             ("75% AEL pass-through", Settings(ael_pass_through=.75)),
             ("2025 fixed O&M floor", Settings(hold_fixed_om_2025=True)),
             ("Synthesis/BOP US$80 million / US$50 million", Settings(synthesis_capex=80, bop_capex=50)),
             ("Synthesis/BOP US$160 million / US$120 million", Settings(synthesis_capex=160, bop_capex=120)),
             ("No performance improvement", Settings(performance_improvement=False)),
             ("AEL sized to reduced load", Settings(size_ael_to_load=True)),
             ("Half credit", Settings(coproduct_fraction=.5)), ("Zero credit", Settings(coproduct_fraction=0.0))]
    out = [{"setting": n, "central_2050": m.central(2050, s)["net_cost"], **_share_cols(shares_2050(s)[1])} for n, s in cases]
    kept = next(r for r in range_tests() if r["design"] == "2025 price offsets retained")
    out.append({"setting": kept["design"], **{k: kept[k] for k in ("central_2050", "local_pct", "learning_pct", "cross_scale_pct")}})
    return out


# ---------------------------------------------------------------- Tables 6, S26, S27, S28 and Figure 6
PAIRED_CASES = [   # (label, Settings, AEL learning, FT learning)
    ("reference", HEADLINE, .05, .05), ("reference", HEADLINE, .132, .05), ("reference", HEADLINE, .18, .05),
    ("No residual BOP", Settings(include_bop=False), .132, .05),
    ("50% AEL pass-through", Settings(ael_pass_through=.5), .132, .05),
    ("6,000 h/y", Settings(hours=6000), .132, .05), ("7,000 h/y", Settings(hours=7000), .132, .05),
    ("AEL cost US$2,000/kW", Settings(ael_cost=2000), .132, .05), ("AEL cost US$2,600/kW", Settings(ael_cost=2600), .132, .05),
    ("Synthesis US$80 million", Settings(synthesis_capex=80), .132, .05),
    ("Synthesis US$160 million", Settings(synthesis_capex=160), .132, .05),
    ("Residual BOP US$50 million", Settings(bop_capex=50), .132, .05),
    ("Residual BOP US$120 million", Settings(bop_capex=120), .132, .05),
    ("Synthesis/BOP US$80 million / US$50 million", Settings(synthesis_capex=80, bop_capex=50), .132, .05),
    ("Synthesis/BOP US$160 million / US$120 million", Settings(synthesis_capex=160, bop_capex=120), .132, .05),
    ("reference", HEADLINE, .132, 0.0), ("reference", HEADLINE, .132, .10),
    ("AEL sized to reduced load", Settings(size_ael_to_load=True), .132, .05),
    ("GenCost AEL path: current policies", Settings(gencost_path="current_policies"), .132, .05),
    ("GenCost AEL path: net zero by 2050", Settings(gencost_path="nze_by_2050"), .132, .05),
    ("GenCost AEL path: net zero post 2050", Settings(gencost_path="nze_post_2050"), .132, .05),
    ("63% LHV, capacity fixed", Settings(lhv_efficiency=X["iea_lhv_efficiency"]), .132, .05),
    ("63% LHV, capacity resized", Settings(lhv_efficiency=X["iea_lhv_efficiency"], resize_to_efficiency=True), .132, .05)]


def paired(year, ael_lr, ft_lr, s: Settings = HEADLINE):
    """Project A (10% WACC, A$10/MWh discount) against project B (7% WACC, central price), Section S8.8."""
    p = m.electricity_price(year, "Central")
    a = m.state(year, p - DISCOUNT, A, ael_lr, ft_lr, s)["net_cost"]
    b = m.state(year, p, B, ael_lr, ft_lr, s)["net_cost"]
    return {"cost_A": a, "cost_B": b, "gap_A_minus_B": a - b,
            "required_discount": m.required_discount(year, ael_lr, ft_lr, s, A, B)}


def paired_projects():
    """Annual series. The label "reference" marks the baseline design; it covers all nine learning pairs."""
    cases = [("reference", HEADLINE, a, f) for a in m.FACTORS[2] for f in m.FACTORS[3]]
    cases += [c for c in PAIRED_CASES if c[0] != "reference"]
    return [{"setting": n, "ael_learning_rate": a, "ft_learning_rate": f, "year": y, **paired(y, a, f, s)}
            for n, s, a, f in cases for y in m.YEARS]


def first_advantage(ael_lr, ft_lr, s):
    """First year with a strictly negative A minus B gap, or None."""
    return next((y for y in m.YEARS if paired(y, ael_lr, ft_lr, s)["gap_A_minus_B"] < 0), None)


def paired_summary():
    out = []
    for n, s, a, f in PAIRED_CASES:
        end = paired(2050, a, f, s)
        at_6000 = paired(2050, a, f, m.replace(s, hours=6000))["required_discount"]
        out.append({"setting": n, "ael_learning_rate": a, "ft_learning_rate": f,
                    "first_year_A_cheaper": first_advantage(a, f, s) or "None",
                    "required_discount_2050": end["required_discount"], "required_discount_2050_at_6000h": at_6000,
                    "gap_2050": end["gap_A_minus_B"]})
    return out


def break_even_hours():
    """Annual hours at which the A$10/MWh discount is just enough in 2050 (central case)."""
    return P["operating_hours"] * m.required_discount(2050) / DISCOUNT


def efficiency_tests():
    e63 = X["iea_lhv_efficiency"]
    cases = [("Reference (50.4%)", HEADLINE), ("63%, fixed capacity", Settings(lhv_efficiency=e63)),
             ("63%, scaled capacity", Settings(lhv_efficiency=e63, resize_to_efficiency=True))]
    out = []
    for n, s in cases:
        end = paired(2050, *m.CENTRAL[2:], s)
        out.append({"case": n, "initial_lhv_efficiency": s.lhv_efficiency or m.REFERENCE_LHV,
                    "installed_ael_MW": P["load_electrolysis"] * (m._efficiency_scale(s) if s.resize_to_efficiency else 1),
                    "central_2025": m.central(2025, s)["net_cost"], "central_2030": m.central(2030, s)["net_cost"],
                    "central_2050": m.central(2050, s)["net_cost"], "required_discount_2050": end["required_discount"],
                    "gap_2050": end["gap_A_minus_B"], "first_year_A_cheaper": first_advantage(*m.CENTRAL[2:], s) or "None"})
    return out


def break_even_efficiency(lo=.50, hi=.70):
    """Initial LHV efficiency that makes the 2050 gap zero with capacity resized (bisection, Section S8.10)."""
    gap = lambda x: paired(2050, *m.CENTRAL[2:], Settings(lhv_efficiency=x, resize_to_efficiency=True))["gap_A_minus_B"]
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if gap(mid) < 0 else (lo, mid)
    return (lo + hi) / 2


def gencost_paths():
    kw, out = P["load_electrolysis"] * 1000, []
    doublings = math.log2(m.ANNUAL[2050]["electrolysis_GW"] / P["ael_reference_experience"])
    for n, g in (("This study", None), ("GenCost, current policies", "current_policies"),
                 ("GenCost, net zero by 2050", "nze_by_2050"), ("GenCost, net zero post 2050", "nze_post_2050")):
        s = Settings(gencost_path=g)
        unit = {y: m.installed_capital(y, *m.CENTRAL[2:], s)["ael"] / kw for y in (2025, 2030, 2040, 2050)}
        out.append({"ael_cost_path": n, **{f"AUD_per_kW_{y}": v for y, v in unit.items()},
                    "central_2025": m.central(2025, s)["net_cost"], "central_2050": m.central(2050, s)["net_cost"],
                    "required_discount_2050": m.required_discount(2050, s=s),
                    "implied_learning_rate": 1 - (unit[2050] / unit[2025]) ** (1 / doublings)})
    return out


# ---------------------------------------------------------------- Table 3 and Section S8.9
def reference_reconciliation():
    """Stepwise move from the converted source MFSP to the 2025 central cost, A$/kg."""
    net = X["source_gross_load"] - P["pem_recovery"]; rate = m.crf(B) + P["fixed_om_fraction"]
    price_src, price = X["source_electricity_price"] * F, m.electricity_price(2025, "Central")
    per_kg = lambda mw, p: mw * p / m.OUTPUT_KG_H
    capital = lambda usd_m: rate * usd_m * 1e6 * F / Q
    total = capital(X["source_total_investment"]) + per_kg(net, price_src) - CREDIT_USD * 1e6 * F / Q
    steps = [("Converted source MFSP", X["source_mfsp"] * F)]
    steps.append(("Unexplained difference after applying study accounting to reference inputs", total))
    total += per_kg(net, price - price_src); steps.append(("Set power price to A$104/MWh at source net load", total))
    total -= per_kg(m.SUPPLIER_MW, price); steps.append(("Exclude capture and CO2 compression load", total))
    total += per_kg(P["pem_recovery"], price); steps.append(("Remove PEM recovery credit", total))
    total += m.central(2025)["co2"]; steps.append(("Charge for purchased CO2-rich feed", total))
    study = sum(m.installed_capital(2025, *m.CENTRAL[2:]).values()) / F / 1e6
    total += capital(study) - capital(X["source_total_investment"])
    steps.append(("Apply study capital for recovery and fixed O&M", total))
    return [{"calculation": n, "change": c - steps[i - 1][1] if i else "", "cost": c} for i, (n, c) in enumerate(steps)]


def reference_checks():
    """Single-value checks quoted in the text (Sections 2.2, 3.1, 4.2, S1, S3, S5, S8.8-S8.10)."""
    net = X["source_gross_load"] - P["pem_recovery"]
    revenue = X["source_mfsp"] * Q / 1e6 + CREDIT_USD
    elec_reported = X["source_opex_fig10"] * X["source_electricity_share_of_opex"]
    elec_net = net * P["operating_hours"] * X["source_electricity_price"] / 1e6
    contained = P["co2_rich_stream_source"] * P["co2_mass_fraction"] / P["co2_rich_stream"]
    alloc = X["energy_allocation_esaf"] / X["energy_allocation_total"]
    gross = lambda y: m.central(y)["net_cost"] - m.central(y)["coproduct_credit"]
    k = {y: m.installed_capital(y, *m.CENTRAL[2:])["ael"] for y in (2025, 2030, 2050)}
    floors = [(y, a, f) for y in m.YEARS for a in m.FACTORS[2] for f in m.FACTORS[3]
              if m.multiplier(m.ANNUAL[y]["ft_experience_index"], f) < P["synthesis_cost_floor"]]
    vals = {
        "reference_lhv_efficiency": m.REFERENCE_LHV,
        "implied_source_revenue_MUSD": revenue,
        "source_revenue_shortfall_MUSD": X["source_opex_fig10"] - revenue,
        "source_electricity_reported_MUSD": elec_reported,
        "source_electricity_at_net_load_MUSD": elec_net,
        "source_electricity_gap_AUD_per_kg": (elec_reported - elec_net) * 1e6 * F / Q,
        "source_investment_without_capture_MUSD": X["source_total_investment"] * (1 - X["source_capture_share_of_investment"]),
        "study_capital_2025_MUSD": sum(m.installed_capital(2025, *m.CENTRAL[2:]).values()) / F / 1e6,
        "energy_allocated_cost_2025": gross(2025) * alloc,
        "energy_allocated_cost_2050": gross(2050) * alloc,
        "contained_co2_change_2025": m.central(2025)["co2"] * (contained - 1),
        "contained_co2_change_2050": m.central(2050)["co2"] * (contained - 1),
        "share_of_ael_capital_reduction_by_2030": (k[2025] - k[2030]) / (k[2025] - k[2050]),
        "minimum_ael_cost_AUD_per_kW": min(m.installed_capital(2050, a, 0.0)["ael"] for a in m.FACTORS[2]) / (P["load_electrolysis"] * 1000),
        "synthesis_floor_first_year": min(y for y, _, _ in floors),
        "synthesis_floor_case_years": 9 * len(floors),
        "price_matching_2025_cost_in_2050": price_for_2025_cost(),
        "break_even_hours_2050": break_even_hours(),
        "break_even_lhv_efficiency": break_even_efficiency(),
    }
    vals |= {f"equal_share_half_width_wacc_{r['wacc_levels']}": r["half_width_AUD_per_MWh"] for r in equal_share_half_widths()}
    return [{"quantity": n, "value": v} for n, v in vals.items()]


# ---------------------------------------------------------------- Figure 3
def trajectories():
    resized = Settings(lhv_efficiency=X["iea_lhv_efficiency"], resize_to_efficiency=True)
    return [{"year": y, "central": m.central(y)["net_cost"], "low_cost_contract": m.central(y, elec="Low")["net_cost"],
             "lhv_63pct_resized": m.central(y, resized)["net_cost"]} for y in m.YEARS]
