"""Did Toronto's 25 Proterra buses leave the street after their maker's failure?

The city publishes every incident that delays a bus, with its number. Incidents that are not a fault of the
vehicle (security, emergencies, collisions, diversions, staff) happen to buses on the street, so the days on
which a bus appears in one trace its use.

Reads   data/extracts/toronto_bus_incidents_2019_2026.csv.gz
Writes  results/toronto.json
Paper   Supplementary Note 3; Supplementary Table 32
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import EXTRACTS
from storage import save

GROUPS = {  # fleet numbers
    'proterra': (3725, 3749),
    'new_flyer_electric': (3700, 3724),
    'byd': (3750, 3759),
    'hybrid_2018_19': (3400, 3654),
}
ELECTRIC = ['proterra', 'new_flyer_electric', 'byd']
START_OF_SERVICE = {  # as published (Wikipedia, Toronto Transit Commission bus system, accessed 22 December 2026)
    'new_flyer_electric': '2019-06-03',
    'proterra': '2019-10-26',
    'byd': '2020-09-08',
}
REFERENCE = 'hybrid_2018_19'
BEFORE = ('2021-01-01', '2023-07-31')
AFTER = ('2024-01-01', '2025-12-31')
DRAWS = 2000
SEED = 1


def size(group):
    first, last = GROUPS[group]
    return last - first + 1


def days_on_the_street(incidents):
    """One row per bus and day with an incident that is not a fault of the vehicle.

    Until 2024 the reason is written out; from 2025 it is a code, and codes of vehicle faults start with E and a
    letter.
    """
    reason = incidents.reason
    fault = reason.str.contains('mechanical', case=False) | reason.str.match(r'^E[A-Z]')
    not_given = reason.str.fullmatch(r'\d*|nan')
    return incidents[~fault & ~not_given].drop_duplicates(['bus', 'date'])


def change(days):
    """Days per bus after over before, relative to the hybrids, with intervals from resampling buses."""
    counts = {}
    for group, (first, last) in GROUPS.items():
        own = days[days.group == group]
        counts[group] = np.column_stack(
            [
                own[own.date.between(*period)].groupby('bus').size().reindex(range(first, last + 1), fill_value=0)
                for period in (BEFORE, AFTER)
            ]
        ).astype(float)

    def relative(own, reference):
        own, reference = own.sum(axis=0), reference.sum(axis=0)
        return (own[1] / own[0]) / (reference[1] / reference[0])

    rng = np.random.default_rng(SEED)

    def resample(x):
        return x[rng.integers(0, len(x), len(x))]

    result = {}
    for group in ELECTRIC:
        draws = [relative(resample(counts[group]), resample(counts[REFERENCE])) for _ in range(DRAWS)]
        low, high = np.percentile(draws, [2.5, 97.5])
        result[group] = {'ratio': relative(counts[group], counts[REFERENCE]), 'low': low, 'high': high}
    return result


def main():
    incidents = pd.read_csv(EXTRACTS / 'toronto_bus_incidents_2019_2026.csv.gz', dtype={'reason': str})
    incidents['reason'] = incidents.reason.fillna('')
    days = days_on_the_street(incidents)
    days = days.assign(year=days.date.str[:4].astype(int))
    per_year = days.groupby(['group', 'year']).size().unstack(fill_value=0)

    recent = days[days.year.between(2021, 2025)].groupby('group').size()
    electric = recent[ELECTRIC].sum() / sum(size(group) for group in ELECTRIC)
    first_seen = incidents.groupby('group').date.min()  # are these the right fleet numbers?
    last_seen = incidents.groupby(['group', 'bus']).date.max()
    save(
        'toronto',
        {
            'days_a_year_per_bus': {group: (per_year.loc[group] / size(group)).to_dict() for group in GROUPS},
            'change_relative_to_hybrids': change(days),
            'electric_over_hybrid_2021_2025': electric / (recent[REFERENCE] / size(REFERENCE)),
            'days_from_start_of_service_to_first_incident': {
                group: (pd.Timestamp(first_seen[group]) - pd.Timestamp(start)).days
                for group, start in START_OF_SERVICE.items()
            },
            'buses_seen_in_2026': {group: int((last_seen[group] >= '2026-01-01').sum()) for group in GROUPS},
        },
    )


if __name__ == '__main__':
    main()
