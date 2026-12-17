"""Check that the model reproduces the values reported in the manuscript and Supplementary Information.

Each check lists reported values as printed (strings), so the comparison uses the printed number of decimals.
"""
import math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import esaf_model as m
import extended as x

results = []


def check(where, got, want):
    """`want` is a space-separated string of printed values; a word such as None is compared as text."""
    got = list(got) if isinstance(got, (list, tuple, np.ndarray)) else [got]
    want = want.replace("\u2212", "-").split(); ok = len(got) == len(want)
    for g, w in zip(got, want):
        try:
            d = len(w.split(".")[1]) if "." in w else 0
            ok &= abs(float(g) - float(w)) <= 0.5 * 10 ** -d + 1e-9
        except ValueError:
            ok &= str(g) == w
    results.append(ok)
    shown = " ".join(f"{g:.6g}" if isinstance(g, float) else str(g) for g in got)
    print(f"{'PASS' if ok else 'FAIL'}  {where}: {shown}" + ("" if ok else f"   reported: {' '.join(want)}"))


def col(table, *keys): return [r[k] for r in table for k in keys]


rows = m.run(); by = {y: [r for r in rows if r["year"] == y] for y in m.YEARS}
c = {y: m.central(y) for y in m.YEARS}
cost = {y: np.array([r["net_cost"] for r in by[y]]) for y in m.YEARS}
sh = {y: m.factorial_shares(by[y]) for y in m.YEARS}
L, G, X = x.LOCAL, x.GLOBAL, x.CROSS
low = {y: m.central(y, elec="Low")["net_cost"] for y in m.YEARS}
k = {y: m.installed_capital(y, *m.CENTRAL[2:]) for y in m.YEARS}
ref = {r["quantity"]: r["value"] for r in x.reference_checks()}

# ---- Abstract, Sections 3.1-3.2, Tables S4, S5, S18, S23, Figures 3-4
check("Central cost 2025/2030/2040/2050", [c[y]["net_cost"] for y in (2025, 2030, 2040, 2050)], "13.00 9.80 10.50 11.53")
check("Low-cost contract 2025/2050", [low[2025], low[2050]], "11.91 6.70")
check("Full range width 2025/2050", [np.ptp(cost[2025]), np.ptp(cost[2050])], "5.50 10.12")
check("2050 P10/median/P90", np.percentile(cost[2050], [10, 50, 90]), "6.46 11.62 13.80")
check("2050 ordered costs 9/41/73", np.sort(cost[2050])[[8, 40, 72]], "6.46 11.62 13.80")
check("2050 min/max", [cost[2050].min(), cost[2050].max()], "5.46 15.58")
check("Distinct costs in 2025", len(set(np.round(cost[2025], 9))), "9")
check("2050 cases: electricity largest; above capital plus O&M",
      [sum(r["largest_gross_block"] == "electricity" for r in by[2050]), sum(r["electricity_exceeds_capital_plus_om"] for r in by[2050])], "81 78")
check("Table S18", [r[h] for r in x.cost_change() if r["component"] != "co2" for h in list(r)[1:]],
      "3.99 2.88 2.13 -1.11 -0.75 -1.86  1.48 1.07 0.79 -0.41 -0.28 -0.69  8.13 6.48 9.28 -1.65 2.81 1.15 "
      "-1.50 -1.50 -1.50 0.00 0.00 0.00  13.00 9.80 11.53 -3.20 1.72 -1.48")
check("Table S18 CO2 row", [r[h] for r in x.cost_change() if r["component"] == "co2" for h in list(r)[1:]], "0.905 0.878 0.824 -0.027 -0.054 -0.081")
eq = {y: c[y]["capital"] + c[y]["fixed_om"] for y in c}
check("Equipment savings before/after 2030", [eq[2025] - eq[2030], eq[2030] - eq[2050]], "1.52 1.03")
e = {y: c[y]["gross_electricity_MWh_per_kg"] for y in c}
check("Electricity price and intensity terms, 2025-2050", [21 * (e[2025] + e[2050]) / 2, (e[2050] - e[2025]) * 114.5], "1.60 -0.45")
check("AEL load 2025/2050 (MW)", [c[y]["electrolyzer_kWh_per_kg_H2_rich_stream"] * 3.84 for y in (2025, 2050)], "188.28 178.50")
check("AEL use per kg stream 2025/2050", [c[y]["electrolyzer_kWh_per_kg_H2_rich_stream"] for y in (2025, 2050)], "49.03 46.48")
check("AEL use per kg contained H2 2025/2050", [c[y]["electrolyzer_kWh_per_kg_contained_H2"] for y in (2025, 2050)], "66.16 62.72")
check("Table S23", col(x.central_inputs(), *list(x.central_inputs()[0])[1:]),
      "695.29 176.61 128.45 3.99 49.03 78.18 104.00 82.00 13.00  434.44 159.39 128.45 2.88 47.74 76.20 85.00 79.54 9.80 "
      "327.32 143.85 128.45 2.39 46.98 75.03 105.00 76.40 10.50  271.46 134.42 128.45 2.13 46.48 74.27 125.00 74.64 11.53")
check("Table S5 electricity term", c[2025]["electricity"], "8.131178")

# ---- Tables 2-3, Sections 4.2, S1-S4, S8.9
check("Gross and net plant power (MW)", [m.P["load_electrolysis"] + m.AUX_MW, m.P["load_electrolysis"] + m.AUX_MW - 1.95], "195.461 193.511")
check("Reference capital and MFSP in A$", [x.X["source_total_investment"] * m.F, x.X["source_mfsp"] * m.F, 71 * m.F], "871.75 10.32 114.00")
check("Study capital 2025 (US$, A$ million)", [ref["study_capital_2025_MUSD"], ref["study_capital_2025_MUSD"] * m.F], "623.04 1000.35")
check("Table 3 costs", col(x.reference_reconciliation(), "cost"), "10.324 12.366 11.567 11.314 11.395 12.300 13.004")
check("Table 3 changes", col(x.reference_reconciliation()[1:], "change"), "2.042 -0.798 -0.254 0.081 0.905 0.703")
check("S8.9 unrounded", [x.reference_reconciliation()[1]["cost"], x.reference_reconciliation()[0]["cost"]], "12.36557 10.32392")
check("S8.9 source revenue, shortfall, electricity (US$ million)", [ref[q] for q in ("implied_source_revenue_MUSD", "source_revenue_shortfall_MUSD",
      "source_electricity_reported_MUSD", "source_electricity_at_net_load_MUSD", "source_investment_without_capture_MUSD")], "148.95 5.36 126.23 114.62 395.8")
check("S8.9 electricity gap A$/kg", ref["source_electricity_gap_AUD_per_kg"], "0.92")
check("Energy-allocated cost 2025/2050", [ref["energy_allocated_cost_2025"], ref["energy_allocated_cost_2050"]], "7.10 6.37")
check("Contained-CO2 billing change 2025/2050", [ref["contained_co2_change_2025"], ref["contained_co2_change_2050"]], "-0.023 -0.021")
check("Share of AEL reduction before 2030 (%)", 100 * ref["share_of_ael_capital_reduction_by_2030"], "62")
check("Minimum AEL cost A$/kW", ref["minimum_ael_cost_AUD_per_kW"], "987.99")
check("Synthesis floor: first year, case-years", [ref["synthesis_floor_first_year"], ref["synthesis_floor_case_years"]], "2047 108")
p430 = 82 * .97 ** math.log2(430 / 50)
check("S4: 430 Mt/y capture in 2030", [p430, (m.co2_price(2030) - p430) * .01104], "74.60 0.05")
check("Table S6 annual and unit credit", [x.CREDIT_USD * m.F, -c[2025]["coproduct_credit"]], "30.41 1.50")
check("Reference LHV efficiency", ref["reference_lhv_efficiency"], "0.503778")

# ---- Section 3.3, Tables 5, S12, S13, S22
check("Local/global 2030, 2040", [sh[2030][L], sh[2030][G], sh[2040][L], sh[2040][G]], "85.99 13.44 90.04 9.55")
check("Table S12, 2050", [sh[2050][q] for q in (L, G, X, "electricity", "wacc", "ael", "ft", "wacc x ael", "wacc x ft")], "93.59 6.15 0.26 88.56 5.03 5.86 0.29 0.25 0.01")
check("Table S12, 2025", [sh[2025][q] for q in (L, "electricity", "wacc")], "100.00 51.26 48.74")
check("Variance 2025/2050", [sh[2025]["variance_AUD2_per_kg2"], sh[2050]["variance_AUD2_per_kg2"]], "2.542 8.422")
mm = lambda name, lv: np.mean([r["net_cost"] for r in by[2050] if r[name] == lv])
check("Marginal-mean ranges 2050: electricity, AEL, WACC, FT", [mm("electricity_path", "High") - mm("electricity_path", "Low"),
      mm("ael_learning_rate", .05) - mm("ael_learning_rate", .18), mm("wacc", .10) - mm("wacc", .03), mm("ft_learning_rate", 0.0) - mm("ft_learning_rate", .10)], "6.42 1.67 1.59 0.38")
ben = lambda n, a, b: [np.mean([r["net_cost"] for r in by[2050] if r["wacc"] == w and r[n] == a]) -
                       np.mean([r["net_cost"] for r in by[2050] if r["wacc"] == w and r[n] == b]) for w in m.FACTORS[1]]
check("Table S13", ben("ael_learning_rate", .05, .18) + ben("ft_learning_rate", 0.0, .10), "1.24 1.69 2.08 0.28 0.39 0.48")
rt = {r["design"]: r for r in x.range_tests()}; three = ("local_pct", "learning_pct", "cross_scale_pct")
check("Table 5", col(list(rt.values())[:7], *three), "93.59 6.15 0.26  74.75 24.22 1.03  77.82 21.28 0.90  59.43 38.92 1.65  48.83 49.09 2.08  93.34 6.57 0.09  30.43 68.60 0.97")
check("Table S22 electricity/AEL", col([rt[q] for q in ("Baseline", "Symmetric +/-5", "Symmetric +/-10", "Symmetric +/-20")], "electricity_pct", "ael_pct"),
      "88.56 5.86 8.71 46.76 27.63 37.07 60.42 20.27")
check("S8.6 electricity cost gaps", [rt[q]["marginal_electricity_gap"] for q in ("Baseline", "Symmetric +/-5", "Symmetric +/-10", "Symmetric +/-20")], "6.42 0.74 1.49 2.97")
d27 = rt["Baseline prices, draft 2027 IASR 4.5/7.5/10% rates"]
check("S8.10 draft 2027 IASR rates", [d27["central_2050"], *(d27[q] for q in three)], "11.63 93.03 6.79 0.17")
check("Equal-share half-widths", col(x.equal_share_half_widths(), "half_width_AUD_per_MWh"), "5.08 10.29")

# ---- Sections 3.2, 3.4, 4.1, Tables 4, 6, S16-S28
check("Table S16", col(x.accounting_tests(), *list(x.accounting_tests()[0])[1:]),
      "13.00 11.53 6.46 13.80 93.59 6.15 0.26 81  12.92 11.43 6.42 13.68 93.47 6.27 0.27 81  13.26 11.83 6.61 14.15 93.95 5.81 0.25 81  12.30 10.82 5.74 12.93 93.46 6.27 0.27 81")
hrs = {r["hours"]: r for r in x.operating_hours()}
check("Table 4", col([hrs[h] for h in (8088, 6000, 4000)], "cost_2050", "matching_price_2050", "local_pct", "n_power_largest_2050"),
      "11.53 125.00 93.59 81  12.54 111.31 89.34 78  14.51 84.79 80.63 68")
check("Table S17", col(hrs.values(), "cost_2025", "matching_price_2025", "cost_2050", "matching_price_2050"),
      "18.60 32.48 14.51 84.79  16.38 60.78 13.33 100.70  14.91 79.65 12.54 111.31  13.85 93.12 11.98 118.88  13.00 104.00 11.53 125.00")
check("S8.1 annual fixed cost, A$ million", [eq[2025] * x.Q / 1e6, eq[2050] * x.Q / 1e6], "110.63 59.09")
check("Gross intensity MWh/kg", [e[2025], e[2050]], "0.0781844 0.0742708")
check("Table S19", col(x.deployment_tests(), "central_2050", *three),
      "11.53 93.59 6.15 0.26  11.82 94.29 5.48 0.23  11.26 93.08 6.64 0.28  11.56 93.64 6.10 0.26  11.49 93.57 6.16 0.26  11.86 94.34 5.43 0.23")
st = x.stack_replacement()
check("Table S20", col(st[:2], "events", "added_cost", "central_2025", "central_2050"), "2 0.023 13.03 11.55  4 0.046 13.05 11.57")
check("S8.10 stack shares of capital", [st[2]["added_cost"], st[4]["added_cost"], st[3]["added_cost"], st[5]["added_cost"]], "0.319 0.425 0.650 0.867")
check("Table S21", col(x.co2_price_test(), "base_price", "higher_price", "added_cost", "central_cost"), "82.00 102.50 0.23 13.23  74.64 93.30 0.21 11.73")
check("Table S24", col(x.price_levels(), "central_2050", "change_from_2025"),
      "6.70 -6.30  8.18 -4.82  9.97 -3.04  11.15 -1.85  11.53 -1.48  11.90 -1.11  12.71 -0.29  13.00 0.00  13.53 0.53")
check("Price matching the 2025 cost", x.price_for_2025_cost(), "144.8914")
check("Table S25", col(x.structural_tests(), "central_2050", *three),
      "11.53 93.59 6.15 0.26  12.69 98.15 1.77 0.08  12.11 96.23 3.62 0.15  12.22 96.40 3.33 0.27  11.06 93.63 6.11 0.26  12.21 93.43 6.30 0.27 "
      "12.02 94.15 5.61 0.24  11.45 94.15 5.61 0.24  12.28 93.59 6.15 0.26  13.03 93.59 6.15 0.26  11.53 74.75 24.22 1.03")
ps = x.paired_summary()
check("Table S26 first year A cheaper", col(ps[:18], "first_year_A_cheaper"), "None 2041 2034 2030 None None None 2036 2047 2037 None 2036 None 2033 None 2048 2038 2040")
check("Table S26 discount", col(ps[:18], "required_discount_2050"), "12.86 9.07 7.62 6.89 12.67 12.23 10.48 8.47 9.67 8.45 10.11 8.25 10.16 7.63 11.20 9.79 8.59 8.83")
check("Table S26 gap", col(ps[:18], "gap_2050"),
      "0.212 -0.069 -0.177 -0.231 0.198 0.165 0.036 -0.114 -0.024 -0.115 0.008 -0.130 0.012 -0.1760 0.0890 -0.016 -0.105 -0.087")
check("Table 6 discount at 6,000 h", [ps[i]["required_discount_2050_at_6000h"] for i in (1, 7, 8, 9, 10, 11, 12, 13, 14, 3, 0, 2, 15, 16, 19, 20, 21, 22)],
      "12.23 11.42 13.04 11.39 13.63 11.12 13.70 10.29 15.09 9.29 17.33 10.27 13.19 11.58 13.19 14.28 15.14 13.60")
check("Table 6 GenCost paths: first year", col(ps[18:21], "first_year_A_cheaper"), "None 2041 None")
check("Required discount 2025/2030/2050", [m.required_discount(y) for y in (2025, 2030, 2050)], "16.13 11.95 9.07")
check("Gap in 2041", x.paired(2041, *m.CENTRAL[2:])["gap_A_minus_B"], "-0.0025")
check("Break-even hours", x.break_even_hours(), "7336")
et = x.efficiency_tests()
check("Table S27", col(et, "installed_ael_MW", "central_2025", "central_2050", "required_discount_2050", "gap_2050", "first_year_A_cheaper"),
      "188.28 13.00 11.53 9.07 -0.0690 2041  188.28 11.43 9.74 11.23 0.0740 None  150.56 10.67 9.44 10.09 0.0054 None")
check("63% LHV resized, 2030", et[2]["central_2030"], "8.08")
check("Break-even LHV efficiency (%)", 100 * x.break_even_efficiency(), "61.87")
gc = x.gencost_paths()
check("Table S28", col(gc, *[q for q in gc[0] if q not in ("ael_cost_path", "implied_learning_rate")]),
      "3693 2307 1738 1442 13.00 11.53 9.07  2100 2004 2003 1856 11.36 11.95 10.39  2100 1971 1718 1665 11.36 11.76 9.78  2100 2045 2027 1918 11.36 12.02 10.59")
check("GenCost implied learning rates (%): lowest, highest", [100 * min(r["implied_learning_rate"] for r in gc[1:]), 100 * max(r["implied_learning_rate"] for r in gc[1:])], "1.4 3.4")
check("AEL start above and end below GenCost (%)", [100 * (gc[0]["AUD_per_kW_2025"] / 2100 - 1), 100 * (1 - gc[0]["AUD_per_kW_2050"] / 1665)], "76 13")
check("Section S6.1 timing gap 2030/2040/2050", [m.timing_diagnostic(y)["local_bop_5pct"] for y in (2030, 2040, 2050)], "0.1002 0.056 0.0211")

print(f"\n{sum(results)} of {len(results)} groups of reported values reproduced.")
assert all(results), "a reported value is not reproduced"
