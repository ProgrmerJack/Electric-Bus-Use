"""Kilometres a year from first registration to the last inspection: electric against other buses in Denmark.

Reads   data/extracts/denmark_buses.csv.gz: the buses licensed for scheduled service in the open extract of the motor
        register, 20 December 2026, including those since taken off the road
Writes  results/denmark_odometers.json
Paper   Abstract; section 2.2; Fig. 2b; Supplementary Fig. 1; Supplementary Table 5
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import EXTRACTS
from estimation import fit_single_buses
from storage import save

SCHEDULED_ONLY = 'Kun godkendt til rutekørsel'  # licensed for scheduled service only
ROUTE_LICENCES = [SCHEDULED_ONLY, 'Rutekørsel']
MIN_KG = 15_000
MAX_KM_A_YEAR = 250_000
MAKES = ('BYD', 'YUTONG', 'EBUSCO', 'VAN HOOL', 'VDL', 'VOLVO', 'SOLARIS', 'MAN')
FEWEST = 8  # buses of a make


def load_register():
    d = pd.read_csv(EXTRACTS / 'denmark_buses.csv.gz', dtype=str)
    d['start'] = pd.to_datetime(d.first_registered.str[:10], errors='coerce')
    d['seen'] = pd.to_datetime(d.inspected.str[:10], errors='coerce')
    d['km'] = pd.to_numeric(d.odometer, errors='coerce') * 1000
    d['kg'] = pd.to_numeric(d.total_weight, errors='coerce')
    d['years'] = (d.seen - d.start).dt.days / 365.25
    d['electric'] = d.fuel.eq('El').astype(int)
    d['make_name'] = d.make.str.upper().replace({'MERCEDES-BENZ/VBI': 'MERCEDES-BENZ'})
    return d


def usable(register):
    """Large buses licensed for routes, first registered in 2016-2024 and inspected at least a year later."""
    q = register[
        register.use.isin(ROUTE_LICENCES) & (register.kg >= MIN_KG) & register.start.dt.year.between(2016, 2024)
    ]
    q = q[(q.km > 0) & (q.years >= 1)].copy()
    q['km_a_year'] = q.km / q.years
    q = q[q.km_a_year <= MAX_KM_A_YEAR].copy()
    q['registered_in'] = q.start.dt.year
    q['age'] = q.years.round().clip(1, 9)
    q['log_years'] = np.log(q.years)
    q['make_model'] = q.make_name + q.model.str.upper()
    return q


def ratio(buses):
    """Electric over other buses with the same year of first registration and years to the inspection."""
    return fit_single_buses(buses, 'km ~ electric | registered_in + age', 'make_model', 'log_years')['electric']


def level(buses):
    return {'buses': len(buses), 'km_a_year': buses.km.sum() / buses.years.sum()}


def compare(buses):
    return {
        'electric': level(buses[buses.electric == 1]),
        'others': level(buses[buses.electric == 0]),
        'ratio': ratio(buses),
    }


def main():
    register = load_register()
    buses = usable(register)
    scheduled = buses[buses.use == SCHEDULED_ONLY]
    electric = buses[buses.electric == 1]

    by_make = {}
    for make, n in electric.make_name.value_counts().items():
        if n >= FEWEST:
            by_make[make] = level(electric[electric.make_name == make])
    scheduled_by_make = {}
    for make in MAKES:
        own = scheduled[(scheduled.electric == 1) & (scheduled.make_name == make)]
        if len(own) >= FEWEST:
            others = scheduled[(scheduled.electric == 0) | (scheduled.make_name == make)]
            scheduled_by_make[make] = {**level(own), 'ratio_to_all_other_buses': ratio(others)}

    # Van Hool went bankrupt in April 2024
    on_routes = register[register.use.isin(ROUTE_LICENCES)]
    van_hool = on_routes[on_routes.fuel.eq('El') & on_routes.make.eq('VAN HOOL')]
    save(
        'denmark_odometers',
        {
            'all_route_licences': compare(buses),
            'scheduled_service_only': compare(scheduled),
            'against_diesel_only': ratio(buses[(buses.electric == 1) | (buses.fuel == 'Diesel')]),
            'still_registered_only': ratio(buses[buses.status == 'Registreret']),
            'electric_by_make': by_make,
            'scheduled_service_by_make': scheduled_by_make,
            'van_hool_electric': {
                'buses': len(van_hool),
                'still_registered': int(van_hool.status.eq('Registreret').sum()),
            },
        },
    )


if __name__ == '__main__':
    main()
