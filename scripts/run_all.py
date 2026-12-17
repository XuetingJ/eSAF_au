"""Run the headline model and all sensitivity tables; write every result used in the paper to outputs/."""
import csv, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import esaf_model as m
import extended as x

OUT = m.ROOT / "outputs"; OUT.mkdir(exist_ok=True)


def write(name, rows):
    # 12 significant digits: full working precision without platform-dependent last-bit noise
    clean = lambda v: f"{0.0 if abs(v) < 1e-12 else v:.12g}" if isinstance(v, float) else v
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader()
        w.writerows({k: clean(v) for k, v in r.items()} for r in rows)


def mean_cost(rows, **levels):
    """Marginal mean over the cases that match the given factor levels."""
    return float(np.mean([r["net_cost"] for r in rows if all(r[k] == v for k, v in levels.items())]))


if __name__ == "__main__":
    rows = m.run()
    by_year = {y: [r for r in rows if r["year"] == y] for y in m.YEARS}
    stats, shares = [], []
    for y, rs in by_year.items():
        c = np.array([r["net_cost"] for r in rs])
        p10, p50, p90 = np.percentile(c, [10, 50, 90])     # the 9th, 41st and 73rd ordered costs
        stats.append({"year": y, "central": m.central(y)["net_cost"], "min": c.min(), "p10": p10, "median": p50, "p90": p90, "max": c.max(),
                      "n_electricity_largest": sum(r["largest_gross_block"] == "electricity" for r in rs),
                      "n_electricity_exceeds_capital_plus_om": sum(r["electricity_exceeds_capital_plus_om"] for r in rs)})
        shares.append({"year": y, **m.factorial_shares(rs)})
    write("case_year_costs.csv", rows)
    write("central_path.csv", [m.central(y) for y in m.YEARS])
    write("annual_statistics.csv", stats)
    write("factorial_shares.csv", shares)
    write("timing_diagnostic.csv", [m.timing_diagnostic(y) for y in m.YEARS])
    end = by_year[2050]
    write("marginal_means_2050.csv", [{"factor": n, "level": lv, "marginal_mean_2050": mean_cost(end, **{n: lv})}
                                      for n, levels in zip(m.FACTOR_NAMES, m.FACTORS) for lv in levels])
    write("learning_benefit_by_wacc_2050.csv", [
        {"wacc": w, "ael_5_to_18": mean_cost(end, wacc=w, ael_learning_rate=.05) - mean_cost(end, wacc=w, ael_learning_rate=.18),
         "ft_0_to_10": mean_cost(end, wacc=w, ft_learning_rate=0.0) - mean_cost(end, wacc=w, ft_learning_rate=.10)}
        for w in m.FACTORS[1]])
    for name, table in {
            "trajectories.csv": x.trajectories, "reference_reconciliation.csv": x.reference_reconciliation,
            "reference_checks.csv": x.reference_checks, "range_tests.csv": x.range_tests,
            "paired_projects.csv": x.paired_projects, "paired_summary.csv": x.paired_summary,
            "accounting_tests.csv": x.accounting_tests, "operating_hours.csv": x.operating_hours,
            "cost_change.csv": x.cost_change, "deployment_tests.csv": x.deployment_tests,
            "stack_replacement.csv": x.stack_replacement, "co2_price_test.csv": x.co2_price_test,
            "central_inputs.csv": x.central_inputs, "price_levels.csv": x.price_levels,
            "structural_tests.csv": x.structural_tests, "efficiency_tests.csv": x.efficiency_tests,
            "gencost_ael_paths.csv": x.gencost_paths}.items():
        write(name, table())
    print("Results written to", OUT)
