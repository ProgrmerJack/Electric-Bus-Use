"""What does the shortfall amount to in miles, diesel and carbon, and how much of it can availability explain?

Reads   results/since_purchase.json, the panel, the totals of the inventory and the federal energy returns
Writes  results/shortfall.json
Paper   Abstract; section 3; Methods, "Miles not run" and "Carbon"; Supplementary Table 30

Sources of the constants
    Carbon        US Environmental Protection Agency, Emission Factors Hub 2025: diesel; the US grid (eGRID2023) on
                  average and for its non-baseload plants, the factor it gives for changes in electricity use; loss
                  on the way
    Battery       Peiseler et al., Nat. Commun. 15, 10301 (2024): central value and range
    Service life  the least a large bus bought with federal funds must serve: 12 years or 500,000 miles
    Availability  published evaluations and a survey of agencies, both from the review of Californian zero-emission
                  buses by the National Laboratory of the Rockies and UC Berkeley (2026)
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import DERIVED
from fleets import follow_fleets, load_panel, since_purchase
from storage import load, save
from transit_returns import energy_returns

KG_PER_GALLON = 10.21
KG_PER_LB = 0.45359237
GRID_LB_PER_MWH = {'average_grid': 771.5, 'non_baseload_plants': 1393.7}
GRID_LOSS = 0.042
BATTERY_KWH = 400
BATTERY_KG_PER_KWH = {'central': 74, 'low': 59, 'high': 115}
SERVICE_LIFE_MILES = 500_000
SEED, DRAWS = 20261223, 4000
AVAILABILITY = {
    'evaluations': {'battery': 0.73, 'conventional': 0.87},
    'survey_of_californian_agencies': {'battery': 0.70, 'conventional': 0.85},
}


def fuel_per_mile():
    """Diesel in 2025 and electricity in 2022-2025; electricity returns outside 0.8-6 kWh a mile are left out."""
    e = energy_returns()
    diesel = e[e.year == 2025]
    electric = e[(e.electric_miles > 0) & (e.electric_kwh > 0)]
    electric = electric[(electric.electric_kwh / electric.electric_miles).between(0.8, 6)]
    return {
        'miles_per_gallon': diesel.diesel_miles.sum() / diesel.diesel_gallons.sum(),
        'kwh_per_mile': electric.electric_kwh.sum() / electric.electric_miles.sum(),
    }


def miles_not_run(ratio):
    """Miles run divided by the ratio is what combustion buses would have run; the difference was not run."""
    bought = since_purchase(follow_fleets(load_panel()))
    bought = bought[bought.groupby('agency').electric.transform('nunique') > 1]
    electric = bought[bought.electric]
    run = electric.miles.sum()
    return {
        'miles_run_since_purchase': run,
        'bus_years': electric.buses.sum(),
        'miles_not_run': {
            'central': run / ratio['ratio'] - run,
            'low': run / ratio['high'] - run,
            'high': run / ratio['low'] - run,
        },
    }


def carbon(miles_a_year, ratio, fuel):
    """Tonnes an electric bus avoids in a year, at its own distance and at that of a combustion bus."""
    battery = {name: BATTERY_KWH * kg / 1000 for name, kg in BATTERY_KG_PER_KWH.items()}
    result = {'battery_tonnes': battery}
    for grid, lb_per_mwh in GRID_LB_PER_MWH.items():
        diesel_kg = KG_PER_GALLON / fuel['miles_per_gallon']
        electric_kg = fuel['kwh_per_mile'] * lb_per_mwh * KG_PER_LB / 1000 / (1 - GRID_LOSS)
        tonnes = miles_a_year * (diesel_kg - electric_kg) / 1000
        result[grid] = {
            'kg_per_mile': {'diesel': diesel_kg, 'electric': electric_kg},
            'tonnes_a_year': {'at_own_distance': tonnes, 'at_combustion_distance': tonnes / ratio},
            'years_to_repay_battery': {name: tonnes_battery / tonnes for name, tonnes_battery in battery.items()},
        }
    return result


def share_explained_by_availability(ratio):
    """ln(availability ratio) over ln(distance ratio): arithmetic on published figures."""
    return {source: np.log(a['battery'] / a['conventional']) / np.log(ratio) for source, a in AVAILABILITY.items()}


def fleet_to_replace(panel):
    """How many electric buses would do the work of the country's full-size combustion buses, at the use of 2025?

    Combustion buses of every age count. They run less than the new ones that electric buses are compared with elsewhere, so
    fewer electric buses are needed for each than the ratio since purchase implies. Interval: resampling of agencies.
    """
    totals = pd.read_csv(DERIVED / 'inventory_totals_2021_2025.csv')
    in_2025 = totals[totals.year == 2025]
    electric, combustion = (in_2025[in_2025[kind]].buses.sum() for kind in ('electric', 'combustion'))

    fleets = panel[(panel.year == 2025) & ~panel.missing & (panel.electric | panel.combustion)]
    sums = fleets.pivot_table(
        index='agency', columns='electric', values=['miles', 'buses'], aggfunc='sum', fill_value=0
    )
    n = len(sums)
    draws = np.random.default_rng(SEED).multinomial(n, np.full(n, 1 / n), size=DRAWS)

    def miles_per_bus(is_electric, weights):
        return weights @ sums['miles', is_electric] / (weights @ sums['buses', is_electric])

    def per_combustion_bus(weights):
        return miles_per_bus(False, weights) / miles_per_bus(True, weights)

    low, high = np.percentile(per_combustion_bus(draws), [2.5, 97.5])
    needed = {'central': per_combustion_bus(np.ones(n)), 'low': low, 'high': high}
    return {
        'combustion_buses': combustion,
        'electric_share_of_buses': electric / (electric + combustion),
        'share_of_full_size_buses_with_miles_on_file': panel[(panel.year == 2025) & ~panel.missing].buses.sum()
        / in_2025.buses.sum(),
        'electric_share_where_miles_are_filed': {
            measure: sums[measure, True].sum() / sums[measure].to_numpy().sum() for measure in ('buses', 'miles')
        },
        'miles_per_bus': {'electric': miles_per_bus(True, np.ones(n)), 'combustion': miles_per_bus(False, np.ones(n))},
        'electric_buses_per_combustion_bus': needed,
        'electric_buses_needed': {name: combustion * value for name, value in needed.items()},
    }


def main():
    stored = load('since_purchase')
    ratio = stored['all_makers']
    miles_a_year = ratio['miles_per_bus_bought_and_year']
    fuel = fuel_per_mile()
    shortfall = miles_not_run(ratio)
    save(
        'shortfall',
        {
            **shortfall,
            **fuel,
            'gallons_not_saved': shortfall['miles_not_run']['central'] / fuel['miles_per_gallon'],
            'electric_buses_per_combustion_bus': 1 / ratio['ratio'],
            'fleet_to_replace_in_2025': fleet_to_replace(load_panel()),
            'years_to_500000_miles': {kind: SERVICE_LIFE_MILES / miles for kind, miles in miles_a_year.items()},
            'carbon': carbon(shortfall['miles_run_since_purchase'] / shortfall['bus_years'], ratio['ratio'], fuel),
            'share_of_gap_explained_by_availability': {
                'all_makers': share_explained_by_availability(ratio['ratio']),
                'without_proterra': share_explained_by_availability(stored['without_proterra']['ratio']),
            },
        },
    )


if __name__ == '__main__':
    main()
