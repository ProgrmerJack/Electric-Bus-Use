"""How much of the gap in Oakland comes from buses that are not ready for service?

AC Transit runs diesel, hybrid, hydrogen and battery-electric buses of 40 ft side by side and reports for each technology
the share of buses ready for service in 2025 and the miles. The share of the gap in miles that lack of readiness
explains is the logarithm of the ratio of readiness over the logarithm of the ratio of miles per bus, as for the
fleets evaluated by the national laboratory (evaluation_logs.py).

Reads   data/coded/oakland_by_technology_2025.csv (typed from AC Transit, Zero Emission Program Annual Progress Report,
        24 June 2026, Figs 13, 18 and 22)
Writes  results/oakland_by_technology.json
Paper   Section 2.5; Supplementary Table 18
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import CODED
from storage import save


def fleet(d, technology):
    d = d[d.technology == technology]
    series = d[d.series != 'all']
    return {
        'buses': series.buses.sum(),
        'miles_per_bus': series.miles.sum() / series.buses.sum(),
        'ready': d.ready.dropna().iloc[0],
        'miles_between_road_calls': series.miles.sum() / series.road_calls.sum(),
    }


def main():
    d = pd.read_csv(CODED / 'oakland_by_technology_2025.csv', dtype={'series': str})
    fleets = {name: fleet(d, name) for name in ('diesel', 'hybrid', 'hydrogen', 'battery-electric')}
    diesel = fleets['diesel']
    against_diesel = {}
    for name, x in fleets.items():
        if name != 'diesel':
            miles, ready = x['miles_per_bus'] / diesel['miles_per_bus'], x['ready'] / diesel['ready']
            against_diesel[name] = {
                'distance': miles,
                'ready': ready,
                'share_of_gap_from_readiness': np.log(ready) / np.log(miles),
            }
    save('oakland_by_technology', {'fleets': fleets, 'against_diesel': against_diesel})


if __name__ == '__main__':
    main()
