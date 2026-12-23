"""Download the returns of US transit agencies from data.transportation.gov (National Transit Database).

Writes to data/fresh/us_transit_returns/. The portal replaces its files every autumn; the copies behind the
paper, in data/raw/us_transit_returns/, are of 22 December 2026.

The 21 yearly inventories (data/raw/us_vehicle_inventory/) come from www.transit.dot.gov/ntd/ntd-data and were
saved by hand, because that site does not answer programs.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from download import get, store

PORTAL = 'https://data.transportation.gov/resource'
PAGE = 20_000  # rows in one request
BUS_MODES = "mode in('MB','CB','RB')"

TABLES = {  # file: identifier at the portal and query
    'vehicle_inventory_2025.csv.gz': ('ifzt-j53d', {}),
    'fuel_and_energy_2022_2025.csv.gz': ('8ehq-7his', {}),
    'service_bus_modes_2022_2025.csv.gz': ('wwdp-t4re', {'$where': f"{BUS_MODES} AND time_period='Annual Total'"}),
    'peak_vehicles_bus_modes_2015_2025.csv.gz': (
        'npsm-38gk',
        {
            '$select': 'ntd_id,agency_name,state,mode,type_of_service,report_year,value',
            '$where': f"field='Vehicles Operated in Maximum Service' AND {BUS_MODES} AND report_year>='2015'",
            '$order': 'ntd_id,report_year,mode,type_of_service',
        },
    ),
}


def download(identifier, query):
    """All rows as CSV text, page by page."""
    lines, offset = [], 0
    while True:
        page = {'$limit': PAGE, '$offset': offset, '$order': ':id', **query}
        rows = get(f'{PORTAL}/{identifier}.csv', page).decode('utf8').splitlines(keepends=True)
        lines += rows if offset == 0 else rows[1:]
        if len(rows) - 1 < PAGE:  # a field can hold a line break, so a full page has at least PAGE lines
            return ''.join(lines)
        offset += PAGE


def main():
    for name, (identifier, query) in TABLES.items():
        store(download(identifier, query), 'us_transit_returns', name)


if __name__ == '__main__':
    main()
