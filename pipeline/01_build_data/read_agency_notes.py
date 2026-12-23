"""Take the agencies' own notes about their buses from the inventories of 2021 to 2025.

Reads   data/raw/us_vehicle_inventory/2021 ... 2025 (column "Notes")
Writes  data/derived/inventory_notes_2021_2025.csv.gz: full-size fleets with a note, or with more buses owned than
        active; labels as filed
        data/derived/inventory_totals_2021_2025.csv: buses owned and active in all full-size fleets, by technology

The notes on battery-electric buses were then read one by one and coded by hand:
data/coded/agency_notes_on_electric_buses.csv.
"""

import concurrent.futures
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import DERIVED, INVENTORIES
from inventory import FULL_SIZE_TYPES, edition_year, lower_text, read_edition

KEEP = ['year', 'new_id', 'agency_name', 'type', 'built', 'maker', 'model', 'fuel', 'buses', 'active', 'miles', 'note']
NO_COMBUSTION = 'Electric|Hydrogen|Other|None'  # fuel labels that are not (or not surely) combustion; nor is a blank


def fleets_of(path):
    edition, _ = read_edition(path)
    fleets = edition[lower_text(edition.type).isin(FULL_SIZE_TYPES)][KEEP].rename(columns={'new_id': 'agency'})
    for column in ('built', 'buses', 'active', 'miles'):
        fleets[column] = pd.to_numeric(fleets[column], errors='coerce')
    fleets['note'] = fleets.note.fillna('').astype(str).str.strip()
    return fleets


def main():
    files = [f for f in sorted(INVENTORIES.glob('*.xlsx')) if 2021 <= edition_year(f) <= 2025]
    with concurrent.futures.ProcessPoolExecutor(3) as pool:
        fleets = pd.concat(pool.map(fleets_of, files))

    worth_reading = (fleets.note != '') | (fleets.buses > fleets.active)
    fleets[worth_reading].to_csv(
        DERIVED / 'inventory_notes_2021_2025.csv.gz', index=False, compression={'method': 'gzip', 'mtime': 0}
    )
    fleets['electric'] = fleets.fuel.eq('Electric Battery')
    fleets['combustion'] = fleets.fuel.notna() & ~fleets.fuel.fillna('').str.contains(NO_COMBUSTION)
    totals = fleets.groupby(['year', 'electric', 'combustion'])[['buses', 'active']].sum()
    totals.reset_index().to_csv(DERIVED / 'inventory_totals_2021_2025.csv', index=False)
    print(f'written: data/derived/ notes of {worth_reading.sum()} fleets, totals of {len(fleets)}')


if __name__ == '__main__':
    main()
