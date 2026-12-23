"""Is a missing day part of a long absence, or does a working bus stay in the depot for the day?

Every day from 1 February to 31 May 2025 in four cities, in Chicago also of 2023, and every day of autumn 2026 in
five more. An absence is long if it lasts 14 days or more; a bus is working outside its long absences.

Reads   data/extracts/us_bus_positions/every_day_*.csv.gz and autumn_2026_*.csv.gz, and results/bus_positions.json
Writes  results/long_absences.json
Paper   Section 2.3; Fig. 3b; Methods, "Long absences"; Supplementary Tables 9 and 10
"""

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from positions import AUTUMN_2026, DRAWS, FLEETS, SEED, long_absences, numbers, service_by_day
from storage import load, save

WINDOWS = {  # name: fleet, year, comparison group
    'chicago_2023': ('chicago', 2023, 'older'),
    'chicago': ('chicago', 2025, 'older'),
    'newyork40': ('newyork40', 2025, 'combustion'),
    'newyork60': ('newyork60', 2025, 'combustion'),
    'sanfrancisco': ('sanfrancisco', 2025, 'combustion'),
    'boston': ('boston', 2025, 'combustion'),
}
WINDOWS_2026 = {fleet: (fleet, 2026, 'combustion') for fleet in AUTUMN_2026 if numbers(fleet, 'combustion')}
MEASURES = (
    'in_service',
    'in_long_absences',
    'in_short_absences',
    'working_bus_out',
    'working_bus_out_on_weekday',
    'working_bus_out_on_weekend_day',
)


def per_bus(fleet, group, year):
    """One row per bus: shares of days in service, in long and in short absences; then, for weekdays and for
    weekends, days out and working days."""
    service, weekend = service_by_day(fleet, group, year)
    service = service.to_numpy()
    long = long_absences(service)
    working = ~long
    return np.column_stack(
        [
            service.mean(axis=1),
            long.mean(axis=1),
            (working & ~service).mean(axis=1),
            service[:, ~weekend].sum(axis=1),
            working[:, ~weekend].sum(axis=1),
            service[:, weekend].sum(axis=1),
            working[:, weekend].sum(axis=1),
        ]
    )


def group_values(buses):
    """The MEASURES for a group of buses; none for days on which no bus of the group was working."""
    totals = buses.sum(axis=0)
    with np.errstate(invalid='ignore'):
        service, long, short = buses[:, :3].mean(axis=0)
        return [service, long, short, service / (1 - long), totals[3] / totals[4], totals[5] / totals[6]]


def values(electric, other):
    """The MEASURES of both groups, and the part of the gap in days in service that long absences hold."""
    a, b = group_values(electric), group_values(other)
    return np.array([*a, *b, held_by_long_absences(a[:2], b[:2])])


def held_by_long_absences(electric, other):
    """Days in service are the days outside long absences times the share of these on which a bus goes out.

    Like the factors of distance, the two multiply, so the gap is divided by their logs. Taking differences instead would
    give long absences more than the whole gap: a bus that is away for weeks cannot also be away for a day. The arguments
    hold the shares of days in service and in long absences.
    """
    (service, long), (other_service, other_long) = electric, other
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.log((1 - long) / (1 - other_long)) / np.log(service / other_service)


def compare(fleet, year, reference):
    electric, other = per_bus(fleet, 'electric', year), per_bus(fleet, reference, year)
    rng = np.random.default_rng(SEED)
    resampled = []
    for _ in range(DRAWS):
        one, two = rng.integers(0, len(electric), len(electric)), rng.integers(0, len(other), len(other))
        resampled.append(values(electric[one], other[two]))
    low, high = np.nanpercentile(resampled, [2.5, 97.5], axis=0)
    cells = [{'value': v, 'low': a, 'high': b} for v, a, b in zip(values(electric, other), low, high)]
    n = len(MEASURES)
    return {
        'electric_buses': len(electric),
        'other_buses': len(other),
        **{name: {'electric': cells[i], 'other': cells[n + i]} for i, name in enumerate(MEASURES)},
        'share_of_gap_in_long_absences': cells[-1],
    }


def electric_only(fleet, year):
    """The MEASURES of electric buses that have no comparison."""
    buses = per_bus(fleet, 'electric', year)
    rng = np.random.default_rng(SEED)
    resampled = [group_values(buses[rng.integers(0, len(buses), len(buses))]) for _ in range(DRAWS)]
    low, high = np.nanpercentile(resampled, [2.5, 97.5], axis=0)
    cells = [{'value': v, 'low': a, 'high': b} for v, a, b in zip(group_values(buses), low, high)]
    return {'electric_buses': len(buses), **{name: {'electric': cells[i]} for i, name in enumerate(MEASURES)}}


def with_other_lines():
    """The share of the gap in days that lies in long absences, if these begin at 7 or at 30 days instead of 14."""
    result = {}
    for shortest in (7, 30):
        result[shortest] = {}
        for name, (fleet, year, reference) in WINDOWS.items():
            share = {}
            for group in ('electric', reference):
                service = service_by_day(fleet, group, year)[0].to_numpy()
                share[group] = service.mean(), long_absences(service, shortest).mean()
            result[shortest][name] = held_by_long_absences(share['electric'], share[reference])
    return result


def days_in_window(windows):
    """First and last day and number of days read in each window."""
    result = {}
    for name, (fleet, year, _) in windows.items():
        days = service_by_day(fleet, 'electric', year)[0].columns
        result[name] = {'first': days[0], 'last': days[-1], 'days': len(days)}
    return result


def share_of_distance_gap(windows, positions):
    """Long absences hold a share of the gap in days, and days a share of the gap in distance: the product of the two."""
    return {
        fleet: positions[fleet]['share_of_gap']['days'] * windows[fleet]['share_of_gap_in_long_absences']['value']
        for fleet in FLEETS
    }


def silent_trackers(windows, against_inventory):
    """Did absent buses run with silent trackers? The inventory would then show this multiple of the tracked miles."""
    result = {}
    for row in against_inventory:
        if row['year'] == 2025:
            absent = windows[row['fleet']]['in_long_absences']['electric']['value']
            result[row['fleet']] = {
                'expected_if_running': 1 / (1 - absent),
                'electric': row['electric']['inventory'] / row['electric']['positions'],
                'other': row['other']['inventory'] / row['other']['positions'],
            }
    return result


def boston():
    """Days in long absences of Boston's five electric buses. Its note says that 1296, 1297 and 1299 wait for parts."""
    service, _ = service_by_day('boston', 'electric', 2025)
    days = long_absences(service).sum(axis=1)
    return {'days': service.shape[1], 'in_long_absences': dict(zip(numbers('boston', 'electric'), days))}


def main():
    windows = {name: compare(*window) for name, window in WINDOWS.items()}
    windows_2026 = {name: compare(*window) for name, window in WINDOWS_2026.items()}
    windows_2026['missoula'] = electric_only('missoula', 2026)
    positions = load('bus_positions')
    save(
        'long_absences',
        {
            'windows': windows,
            'autumn_2026': windows_2026,
            'days_in_autumn_2026': days_in_window({**WINDOWS_2026, 'missoula': ('missoula', 2026, None)}),
            'share_of_gap_with_other_lines': with_other_lines(),
            'share_of_distance_gap': share_of_distance_gap(windows, positions['fleets']),
            'silent_trackers': silent_trackers(windows, positions['against_inventory']),
            'boston': boston(),
        },
    )


if __name__ == '__main__':
    main()
