"""Do electric buses run further where they are a larger share of the fleet?

Report years 2022-2025, buses one to six years old. Agencies that are nearly all electric have no combustion
buses to compare with, so electric buses are set against the national average of combustion buses of the same
build year, type and year. Within agencies, 2018-2025, the ratio of electric to combustion buses is followed as
the electric share changes.

Writes  results/share_of_fleet.json
Paper   Section 2.5; Supplementary Note 1; Supplementary Table 15
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import DERIVED
from estimation import as_ratio, drop_groups_without_miles, fit_ratio, fit_ratios, group_id
from fleets import fleet_sizes, follow_fleets, load_panel, look_up, same_agency_ratio, with_expected_miles
from inventory import COMBUSTION
from storage import save
from transit_returns import fuel_returns, service_returns

SHARES = {
    'up to 5%': (0, 0.05),
    '5-15%': (0.05, 0.15),
    '15-50%': (0.15, 0.5),
    '50-80%': (0.5, 0.8),
    'above 80%': (0.8, 1.01),
}
OWNED = {'1-5': (1, 5), '6-15': (6, 15), '16-40': (16, 40), '41 or more': (41, 9999)}
ANTELOPE_VALLEY = '90121'  # by far the largest agency above 80%


def in_share(fleets, limits):
    return fleets[(fleets.share > limits[0]) & (fleets.share <= limits[1])]


def against_national_average(electric):
    """Miles over expected miles in each class of electric share, with an interval from differences between agencies."""
    result = {}
    for name, limits in SHARES.items():
        agencies = in_share(electric, limits).groupby('agency')[['miles', 'expected']].sum()
        n = len(agencies)
        if n < 5:
            result[name] = {'agencies': n, 'note': 'too few'}
            continue
        ratio = agencies.miles.sum() / agencies.expected.sum()
        residual = (agencies.miles - ratio * agencies.expected) / agencies.expected.sum()
        se = np.sqrt((residual**2).sum() * n / (n - 1)) / ratio
        result[name] = {**as_ratio(np.log(ratio), se, n), 'agencies': n}
    return result


def within_agencies(buses):
    """Factor on the electric-to-combustion ratio of an agency for ten more points of electric share."""
    d = buses[buses.share <= 0.8]
    d = d[d.groupby(['agency', 'year']).electric.transform('nunique') > 1].copy()
    d['agency_year'] = group_id(d.agency, d.year)
    d['built_year'] = group_id(d.built, d.year)
    d['type_year'] = group_id(d.type, d.year)
    d['agency_technology'] = group_id(d.agency, d.electric)
    d['ten_points'] = d.electric * d.share * 10
    return fit_ratio(d, 'ten_points', ['agency_year', 'built_year', 'type_year', 'agency_technology'])


def same_buses(fleets, columns):
    """The same factor from following the same buses, for the share of this year ('now') or the next."""
    d = fleets.dropna(subset=columns).copy()
    d['agency_year'] = group_id(d.agency, d.year)
    d['cohort_year'] = group_id(d.electric, d.built, d.year)
    effects = ['fleet', 'agency_year', 'cohort_year']
    d = drop_groups_without_miles(d, effects)
    d = d[d.groupby('fleet').year.transform('nunique') > 1].copy()
    for column in columns:
        d[column] = d.electric * d[column] * 10
    return fit_ratios(d, columns, effects)[0]


def follow_same_buses(panel, share):
    f = follow_fleets(panel)
    f = f[f.built.between(2014, 2022) & f.year.between(2018, 2025) & (f.year > f.built) & ~f.missing]
    f = f[f.groupby(['agency', 'year']).electric.transform('nunique') > 1]
    f = f.assign(now=look_up(share, f.agency, f.year), next=look_up(share, f.agency, f.year + 1))
    f = f[f.now <= 0.8]

    electric_buses = f[f.electric].groupby(['agency', 'year']).buses.sum()
    weight = 1 / look_up(electric_buses, f.agency, f.year)
    alike = f.assign(buses=f.buses * weight, miles=f.miles * weight)
    proterra = f.electric & f.maker.eq('Proterra')
    return {
        'share_of_this_year': same_buses(f, ['now']),
        'share_of_this_and_the_next_year': same_buses(f, ['now', 'next']),
        'without_proterra': same_buses(f[~proterra], ['now']),
        'every_agency_alike': same_buses(alike, ['now']),
    }


def antelope_valley(panel, electric):
    """The first large agency to run only electric buses, against the nation and against its own past."""

    def miles_per_bus(x):
        return x.miles.sum() / x.buses.sum()

    recent = electric[electric.agency == ANTELOPE_VALLEY]
    own = panel[panel.agency == ANTELOPE_VALLEY]
    own = own[(own.year - own.built).between(1, 6)]
    now = miles_per_bus(own[own.electric & own.year.between(2022, 2025)])
    before = miles_per_bus(own[~own.electric & own.year.between(2015, 2019)])

    notes = pd.read_csv(DERIVED / 'inventory_notes_2021_2025.csv.gz', keep_default_na=False, na_values={'miles': ''})
    leased = notes[
        (notes.year == 2024)
        & notes.agency_name.str.contains('Antelope Valley')
        & notes.note.str.contains('leased to temporarily replace')
    ]
    return {
        'miles_per_bus': miles_per_bus(recent),
        'against_national_average': recent.miles.sum() / recent.expected.sum(),
        'own_combustion_miles_per_bus_2015_2019': before,
        'against_own_combustion_buses': now / before,
        'leased_diesel_coaches_2024': int(leased.buses.astype(float).sum()),
        'miles_of_the_leased_coaches': leased.miles.sum(),
    }


def local_service_of_antelope_valley(panel):
    """Which fuel its local service burns, and how far each bus of that service runs (coaches run its commuter lines)."""
    burned, served = fuel_returns(['MB']).loc[ANTELOPE_VALLEY], service_returns(['MB']).loc[ANTELOPE_VALLEY]
    buses = panel[(panel.agency == ANTELOPE_VALLEY) & (panel.year == 2025) & panel.type.isin(['bus', 'articulated'])]
    return {
        'gallons_of_fuel_2022_2025': burned.fuel.sum(),
        'buses_2025': buses.buses.sum(),
        'of_these_electric': buses.buses[buses.electric].sum(),
        'needed_at_peak_2025': served.peak_vehicles[2025],
        'miles_per_bus_2025': buses.miles.sum() / buses.buses.sum(),
        'electric_miles_over_miles_of_service_2025': burned.electric_miles[2025] / served.miles[2025],
    }


def main():
    panel = load_panel()
    sizes = fleet_sizes(panel)
    buses = panel[~panel.missing & (panel.electric | panel.combustion) & panel.year.between(2018, 2025)]
    buses = buses.assign(
        share=look_up(sizes.share, buses.agency, buses.year),
        electric_owned=look_up(sizes.electric, buses.agency, buses.year),
    )
    buses = buses[(buses.year - buses.built).between(1, 6)]
    late = buses[buses.year >= 2022]
    electric = with_expected_miles(late[late.electric], buses[buses.combustion])

    in_2025 = sizes.xs(2025, level='year')
    save(
        'share_of_fleet',
        {
            'against_national_average': against_national_average(electric),
            'without_proterra': against_national_average(electric[electric.maker != 'Proterra']),
            'without_antelope_valley': against_national_average(electric[electric.agency != ANTELOPE_VALLEY]),
            'at_the_same_agency': {
                name: same_agency_ratio(in_share(late, SHARES[name]), ['battery'], COMBUSTION)
                for name in ('up to 5%', '5-15%', '15-50%')
            },
            'where_battery_buses_were_in_2025': {
                name: in_share(in_2025, limits).electric.sum() / in_2025.electric.sum()
                for name, limits in SHARES.items()
            },
            'by_electric_buses_owned': {
                name: same_agency_ratio(late[late.electric_owned.between(*limits)], ['battery'], COMBUSTION)
                for name, limits in OWNED.items()
            },
            'within_agencies_per_ten_points': within_agencies(buses),
            'same_buses_per_ten_points': follow_same_buses(panel, sizes.share),
            'antelope_valley': antelope_valley(panel, electric),
            'antelope_valley_local_service': local_service_of_antelope_valley(panel),
        },
    )


if __name__ == '__main__':
    main()
