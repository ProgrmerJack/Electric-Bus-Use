"""US cities measured as Israel is: how many of all buses owned are out on a working day, and on the road at each hour?

The ten US fleets with a comparison, by the rules of israel_bus_days.py: weekdays of the windows read day by day; buses in service
on none of six days in a row that begin on a Thursday (in Israel the days read are 17 to 22 December); and, where the hours are
known, the share of all buses owned that are on the road. Israel's buses were built since 2022, so the US electric buses built
since then are also measured alone. Each electric bus counts alike; the other buses of a fleet get the weight of its electric ones.

Reads   data/extracts/us_bus_positions/, data/extracts/us_bus_duties/, data/derived/bus_panel_2002_2025.csv.gz
Writes  results/same_clock.json
Paper   Abstract; section 2.4; Fig. 4; Supplementary Table 13
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import DUTIES, POSITIONS
from estimation import ratio_leaving_one_out
from fleets import load_panel
from positions import (
    ALL_FLEETS,
    BUILT_SINCE_2022,
    FLEETS,
    FLEETS_2026,
    IN_SERVICE,
    city_of,
    expand,
    numbers,
    sampled_days,
)
from storage import save

GROUPS = ('electric', 'combustion')
HOURS_KNOWN = ('chicago', 'newyork40', 'newyork60', 'boston', 'oakland', 'seattle40', 'seattle60', 'madison')
COMPARED = {fleet: ALL_FLEETS[fleet]['electric'] for fleet in (*FLEETS, *FLEETS_2026) if numbers(fleet, 'combustion')}
CLOCK = range(4, 25)
SIX_DAYS, THURSDAY = 6, 3
OWNERS = {  # the agencies with electric buses built since 2022, by their numbers in the inventory
    'newyork40': '20008',
    'sanfrancisco': '90015',
    'oakland': '90014',
    'santamonica': '90008',
    'seattle40': '1',
    'madison': '50005',
}
DRAWS, SEED = 2000, 1


def minutes_by_day(fleet, ids):
    """One row per bus, one column per day of the window; days before a new bus first appears are left empty."""
    if fleet in FLEETS_2026:
        days = sampled_days(fleet)
    else:
        days = pd.read_csv(POSITIONS / f'every_day_{city_of(fleet)}_2025.csv.gz')
    dates = pd.date_range(days.date.min(), days.date.max()).strftime('%Y-%m-%d')
    new = set(expand(ALL_FLEETS[fleet].get('delivered', [])))
    table = days[days.bus.isin(ids)].pivot_table(index='bus', columns='date', values='minutes', aggfunc='sum')
    table = table.reindex(index=ids, columns=dates).fillna(0.0)
    for bus in new & set(ids):
        seen = np.flatnonzero(table.loc[bus] >= IN_SERVICE)
        table.loc[bus, dates[: seen[0]] if len(seen) else dates] = np.nan
    return table.dropna(how='all')


def per_bus(fleet, ids):
    """For each bus: weekdays owned, weekdays in service, hours on them, spells of six days and those without service."""
    table = minutes_by_day(fleet, ids)
    weekday = pd.to_datetime(table.columns).day_of_week
    on_weekdays = table.loc[:, weekday < 5].to_numpy()
    out = np.nan_to_num(on_weekdays) >= IN_SERVICE
    starts = [i for i in np.flatnonzero(weekday == THURSDAY) if i + SIX_DAYS <= table.shape[1]]
    spells = np.stack([table.iloc[:, i : i + SIX_DAYS].to_numpy() for i in starts])
    counted = ~np.isnan(spells).any(axis=2)
    without = counted & (np.nan_to_num(spells) < IN_SERVICE).all(axis=2)
    return np.column_stack(
        [
            (~np.isnan(on_weekdays)).sum(axis=1),
            out.sum(axis=1),
            np.where(out, on_weekdays, 0).sum(axis=1) / 60,
            counted.sum(axis=0),
            without.sum(axis=0),
        ]
    ).astype(float)


def measures(rows):
    owned, out, hours, spells, without = rows.sum(axis=0)
    return np.array([out / owned, hours / out if out else np.nan, hours / owned, without / spells])


NAMES = ('days_in_service', 'hours_on_such_days', 'hours_per_bus', 'out_on_none_of_six_days')


def together(buses):
    """All fleets, each electric bus alike. The interval of a ratio comes from leaving out one city at a time, as elsewhere
    for all fleets together; that from resampling buses holds for these buses only."""
    weight = np.array([len(x['electric']) for x in buses.values()], float)

    def level(some, w):
        return {g: np.average([measures(x[g]) for x in some], axis=0, weights=w) for g in GROUPS}

    everything = level(list(buses.values()), weight)
    rng = np.random.default_rng(SEED)
    drawn = []
    for _ in range(DRAWS):
        some = [{g: x[g][rng.integers(0, len(x[g]), len(x[g]))] for g in GROUPS} for x in buses.values()]
        one = level(some, weight)
        drawn.append(one['electric'] / one['combustion'])
    low, high = np.nanpercentile(drawn, [2.5, 97.5], axis=0)
    cities = np.array([city_of(fleet) for fleet in buses])
    left_out = []
    for city in dict.fromkeys(cities):
        rest = cities != city
        one = level([x for x, keep in zip(buses.values(), rest) if keep], weight[rest])
        left_out.append(one['electric'] / one['combustion'])
    ratio = everything['electric'] / everything['combustion']
    return {
        'electric_buses': int(weight.sum()),
        'cities': len(set(cities)),
        **{g: dict(zip(NAMES, everything[g])) for g in GROUPS},
        'electric_over_other': {
            name: {
                **ratio_leaving_one_out(ratio[i], [x[i] for x in left_out]),
                'among_these_buses': {'ratio': ratio[i], 'low': low[i], 'high': high[i]},
            }
            for i, name in enumerate(NAMES[:3])
        },
    }


def owned_weekdays(fleet, ids, weekdays):
    """Weekdays read on which each bus was owned: a bus delivered in the period counts from its first appearance."""
    new = set(expand(ALL_FLEETS[fleet].get('delivered', []))) & set(ids)
    first = sampled_days(fleet).groupby('bus').date.min() if new else {}
    return sum(
        sum(day >= first[bus] for day in weekdays) if bus in new else len(weekdays)
        for bus in ids
        if bus not in new or bus in first
    )


def by_the_clock(electric):
    """Share of all buses owned that are on the road on weekdays, from each hour to the next."""
    curves, weight = {group: [] for group in GROUPS}, []
    for fleet, ranges in electric.items():
        hours = pd.read_csv(DUTIES / f'hours_{city_of(fleet)}.csv.gz')
        dates = pd.read_csv(DUTIES / f'duties_{city_of(fleet)}.csv.gz', usecols=['date']).date.unique()
        weekdays = [d for d in dates if pd.Timestamp(d).weekday() < 5 and d >= ALL_FLEETS[fleet]['start']]
        for group, ids in (('electric', expand(ranges)), ('combustion', numbers(fleet, 'combustion'))):
            own, owned = hours[hours.bus.isin(ids)], owned_weekdays(fleet, ids, weekdays)
            curves[group].append([own[str(hour)].sum() / 60 / owned for hour in CLOCK])
            if group == 'electric':
                weight.append(owned / len(weekdays))
    return {
        'from_hour': list(CLOCK),
        'fleets': len(electric),
        'cities': len({city_of(fleet) for fleet in electric}),
        'electric_buses': round(sum(weight)),
        **{group: np.average(curves[group], axis=0, weights=weight) for group in GROUPS},
    }


def newer_than_the_inventory(sample):
    """Electric buses followed that the federal inventory of 2025 does not list yet, so that they were built later."""
    panel = load_panel()
    listed = panel[panel.electric & (panel.year == 2025) & (panel.built >= 2022)].groupby('agency').buses.sum()
    return sum(max(0, len(x['electric']) - int(listed[OWNERS[fleet]])) for fleet, x in sample.items())


def main():
    others = {fleet: per_bus(fleet, numbers(fleet, 'combustion')) for fleet in COMPARED}
    samples = {'all_electric_buses': COMPARED, 'built_since_2022': BUILT_SINCE_2022}
    buses = {
        name: {
            fleet: {'electric': per_bus(fleet, expand(ranges)), 'combustion': others[fleet]}
            for fleet, ranges in sample.items()
        }
        for name, sample in samples.items()
    }
    save(
        'same_clock',
        {
            'fleets': {
                fleet: {g: {'buses': len(x[g]), **dict(zip(NAMES, measures(x[g])))} for g in GROUPS}
                for fleet, x in buses['all_electric_buses'].items()
            },
            'fleets_built_since_2022': {
                fleet: {'buses': len(x['electric']), **dict(zip(NAMES, measures(x['electric'])))}
                for fleet, x in buses['built_since_2022'].items()
            },
            **{name: together(sample) for name, sample in buses.items()},
            'newer_than_the_inventory_of_2025': newer_than_the_inventory(buses['built_since_2022']),
            'on_the_road': by_the_clock({f: COMPARED[f] for f in HOURS_KNOWN}),
            'on_the_road_built_since_2022': by_the_clock(
                {f: r for f, r in BUILT_SINCE_2022.items() if f in HOURS_KNOWN}
            ),
        },
    )


if __name__ == '__main__':
    main()
