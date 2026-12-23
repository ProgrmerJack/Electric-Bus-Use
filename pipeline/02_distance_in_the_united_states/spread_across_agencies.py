"""Do the electric buses of one maker run equally far at every agency?

Miles of electric buses one to eight years old in 2022-2025 over the miles that as many combustion buses of the same agency, year
and type ran, for each agency with eight or more bus-years of a maker.

Writes  results/spread_across_agencies.json
Paper   Section 2.1; Supplementary Note 1
"""

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from fleets import load_panel
from storage import save

MAKERS = ('New Flyer', 'Gillig', 'BYD', 'Proterra')
FEWEST = 8  # bus-years of a maker at an agency


def load_electric():
    """Electric fleets with the miles expected of them: buses owned times miles per combustion bus at the agency."""
    d = load_panel()
    d = d[~d.missing & (d.electric | d.combustion) & d.year.between(2022, 2025) & (d.year - d.built).between(1, 8)]
    combustion, electric = d[d.combustion], d[d.electric].copy()
    electric['expected'] = np.nan
    for keys in (['agency', 'year', 'type'], ['agency', 'year']):  # any type where the agency has none of the same
        sums = combustion.groupby(keys)[['miles', 'buses']].sum()
        per_bus = electric.set_index(keys).index.map(sums.miles / sums.buses)
        electric['expected'] = electric.expected.fillna(per_bus.to_series(index=electric.index) * electric.buses)
    return electric[electric.expected > 0]


def main():
    electric, result = load_electric(), {}
    for maker in MAKERS:
        sums = electric[electric.maker == maker].groupby('agency')[['miles', 'expected', 'buses']].sum()
        ratio = (sums.miles / sums.expected)[sums.buses >= FEWEST]
        tenth, median, ninetieth = ratio.quantile([0.1, 0.5, 0.9])
        result[maker] = {'agencies': len(ratio), 'tenth': tenth, 'median': median, 'ninetieth': ninetieth}
    save('spread_across_agencies', result)


if __name__ == '__main__':
    main()
