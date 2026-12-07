import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from green_stock.config import PROJECT_ROOT, RESULTS_DIR

FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"

LABELS = {"har": "HAR", "garch": "GARCH", "gjr": "GJR-GARCH", "lightgbm": "LightGBM",
          "combo": "GJR + LightGBM", "riskmetrics": "RiskMetrics (EWMA, Normal)",
          "normal": "Combined, Normal", "student_t": "Combined, Student-t", "fhs": "Combined, FHS"}

MODELS = ["combo", "gjr", "lightgbm", "garch", "har"]
MODEL_COLOURS = dict(zip(MODELS, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]))
MODEL_MARKERS = dict(zip(MODELS, ["o", "s", "^", "D", "v"]))

METHODS = ["riskmetrics", "normal", "student_t", "fhs"]
CHOSEN, OTHER = "#257de0", "#9dc8f7"

ZONES = {"green": ("Green (0–4 breaches)", "#0aac23", "white"),
         "amber": ("Amber (5–9)", "#fbb315", "#191919"),
         "red": ("Red (10+)", "#dc3c3d", "white")}

INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
STYLE = {"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "axes.edgecolor": AXIS,
         "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
         "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.8,
         "xtick.color": MUTED, "ytick.color": MUTED, "legend.frameon": False}


def improvement_by_year(table):
    gain = -table[MODELS]
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.axhline(0, color=AXIS, linewidth=1)
        for model in MODELS:
            ax.plot(gain.index, gain[model], color=MODEL_COLOURS[model], marker=MODEL_MARKERS[model],
                    linewidth=2, markersize=6, label=LABELS[model])
        ax.set_xticks(gain.index)
        ax.set_ylabel("QLIKE improvement over EWMA (0 = EWMA)")
        ax.set_title("Volatility forecasts: improvement over EWMA by year", loc="left", fontweight="bold")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncols=len(MODELS))
    return fig


def calm_vs_stressed(table):
    gain = -table[MODELS]
    x = np.arange(len(gain.index))
    width = 0.8 / len(MODELS)
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.axhline(0, color=AXIS, linewidth=1)
        for i, model in enumerate(MODELS):
            ax.bar(x + (i - (len(MODELS) - 1) / 2) * width, gain[model], width, color=MODEL_COLOURS[model],
                   edgecolor="white", linewidth=1, label=LABELS[model])
        ax.set_xticks(x, [f"{regime.capitalize()} days" for regime in gain.index])
        ax.set_ylabel("QLIKE improvement over EWMA (0 = EWMA)")
        ax.set_title("Volatility forecasts on calm and stressed days", loc="left", fontweight="bold")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncols=len(MODELS))
        fig.text(0.01, -0.06, "Stressed: FTSE 100 22-day volatility in its top 10% over 2019 to 2026.",
                 color=MUTED, fontsize=9)
    return fig


def breach_rates_99(table):
    rates = table.loc[METHODS, "breach_99"] * 100
    y = np.arange(len(METHODS))
    with plt.rc_context({**STYLE, "axes.grid.axis": "x"}):
        fig, ax = plt.subplots(figsize=(8, 3.5))
        ax.barh(y, rates, height=0.6, color=[CHOSEN if method == "student_t" else OTHER for method in METHODS])
        for position, rate in zip(y, rates):
            ax.text(max(rate, 1) + 0.03, position, f"{rate:.2f}%", va="center")
        ax.axvline(1, color=INK, linestyle="--", linewidth=1)
        ax.text(1.03, -0.75, "1% target", va="center")
        ax.set_yticks(y, [LABELS[method] for method in METHODS])
        ax.set_ylim(len(METHODS) - 0.5, -1)
        ax.set_xlabel("Share of days the loss was worse than 99% VaR (%)")
        ax.set_title("99% VaR breach rate, 2020 to 2026", loc="left", fontweight="bold")
    return fig


def traffic_light(table):
    shares = table.loc[METHODS, list(ZONES)] * 100
    y = np.arange(len(METHODS))
    left = np.zeros(len(METHODS))
    with plt.rc_context({**STYLE, "axes.grid": False}):
        fig, ax = plt.subplots(figsize=(8, 3.5))
        for zone, (label, colour, text) in ZONES.items():
            bars = ax.barh(y, shares[zone], left=left, height=0.6, color=colour,
                           edgecolor="white", linewidth=1.5, label=label)
            ax.bar_label(bars, labels=[f"{v:.0f}%" if v >= 8 else "" for v in shares[zone]],
                         label_type="center", color=text)
            left += shares[zone].to_numpy()
        ax.set_yticks(y, [LABELS[method] for method in METHODS])
        ax.invert_yaxis()
        ax.set_xlim(0, 100)
        ax.set_xlabel("Share of company-years (%)")
        ax.set_title("Basel traffic light for 99% VaR, per company-year", loc="left", fontweight="bold")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncols=len(ZONES))
    return fig


CHARTS = {"improvement_by_year": (improvement_by_year, "qlike_by_year"),
          "calm_vs_stressed": (calm_vs_stressed, "qlike_by_regime"),
          "breach_rates_99": (breach_rates_99, "breach_rates"),
          "traffic_light": (traffic_light, "traffic_light")}


def main():
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    for name, (draw, table) in CHARTS.items():
        fig = draw(pd.read_parquet(RESULTS_DIR / f"{table}.parquet"))
        path = FIGURES_DIR / f"{name}.png"
        fig.savefig(path, dpi=200, bbox_inches="tight")
        plt.close(fig)
        print("Saved", path.relative_to(PROJECT_ROOT))


if __name__ == "__main__":
    main()
