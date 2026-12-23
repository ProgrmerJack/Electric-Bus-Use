"""Odometers of electric against other city buses in Israel, by operator and build year.

Reads   data/extracts/israel_buses_2026-12-22.csv.gz: every bus in public transport, with its odometer
Writes  results/israel_odometers.json
Paper   Abstract; sections 2.2 and 2.4; Fig. 2b; Supplementary Table 6
"""

import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import EXTRACTS
from estimation import fit_ratio, group_id
from storage import save

READ_ON = 2026.97  # 22 December 2026, in years
BUILT = (2018, 2025)
MAX_KM_A_YEAR = 200_000


def city_buses(d):
    d = d[d.service.eq('city') & d.built.between(*BUILT) & d.km.notna() & d.drive.notna()].copy()
    d['years'] = READ_ON - (d.built + 0.5)  # on average since the middle of the build year
    d = d[d.km / d.years <= MAX_KM_A_YEAR]
    d['miles'], d['buses'], d['agency'] = d.km, 1.0, d.operator
    d['is_electric'] = d.drive.eq('electric')
    d['operator_built'] = group_id(d.operator, d.built)
    d['cluster_built'] = group_id(d.cluster, d.built)
    d['size_built'] = group_id(d['size'], d.built)
    return d


def compare(buses, same='operator_built'):
    d = buses[buses.groupby(same).is_electric.transform('nunique') > 1]
    electric, other = d[d.is_electric], d[~d.is_electric]
    return {
        **fit_ratio(d, 'is_electric', [same, 'size_built']),
        'electric_buses': len(electric),
        'other_buses': len(other),
        'km_a_year': {
            'electric': electric.km.sum() / electric.years.sum(),
            'other': other.km.sum() / other.years.sum(),
        },
    }


def main():
    register = pd.read_csv(EXTRACTS / 'israel_buses_2026-12-22.csv.gz')
    buses = city_buses(register)
    diesel = buses[buses.drive != 'gas']
    recent = buses.built >= 2022  # the first years with more than a few dozen electric buses
    save(
        'israel_odometers',
        {
            'buses_listed': len(register),
            'electric_buses_listed': int(register.drive.eq('electric').sum()),
            'against_diesel': compare(diesel),
            'against_diesel_and_gas': compare(buses),
            'same_cluster_of_lines': compare(diesel, 'cluster_built'),
            'built_since_2022_against_diesel': compare(diesel[diesel.built >= 2022]),
            'built_since_2022_against_diesel_and_gas': compare(buses[recent]),
            'by_build_year': {str(int(y)): compare(diesel[diesel.built == y]) for y in (2022, 2023, 2024, 2025)},
        },
    )


if __name__ == '__main__':
    main()
