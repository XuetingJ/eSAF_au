# eSAF_au: dynamic techno-economic model of Australian eSAF production, 2025–2050

Code and data for:

> *When does cheaper electricity offset higher financing costs for synthetic aviation fuels?* (manuscript in preparation)

The model calculates the annual plant-gate production cost of electro-sustainable aviation fuel (eSAF) from an
alkaline-electrolysis – reverse-water-gas-shift – Fischer–Tropsch (AEL–RWGS–FT) plant in Australia, for
81 scenario combinations over 26 years (2,106 case-years). It separates the within-year cost spread into local
(electricity, financing) and global (equipment learning) effects, and calculates the electricity price discount that a
project with a 10% cost of capital needs to match one with 7%.

## Quick start

```bash
git clone https://github.com/XuetingJ/eSAF_au.git
cd eSAF_au
pip install -r requirements.txt
python scripts/run_all.py                      # all results -> outputs/
python scripts/make_figures.py                 # all figures (300 dpi PNG and vector PDF) -> figures/
python verification/check_reported_values.py   # compares the model with the values printed in the paper
python verification/independent_check.py       # recalculates the headline model without using src/
```

Python 3.10 or later; the full run takes a few seconds.

## Headline results

| Result (real 2026 A$) | 2025 | 2030 | 2050 |
|---|---|---|---|
| Central plant-gate cost, A$ kg⁻¹ | 13.00 | 9.80 | 11.53 |
| Same case with the low-cost power contract, A$ kg⁻¹ | 11.91 | 9.04 | 6.70 |
| Power discount needed to offset 10% versus 7% WACC, A$ MWh⁻¹ | 16.13 | 11.95 | 9.07 |

## Repository layout

```
data/          model inputs
src/           esaf_model.py (cost model) and extended.py (sensitivity and comparison tables)
scripts/       run_all.py (results) and make_figures.py (Figures 1–6 and S1–S3)
outputs/       annual series behind the paper's figures (run_all.py rebuilds these and the summary tables)
verification/  check_reported_values.py and independent_check.py
```

## Model

For each year *t* and scenario case, the plant-gate cost (A$ per kg of neat eSAF, real June 2026 dollars) is

```
C_t = (CRF_t · K_t + A_FOM,t + A_E,t + A_CO2,t − B_t) / Q_t
```

| Term | Meaning |
|---|---|
| `K_t` | Installed capital: alkaline electrolysis + synthesis and upgrading + residual balance of plant (BOP) |
| `CRF_t` | Capital-recovery factor at the real pre-tax WACC over 30 years |
| `A_FOM,t` | Fixed operations and maintenance, 3% of installed capital per year |
| `A_E,t` | Purchased electricity: electrolysis load plus 7.181 MW for cooling and syngas compression |
| `A_CO2,t` | Purchased, process-ready CO₂-rich feed at a capture-cost proxy |
| `B_t` | Diesel and naphtha co-product credit |
| `Q_t` | Annual neat-eSAF output (20.22 million kg) |

Four factors with three levels each give the 81 cases:

| Factor | Levels |
|---|---|
| Electricity path, A$ MWh⁻¹ in 2025 / 2030 / 2040 / 2050 | Low 90 / 75 / 65 / 60; Central 104 / 85 / 105 / 125; High 125.5 / 106.5 / 126.5 / 146.5 |
| Real pre-tax WACC | 3% / 7% / 10% |
| AEL capital learning rate | 5% / 13.2% / 18% per doubling |
| FT capital learning rate | 0% / 5% / 10% per doubling |

The central path follows GenCost 2025–26. The high path adds GenCost's 2050 transmission component. The low path is an
assumed low-cost contract, not a published estimate.

**Power discount.** Project A has a 10% WACC and cheaper power; project B has a 7% WACC and pays the central price. The
break-even discount is `[CRF(10%) − CRF(7%)] · K / (Q · e)`, where `e` is gross electricity use per kg. It does not
depend on the electricity price level.

**Hydrogen basis.** The reference plant's 3.84 t h⁻¹ stream contains 74.11 wt% H₂; the rest is water. Electrolyzer use
in the code is per kg of this H₂-rich stream (49.03 kWh kg⁻¹ in 2025). Per kg of contained H₂ it is 66.16 kWh kg⁻¹, or
50.4% on a lower-heating-value basis.

**CO₂ boundary.** The supplier is assumed to capture, dry and compress the CO₂. The reference plant's capture (4.950 MW)
and CO₂-compression (1.145 MW) loads are therefore excluded and tested separately.

To run a variant, pass a `Settings` object:

```python
import sys; sys.path.insert(0, "src")
import esaf_model as m

m.central(2050)["net_cost"]                                  # 11.53
m.central(2050, m.Settings(hours=6000))["net_cost"]          # 12.54
m.required_discount(2050, s=m.Settings(hours=6000))          # 12.23
```

## Inputs

| File | Content | Paper |
|---|---|---|
| `parameters.csv` | Adopted parameters with units and sources | Table 1, Table S7 |
| `annual_inputs.csv` | Annual experience and the three electricity paths | Tables S8, S9 |
| `factor_levels.csv` | Factor levels of the 81-case design | Table S10 |
| `domestic_experience.csv` | Domestic experience paths for the timing diagnostic | Table S11 |
| `sensitivity_inputs.csv` | Inputs used only in sensitivity tests and the reference comparison | Table 3, Sections S8.4–S8.10 |
| `gencost_ael_capex.csv` | Alkaline electrolyzer costs transcribed from GenCost 2025–26, Appendix Table B.11 | Section S8.11 |

Source numbers in the CSV files, such as [8], refer to the main-text reference list.

## Outputs

Included in the repository:

| File | Content | Paper |
|---|---|---|
| `case_year_costs.csv` | All 2,106 case-year costs and cost blocks | Section 2.5 |
| `central_path.csv` | Central-case annual costs and cost blocks | Figs. 3, 4; Table S4 |
| `trajectories.csv` | Central, low-cost contract and 63% LHV paths | Fig. 3 |
| `annual_statistics.csv` | Annual minimum, P10, median, P90 and maximum; electricity-largest counts | Fig. 3, Section S6.2 |
| `factorial_shares.csv` | Annual shares of all factorial effects, grouped shares and variance | Fig. 5, Table S12 |
| `paired_projects.csv` | Project A and B costs, gap and required discount by year (`reference` = baseline design) | Fig. 6 |
| `timing_diagnostic.csv` | Delayed-minus-early unit cost | Fig. S2 |

`run_all.py` also writes these summary tables. Git ignores them because the paper prints the results and the script
rebuilds them in seconds:

| File | Content | Paper |
|---|---|---|
| `cost_change.csv` | Cost change by component, 2025–2030–2050 | Fig. 4, Table S18 |
| `range_tests.csv` | Variance shares under other electricity and WACC ranges | Tables 5, S22; Section S8.10 |
| `paired_summary.csv` | Required 2050 discount, gap and first year A costs less | Tables 6, S26 |
| `reference_reconciliation.csv` | Steps from the source selling price to the 2025 cost | Table 3 |
| `reference_checks.csv` | Single values quoted in the text | Sections 3.1, 4.2, S3–S5, S8.7–S8.10 |
| `marginal_means_2050.csv` | 2050 mean cost by factor level | Section S6.2 |
| `learning_benefit_by_wacc_2050.csv` | Learning benefit at each WACC | Table S13 |
| `accounting_tests.csv` | PEM recovery, capture and compression load, and BOP tests | Table S16 |
| `operating_hours.csv` | Cost and matching electricity price by operating hours | Tables 4, S17 |
| `deployment_tests.csv` | Global deployment tests | Table S19 |
| `stack_replacement.csv` | Stack replacement tests | Table S20, Section S8.10 |
| `co2_price_test.csv` | 25% higher CO₂ cost | Table S21 |
| `central_inputs.csv` | Central capital, electricity and CO₂ inputs | Table S23 |
| `price_levels.csv` | Central 2050 cost at other electricity prices | Table S24 |
| `structural_tests.csv` | Pass-through, O&M, capital, sizing and credit tests | Table S25 |
| `efficiency_tests.csv` | 63% LHV tests | Table S27 |
| `gencost_ael_paths.csv` | Results with GenCost electrolyzer costs | Table S28 |

## Licence

© 2026 Commonwealth Scientific and Industrial Research Organisation (CSIRO).

Code: MIT (see `LICENSE`). Data in `data/` and `outputs/`: CC BY 4.0. Values transcribed from other publications remain
subject to their sources' terms; please cite those sources.

## Citation

See `CITATION.cff`. Please cite the paper once published.
