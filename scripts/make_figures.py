"""Draw manuscript Figures 1-6 and Supplementary Figures S1-S3 from the model; writes PNG and vector PDF files to figures/."""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch
from matplotlib.ticker import FuncFormatter, PercentFormatter
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import esaf_model as m
import extended as x

FIG = m.ROOT / "figures"; FIG.mkdir(exist_ok=True)
BLUE, PALE, ORANGE, GREEN = "#0072B2", "#9ECAE1", "#E69F00", "#009E73"      # Okabe-Ito hues
BROWN, DKGREEN, GREY, INK = "#8A5A00", "#006B4F", "#444444", "#000000"      # darker shades for text
UNIT = "A$ kg⁻¹"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.labelsize": 8, "legend.fontsize": 8, "legend.frameon": False,
                     "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "axes.linewidth": .8, "hatch.linewidth": .8, "savefig.dpi": 300,
                     "pdf.fonttype": 42})                                   # TrueType fonts embedded in PDF output
WIDTH = 6.26                                                                # text width of the manuscript, inches
years = np.array(m.YEARS)
by_year = {y: m.run(years=[y]) for y in m.YEARS}
cost = {y: np.array([r["net_cost"] for r in by_year[y]]) for y in m.YEARS}
central = {y: m.central(y) for y in m.YEARS}


def save(fig, name):
    """Write a 300 dpi PNG for the manuscript and a vector PDF (fonts embedded) for journal upload."""
    fig.savefig(FIG / name)
    fig.savefig((FIG / name).with_suffix(".pdf"))
    plt.close(fig)


def anchors(ax):
    for y in (2030, 2040): ax.axvline(y, color=GREY, lw=.7, ls=(0, (5, 4)), zorder=1)


def canvas(h, xmax, ymax):
    fig = plt.figure(figsize=(WIDTH, h)); ax = fig.add_axes([.005, .005, .99, .99])
    ax.set_xlim(0, xmax); ax.set_ylim(0, ymax); ax.axis("off")
    return fig, ax


def box(ax, x0, y0, w, h, ec=GREY, fc="white", ls="-", lw=1.2):
    ax.add_patch(FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0,rounding_size=.7", fc=fc, ec=ec, ls=ls, lw=lw))


def arrow(ax, p, q, color=INK):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=9, lw=1.2, color=color, shrinkA=0, shrinkB=0))


# ---------------------------------------------------------------- Figure 1: process and plant-gate boundary
def figure1():
    fig, ax = canvas(3.77, 100, 60)
    t = lambda px, py, s, c=INK, **k: ax.text(px, py, s, color=c, ha="center", va="center", linespacing=1.35, **k)
    box(ax, 21, 8.5, 56, 50)
    ax.text(23, 56, f"Plant-gate boundary ({m.P['operating_hours']:,.0f} h y⁻¹, {x.Q / 1e6:.2f} kt y⁻¹)", fontweight="bold", fontsize=8.5, va="center")
    box(ax, .5, 41, 17.5, 9, BLUE); t(9.25, 45.5, "Purchased power\n(three price paths)", BLUE, fontsize=7.3)
    box(ax, .5, 27.5, 17.5, 8, INK); t(9.25, 31.5, "Process\nwater")
    box(ax, .5, 10, 17.5, 9, ORANGE); t(9.25, 14.5, "Purchased\nCO₂-rich feed", BROWN)
    box(ax, 25.5, 26, 20.5, 24, BLUE); t(35.75, 45.6, "Alkaline\nelectrolysis", BLUE, fontweight="bold", fontsize=8.5)
    use = [central[y]["electrolyzer_kWh_per_kg_contained_H2"] for y in (2025, 2050)]
    eff = [100 * m.P["h2_lhv"] / u for u in use]
    t(35.75, 34, f"Capital block $K_{{EL}}$\n{m.P['load_electrolysis']:.2f} MW installed\n{use[0]:.1f} → {use[1]:.1f}\nkWh kg⁻¹ H₂\n"
      f"({eff[0]:.1f}% → {eff[1]:.1f}% LHV)", BLUE, fontsize=7.5)
    box(ax, 54, 26, 21, 24, GREEN); t(64.5, 45.4, "RWGS, FT synthesis\nand upgrading", DKGREEN, fontweight="bold", fontsize=7.8)
    t(64.5, 35.3, f"Capital block $K_{{SYN}}$\n{m.P['esaf_output_rate']:.2f} t eSAF h⁻¹", DKGREEN, fontsize=7.5)
    box(ax, 25.5, 17, 20.5, 6.5); t(35.75, 20.2, "Residual balance of plant\nCapital block $K_{BOP}$", GREY, fontsize=7)
    box(ax, 57, 10.5, 18, 7.5, ls=(0, (4, 2))); t(66, 14.2, "PEM recovery\n(sensitivity only)", GREY, fontsize=7.3)
    arrow(ax, (18, 45.5), (25.5, 45.5), BLUE)
    ax.plot([22.5, 22.5, 64.5], [45.5, 53.2, 53.2], color=BLUE, lw=1.2); arrow(ax, (64.5, 53.2), (64.5, 50), BLUE)
    t(43.5, 51.8, "Auxiliary power", BLUE, fontsize=7.3)
    arrow(ax, (18, 31.5), (25.5, 31.5)); arrow(ax, (46, 36.4), (54, 36.4)); t(50, 39.8, "H₂-rich\nstream", fontsize=7.3)
    ax.plot([18, 55.5], [14.5, 14.5], color=ORANGE, lw=1.2); arrow(ax, (55.5, 14.5), (55.5, 26), ORANGE)
    arrow(ax, (66, 26), (66, 18), GREY)
    for y0, s, ec, c, w in ((41, f"Neat eSAF\n{m.P['esaf_output_rate']:.2f} t h⁻¹", GREEN, DKGREEN, "bold"),
                            (32, "Diesel\n(credit)", GREY, GREY, "normal"), (23, "Naphtha\n(credit)", GREY, GREY, "normal")):
        box(ax, 83, y0, 16.5, 7.5, ec); t(91.25, y0 + 3.75, s, c, fontweight=w)
        ya = max(y0 + 3.75, 27.6)                       # the naphtha arrow leaves the block just above its lower edge
        arrow(ax, (75, ya), (83, ya), GREEN if ec == GREEN else GREY)
    box(ax, .5, .8, 99, 5.6, INK); t(50, 3.6, "Plant-gate cost = annualized capital + fixed O&M + electricity + CO₂ − co-product credit", fontsize=8.3)
    save(fig, "Figure1_process_boundary.png")


# ---------------------------------------------------------------- Figure 2: scenario framework
def figure2():
    fig, ax = canvas(3.99, 100, 64)
    t = lambda px, py, s, c=INK, ha="center", **k: ax.text(px, py, s, color=c, ha=ha, va="center", linespacing=1.5, **k)
    n = [len(f) for f in m.FACTORS]; pct = lambda v: ", ".join(f"{100 * q:g}%" for q in v)
    for x0, head, ec, c, lines in (
            (1.5, f"Global equipment learning ({n[2]} × {n[3]} = {n[2] * n[3]})", ORANGE, BROWN,
             (("Alkaline electrolysis", pct(m.FACTORS[2])), ("FT synthesis", pct(m.FACTORS[3])))),
            (51, f"Australian project terms ({n[0]} × {n[1]} = {n[0] * n[1]})", BLUE, BLUE,
             (("Power price", ", ".join(p.lower() for p in m.FACTORS[0])), ("Real rate used as WACC", pct(m.FACTORS[1]))))):
        t(x0 + 23.75, 62, head, c, fontweight="bold", fontsize=8.5); box(ax, x0, 47, 47.5, 11.5, ec)
        for yy, (a, b) in zip((55.4, 50.3), lines):
            t(x0 + 2.5, yy, a, ha="left"); t(x0 + 45, yy, b, c, ha="right", fontweight="bold")
        arrow(ax, (x0 + 23.75, 47), (x0 + 23.75, 41.4))
    box(ax, 1.5, 32, 97, 9.4); t(50, 38.6, "Full-factorial scenario matrix", fontweight="bold", fontsize=8.8)
    t(50, 34.6, f"{n[2] * n[3]} learning states × {n[0] * n[1]} project terms × {len(m.YEARS)} years ({m.YEARS[0]}–{m.YEARS[-1]}) = {int(np.prod(n)) * len(m.YEARS):,} case-years")
    arrow(ax, (50, 32), (50, 27.4)); box(ax, 1.5, 18, 97, 9.4)
    t(50, 22.7, "Shared annual inputs: deployment paths, electrolyzer electricity use, CO₂ cost,\n"
      f"co-product credit, {m.P['economic_life']:.0f}-year life and {m.P['operating_hours']:,.0f} h y⁻¹")
    for x0, ec, c, s in ((1.5, BLUE, BLUE, "Cost trajectory\nand its drivers\n(Figures 3 and 4)"),
                         (35, ORANGE, BROWN, "Within-year\nvariance shares\n(Figure 5, Table 5)"),
                         (68.5, GREEN, DKGREEN, "Discount needed to\noffset costlier finance\n(Figure 6, Table 6)")):
        box(ax, x0, 1, 30, 12.2, ec); t(x0 + 15, 7.1, s, c); arrow(ax, (x0 + 15, 18), (x0 + 15, 13.2))
    save(fig, "Figure2_scenario_framework.png")


# ---------------------------------------------------------------- Figure 3: central trajectory and scenario range
def figure3():
    fig, ax = plt.subplots(figsize=(WIDTH, 3.31)); tr = x.trajectories()
    q = np.array([[cost[y].min(), *np.percentile(cost[y], [10, 90]), cost[y].max()] for y in m.YEARS]).T
    full = ax.fill_between(years, q[0], q[3], color="#DEEBF4", lw=0, label="Full range")
    mid = ax.fill_between(years, q[1], q[2], color="#A3C8E2", lw=0, label="10th–90th percentiles")
    anchors(ax)
    l1, = ax.plot(years, [r["central"] for r in tr], color=BLUE, lw=2.2, label="Central case", zorder=4)
    l2, = ax.plot(years, [r["lhv_63pct_resized"] for r in tr], color=DKGREEN, lw=1.7, ls=(0, (5, 2)), label="Central, 63% LHV electrolyzer", zorder=3)
    l3, = ax.plot(years, [r["low_cost_contract"] for r in tr], color=BROWN, lw=1.7, ls=(0, (1, 1.6)), label="Central, low-cost contract", zorder=3)
    for y, dx, dy, ha in ((2025, 6, 6, "left"), (2030, 6, 7, "left"), (2040, -5, 7, "right"), (2050, -4, 7, "right")):
        v = central[y]["net_cost"]; ax.plot(y, v, "o", color=BLUE, ms=5, zorder=5, clip_on=False)
        ax.annotate(f"{v:.2f}", (y, v), xytext=(dx, dy), textcoords="offset points", ha=ha, fontweight="bold", fontsize=8.5)
    ax.set(xlim=(2025, 2050), ylim=(4, 17), xlabel="Model year", ylabel=f"Plant-gate cost ({UNIT})", yticks=range(4, 17, 2))
    ax.legend(handles=[l1, l2, l3, full, mid], ncol=3, loc="lower left", bbox_to_anchor=(-.01, 1.01), fontsize=7.5, columnspacing=1.4, handlelength=2.4)
    fig.subplots_adjust(left=.085, right=.97, bottom=.135, top=.84); save(fig, "Figure3_cost_trajectory.png")


# ---------------------------------------------------------------- Figure 4: components and waterfall
def figure4():
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 3.49), width_ratios=[1, 1.75])
    keys = ["capital", "fixed_om", "electricity", "co2", "coproduct_credit"]
    for i, (y, col) in enumerate(((2025, BLUE), (2030, PALE), (2050, ORANGE))):
        a.bar(np.arange(5) + (i - 1) * .27, [central[y][k] for k in keys], .27, color=col, ec="black", lw=.5, label=str(y))
    a.axhline(0, color="black", lw=.8); a.set_xticks(range(5), ["Capital", "Fixed\nO&M", "Power", "CO₂", "Credit"], fontsize=7)
    a.set(ylabel=UNIT, ylim=(-2, 10.2), yticks=range(-2, 11, 2))
    a.legend(ncol=3, loc="lower left", bbox_to_anchor=(-.04, 1.0), handlelength=1, handletextpad=.4, columnspacing=.9, fontsize=7.5)
    b.set(ylim=(0, 15), xlim=(-.6, 8.6)); level = central[2025]["net_cost"]; pos = 0
    labels = ["2025", "Capital\n+ O&M", "Power", "CO₂", "2030", "Capital\n+ O&M", "Power", "CO₂", "2050"]
    total = lambda i, v: (b.bar(i, v, .74, color=BLUE, ec="black", lw=.5), b.text(i, v + .25, f"{v:.2f}", ha="center", fontweight="bold", fontsize=7.5))
    total(0, level)
    for y0, y1 in ((2025, 2030), (2030, 2050)):
        c0, c1 = central[y0], central[y1]
        for d in (c1["capital"] + c1["fixed_om"] - c0["capital"] - c0["fixed_om"], c1["electricity"] - c0["electricity"], c1["co2"] - c0["co2"]):
            b.plot([pos + .37, pos + .63], [level, level], color=GREY, lw=.7); pos += 1
            b.bar(pos, abs(d), .74, bottom=min(level, level + d), color="white" if d > 0 else ORANGE, hatch="////" if d > 0 else None, ec="black", lw=.5)
            top = d > 0; b.text(pos, max(level, level + d) + .25 if top else min(level, level + d) - .22, f"{d:+.2f}".replace("-", "−"),
                                ha="center", va="bottom" if top else "top", fontsize=7.5)
            level += d
        b.plot([pos + .37, pos + .63], [level, level], color=GREY, lw=.7); pos += 1; total(pos, c1["net_cost"])
    b.set_xticks(range(9), labels, fontsize=7); b.set_ylabel(UNIT)
    for ax, s in ((a, "A   Cost components"), (b, "B   Change in central cost")): ax.set_title(s, loc="left", fontweight="bold", fontsize=8.5, pad=23)
    fig.subplots_adjust(left=.075, right=.99, bottom=.125, top=.83, wspace=.2); save(fig, "Figure4_cost_components.png")


# ---------------------------------------------------------------- Figure 5: variance shares
def figure5():
    fig, ax = plt.subplots(figsize=(WIDTH, 3.375)); sh = [m.factorial_shares(by_year[y]) for y in m.YEARS]
    local, glob = (np.array([s[k] for s in sh]) for k in (x.LOCAL, x.GLOBAL)); top = np.full(len(years), 100.0)
    ax.fill_between(years, 0, local, color=BLUE, lw=0); ax.fill_between(years, local, local + glob, color=ORANGE, lw=0)
    ax.fill_between(years, local + glob, top, fc="white", ec=GREY, hatch="////", lw=.3); anchors(ax)
    ax.set(xlim=(2025, 2050), ylim=(0, 100), yticks=range(0, 101, 25), xlabel="Model year", ylabel="Share of within-year cost variance")
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    ax.legend(handles=[Patch(fc=BLUE, label="Australian electricity and financing"), Patch(fc=ORANGE, label="Global equipment learning"),
                       Patch(fc="white", ec=GREY, hatch="////", label="Cross-scale interactions")], ncol=2, loc="lower left", bbox_to_anchor=(-.01, 1.0))
    fig.subplots_adjust(left=.1, right=.97, bottom=.13, top=.85); save(fig, "Figure5_variance_shares.png")


# ---------------------------------------------------------------- Figure 6: paired projects
def figure6():
    fig, ax = plt.subplots(figsize=(WIDTH, 3.31)); anchors(ax); ax.axhline(0, color="black", lw=.9, zorder=2)
    styles = {.05: (ORANGE, ORANGE, (0, (5, 2))), .132: (BLUE, BLUE, "-"), .18: (GREEN, DKGREEN, (0, (6, 1.6, 1, 1.6)))}
    for lr, (c, txt, ls) in styles.items():
        gap = [x.paired(y, lr, .05)["gap_A_minus_B"] for y in m.YEARS]
        ax.plot(years, gap, color=c, ls=ls, lw=2, label=f"AEL learning {100 * lr:g}%", zorder=3)
        first = x.first_advantage(lr, .05, m.HEADLINE)
        if first:
            v = gap[first - 2025]; ax.plot(first, v, "o", color=c, ms=5.5, zorder=4)
            ax.annotate(str(first), (first, v), xytext=(0, -9), textcoords="offset points", ha="center", va="top", color=txt, fontweight="bold",
                        fontsize=8.5, bbox=dict(fc="white", ec="none", pad=.6), zorder=5)
    ax.text(2025.5, .07, "B costs less", color=GREY, va="center"); ax.text(2025.5, -.13, "A costs less", color=GREY, va="center")
    ax.set(xlim=(2025, 2050), ylim=(-.225, .53), yticks=np.arange(-2, 6) / 10, xlabel="Model year", ylabel=f"Project A minus project B ({UNIT})")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}".replace("-", "−")))
    ax.legend(ncol=3, loc="lower left", bbox_to_anchor=(-.01, 1.0), handlelength=3)
    fig.subplots_adjust(left=.1, right=.97, bottom=.135, top=.89); save(fig, "Figure6_paired_projects.png")


# ---------------------------------------------------------------- Figure S1: workflow
def figure_s1():
    fig, ax = canvas(3.9, 100, 62)
    steps = [("Interpolate annual inputs", "Experience grows geometrically. Electricity prices change linearly."),
             ("Set the technology state", "Apply learning rates and floors to capital and performance."),
             ("Evaluate each project", "Annualize capital, add operating costs and subtract co-product revenue."),
             ("Compare the 81 cases within each year", "Compute the cost distribution, variance shares and paired project gaps."),
             ("Compare years from 2025 to 2050", "Separate price and efficiency effects and identify ranking changes.")]
    for i, (h, s) in enumerate(steps):
        y0 = 51 - i * 12.3; ec, fc = (BLUE, "#ECF4FB") if i < 3 else (ORANGE, "#FFF6E3")
        box(ax, 3, y0, 94, 10, ec, fc)
        ax.text(6.5, y0 + 6.5, f"{i + 1}   {h}", fontweight="bold", fontsize=8.8, va="center"); ax.text(9.4, y0 + 3, s, fontsize=7.8, va="center", color=GREY)
        if i: arrow(ax, (50, y0 + 12.3), (50, y0 + 10))
    save(fig, "FigureS1_workflow.png")


# ---------------------------------------------------------------- Figure S2: domestic timing diagnostic
def figure_s2():
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.75))
    a.plot(years, [float(m.DOM[y]["early_units"]) for y in m.YEARS], color=BLUE, lw=2, label="Early deployment")
    a.plot(years, [float(m.DOM[y]["delayed_units"]) for y in m.YEARS], color=ORANGE, lw=2, ls=(0, (2.4, 1)), label="Delayed deployment")
    a.set(ylabel="Experience index (2025 = 1)", ylim=(-2, 64))
    gap = [m.timing_diagnostic(y)["local_bop_5pct"] for y in m.YEARS]
    b.plot(years, gap, color=BLUE, lw=2, label="5% local BOP learning"); b.axhline(0, color="#555577", lw=1, ls=(0, (4, 2)), label="Global learning only")
    for y, dx, dy, ha in ((2030, 0, 7, "center"), (2040, 3, 6, "left"), (2050, -2, 8, "right")):
        v = gap[y - 2025]; b.plot(y, v, "o", color=BLUE, ms=5, clip_on=False)
        b.annotate(f"{v:.3f}", (y, v), xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=7.5)
    b.set(ylabel=f"Delayed minus early ({UNIT})", ylim=(-.008, .13))
    for ax, s in ((a, "A   Domestic experience"), (b, "B   Cost of delayed deployment")):
        ax.set(xlim=(2025, 2050), xticks=(2025, 2030, 2040, 2050), xlabel="Model year")
        ax.set_title(s, loc="left", fontweight="bold", fontsize=8.5, pad=20)
        ax.legend(ncol=2, loc="lower left", bbox_to_anchor=(-.03, .99), fontsize=7, handlelength=1.7, columnspacing=.7, handletextpad=.4, borderpad=.2)
    fig.subplots_adjust(left=.075, right=.95, bottom=.155, top=.81, wspace=.3); save(fig, "FigureS2_timing_diagnostic.png")


# ---------------------------------------------------------------- Figure S3: financing and AEL learning
def figure_s3():
    fig, ax = plt.subplots(figsize=(5.92, 3.36))
    for w, c, mk in zip(m.FACTORS[1], (GREEN, BLUE, ORANGE), "os^"):
        mean = [np.mean([r["net_cost"] for r in by_year[2050] if r["wacc"] == w and r["ael_learning_rate"] == lr]) for lr in m.FACTORS[2]]
        ax.plot([100 * lr for lr in m.FACTORS[2]], mean, mk, color=c, mec="black", mew=.6, ms=6.5, label=f"{100 * w:g}% real WACC")
    ax.set(xlim=(3, 20), xticks=[100 * lr for lr in m.FACTORS[2]], ylim=(9, 13.2), xlabel="AEL capital learning per doubling (%)", ylabel=f"Mean cost ({UNIT})")
    ax.set_xticklabels([f"{100 * lr:g}" for lr in m.FACTORS[2]]); ax.legend(ncol=3, loc="lower left", bbox_to_anchor=(-.01, 1.0))
    fig.subplots_adjust(left=.1, right=.98, bottom=.135, top=.9); save(fig, "FigureS3_wacc_ael_learning.png")


if __name__ == "__main__":
    for draw in (figure1, figure2, figure3, figure4, figure5, figure6, figure_s1, figure_s2, figure_s3): draw()
    print("Figures written to", FIG)
