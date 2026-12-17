"""Annual plant-gate techno-economic model of Australian eSAF production, 2025-2050.

Implements Eqs. (1)-(3) of the manuscript and Eqs. (S1)-(S9), (Pa) and (Pb) of the Supplementary
Information. All inputs are read from data/. Monetary values are real 2026 Australian dollars (A$).

Electrolyzer intensity is stored per kg of H2-RICH STREAM (the reference-plant basis, 74.11 wt% H2).
Divide by P["h2_mass_fraction"] for kWh per kg of contained H2.
"""
from __future__ import annotations
import csv, itertools, math
from dataclasses import dataclass, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "data"
YEARS = list(range(2025, 2051))


def _read(name):
    with open(INPUTS / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


P = {r["parameter"]: float(r["value"]) for r in _read("parameters.csv")}
ANNUAL = {int(r["year"]): {k: float(v) for k, v in r.items() if k != "year"} for r in _read("annual_inputs.csv")}
DOM = {int(r["year"]): r for r in _read("domestic_experience.csv")}
GENCOST = {int(r["year"]): {k: float(v) for k, v in r.items() if k != "year"} for r in _read("gencost_ael_capex.csv")}
LEVELS = {r["factor"]: r["levels"].split(";") for r in _read("factor_levels.csv")}
FACTORS = [LEVELS["electricity_path"],
           [float(x) for x in LEVELS["wacc"]],
           [float(x) for x in LEVELS["ael_learning_rate"]],
           [float(x) for x in LEVELS["ft_learning_rate"]]]
FACTOR_NAMES = ["electricity_path", "wacc", "ael_learning_rate", "ft_learning_rate"]
CENTRAL = ("Central", 0.07, 0.132, 0.05)

F = P["monetary_factor"]                                        # A$(2026) per US$(2024)
OUTPUT_KG_H = P["esaf_output_rate"] * 1000                      # kg eSAF / h
H2_STREAM_KG_H = P["h2_rich_stream"] * 1000                     # kg H2-rich stream / h
PERF0 = P["load_electrolysis"] / P["h2_rich_stream"]            # kWh / kg H2-rich stream, 2025
REFERENCE_LHV = (H2_STREAM_KG_H * P["h2_mass_fraction"] * P["h2_lhv"]) / (P["load_electrolysis"] * 1000)
AUX_MW = P["load_electrolyzer_cooling"] + P["load_syngas_compression"]         # on-site auxiliary load
SUPPLIER_MW = P["load_psa_co2_capture"] + P["load_co2_compression"]            # excluded from the headline


@dataclass(frozen=True)
class Settings:
    """Accounting and structural choices. The defaults are the headline specification."""
    # accounting tests (Table S16)
    credit_pem: bool = False             # net 1.95 MW of PEM recovery against purchases
    add_supplier_loads: bool = False     # add the 6.095 MW capture and compression load to plant electricity
    include_bop: bool = True             # False removes the US$80 million residual BOP allowance
    # operation (Table S17)
    hours: float = P["operating_hours"]
    # capital allowances, US$(2024) (Tables S25, S26)
    ael_cost: float = P["ael_installed_cost"]       # US$/kW
    synthesis_capex: float = P["synthesis_capex"]   # US$ million
    bop_capex: float = P["bop_capex"]               # US$ million
    ael_pass_through: float = 1.0        # share of the modeled AEL capital reduction that reaches the plant
    gencost_path: str | None = None      # replace the AEL capital path with a GenCost series (Table S28)
    # performance and sizing (Tables S25-S27)
    performance_improvement: bool = True
    size_ael_to_load: bool = False       # scale the AEL package with its annual load relative to 2025
    lhv_efficiency: float | None = None  # initial LHV efficiency; None keeps the reference load
    resize_to_efficiency: bool = False   # also scale the installed AEL capacity by the same ratio
    # other structural tests
    hold_fixed_om_2025: bool = False     # keep annual fixed O&M at its 2025 level
    coproduct_fraction: float = 1.0
    co2_price_factor: float = 1.0
    # deployment stress tests (Table S19): multiply the experience ratios
    electrolysis_factor: float = 1.0
    ft_factor: float = 1.0


HEADLINE = Settings()


def crf(r, n=P["economic_life"]):
    """Capital-recovery factor (Eq. S3)."""
    return r * (1 + r) ** n / ((1 + r) ** n - 1)


def multiplier(ratio, lr):
    """Experience-curve multiplier (X/X0)^(-b), b = -ln(1-LR)/ln 2 (Eqs. 2-3)."""
    return ratio ** (math.log(1 - lr) / math.log(2))


def electricity_price(year, path):
    """A$/MWh. `path` is Low, Central or High, or a number used as the price itself."""
    if isinstance(path, str):
        return ANNUAL[year][f"electricity_{path.lower()}_AUD_per_MWh"]
    return float(path)


def electrolyzer_intensity(year, s: Settings = HEADLINE):
    """kWh per kg of H2-rich stream (Eq. Pa). A new initial efficiency scales the path and its floor."""
    ratio = ANNUAL[year]["electrolysis_GW"] / P["ael_reference_experience"] * s.electrolysis_factor
    u = max(P["ael_performance_floor"], PERF0 * multiplier(ratio, P["ael_performance_improvement"])) \
        if s.performance_improvement else PERF0
    return u * _efficiency_scale(s)


def _efficiency_scale(s):
    return 1.0 if s.lhv_efficiency is None else REFERENCE_LHV / s.lhv_efficiency


def auxiliary_mw(s: Settings = HEADLINE):
    return AUX_MW + (SUPPLIER_MW if s.add_supplier_loads else 0.0) - (P["pem_recovery"] if s.credit_pem else 0.0)


def electricity_per_kg(year, s: Settings = HEADLINE):
    """Gross electricity use e_t, MWh per kg of neat eSAF."""
    return (electrolyzer_intensity(year, s) * H2_STREAM_KG_H / 1000 + auxiliary_mw(s)) / OUTPUT_KG_H


def co2_price(year, s: Settings = HEADLINE):
    """A$ per tonne of CO2-rich feed (Eq. Pb)."""
    ratio = ANNUAL[year]["point_capture_Mt_per_y"] / P["co2_reference_experience"]
    return max(P["co2_price_floor"], P["co2_price"] * multiplier(ratio, P["co2_learning_rate"])) * s.co2_price_factor


def installed_capital(year, ael_lr, ft_lr, s: Settings = HEADLINE, bop_local_units=None):
    """Installed AEL, synthesis/upgrading and residual BOP capital, A$ (Eqs. 2 and S2)."""
    ael_ratio = ANNUAL[year]["electrolysis_GW"] / P["ael_reference_experience"] * s.electrolysis_factor
    ft_ratio = ANNUAL[year]["ft_experience_index"] / P["ft_reference_experience"] * s.ft_factor
    if s.gencost_path:
        ael_unit = GENCOST[year][s.gencost_path]                               # A$/kW
    else:
        base = s.ael_cost * F
        learned = max(P["ael_cost_floor"], base * multiplier(ael_ratio, ael_lr))
        ael_unit = base - s.ael_pass_through * (base - learned)
    kw = P["load_electrolysis"] * 1000
    if s.resize_to_efficiency:
        kw *= _efficiency_scale(s)
    if s.size_ael_to_load:
        kw *= electrolyzer_intensity(year, s) / (PERF0 * _efficiency_scale(s))
    k_syn = s.synthesis_capex * 1e6 * F * max(P["synthesis_cost_floor"], multiplier(ft_ratio, ft_lr))
    k_bop = s.bop_capex * 1e6 * F if s.include_bop else 0.0
    if bop_local_units is not None:      # local BOP learning diagnostic (Section S6.1)
        k_bop *= max(P["bop_cost_floor"], multiplier(bop_local_units, P["bop_local_learning_diagnostic"]))
    return {"ael": kw * ael_unit, "synthesis": k_syn, "bop": k_bop}


def state(year, elec, wacc, ael_lr, ft_lr, s: Settings = HEADLINE, bop_local_units=None):
    """One annual plant-gate cost state (Eqs. 1 and S1-S6). Returns A$/kg blocks and net cost."""
    q = OUTPUT_KG_H * s.hours                                                  # kg eSAF / y
    k = installed_capital(year, ael_lr, ft_lr, s, bop_local_units)
    K = sum(k.values())
    K_om = sum(installed_capital(2025, ael_lr, ft_lr, s).values()) if s.hold_fixed_om_2025 else K
    e = electricity_per_kg(year, s)
    price = electricity_price(year, elec)
    # co-product revenue scales with hours, so the credit per kg is fixed (Section S2.1)
    credit = (P["diesel_revenue"] + P["naphtha_revenue"]) * 1e6 * F / (OUTPUT_KG_H * P["operating_hours"])
    blocks = {"capital": K * crf(wacc) / q, "electricity": e * price,
              "co2": P["co2_rich_stream"] / OUTPUT_KG_H * co2_price(year, s),
              "fixed_om": K_om * P["fixed_om_fraction"] / q,
              "coproduct_credit": -credit * s.coproduct_fraction}
    gross = {n: v for n, v in blocks.items() if n != "coproduct_credit"}
    u = electrolyzer_intensity(year, s)
    return {"year": year, "electricity_path": elec, "electricity_price_AUD_per_MWh": price, "wacc": wacc,
            "ael_learning_rate": ael_lr, "ft_learning_rate": ft_lr, **blocks, "net_cost": sum(blocks.values()),
            "largest_gross_block": max(gross, key=gross.get),
            "electricity_exceeds_capital_plus_om": blocks["electricity"] > blocks["capital"] + blocks["fixed_om"],
            "electrolyzer_kWh_per_kg_H2_rich_stream": u,
            "electrolyzer_kWh_per_kg_contained_H2": u / P["h2_mass_fraction"],
            "gross_electricity_MWh_per_kg": e, "installed_capital_AUD": K}


def run(s: Settings = HEADLINE, years=YEARS, factors=FACTORS):
    """All 81 cases for each year (2,106 case-years by default)."""
    return [state(y, *c, s=s) for y in years for c in itertools.product(*factors)]


def central(year, s: Settings = HEADLINE, elec="Central"):
    """Central case: 7% WACC, 13.2% AEL learning and 5% FT learning."""
    return state(year, elec, *CENTRAL[1:], s=s)


def factorial_shares(rows, factors=FACTORS):
    """Balanced 3^4 decomposition of the between-case sum of squares for one year (Section S5).
    `rows` are the 81 states in itertools.product order. Returns shares (%) and the variance."""
    import numpy as np
    arr = np.array([r["net_cost"] for r in rows]).reshape([len(f) for f in factors])
    g = arr.mean(); total = ((arr - g) ** 2).sum()
    names = ["electricity", "wacc", "ael", "ft"]; eff = {}
    for k in range(1, 5):
        for sub in itertools.combinations(range(4), k):
            other = tuple(i for i in range(4) if i not in sub)
            e = (arr.mean(axis=other, keepdims=True) if other else arr) - g
            for k2 in range(1, k):
                for s2 in itertools.combinations(sub, k2):
                    e = e - eff[s2]
            eff[sub] = np.broadcast_to(e, arr.shape)
    ss = {sub: float((v ** 2).sum()) for sub, v in eff.items()}
    share = {" x ".join(names[i] for i in sub): 100 * v / total for sub, v in ss.items()}
    share["GROUP local main effects"] = share["electricity"] + share["wacc"]
    share["GROUP global-learning main effects"] = share["ael"] + share["ft"]
    share["GROUP cross-scale interactions"] = sum(
        100 * v / total for sub, v in ss.items() if set(sub) & {0, 1} and set(sub) & {2, 3})
    share["variance_AUD2_per_kg2"] = float(arr.var())
    return share


def required_discount(year, ael_lr=CENTRAL[2], ft_lr=CENTRAL[3], s: Settings = HEADLINE, wacc_a=0.10, wacc_b=0.07):
    """Break-even power discount, A$/MWh: [CRF(a) - CRF(b)] K / (Q e) (Section 2.5).
    Independent of the electricity price level."""
    K = sum(installed_capital(year, ael_lr, ft_lr, s).values())
    return (crf(wacc_a) - crf(wacc_b)) * K / (OUTPUT_KG_H * s.hours) / electricity_per_kg(year, s)


def timing_diagnostic(year, s: Settings = HEADLINE):
    """Delayed-minus-early unit cost (Eq. S9), central case, without and with 5% local BOP learning."""
    d = DOM[year]
    early = state(year, *CENTRAL, s=s, bop_local_units=float(d["early_units"]))["net_cost"]
    delayed = state(year, *CENTRAL, s=s, bop_local_units=float(d["delayed_units"]))["net_cost"]
    return {"year": year, "no_local_learning": 0.0, "local_bop_5pct": delayed - early,
            "early_cost_local": early, "delayed_cost_local": delayed}
