"""Shared chart style for the notebooks: white surface, recessive axes, thin marks,
and a fixed categorical palette (validated default slots, applied in order)."""
import matplotlib as mpl
import matplotlib.pyplot as plt

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
MUTED = "#b8c4d0"


def setup():
    mpl.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 110, "figure.facecolor": "white", "axes.facecolor": "white",
        "font.size": 10.5, "font.family": "DejaVu Sans",
        "axes.edgecolor": GRID, "axes.labelcolor": INK2, "axes.titlesize": 12.5, "axes.titleweight": "bold",
        "axes.titlecolor": INK, "axes.titlelocation": "left", "axes.titlepad": 12,
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
        "xtick.color": INK2, "ytick.color": INK2, "xtick.major.size": 0, "ytick.major.size": 0,
        "legend.frameon": False, "legend.fontsize": 9.5, "lines.linewidth": 2,
    })


def hbar(ax, labels, values, highlight=None, fmt="{:,.0f}", color=SERIES[0]):
    """Horizontal bars with direct value labels; optional highlighted labels in the accent color."""
    colors = [SERIES[1] if highlight and l in highlight else color for l in labels]
    y = range(len(labels))
    ax.barh(y, values, color=colors, height=0.62)
    ax.set_yticks(list(y), labels)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    vmax = max(values) if len(values) else 1
    for i, v in enumerate(values):
        ax.text(v + vmax * 0.01, i, fmt.format(v), va="center", color=INK, fontsize=9)
    ax.set_xlim(0, vmax * 1.15)
