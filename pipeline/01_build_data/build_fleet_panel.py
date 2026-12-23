"""Join 21 yearly inventories of US transit vehicles into one panel of full-size bus fleets, 2002 to 2025.

Reads   data/raw/us_vehicle_inventory/*.xlsx (the editions of 2008, 2013 and 2016 were not available)
Writes  data/derived/bus_panel_2002_2025.csv.gz: one row per agency, maker, fuel, build year, bus type, ownership,
        drive and report year, with buses owned, buses active and miles run in the year
        results/fleet_panel_log.json: rows read, dropped and corrected
"""

import concurrent.futures
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import DERIVED, INVENTORIES
from inventory import (
    FILES_MILEAGE, FULL_SIZE_TYPES, TOO_FAR,
    edition_year, fuel_class, is_renewable_diesel, is_yes, lower_text, maker_name, read_edition,
)  # fmt: skip
from storage import save

NEW_YORK = '20008'  # New York City Transit


def read_all():
    """All editions, one below the other, with numbers as numbers."""
    files = sorted(INVENTORIES.glob('*.xlsx'))
    with concurrent.futures.ProcessPoolExecutor(8) as pool:
        editions = list(pool.map(read_edition, files))
    rows = pd.concat([edition for edition, _ in editions], ignore_index=True)
    for column in ('buses', 'active', 'built', 'miles', 'lifetime_miles'):
        rows[column] = pd.to_numeric(rows[column].astype(str).str.replace(',', ''), errors='coerce')
    return rows, {edition_year(file): n for file, (_, n) in zip(files, editions)}


def clean_id(column):
    return column.astype('string').str.strip().str.replace(r'\.0$', '', regex=True).str.upper()


def agency_numbers(rows):
    """Five-digit agency numbers; the four-digit ones of early editions are matched through editions that carry both."""
    old = clean_id(rows.old_id).str.lstrip('0')
    new = clean_id(rows.new_id).str.lstrip('0')
    both = new.notna() & old.notna() & (old != '') & rows.year.between(2014, 2018)
    match = pd.DataFrame({'old': old, 'new': new})[both].drop_duplicates('old').set_index('old').new
    return new.fillna(old.map(match)).fillna('old' + old.fillna(''))


def compare_mileage_fields(rows):
    """Do the miles of a year agree with the growth of the lifetime average since the edition before?"""
    fleets = rows[(rows.year >= 2018) & (rows.active > 0) & (rows.miles > 0) & (rows.lifetime_miles > 0)]
    fleets = fleets.assign(miles_per_bus=fleets.miles / fleets.active, fleet=clean_id(fleets.inventory_id))
    identity = ['agency', 'fleet', 'built', 'year']
    fleets = fleets[[*identity, 'miles_per_bus', 'lifetime_miles']]
    year_before = fleets.assign(year=fleets.year + 1)[[*identity, 'lifetime_miles']]
    pairs = fleets.merge(year_before, on=identity, suffixes=('', '_before'))
    pairs = pairs[pairs.year - pairs.built >= 3]
    growth = pairs.lifetime_miles - pairs.lifetime_miles_before
    ratio = pairs.miles_per_bus / growth.where(growth > 0)
    return {
        'fleet_years': len(pairs),
        'median_ratio': ratio.median(),
        'share_within_25pct': ratio.between(0.8, 1.25).mean(),
    }


def buses_by_year(rows):
    return {year: int(buses) for year, buses in rows.groupby('year').buses.sum().items()}


def classify(rows, log):
    """Maker, fuel, ownership and drive, with corrections of labels that are known to be wrong."""
    rows['maker'] = maker_name(rows.maker, rows.other_maker)
    label = lower_text(rows.fuel)
    renewable = is_renewable_diesel(label, rows.other_fuel)
    log['renewable_diesel_filed_as_other'] = buses_by_year(rows[renewable])
    label = label.mask(renewable, 'diesel fuel')
    rows['fuel'] = fuel_class(label)

    # hybrids filed as diesel: New Flyer's diesel-electric models (DE..), or "hybrid" in the model name
    model = rows.model.astype('string').fillna('').str.upper()
    plain = model.str.replace(r'[^A-Z0-9]', '', regex=True)
    diesel_electric = rows.maker.eq('New Flyer') & plain.str.match(r'X?DE\d\d')
    hybrid = (rows.fuel.eq('diesel') & (diesel_electric | plain.str.contains('HYBRID'))).fillna(False)
    log['hybrids_filed_as_diesel'] = buses_by_year(rows[hybrid])
    rows.loc[hybrid, 'fuel'] = 'hybrid'

    ownership = lower_text(rows.ownership)
    public = ownership.str.contains('public') & (
        ownership.str.contains('owned outright') | ownership.str.contains('lease purchase')
    )
    rows['owner'] = np.where(public, 'public', 'other')

    # petrol-electric hybrids with drives by ISE: New Flyer models GE.. and GA.., and NABI or New Flyer petrol
    # hybrids
    petrol_hybrid = label.str.contains('hyb') & label.str.contains('gas')
    ise = (
        rows.maker.isin(['New Flyer', 'NABI'])
        & rows.built.between(2004, 2010)
        & (model.str.match(r'^\s*G[AE]\s?\d') | petrol_hybrid)
    )
    rows['drive'] = np.where(ise, 'ISE', 'usual')
    return rows


def correct_new_york_2025(rows, log):
    """Two errors in the entries of New York City Transit in the edition of 2025."""
    new_york = rows.agency.eq(NEW_YORK)
    in_2025 = rows.year == 2025

    # articulated buses on rapid routes are listed twice; in every other edition its total equals its active buses
    twice = new_york & in_2025 & rows.type.eq('articulated') & (rows.buses > rows.active) & (rows.active > 0)
    log['new_york_2025_articulated_listed_twice'] = int((rows.buses - rows.active)[twice].sum())
    rows.loc[twice, 'buses'] = rows.active[twice]

    # its new 40 ft electric buses show their miles since delivery (equal to the lifetime average): take off
    # those of 2024
    electric = new_york & rows.fuel.eq('battery') & rows.type.eq('bus') & rows.built.isin([2023, 2024])
    miles_2024 = rows[electric & (rows.year == 2024)].miles.sum()
    now = electric & in_2025
    yearly_over_lifetime = (rows.miles / rows.active / rows.lifetime_miles)[now].median()
    assert abs(yearly_over_lifetime - 1) < 0.02
    rows.loc[now, 'miles'] = rows.miles[now] - miles_2024 * rows.buses[now] / rows.buses[now].sum()
    log['new_york_40ft_electric_2025'] = {
        'yearly_over_lifetime_average': yearly_over_lifetime,
        'miles_of_2024_taken_off': miles_2024,
    }
    return rows


def main():
    rows, rows_in_file = read_all()
    log = {'rows_in_file': rows_in_file}
    rows['agency'] = agency_numbers(rows)

    rows['type'] = lower_text(rows.type).map(FULL_SIZE_TYPES)
    rows = rows[rows.type.notna()]
    log['full_size_rows'] = len(rows)

    rows = rows[~is_yes(rows.reported_by_another_agency)]
    rows = rows[(rows.year < 2015) | rows.reporter.isin(FILES_MILEAGE)]
    log['after_reporter_and_ownership_rules'] = len(rows)

    rows = rows[(rows.buses > 0) & (rows.buses < 2000) & rows.built.between(1970, 2026)].copy()
    rows['active'] = rows.active.fillna(0)
    log['yearly_miles_against_growth_of_lifetime_miles'] = compare_mileage_fields(rows)

    rows = classify(rows, log)
    rows = correct_new_york_2025(rows, log)

    # no mileage beside active buses is a missing report; before 2009 blanks were stored as zeros
    no_report = rows.miles.isna() | ((rows.miles == 0) & (rows.year < 2009))
    rows['missing'] = (rows.active > 0) & no_report
    rows['miles'] = rows.miles.fillna(0)
    implausible = ~rows.missing & (rows.miles / rows.buses > TOO_FAR)
    log['implausible_rows_dropped'] = int(implausible.sum())
    rows = rows[~implausible]
    log['rows_with_active_buses_and_no_mileage'] = rows.groupby('year').missing.sum().to_dict()

    rows['built'] = rows.built.astype(int)
    identity = ['agency', 'maker', 'fuel', 'built', 'type', 'owner', 'drive', 'year']
    panel = rows.groupby(identity).agg(
        buses=('buses', 'sum'), active=('active', 'sum'), miles=('miles', 'sum'), missing=('missing', 'any')
    )
    file = DERIVED / 'bus_panel_2002_2025.csv.gz'
    panel.reset_index().to_csv(file, index=False, compression={'method': 'gzip', 'mtime': 0})
    log['rows_in_panel'] = len(panel)
    save('fleet_panel_log', log)


if __name__ == '__main__':
    main()
