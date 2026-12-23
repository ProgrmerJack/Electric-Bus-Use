"""Buses of nine US cities followed by number, from public archives of their positions.

FLEETS, five fleets in four cities, 2023 to 2026. Two extracts per city (stage 00): sampled days with minutes in
service, miles and routes of every bus; and every day of a window of four months with the minutes in service only.
FLEETS_2026, six fleets in five more cities, autumn 2026. One extract per city: minutes, miles and routes of every
bus on every day.
"""

import numpy as np
import pandas as pd

from paths import POSITIONS

IN_SERVICE = 30  # minutes with positions on a trip that make a day in service
LONG_ABSENCE = 14  # days in a row without service
DRAWS = 1000
SEED = 1

# fleet numbers of the electric buses followed and of combustion buses of like length and age; first day counted.
# Buses 'delivered' during the period count from their first appearance. Each range of electric buses is one series.
FLEETS = {
    'chicago': {
        'name': 'Chicago',
        'electric': [(600, 622)],
        'combustion': [(8350, 8949)],
        'delivered': [(8350, 8949)],
        'older': [(7900, 8349)],  # diesel buses built in 2014-2019, all there before the electric ones
        'start': '2023-01-01',
    },
    'newyork40': {
        'name': 'New York, 40 ft',
        'city': 'newyork',
        'electric': [(4965, 5024)],
        'combustion': [(7851, 7989), (8755, 8963), (9416, 9499), (9510, 9912)],
        'start': '2025-01-01',
    },
    'newyork60': {
        'name': 'New York, 60 ft',
        'city': 'newyork',
        'electric': [(4950, 4964)],
        'combustion': [(6126, 6286)],
        'start': '2023-04-28',
    },
    'sanfrancisco': {
        'name': 'San Francisco',
        'electric': [(5001, 5012)],
        'delivered': [(5011, 5012)],  # in the inventory from 2025 on
        'combustion': [(8751, 8780), (8800, 8969)],
        'start': '2024-01-01',
    },
    'boston': {
        'name': 'Boston, 60 ft',
        'electric': [(1295, 1299)],
        'combustion': [(1250, 1293), (1300, 1344)],
        'start': '2024-01-01',
    },
}
OTHER_ELECTRIC = {'newyork': [(5025, 5218), (5603, 5692)]}  # newer electric buses, in neither group

FLEETS_2026 = {
    'oakland': {
        'name': 'Oakland',
        'electric': [(8001, 8005), (8006, 8028)],  # New Flyer, Gillig
        'combustion': [(1601, 1635), (1641, 1690), (1701, 1750)],
        'start': '2026-09-01',
    },
    'santamonica': {
        'name': 'Santa Monica',
        'electric': [(2101, 2118), (2501, 2515)],
        'combustion': [(1701, 1719), (1801, 1819)],
        'start': '2026-09-01',
    },
    'seattle40': {
        'name': 'Seattle, 40 ft',
        'city': 'seattle',
        'electric': [(4700, 4719), (1000, 1099)],
        'combustion': [(7300, 7494)],
        'delivered': [(1018, 1099)],  # the federal inventory of 2025 lists the first 18 of these Gillig buses
        'start': '2026-09-09',
    },
    'seattle60': {
        'name': 'Seattle, 60 ft',
        'city': 'seattle',
        'electric': [(4800, 4819)],
        'combustion': [(6220, 6289), (6400, 6412)],
        'start': '2026-09-09',
    },
    'madison': {
        'name': 'Madison, 60 ft',  # it has no combustion bus of that length: those of 40 ft are taken
        'electric': [(2301, 2362)],
        'combustion': [(1901, 1915), (2004, 2015), (2201, 2215)],
        'start': '2026-09-01',
    },
    'missoula': {
        'name': 'Missoula',  # nearly all electric: too few combustion buses for a comparison
        'electric': [(19601, 19606), (21201, 21202), (21701, 21704), (23705, 23708), (25709, 25720)],
        'combustion': [],
        'delivered': [(25713, 25720)],
        'start': '2026-09-01',
    },
}
# Seattle's 40 ft fleet by maker: its New Flyer buses, like those of 60 ft, were parked in October 2025 under a recall
SEATTLE_BY_MAKER = {
    'seattle40newflyer': {**FLEETS_2026['seattle40'], 'name': 'New Flyer', 'electric': [(4700, 4719)]},
    'seattle40gillig': {**FLEETS_2026['seattle40'], 'name': 'Gillig', 'electric': [(1000, 1099)]},
}
# Madison's three 40 ft Proterra buses stand parked under a recall, and are left out of its fleet of 60 ft buses above
MADISON_WITH_PARKED_BUSES = {
    'madisonwithparked': {
        **FLEETS_2026['madison'],
        'name': 'Madison, with three parked Proterra buses',
        'city': 'madison',
        'electric': [(2301, 2362), (2001, 2003)],
    }
}
# electric buses built since 2022, by the build years in the federal inventory of 2025; Seattle's from 1018 on came later
BUILT_SINCE_2022 = {
    'newyork40': [(4965, 5024)],
    'sanfrancisco': [(5005, 5006), (5010, 5012)],
    'oakland': [(8008, 8028)],
    'santamonica': [(2501, 2515)],
    'seattle40': [(1000, 1099)],
    'madison': [(2301, 2362)],
}
AUTUMN_2026 = {**FLEETS_2026, **SEATTLE_BY_MAKER, **MADISON_WITH_PARKED_BUSES}
ALL_FLEETS = {**FLEETS, **AUTUMN_2026}


def city_of(fleet):
    return ALL_FLEETS[fleet].get('city', fleet)


def expand(ranges):
    return [number for first, last in ranges for number in range(first, last + 1)]


def numbers(fleet, group):
    return expand(ALL_FLEETS[fleet][group])


# ---- minutes, miles and routes


def sampled_days(fleet, since=None, until=None):
    """The days read for this city; in autumn 2026 these are all days."""
    extract = 'autumn_2026' if fleet in AUTUMN_2026 else 'sampled_days'
    days = pd.read_csv(POSITIONS / f'{extract}_{city_of(fleet)}.csv.gz', dtype={'route': str})
    days = days[days.date >= (since or ALL_FLEETS[fleet]['start'])]
    return days[days.date <= until] if until else days


def totals_per_bus(fleet, days):
    """Days owned and in service, minutes and miles over the sampled days, one row per bus of each group."""
    dates = days.date.unique()
    by_day = days.groupby(['bus', 'date'])[['minutes', 'miles']].sum().reset_index()
    by_day['service'] = by_day.minutes >= IN_SERVICE
    delivered = expand(ALL_FLEETS[fleet].get('delivered', []))
    groups = []
    for group in ('electric', 'combustion', 'older'):
        ids = expand(ALL_FLEETS[fleet].get(group, []))
        if not ids:
            continue
        seen = by_day[by_day.bus.isin(ids)]
        first = seen.groupby('bus').date.min()
        counted = [bus for bus in ids if bus not in delivered or bus in first.index]
        totals = seen.groupby('bus')[['service', 'minutes', 'miles']].sum().reindex(counted).fillna(0.0)
        totals['owned'] = [(dates >= first[bus]).sum() if bus in delivered else len(dates) for bus in counted]
        groups.append(totals.assign(group=group).reset_index(names='bus'))
    return pd.concat(groups, ignore_index=True)


FACTORS = ('days_in_service', 'hours_on_such_days', 'miles_an_hour')
MEASURES = (*FACTORS, 'hours_a_day_per_bus', 'miles_a_day_per_bus')


def use(totals):
    """The five MEASURES for the sum of a group; columns are service, minutes, miles and owned."""
    service, minutes, miles, owned = totals.sum(axis=0)
    hours = minutes / 60
    # the distance is measured over all time in service, waits included
    return np.array([service / owned, hours / service, miles / hours, hours / owned, miles / owned])


def group_totals(buses, group):
    return buses[buses.group == group][['service', 'minutes', 'miles', 'owned']].to_numpy(float)


def electric_only(buses):
    """The measures of electric buses that have no comparison, each with an interval from resampling buses."""
    a = group_totals(buses, 'electric')
    rng = np.random.default_rng(SEED)
    resampled = [use(a[rng.integers(0, len(a), len(a))]) for _ in range(DRAWS)]
    low, high = np.nanpercentile(resampled, [2.5, 97.5], axis=0)
    measures = {
        name: {'electric': x, 'low': low[i], 'high': high[i]} for i, (name, x) in enumerate(zip(MEASURES, use(a)))
    }
    return {**measures, 'electric_buses': len(a)}


def compare(buses, reference='combustion'):
    """Electric buses against the reference group: each measure with its ratio and an interval from resampling buses."""
    a, b = group_totals(buses, 'electric'), group_totals(buses, reference)
    rng = np.random.default_rng(SEED)
    resampled = []
    for _ in range(DRAWS):
        one, two = rng.integers(0, len(a), len(a)), rng.integers(0, len(b), len(b))
        resampled.append(use(a[one]) / use(b[two]))
    low, high = np.nanpercentile(resampled, [2.5, 97.5], axis=0)
    use_a, use_b = use(a), use(b)
    result = {
        name: {'electric': use_a[i], 'other': use_b[i], 'ratio': use_a[i] / use_b[i], 'low': low[i], 'high': high[i]}
        for i, name in enumerate(MEASURES)
    }
    logs = np.log([result[name]['ratio'] for name in FACTORS])
    result['share_of_gap'] = dict(zip(('days', 'hours', 'speed'), logs / logs.sum()))
    result['electric_buses'], result['other_buses'] = len(a), len(b)
    return result


# ---- every day of a window


def service_by_day(fleet, group, year):
    """Table bus by day (true if in service) and which of the days fall on a weekend.

    The window is 1 February to 31 May of the year, or autumn 2026. Days that the archive lacks are left out,
    and so are buses delivered during the window.
    """
    if fleet in AUTUMN_2026:
        days = sampled_days(fleet).groupby(['bus', 'date']).minutes.sum().reset_index()
    else:
        days = pd.read_csv(POSITIONS / f'every_day_{city_of(fleet)}_{year}.csv.gz')
    days = days[days.minutes >= IN_SERVICE]
    dates = pd.DatetimeIndex(sorted(days.date.unique()))
    delivered = expand(ALL_FLEETS[fleet].get('delivered', []))
    ids = [bus for bus in numbers(fleet, group) if bus not in delivered]
    own = days[days.bus.isin(ids)]
    table = pd.crosstab(own.bus, own.date).reindex(index=ids, columns=dates.strftime('%Y-%m-%d'), fill_value=0)
    return table > 0, dates.day_of_week >= 5


def long_absences(service, shortest=LONG_ABSENCE):
    """Which days without service belong to a run of `shortest` days or more. Takes and returns a table bus by day."""
    result = np.zeros(service.shape, bool)
    for i, days in enumerate(np.asarray(service)):
        start = 0
        for end in range(1, len(days) + 1):
            if end == len(days) or days[end] != days[start]:
                if not days[start] and end - start >= shortest:
                    result[i, start:end] = True
                start = end
    return result
