"""The look shared by all figures, drawn at the size of print: 7.2 inches wide, type of 7 points.

Blue is battery-electric in every figure. Panels carry a letter only; what they show is said in the legend of the paper.
"""

import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import FIGURES
from storage import load  # noqa: F401  (used by the figure scripts)

BLUE, ORANGE, GREEN, GREY, PALE = '#2b6cb0', '#c05621', '#2f855a', '#718096', '#cbd5e0'
SMALL = 6.2  # type of the smaller notes
ALL, PART, REGISTERED = (
    'D',
    'o',
    's',
)  # markers: every bus or vehicle, a part of them, all registered buses of a country

plt.rcParams.update(
    {
        'font.family': 'DejaVu Sans',  # comes with matplotlib, so the figures are the same on every machine
        'font.size': 7,
        'axes.spines.top': False,
        'axes.spines.right': False,
        'pdf.fonttype': 42,
        'legend.frameon': False,
        'legend.fontsize': SMALL,
    }
)


def tag(ax, letter, x=-0.02, y=1.02):
    """The letter of a panel."""
    ax.text(x, y, letter, transform=ax.transAxes, fontweight='bold', fontsize=9, ha='right', va='bottom')


def dashed(ax, at=1, vertical=True):
    """The line of equal distance, or another reference."""
    (ax.axvline if vertical else ax.axhline)(at, color=GREY, lw=0.6, ls='--', zorder=1)


def estimate(ax, x, y, color, marker=PART, size=3.5):
    """A point with its interval, if it has one."""
    if 'low' in x:
        ax.plot([x['low'], x['high']], [y, y], color=color, lw=1.2, zorder=3)
    ax.plot(x['ratio'], y, marker, color=color, ms=size + 0.5 if marker == ALL else size, zorder=4)


def forest(ax, rows, xlabel, right, step=0.25):
    """One line per comparison: label, point, interval, and the ratio in figures at the right edge.

    A row is (label, estimate, colour, marker). None leaves a gap; a text stands above the group that follows.
    """
    y, places, labels = 0, [], []
    for row in rows:
        if row is None:
            y += 0.55
        elif isinstance(row, str):
            box = {'fc': 'white', 'ec': 'none', 'pad': 0.5}  # over the line of equal distance
            across = ax.get_yaxis_transform()
            ax.text(0.02, y, row, transform=across, fontsize=SMALL, color=GREY, va='center', bbox=box, zorder=2)
            y += 0.95
        else:
            label, x, color, marker = row
            estimate(ax, x, y, color, marker)
            ax.text(1.01, y, f'{x["ratio"]:.2f}', transform=ax.get_yaxis_transform(), fontsize=SMALL, va='center')
            places.append(y)
            labels.append(label)
            y += 1
    dashed(ax)
    ax.set_yticks(places)
    ax.set_yticklabels(labels)
    ax.set_ylim(y - 0.4, -0.7)
    ax.set_xlim(0, right)
    ax.set_xticks([step * i for i in range(int(right / step) + 1)])
    ax.set_xlabel(xlabel)


def save(fig, name):
    for kind, extra in (('pdf', {'metadata': {'CreationDate': None}}), ('png', {'dpi': 220})):
        fig.savefig(FIGURES / f'{name}.{kind}', bbox_inches='tight', **extra)
    plt.close(fig)
    print(f'written: figures/output/{name}.pdf and .png')
