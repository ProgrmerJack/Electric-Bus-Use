"""How far do cars of the failed maker Fisker run, in a ride-hail fleet and in private hands?

Fisker filed for bankruptcy in June 2024. A New York leasing firm bought some 3,000 of its electric SUVs for ride-hail
drivers, and with them control of the software they depend on. Private owners were left to find repairs themselves.

Ride-hail cars: miles from one inspection to the next, against other electric ride-hail cars in the same quarter, errors
clustered by car. Private cars: miles between the first and last inspection, against other electric SUVs built in the same
year; intervals from resampling cars. Both also without Teslas, which run further than other electric cars.

Reads   data/extracts/new_york_electric_cars.csv.gz (stage 00, new_york_inspections.py)
Writes  results/fisker.json
Paper   Supplementary Note 3; Supplementary Fig. 2; Supplementary Table 33
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import EXTRACTS
from estimation import fit_ratio
from storage import save

SEED, DRAWS = 20261223, 4000
OTHER_ELECTRIC = ('Tesla', 'other electric')
SETTLED = '2025Q3'  # most of the cars were on the road from the summer of 2025
FEWEST = 100  # cars in a quarter


def ride_hail(d):
    d = d.assign(buses=d.days / 365.25, agency=d.vehicle, is_fisker=d.group.eq('Fisker'), everyone=0)

    def against(others, sample):
        sample = sample[sample.group.isin(['Fisker', *others])]
        return {
            **fit_ratio(sample, 'is_fisker', ['quarter', 'everyone']),
            'fisker_cars': sample[sample.is_fisker].vehicle.nunique(),
            'other_cars': sample[~sample.is_fisker].vehicle.nunique(),
        }

    settled = d[d.quarter >= SETTLED]
    d = d.assign(kind=d.group.where(~d.group.isin(OTHER_ELECTRIC), 'other electric'))
    by_quarter = {}
    for quarter, q in d.groupby('quarter'):
        cars = q.groupby('kind').vehicle.nunique()
        if (cars.reindex(['Fisker', 'other electric', 'with an engine'], fill_value=0) >= FEWEST).all():
            total = q.groupby('kind')[['miles', 'days']].sum()
            by_quarter[quarter] = {
                'miles_a_year': (total.miles / total.days * 365.25).to_dict(),
                'against_other_electric': against(OTHER_ELECTRIC, q),
            }
    early = d[d.quarter < SETTLED].groupby('kind').vehicle.unique()
    late = set(d[d.quarter >= '2026Q2'].vehicle)
    return {
        'since': SETTLED,
        'against_other_electric': against(OTHER_ELECTRIC, settled),
        'against_other_electric_without_teslas': against(['other electric'], settled),
        'against_cars_with_an_engine': against(['with an engine'], settled),
        'by_quarter': by_quarter,
        'seen_again_since_april_2026': {
            kind: {'cars_seen_before': len(cars), 'share': np.mean([car in late for car in cars])}
            for kind, cars in early.items()
        },
    }


def private(d, others=OTHER_ELECTRIC):
    fisker, others = d[d.group == 'Fisker'], d[d.group.isin(others)]

    def rate(miles, days):
        return miles.sum() / days.sum() * 365.25

    rng = np.random.default_rng(SEED)
    a, b = (q[['miles', 'days']].to_numpy(float) for q in (fisker, others))
    draws = []
    for _ in range(DRAWS):
        x, y = a[rng.integers(0, len(a), len(a))], b[rng.integers(0, len(b), len(b))]
        draws.append(rate(x[:, 0], x[:, 1]) / rate(y[:, 0], y[:, 1]))
    low, high = np.quantile(draws, [0.025, 0.975])
    ours, theirs = rate(fisker.miles, fisker.days), rate(others.miles, others.days)
    return {
        'ratio': ours / theirs,
        'low': low,
        'high': high,
        'fisker_cars': len(fisker),
        'other_cars': len(others),
        'miles_a_year': {'Fisker': ours, 'other electric': theirs},
        'median_miles_a_year': {
            'Fisker': (fisker.miles / fisker.days * 365.25).median(),
            'other electric': (others.miles / others.days * 365.25).median(),
        },
    }


def main():
    d = pd.read_csv(EXTRACTS / 'new_york_electric_cars.csv.gz')
    save(
        'fisker',
        {
            'ride_hail': ride_hail(d[d.owner == 'ride-hail']),
            'private': private(d[d.owner == 'private']),
            'private_without_teslas': private(d[d.owner == 'private'], ['other electric']),
        },
    )


if __name__ == '__main__':
    main()
