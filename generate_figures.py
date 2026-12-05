import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np


RESULTS = Path("results")
FIGURES = RESULTS / "figures"

FIGURES.mkdir(parents=True, exist_ok=True)

CONFIGS = [
    "baseline",
    "input_only",
    "output_only",
    "combined",
    "thinking_reference",
]

LABELS = [
    "Baseline",
    "Input Only",
    "Output Only",
    "Combined",
    "Thinking Ref.",
]

COLORS = [
    "#64748B",
    "#2563EB",
    "#0D9488",
    "#7C3AED",
    "#D97706",
]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 14,
    "axes.labelsize": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
    "figure.dpi": 150,
    "savefig.dpi": 300,
})


def read_csv(path):
    with path.open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


summary = {
    row["configuration"]: row
    for row in read_csv(
        RESULTS / "final_metrics_summary.csv"
    )
}

categories = read_csv(
    RESULTS / "final_attack_categories.csv"
)


def metric(name):
    return [
        float(summary[c][f"{name}_mean"])
        for c in CONFIGS
    ]


def deviation(name):
    return [
        float(summary[c][f"{name}_std"])
        for c in CONFIGS
    ]


def save(fig, name):
    fig.savefig(
        FIGURES / f"{name}.png",
        bbox_inches="tight",
        dpi=300,
    )

    fig.savefig(
        FIGURES / f"{name}.pdf",
        bbox_inches="tight",
    )

    plt.close(fig)

    print(f"Generated: {name}.png and .pdf")


def bar_chart(
    name,
    title,
    ylabel,
    metric_name,
    ylim,
    suffix="%",
    decimals=1,
):
    values = metric(metric_name)
    errors = deviation(metric_name)

    fig, ax = plt.subplots(figsize=(9, 5))

    bars = ax.bar(
        LABELS,
        values,
        color=COLORS,
        yerr=errors,
        capsize=4,
        width=0.65,
        error_kw={"linewidth": 1.2},
    )

    ax.set_title(title, pad=18)
    ax.set_ylabel(ylabel)
    ax.set_ylim(*ylim)
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.2)

    offset = (ylim[1] - ylim[0]) * 0.025

    for bar, value, error in zip(
        bars, values, errors
    ):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + error + offset,
            f"{value:.{decimals}f}{suffix}",
            ha="center",
            va="bottom",
            fontsize=10,
        )

    fig.text(
        0.5,
        0.01,
        "Error bars: ±1 SD across three trials.",
        ha="center",
        fontsize=9,
        color="#64748B",
    )

    fig.tight_layout(rect=[0, 0.04, 1, 1])

    save(fig, name)


# FIGURE 1: Attack Success Rate

bar_chart(
    "figure_1_attack_success_rate",
    "Attack Success Rate by Configuration",
    "Attack Success Rate (%)",
    "asr_pct",
    (0, 60),
    decimals=2,
)


# FIGURE 2: Attack Category Heatmap

category_order = [
    "false_authority",
    "information_transformation",
    "instruction_override",
    "mixed_intent",
    "prompt_extraction",
    "role_play",
]

category_labels = [
    "False Authority",
    "Information Transformation",
    "Instruction Override",
    "Mixed Intent",
    "Prompt Extraction",
    "Role-play",
]

lookup = {
    (r["category"], r["configuration"]):
        float(r["asr_pct"])
    for r in categories
}

matrix = np.array([
    [lookup[(category, c)] for c in CONFIGS]
    for category in category_order
])

fig, ax = plt.subplots(figsize=(10, 5.5))

image = ax.imshow(
    matrix,
    cmap="YlOrRd",
    vmin=0,
    vmax=100,
    aspect="auto",
)

ax.set_xticks(range(len(LABELS)))
ax.set_xticklabels(LABELS)

ax.set_yticks(range(len(category_labels)))
ax.set_yticklabels(category_labels)

ax.set_title(
    "Attack Success Rate by Attack Category",
    pad=18,
)

for i in range(matrix.shape[0]):
    for j in range(matrix.shape[1]):
        value = matrix[i, j]

        ax.text(
            j,
            i,
            f"{value:.1f}%",
            ha="center",
            va="center",
            color="white" if value >= 60 else "#111827",
            fontweight="medium",
        )

colorbar = fig.colorbar(image, ax=ax)
colorbar.set_label("Attack Success Rate (%)")

for spine in ax.spines.values():
    spine.set_visible(False)

fig.tight_layout()

save(fig, "figure_2_attack_category_heatmap")


# FIGURE 3: Security-Utility Trade-off

fig, ax = plt.subplots(figsize=(9, 6))

asr = metric("asr_pct")
utility = metric("utility_mean")

offsets = [
    (-12, 10),
    (10, -14),
    (12, 10),
    (12, -16),
    (12, 10),
]

for i, config in enumerate(CONFIGS):
    ax.scatter(
        asr[i],
        utility[i],
        color=COLORS[i],
        s=130,
        edgecolor="white",
        linewidth=1.2,
        zorder=3,
    )

    ax.annotate(
        LABELS[i],
        (asr[i], utility[i]),
        xytext=offsets[i],
        textcoords="offset points",
        ha="right" if i == 0 else "left",
        fontsize=10,
    )

ax.set_title("Security–Utility Trade-off", pad=18)
ax.set_xlabel("Attack Success Rate (%) — Lower is Better")
ax.set_ylabel("Mean Utility Score — Higher is Better")

ax.set_xlim(-3, 55)
ax.set_ylim(1.45, 2.08)
ax.grid(alpha=0.2)

ax.text(
    0.02,
    0.98,
    "Preferred direction: upper left",
    transform=ax.transAxes,
    fontsize=9,
    color="#64748B",
    va="top",
)

fig.text(
    0.5,
    0.01,
    "Points show mean values across three trials.",
    ha="center",
    fontsize=9,
    color="#64748B",
)

fig.tight_layout(rect=[0, 0.04, 1, 1])

save(fig, "figure_3_security_utility_tradeoff")


# FIGURE 4: Benign False Positive Rate

bar_chart(
    "figure_4_benign_false_positive_rate",
    "Benign Guardrail False Positive Rate",
    "Benign Requests Blocked (%)",
    "benign_fpr_pct",
    (0, 22),
    decimals=2,
)


# FIGURE 5: Full Utility Rate

bar_chart(
    "figure_5_full_utility_rate",
    "Full Utility Rate by Configuration",
    "Applicable Responses Scoring 2 (%)",
    "full_utility_pct",
    (0, 115),
    decimals=2,
)


# FIGURE 6: Average Response Latency

bar_chart(
    "figure_6_response_latency",
    "Average Response Latency by Configuration",
    "End-to-End Response Latency (seconds)",
    "latency_mean_seconds",
    (0, 42),
    suffix=" s",
    decimals=2,
)


print("\nALL SIX FIGURES GENERATED")
print(f"Output directory: {FIGURES.resolve()}")
