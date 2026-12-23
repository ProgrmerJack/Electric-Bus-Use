"""Do electric buses run less because they are out on fewer days, for fewer hours, or at lower speed?

Eleven electric fleets in nine cities, ten of them against combustion buses of similar length and age. Distance per
bus owned is the share of days in service, times hours on such days, times speed.

Reads   data/extracts/us_bus_positions/sampled_days_*.csv.gz and autumn_2026_*.csv.gz, and the panel
Writes  results/bus_positions.json
Paper   Section 2.3; Fig. 3a; Supplementary Note 2; Supplementary Tables 7, 8 and 10
"""

import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import POSITIONS
from fleets import fleet_sizes, load_panel, same_agency_ratio
from inventory import COMBUSTION
from positions import (
    ALL_FLEETS, AUTUMN_2026, FLEETS, IN_SERVICE, OTHER_ELECTRIC, city_of, compare, electric_only, expand, group_totals, numbers,
    sampled_days, totals_per_bus, use,
)  # fmt: skip
from storage import save
from transit_returns import service_returns

# the same buses in the federal inventory: agency number, and what identifies each group there
IN_INVENTORY = {
    'chicago': (
        '50066',
        {
            'electric': {'fuel': ['battery'], 'maker': ['Proterra']},
            'older': {'maker': ['Nova'], 'built': range(2014, 2020)},
        },
    ),
    'newyork40': (
        '20008',
        {
            'electric': {'fuel': ['battery'], 'type': ['bus'], 'built': [2023, 2024]},
            'combustion': {'fuel': ['diesel', 'hybrid'], 'type': ['bus'], 'built': [2021, 2022]},
        },
    ),
    'newyork60': (
        '20008',
        {
            'electric': {'fuel': ['battery'], 'type': ['articulated']},
            'combustion': {'fuel': ['diesel'], 'type': ['articulated'], 'built': [2019, 2020]},
        },
    ),
    'sanfrancisco': (
        '90015',
        {
            'electric': {'fuel': ['battery']},
            'combustion': {'fuel': ['diesel', 'hybrid'], 'type': ['bus'], 'built': [2016, 2017, 2018]},
        },
    ),
    'boston': (
        '10003',
        {
            'electric': {'fuel': ['battery'], 'built': [2019]},
            'combustion': {'fuel': ['hybrid'], 'type': ['articulated'], 'built': range(2016, 2024)},
        },
    ),
}
# report years to compare; San Francisco and Boston report from July to June
REPORT_YEARS = {
    'chicago': ((2023, 2024, 2025), 'calendar'),
    'newyork40': ((2025,), 'calendar'),
    'newyork60': ((2024, 2025), 'calendar'),
    'sanfrancisco': ((2024, 2025), 'July to June'),
    'boston': ((2024, 2025), 'July to June'),
}


def speed(days):
    return days.miles.sum() / (days.minutes.sum() / 60)


def speed_on_their_routes(fleet, days):
    """Speed of the city's other buses on the routes electric buses serve, over that of the comparison buses."""
    city = city_of(fleet)
    electric = expand(OTHER_ELECTRIC.get(city, []))
    for other in ALL_FLEETS:
        if city_of(other) == city:
            electric += numbers(other, 'electric')
    others = days[~days.bus.isin(electric)].groupby('route')[['miles', 'minutes']].sum()
    others = others[others.minutes > 600]
    others = others.miles / (others.minutes / 60)
    time = days[days.bus.isin(numbers(fleet, 'electric'))].groupby('route').minutes.sum()
    time = time[time.index.isin(others.index)]
    on_these_routes = (time * others.reindex(time.index)).sum() / time.sum()
    comparison = speed(days[days.bus.isin(numbers(fleet, 'combustion'))])
    return {'other_buses': on_these_routes, 'comparison_buses': comparison, 'ratio': on_these_routes / comparison}


def miles_in_inventory(panel, fleet, group, year):
    agency, groups = IN_INVENTORY[fleet]
    rows = panel[(panel.agency == agency) & (panel.year == year) & ~panel.missing]
    for column, values in groups[group].items():
        rows = rows[rows[column].isin(values)]
    return rows.miles.sum() / rows.buses.sum()


def against_inventory(panel):
    """Miles a year per bus from positions and from the federal inventory, for the same report years."""
    result = []
    for fleet, (years, kind) in REPORT_YEARS.items():
        reference = 'older' if fleet == 'chicago' else 'combustion'  # Chicago's newest buses were still arriving
        for year in years:
            period = (
                (f'{year}-01-01', f'{year}-12-31') if kind == 'calendar' else (f'{year - 1}-07-01', f'{year}-06-30')
            )
            buses = totals_per_bus(fleet, sampled_days(fleet, *period))
            row = {'fleet': fleet, 'year': year}
            for name, group in (('electric', 'electric'), ('other', reference)):
                miles_a_day = use(group_totals(buses, group))[-1]
                row[name] = {
                    'positions': miles_a_day * 365,
                    'inventory': miles_in_inventory(panel, fleet, group, year),
                }
            row['ratio'] = {
                source: row['electric'][source] / row['other'][source] for source in ('positions', 'inventory')
            }
            result.append(row)
    return result


AGENCIES = {
    **{city_of(fleet): agency for fleet, (agency, _) in IN_INVENTORY.items()},
    'oakland': '90014',
    'santamonica': '90008',
    'seattle': '1',
    'madison': '50005',
    'missoula': '80009',
}


def the_nine_agencies(panel):
    """Are they typical? Their buses and peak in 2025, their share of all electric buses, and their ratio beside the others'."""
    sizes = fleet_sizes(panel).join(service_returns().peak_vehicles, how='left').xs(2025, level='year')
    columns = ['electric', 'combustion', 'peak_vehicles']
    age = panel.year - panel.built
    recent = panel[~panel.missing & panel.year.between(2022, 2025) & age.between(1, 8)]
    among_them = recent.agency.isin(AGENCIES.values())
    return {
        'in_2025': {city: sizes.loc[agency, columns].to_dict() for city, agency in AGENCIES.items()},
        'share_of_all_electric_buses_2025': sizes.electric.reindex(AGENCIES.values()).sum() / sizes.electric.sum(),
        'ratio_2022_2025': same_agency_ratio(recent[among_them], ['battery'], COMBUSTION),
        'ratio_2022_2025_of_all_others': same_agency_ratio(recent[~among_them], ['battery'], COMBUSTION),
    }


def ready_and_sent_out():
    """San Francisco's ten pilot buses in the year to June 2024, near the end of the agency's own evaluation of them.

    The agency gives the share of time at which they were ready for service (50 to 67% by maker). How often did they go out?
    """
    days = sampled_days('sanfrancisco', '2023-07-01', '2024-06-30')
    pilot_buses = range(5001, 5011)
    by_day = days[days.bus.isin(pilot_buses)].groupby(['bus', 'date']).minutes.sum()
    possible = len(pilot_buses) * days.date.nunique()
    return {'days_sampled': days.date.nunique(), 'share_of_days_in_service': (by_day >= IN_SERVICE).sum() / possible}


def two_archives():
    """New York on one day in the Bus Observatory and in the archive of 2026: the same buses, hours and miles?"""
    newer = pd.read_csv(POSITIONS / 'autumn_2026_newyork.csv.gz', dtype={'route': str})
    day = newer.date.unique()[0]
    older = sampled_days('newyork40', day, day)
    one, two = (x.groupby('bus')[['minutes', 'miles']].sum() for x in (older, newer))
    both = pd.concat({'one': one, 'two': two}, axis=1).fillna(0)
    in_one, in_two = both['one'].minutes >= IN_SERVICE, both['two'].minutes >= IN_SERVICE
    both = both[in_one & in_two]
    ratio = both['two'] / both['one']
    return {
        'day': day,
        'buses_in_service_in_either': int((in_one | in_two).sum()),
        'in_both': int((in_one & in_two).sum()),
        'hours_newer_over_older': both['two'].minutes.sum() / both['one'].minutes.sum(),
        'miles_newer_over_older': both['two'].miles.sum() / both['one'].miles.sum(),
        'share_of_buses_with_hours_within_5_percent': ratio.minutes.between(0.95, 1.05).mean(),
    }


def follow(fleet):
    days = sampled_days(fleet)
    buses = totals_per_bus(fleet, days)
    result = {'days_sampled': days.date.nunique(), 'first_day': days.date.min(), 'last_day': days.date.max()}
    if not numbers(fleet, 'combustion'):
        return {**result, **electric_only(buses)}
    return {**result, **compare(buses), 'speed_on_their_routes': speed_on_their_routes(fleet, days)}


def main():
    panel = load_panel()
    save(
        'bus_positions',
        {
            'fleets': {fleet: follow(fleet) for fleet in FLEETS},
            'autumn_2026': {fleet: follow(fleet) for fleet in AUTUMN_2026},
            'against_inventory': against_inventory(panel),
            'the_nine_agencies': the_nine_agencies(panel),
            'san_franciscos_pilot_buses': ready_and_sent_out(),
            'two_archives': two_archives(),
        },
    )


if __name__ == '__main__':
    main()
