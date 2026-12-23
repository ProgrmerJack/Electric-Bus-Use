"""California's register of state vehicles, cleaned, with each vehicle's yearly minimum mileage.

Reads   data/extracts/california_state_fleet.csv.gz, the register 2015-2025
        data/raw/california/, the state's two tables of minimum mileages and two earlier forms
Writes  data/derived/state_vehicles_2016_2025.csv.gz, one row per vehicle and usable year
        results/state_fleet_log.json, what was dropped and why, and the check against odometers
Paper   Methods, "State vehicles in California"; Supplementary Table 23
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import DERIVED
from state_fleet import (
    EMERGENCY,
    NOT_USED,
    RULE_CLASS_OF,
    in_ordinary_use,
    lifetime_readings,
    minimum_mileage,
    minimums_in_earlier_forms,
    read_register,
)
from storage import save

KEPT = [
    'agency',
    'vehicle',
    'year',
    'disposed',
    'delivered',
    'class',
    'asset',
    'drive',
    'model',
    'use',
    'emergency',
    'postcode',
    'miles',
    'minimum',
]


def repeated(register, year, before):
    """Vehicles filed with exactly the same miles in two editions."""
    miles = register.pivot(index=['agency', 'vehicle'], columns='year', values='miles')[[before, year]].dropna()
    return {'vehicles_in_both': len(miles), 'share_repeated': (miles[year] == miles[before]).mean()}


def against_odometers(register, clean):
    """Mean of the filed yearly miles over the yearly miles that follow from the odometer at disposal."""
    filed = in_ordinary_use(clean)
    filed = filed[filed['class'].isin(['car', 'suv', 'pickup'])].groupby(['agency', 'vehicle'])
    filed = pd.DataFrame({'filed': filed.miles.mean(), 'editions': filed.miles.count(), 'drive': filed.drive.last()})
    gone = register[register.disposed & (register.miles_when_disposed > 500)]
    gone = gone.drop_duplicates(['agency', 'vehicle'], keep='last').set_index(['agency', 'vehicle'])
    at_start = gone.miles_when_acquired.where(gone.miles_when_acquired < gone.miles_when_disposed, 0).fillna(0)
    years = (gone.disposed_on - gone.delivered_on).dt.days / 365.25
    odometer = ((gone.miles_when_disposed - at_start) / years).rename('odometer')
    x = filed.join(pd.DataFrame({'odometer': odometer, 'years': years}), how='inner')
    x = x[(x.years >= 2) & (x.editions >= 2) & x.odometer.between(100, 80_000)]
    electric = x[x.drive == 'electric']
    same_agencies = x[x.index.get_level_values('agency').isin(electric.index.get_level_values('agency'))]
    result = {
        drive: {'vehicles': len(q), 'median_filed_over_odometer': (q.filed / q.odometer).median()}
        for drive, q in x.groupby('drive')
        if drive in ('electric', 'combustion')
    }
    for drive in result:
        result[drive]['odometer_miles_a_year_at_the_same_agencies'] = same_agencies[
            same_agencies.drive == drive
        ].odometer.mean()
    return result


def same_vehicles_year_by_year(clean, agency):
    """Mean miles of the combustion vehicles that an agency filed in every edition from 2022 to 2025."""
    d = in_ordinary_use(clean)
    d = d[d.agency.str.startswith(agency) & d.drive.eq('combustion') & (d.miles <= 80_000) & (d.year >= 2022)]
    miles = d.pivot(index='vehicle', columns='year', values='miles').dropna()
    return {'vehicles': len(miles), 'miles': miles.mean().to_dict()}


def main():
    register = read_register()
    lifetime = lifetime_readings(register)
    clean = register[~register.year.isin(NOT_USED)].copy()
    clean.loc[pd.MultiIndex.from_frame(clean[['agency', 'year']]).isin(lifetime.index), 'miles'] = np.nan
    clean['emergency'] = clean.use.str.contains(EMERGENCY)

    largest, others = minimum_mileage()
    clean['minimum'] = [
        largest.get(agency, others).get(RULE_CLASS_OF.get(asset), np.nan)
        for agency, asset in zip(clean.agency, clean.asset)
    ]
    check = against_odometers(register, clean)
    clean = clean[KEPT].astype({'delivered': 'Int64'}).sort_values(['agency', 'vehicle', 'year'])
    path = DERIVED / 'state_vehicles_2016_2025.csv.gz'
    clean.to_csv(path, index=False, compression={'method': 'gzip', 'mtime': 0})
    print(f'written: data/derived/{path.name}, {len(clean)} rows')

    in_use = in_ordinary_use(clean)
    in_use = in_use[in_use['class'].isin(['car', 'suv', 'pickup'])]
    save(
        'state_fleet_log',
        {
            'road_vehicles_and_years_in_the_register': len(register),
            'filed_for_2015': int(register[register.year == 2015].miles.notna().sum()),
            'edition_2021_against_2020': repeated(register, 2021, 2020),
            'edition_2019_against_2018': repeated(register, 2019, 2018),
            'agency_years_with_lifetime_readings': {f'{a}, {y}': share for (a, y), share in lifetime.items()},
            'share_without_mileage': {
                drive: (q.miles.isna().groupby(q.year).mean()).to_dict()
                for drive, q in in_use.groupby('drive')
                if drive != 'other'
            },
            'filed_miles_against_odometers_at_disposal': check,
            'same_combustion_vehicles_of_the_department_of_transportation': same_vehicles_year_by_year(
                clean, 'transportation'
            ),
            'minimums_in_earlier_forms': minimums_in_earlier_forms(),
            'cut_offs_of_the_minimum': sorted(clean.minimum.dropna().unique()),
        },
    )


if __name__ == '__main__':
    main()
