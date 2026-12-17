"""Independent check of the headline model.

Uses only the Python standard library and does NOT import src/. Inputs are typed in from main Table 1 and
Tables S2 and S7-S10, and the cost equation is written in closed form: C = e P + g K + v (Section S5).
Compares all 2,106 case-years, the variance shares and the power discounts with the files in outputs/.
"""
import csv, math
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "outputs"
DATA = OUT.parent / "data"
YEARS = range(2025, 2051)
FX = 1.605586
Q = 2500 * 8088
ANCHOR = {"gw": {2025: 4, 2030: 40, 2040: 160, 2050: 400}, "cap": {2025: 50, 2030: 100, 2040: 250, 2050: 425},
          "ft": {2025: 1, 2030: 4, 2040: 16, 2050: 40},
          "Low": {2025: 90, 2030: 75, 2040: 65, 2050: 60}, "Central": {2025: 104, 2030: 85, 2040: 105, 2050: 125},
          "High": {2025: 125.5, 2030: 106.5, 2040: 126.5, 2050: 146.5}}
PATHS, WACC, AEL, FT = ("Low", "Central", "High"), (.03, .07, .10), (.05, .132, .18), (0.0, .05, .10)


def interp(name, y, geometric):
    a = ANCHOR[name]; ks = sorted(a)
    lo = max(k for k in ks if k <= y and k < 2050); hi = ks[ks.index(lo) + 1]; w = (y - lo) / (hi - lo)
    return a[lo] ** (1 - w) * a[hi] ** w if geometric else a[lo] * (1 - w) + a[hi] * w


def annuity(r): return r / (1 - (1 + r) ** -30)
def mean(v): return sum(v) / len(v)
def var(v): return mean([x * x for x in v]) - mean(v) ** 2
def ael_capital(y, lr): return 188280 * max(700, 2300 * FX * (1 - lr) ** math.log2(interp("gw", y, True) / 4))
def syn_capital(y, lr): return 110e6 * FX * max(.6, (1 - lr) ** math.log2(interp("ft", y, True)))
def intensity(y): return (188.28 * .992 ** math.log2(interp("gw", y, True) / 4) + 2.262 + 4.919) / 2500
def other(y): return 27.6 / 2500 * max(54, 82 * .97 ** math.log2(interp("cap", y, True) / 50)) - 18.94e6 * FX / Q


def read(path):
    with open(path, newline="", encoding="utf-8") as f: return list(csv.DictReader(f))


BOP = 80e6 * FX
worst = {"annual inputs": 0.0, "case-year cost": 0.0, "variance share (points)": 0.0, "power discount": 0.0}
for r in read(DATA / "annual_inputs.csv"):
    y = int(r["year"])
    for col, name, geo in (("electrolysis_GW", "gw", 1), ("point_capture_Mt_per_y", "cap", 1), ("ft_experience_index", "ft", 1),
                           ("electricity_low_AUD_per_MWh", "Low", 0), ("electricity_central_AUD_per_MWh", "Central", 0),
                           ("electricity_high_AUD_per_MWh", "High", 0)):
        worst["annual inputs"] = max(worst["annual inputs"], abs(float(r[col]) / interp(name, y, geo) - 1))
cases = read(OUT / "case_year_costs.csv"); assert len(cases) == 2106
for r in cases:
    y, w = int(r["year"]), float(r["wacc"])
    K = ael_capital(y, float(r["ael_learning_rate"])) + syn_capital(y, float(r["ft_learning_rate"])) + BOP
    c = intensity(y) * interp(r["electricity_path"], y, False) + (annuity(w) + .03) / Q * K + other(y)
    worst["case-year cost"] = max(worst["case-year cost"], abs(c - float(r["net_cost"])))
for r in read(OUT / "factorial_shares.csv"):
    y = int(r["year"]); g = [(annuity(w) + .03) / Q for w in WACC]
    va, vf = var([ael_capital(y, x) for x in AEL]), var([syn_capital(y, x) for x in FT])
    mk = mean([ael_capital(y, x) for x in AEL]) + mean([syn_capital(y, x) for x in FT]) + BOP
    local = intensity(y) ** 2 * var([interp(p, y, False) for p in PATHS]) + mk ** 2 * var(g)
    glob, cross = mean(g) ** 2 * (va + vf), var(g) * (va + vf); total = local + glob + cross
    for part, col in ((local, "GROUP local main effects"), (glob, "GROUP global-learning main effects"), (cross, "GROUP cross-scale interactions")):
        worst["variance share (points)"] = max(worst["variance share (points)"], abs(100 * part / total - float(r[col])))
for r in read(OUT / "paired_projects.csv"):
    if r["setting"] == "reference":
        y = int(r["year"]); K = ael_capital(y, float(r["ael_learning_rate"])) + syn_capital(y, float(r["ft_learning_rate"])) + BOP
        d = (annuity(.10) - annuity(.07)) * K / Q / intensity(y)
        worst["power discount"] = max(worst["power discount"], abs(d - float(r["required_discount"])))
        gap = (d - 10) * intensity(y); worst["power discount"] = max(worst["power discount"], abs(gap - float(r["gap_A_minus_B"])))
for k, v in worst.items(): print(f"{'PASS' if v < 1e-6 else 'FAIL'}  largest difference, {k}: {v:.1e}")
assert max(worst.values()) < 1e-6, "independent calculation disagrees with outputs/"
print("Independent calculation agrees with outputs/.")
