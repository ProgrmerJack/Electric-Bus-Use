"""The other yearly returns of US transit agencies: service, energy, and vehicles needed at peak. Bus modes only."""

import pandas as pd

from paths import RETURNS

BUS_MODES = ['MB', 'RB', 'CB']  # local bus, bus rapid transit, commuter bus


def _number(column):
    return pd.to_numeric(column, errors='coerce')


def service_returns(modes=BUS_MODES):
    """Vehicle miles, vehicle hours and vehicles operated at peak, by agency and year (2022-2025)."""
    s = pd.read_csv(RETURNS / 'service_bus_modes_2022_2025.csv.gz', dtype=str)
    s = s[s['mode'].isin(modes)]
    s = pd.DataFrame(
        {
            'agency': s['_5_digit_ntd_id'].str.lstrip('0'),
            'year': s.report_year.astype(int),
            'miles': _number(s.actual_vehicles_passenger_car_miles),
            'hours': _number(s.actual_vehicles_passenger_car_hours),
            'peak_vehicles': _number(s.mode_voms),
        }
    )
    return s.groupby(['agency', 'year']).sum()


def energy_returns():
    """Miles and energy of battery-electric and diesel buses, one row per agency, mode and year (2022-2025)."""
    e = pd.read_csv(RETURNS / 'fuel_and_energy_2022_2025.csv.gz', dtype=str, low_memory=False)
    e = e[e.modecd.isin(BUS_MODES)]
    columns = {
        'electric_miles': 'electric_battery',
        'electric_kwh': 'electric_battery_kwh',
        'diesel_miles': 'diesel',
        'diesel_gallons': 'diesel_gal',
    }
    numbers = {name: _number(e[column]).fillna(0) for name, column in columns.items()}
    return pd.DataFrame({'agency': e.ntd_id, 'year': e.report_year.astype(int), **numbers})


def peak_vehicles():
    """Vehicles operated in maximum service, by agency and year (2015-2025, federal time series)."""
    v = pd.read_csv(RETURNS / 'peak_vehicles_bus_modes_2015_2025.csv.gz', dtype=str)
    v = pd.DataFrame({'agency': v.ntd_id.str.lstrip('0'), 'year': v.report_year.astype(int), 'peak': _number(v.value)})
    return v.groupby(['agency', 'year']).peak.sum()
