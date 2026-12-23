"""At which link of the chain from a bus owned to a mile driven do electric buses fall behind?

Distance per bus owned is a product: days outside long absences (14 days or more), times the share of these on which the bus
goes out, times hours on such a day, times speed. The log of the distance ratio is therefore a sum of four parts. The parts
are added up over the fleets, each fleet counting once or each electric bus counting once, and the interval comes from
leaving out one city at a time.

Then an upper estimate for range. The longest day a series of electric buses shows it can do (the 95th percentile of its days
in service) is taken as its range. Every day of the comparison buses is cut off there, or, if duties cannot be split, every
longer day is replaced by an average day within that range. The distance lost in this way is set against the gap.

Reads   results/bus_positions.json and long_absences.json, data/extracts/us_bus_positions/ and the panel
Writes  results/what_holds_the_gap.json
Paper   Abstract; sections 2.3 and 2.4; Fig. 3c; Table 1; Supplementary Table 11
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from estimation import pooled_shares
from fleets import load_panel, same_agency_ratio
from inventory import COMBUSTION
from positions import ALL_FLEETS, FLEETS, FLEETS_2026, IN_SERVICE, city_of, numbers, sampled_days
from storage import load, save

COMPARED = [fleet for fleet in {**FLEETS, **FLEETS_2026} if numbers(fleet, 'combustion')]
# fleets that hold buses parked for new batteries; Seattle's Gillig buses are not among them
UNDER_RECALL = ('seattle40', 'seattle60')
NOT_UNDER_RECALL = 'seattle40gillig'
PARTS = ('long_absences', 'kept_in_on_other_days', 'shorter_hours', 'lower_speed')
BETTER_USED = 0.3  # ratio of distance that splits the ten fleets into two halves


# ---- the parts of the gap


def parts_of(fleet, positions, windows):
    """Logs of the ratios that make up the distance ratio of a fleet."""
    x = positions[fleet]
    days = np.log(x['days_in_service']['ratio'])
    long = days * windows[fleet]['share_of_gap_in_long_absences']['value']
    return {
        'long_absences': long,
        'kept_in_on_other_days': days - long,
        'shorter_hours': np.log(x['hours_on_such_days']['ratio']),
        'lower_speed': np.log(x['miles_an_hour']['ratio']),
    }


def long_absences_by_differences(fleet, positions, windows):
    """The part of long absences if the gap in days in service is divided by differences of shares, not by logs."""
    x, days = windows[fleet], np.log(positions[fleet]['days_in_service']['ratio'])
    away = x['in_long_absences']['electric']['value'] - x['in_long_absences']['other']['value']
    return days * away / (x['in_service']['other']['value'] - x['in_service']['electric']['value'])


# ---- an upper estimate for range


def miles_by_day(buses, days):
    """Miles of each bus on each of its days in service."""
    by_day = days[days.bus.isin(buses)].groupby(['bus', 'date'])[['minutes', 'miles']].sum()
    return by_day[by_day.minutes >= IN_SERVICE].miles


def left_after_cut(miles, longest):
    """The share of distance that is left if no day is longer than this."""
    return miles.clip(upper=longest).sum() / miles.sum()


def left_within(miles, longest):
    """The same if every longer day is replaced by an average day that is not longer."""
    return miles[miles <= longest].mean() / miles.mean()


def range_estimate(fleet, gap):
    """Each series of electric buses has its own range; the losses are averaged by the number of buses seen."""
    days = sampled_days(fleet)
    other = miles_by_day(numbers(fleet, 'combustion'), days)
    series = {}
    for first, last in ALL_FLEETS[fleet]['electric']:
        electric = miles_by_day(range(first, last + 1), days)
        longest = np.percentile(electric, 95)
        series[f'{first}-{last}'] = {
            'buses': electric.index.get_level_values('bus').nunique(),
            'longest_day': longest,
            'mean_day': electric.mean(),
            'left_if_cut': left_after_cut(other, longest),
            'left_if_not_split': left_within(other, longest),
        }
    buses = [x['buses'] for x in series.values()]
    left = {k: np.average([x[k] for x in series.values()], weights=buses) for k in ('left_if_cut', 'left_if_not_split')}
    return {
        'series': series,
        'mean_day_of_comparison_buses': other.mean(),
        'share_of_gap_if_days_are_cut': np.log(left['left_if_cut']) / gap,
        'share_of_gap_if_duties_cannot_be_split': np.log(left['left_if_not_split']) / gap,
        'logs': {'cut': np.log(left['left_if_cut']), 'not_split': np.log(left['left_if_not_split'])},
    }


# ---- the whole country: agencies with short, middling and long duties


def by_length_of_duties(panel):
    """The ratio in 2022-2025 at agencies in thirds by the distance of their combustion buses in 2017-2020.

    Buses one to eight years old. The agencies are sorted by an earlier period, because sorting by the denominator of the ratio
    itself would lift the ratio in the first third and lower it in the last.
    """
    age = panel.year - panel.built
    in_age = panel[~panel.missing & age.between(1, 8) & (panel.electric | panel.combustion)]
    recent = in_age[in_age.year.between(2022, 2025)]
    earlier = in_age[in_age.year.between(2017, 2020) & in_age.combustion].groupby('agency')[['miles', 'buses']].sum()
    both_kinds = recent.groupby('agency').electric.nunique().loc[lambda kinds: kinds > 1].index
    per_bus = (earlier.miles / earlier.buses).loc[lambda miles: miles > 0]
    third = pd.qcut(per_bus[per_bus.index.isin(both_kinds)], 3, labels=['short', 'middling', 'long'])
    result = {}
    for name in third.cat.categories:
        x = recent[recent.agency.isin(third.index[third == name])]
        kinds = {'electric': x[x.electric], 'combustion': x[x.combustion]}
        result[name] = {
            **same_agency_ratio(x, ['battery'], COMBUSTION),
            'agencies_in_third': int((third == name).sum()),
            'miles_a_day_per_bus': {k: y.miles.sum() / y.buses.sum() / 365 for k, y in kinds.items()},
        }
    return result


def main():
    positions, absences = load('bus_positions'), load('long_absences')
    measured = {**positions['fleets'], **positions['autumn_2026']}
    windows = {**absences['windows'], **absences['autumn_2026']}

    rows, ranges = [], {}
    for fleet in [*COMPARED, NOT_UNDER_RECALL]:
        gap = np.log(measured[fleet]['miles_a_day_per_bus']['ratio'])
        ranges[fleet] = range_estimate(fleet, gap)
        rows.append(
            {
                'fleet': fleet,
                'city': city_of(fleet),
                'electric_buses': measured[fleet]['electric_buses'],
                'gap': gap,
                **parts_of(fleet, measured, windows),
                'long_absences_by_differences': long_absences_by_differences(fleet, measured, windows),
                'range_if_days_are_cut': ranges[fleet]['logs']['cut'],
                'range_if_duties_cannot_be_split': ranges[fleet]['logs']['not_split'],
            }
        )
    every_row = pd.DataFrame(rows).set_index('fleet')
    table = every_row.loc[COMPARED]
    columns = [*PARTS, 'range_if_days_are_cut', 'range_if_duties_cannot_be_split']
    samples = {
        'all_fleets': table,
        'without_buses_under_recall': every_row.drop(index=list(UNDER_RECALL)),
        'four_cities_2023_to_2026': table[table.index.isin(FLEETS)],
        'autumn_2026': table[table.index.isin(FLEETS_2026)],
    }
    better_used = np.exp(table.gap) >= BETTER_USED
    samples['better_used'], samples['worse_used'] = table[better_used], table[~better_used]
    # is the part of long absences larger than that of shorter hours?
    differences = {
        name: pooled_shares(x.assign(difference=x.long_absences - x.shorter_hours), ['difference'])['difference']
        for name, x in samples.items()
    }
    save(
        'what_holds_the_gap',
        {
            'parts_of_the_gap_in_logs': every_row.drop(columns=['city', 'electric_buses']).to_dict('index'),
            'pooled': {
                name: {'fleets': len(x), 'cities': x.city.nunique(), **pooled_shares(x, columns)}
                for name, x in samples.items()
            },
            'pooled_each_bus_alike': pooled_shares(table, columns, weight='electric_buses'),
            'pooled_if_days_are_divided_by_differences': pooled_shares(table, ['long_absences_by_differences']),
            'long_absences_minus_shorter_hours': differences,
            'range': ranges,
            'by_length_of_duties': by_length_of_duties(load_panel()),
            'comparison_buses_days_in_service': np.mean([measured[f]['days_in_service']['other'] for f in COMPARED]),
        },
    )


if __name__ == '__main__':
    main()
