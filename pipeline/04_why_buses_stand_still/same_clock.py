"""US cities measured as Israel is: how many of all buses owned are out on a working day, and on the road at each hour?

The ten US fleets with a comparison, by the rules of israel_bus_days.py: weekdays of the windows read day by day; buses in service
on none of six days in a row that begin on a Thursday (in Israel the days read are 17 to 22 December); and, for the eight fleets
whose hours are known, the share of all buses owned that are on the road.

Reads   data/extracts/us_bus_positions/every_day_*.csv.gz, autumn_2026_*.csv.gz; data/extracts/us_bus_duties/
Writes  results/same_clock.json
Paper   Abstract; section 2.4; Fig. 4; Supplementary Table 13
"""

import pathlib
import sys

import numpy as np
import pandas as pd
from scipy.stats import t as student

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import DUTIES, POSITIONS
from positions import ALL_FLEETS, FLEETS, FLEETS_2026, IN_SERVICE, city_of, expand, numbers, sampled_days
from storage import save

GROUPS = ('electric', 'combustion')
HOURS_KNOWN = ('chicago', 'newyork40', 'newyork60', 'boston', 'oakland', 'seattle40', 'seattle60', 'madison')
COMPARED = [*FLEETS, *(fleet for fleet in FLEETS_2026 if numbers(fleet, 'combustion'))]
CLOCK = range(4, 25)
SIX_DAYS, THURSDAY = 6, 3


def minutes_by_day(fleet, group):
    """One row per bus, one column per day of the window; days before a new bus first appears are left empty."""
    if fleet in FLEETS_2026:
        days = sampled_days(fleet)
    else:
        days = pd.read_csv(POSITIONS / f'every_day_{city_of(fleet)}_2025.csv.gz')
    dates = pd.date_range(days.date.min(), days.date.max()).strftime('%Y-%m-%d')
    ids, new = numbers(fleet, group), set(expand(ALL_FLEETS[fleet].get('delivered', [])))
    table = days[days.bus.isin(ids)].pivot_table(index='bus', columns='date', values='minutes', aggfunc='sum')
    table = table.reindex(index=ids, columns=dates).fillna(0.0)
    for bus in new & set(ids):
        seen = np.flatnonzero(table.loc[bus] >= IN_SERVICE)
        table.loc[bus, dates[: seen[0]] if len(seen) else dates] = np.nan
    return table.dropna(how='all')


def by_the_day(fleet):
    result = {}
    for group in GROUPS:
        table = minutes_by_day(fleet, group)
        weekday = pd.to_datetime(table.columns).day_of_week
        on_weekdays = table.loc[:, weekday < 5].to_numpy()
        on_weekdays = on_weekdays[~np.isnan(on_weekdays)]
        out = on_weekdays >= IN_SERVICE
        starts = [i for i in np.flatnonzero(weekday == THURSDAY) if i + SIX_DAYS <= table.shape[1]]
        six_days = np.concatenate([table.iloc[:, i : i + SIX_DAYS].dropna().to_numpy() for i in starts])
        result[group] = {
            'buses': len(table),
            'days_in_service': out.mean(),
            'hours_on_such_days': on_weekdays[out].mean() / 60,
            'out_on_none_of_six_days': (six_days < IN_SERVICE).all(axis=1).mean(),
        }
    return result


def geometric_mean(fleets, measure):
    """Electric over other buses, each fleet alike, with an interval from leaving out one city at a time."""
    logs = pd.Series({fleet: np.log(x['electric'][measure] / x['combustion'][measure]) for fleet, x in fleets.items()})
    cities = pd.Series({fleet: city_of(fleet) for fleet in fleets})
    without = np.array([logs[cities != city].mean() for city in cities.unique()])
    n = len(without)
    half = student.ppf(0.975, n - 1) * np.sqrt((n - 1) / n * ((without - without.mean()) ** 2).sum())
    return {'ratio': np.exp(logs.mean()), 'low': np.exp(logs.mean() - half), 'high': np.exp(logs.mean() + half)}


def by_the_clock():
    """Share of all buses owned on the road, weekdays; each electric bus alike, other buses with the weight of their fleet's."""
    curves, weight = {group: [] for group in GROUPS}, []
    for fleet in HOURS_KNOWN:
        hours = pd.read_csv(DUTIES / f'hours_{city_of(fleet)}.csv.gz')
        dates = pd.read_csv(DUTIES / f'duties_{city_of(fleet)}.csv.gz', usecols=['date']).date.unique()
        weekdays = [d for d in dates if pd.Timestamp(d).weekday() < 5 and d >= ALL_FLEETS[fleet]['start']]
        new = set(expand(ALL_FLEETS[fleet].get('delivered', [])))
        for group in GROUPS:
            ids = numbers(fleet, group)
            own = hours[hours.bus.isin(ids)]
            owned = len([bus for bus in ids if bus not in new or bus in set(own.bus)])
            curves[group].append([own[str(hour)].sum() / 60 / (owned * len(weekdays)) for hour in CLOCK])
            if group == 'electric':
                weight.append(owned)
    return {
        'from_hour': list(CLOCK),
        'fleets': len(HOURS_KNOWN),
        **{group: np.average(curves[group], axis=0, weights=weight) for group in GROUPS},
    }


def main():
    fleets = {fleet: by_the_day(fleet) for fleet in COMPARED}
    measures = ('days_in_service', 'hours_on_such_days', 'out_on_none_of_six_days')
    save(
        'same_clock',
        {
            'fleets': fleets,
            'mean_of_fleets': {
                group: {measure: np.mean([x[group][measure] for x in fleets.values()]) for measure in measures}
                for group in GROUPS
            },
            'electric_over_other': {measure: geometric_mean(fleets, measure) for measure in measures[:2]},
            'on_the_road': by_the_clock(),
        },
    )


if __name__ == '__main__':
    main()
