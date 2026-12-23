"""What became of Chicago's 23 Proterra buses when their maker failed in August 2023?

Hours in service per bus against 450 diesel buses built in 2014-2019, from bus positions, before (May 2022 to
July 2023) and after (from January 2024); and days in long absences, February to May of 2023 and of 2025.

Reads   data/extracts/us_bus_positions/ (Chicago)
Writes  results/chicago_proterra_buses.json
Paper   Section 2.6; Supplementary Note 3; Supplementary Fig. 3g
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from positions import DRAWS, SEED, long_absences, numbers, sampled_days, service_by_day
from storage import save

BEFORE = ('2022-05-20', '2023-07-31')
AFTER = ('2024-01-01', '2026-12-31')
GROUPS = ('electric', 'older')


def minutes_by_day(days):
    """For each group, a table of minutes in service: one row per bus, one column per sampled day."""
    table = days.groupby(['bus', 'date']).minutes.sum().unstack(fill_value=0.0)
    return {group: table.reindex(numbers('chicago', group)).fillna(0.0) for group in GROUPS}


def period(table, limits):
    return table.loc[:, [date for date in table.columns if limits[0] <= date <= limits[1]]].to_numpy()


def change(tables):
    """Hours per electric bus after over before, relative to the older diesel buses."""
    e0, e1 = period(tables['electric'], BEFORE), period(tables['electric'], AFTER)
    o0, o1 = period(tables['older'], BEFORE), period(tables['older'], AFTER)

    def estimate(electric, older, days_before, days_after):
        """With weights for buses and days."""
        after = (electric @ e1 @ days_after) / (older @ o1 @ days_after)
        before = (electric @ e0 @ days_before) / (older @ o0 @ days_before)
        return after / before

    def ones(n):
        return np.ones(n)

    def resampled(rng, n):
        return np.bincount(rng.integers(0, n, n), minlength=n).astype(float)

    n_electric, n_older, n_before, n_after = len(e0), len(o0), e0.shape[1], e1.shape[1]
    rng = np.random.default_rng(SEED)
    buses = [
        estimate(resampled(rng, n_electric), resampled(rng, n_older), ones(n_before), ones(n_after))
        for _ in range(DRAWS)
    ]
    rng = np.random.default_rng(SEED)
    buses_and_days = [
        estimate(resampled(rng, n_electric), resampled(rng, n_older), resampled(rng, n_before), resampled(rng, n_after))
        for _ in range(DRAWS)
    ]
    low, high = np.percentile(buses, [2.5, 97.5])
    wide_low, wide_high = np.percentile(buses_and_days, [2.5, 97.5])
    return {
        'ratio': estimate(ones(n_electric), ones(n_older), ones(n_before), ones(n_after)),
        'low': low,
        'high': high,
        'with_days_resampled': {'low': wide_low, 'high': wide_high},
    }


def first_appearances(tables):
    """How many of the 23 buses had been seen in service by the end of September 2022?"""
    seen = tables['electric'] > 0
    first = seen.idxmax(axis=1)[seen.any(axis=1)]
    return {'buses': len(seen), 'by_end_of_september_2022': int((first <= '2022-09-30').sum())}


def by_quarter(tables):
    """Hours a day per bus in each quarter."""
    result = {}
    quarters = pd.PeriodIndex(tables['electric'].columns, freq='Q').astype(str)
    for quarter in sorted(set(quarters)):
        now = quarters == quarter
        hours = {group: table.loc[:, now].to_numpy().mean() / 60 for group, table in tables.items()}
        result[quarter] = {**hours, 'ratio': hours['electric'] / hours['older'], 'days_sampled': int(now.sum())}
    return result


def change_in_long_absences():
    """Points by which the share of days in long absences rose from 2023 to 2025, beyond the diesel buses."""
    share = {}
    for group in GROUPS:
        for year in (2023, 2025):
            service, _ = service_by_day('chicago', group, year)
            share[group, year] = long_absences(service).mean(axis=1)
    rise = {group: share[group, 2025] - share[group, 2023] for group in GROUPS}
    electric, older = rise['electric'], rise['older']
    rng = np.random.default_rng(SEED)
    resampled = []
    for _ in range(DRAWS):
        one, two = rng.integers(0, len(electric), len(electric)), rng.integers(0, len(older), len(older))
        resampled.append(electric[one].mean() - older[two].mean())
    low, high = np.percentile(resampled, [2.5, 97.5])
    return {'points': electric.mean() - older.mean(), 'low': low, 'high': high}


def main():
    tables = minutes_by_day(sampled_days('chicago', since=BEFORE[0]))
    save(
        'chicago_proterra_buses',
        {
            'hours_after_against_before': change(tables),
            'by_quarter': by_quarter(tables),
            'buses_seen': first_appearances(tables),
            'rise_in_long_absences_2023_to_2025': change_in_long_absences(),
        },
    )


if __name__ == '__main__':
    main()
