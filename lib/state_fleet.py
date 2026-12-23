"""California's register of state vehicles: reading and cleaning it, and the minimum mileage of each department.

The register has one row per vehicle and year since 2015, with the miles driven in the year. Checks made before any
comparison showed faults, which are handled here:

- no mileage was filed for 2015;
- the edition of 2021 repeats the mileage of 2020 for every vehicle; that of 2019 repeats 2018 for most vehicles and
  holds lifetime readings for others. Neither is used;
- an agency-year in which more than a fifth of the vehicles are filed above 40,000 miles holds lifetime readings and
  is dropped. Only the highway patrol drives that far.
"""

import numpy as np
import openpyxl
import pandas as pd

from paths import CALIFORNIA, DERIVED, EXTRACTS

REGISTER = EXTRACTS / 'california_state_fleet.csv.gz'
NO_NUMBER = 'Not Applicable'
COLUMNS = {
    'Agency': 'agency',
    'Equipment_Number': 'vehicle',
    'Report_Year': 'year',
    'Disposed': 'disposed',
    'Model_Year': 'built',
    'Make_Model': 'model',
    'Postal_Code': 'postcode',
    'Asset_Type': 'asset',
    'Fuel_Type': 'fuel',
    'Engine_Configuration': 'engine',
    'Primary_Application': 'use',
    'Acquisition_Delivery_Date': 'delivered_on',
    'Acquisition_Mileage': 'miles_when_acquired',
    'Disposition_Date': 'disposed_on',
    'Disposition_Mileage': 'miles_when_disposed',
    'Total_Miles': 'miles',
}
CLASSES = {
    'car': ('Auto-Subcompact', 'Auto-Compact', 'Auto-Midsize', 'Auto-Fullsize', 'Plugin Hybrid'),
    'suv': ('SUV', 'SUV-LD', 'SUV-MD'),
    'pickup': ('Pickup', 'Pickup-LD', 'Pickup-MD'),
    'van': ('Van', 'Van-LD-Other', 'Van-LD-Minivan', 'Minivan', 'Van-MD'),
    'truck': ('Truck', 'Truck-LD', 'Truck-MD', 'Truck-HD'),
}
CLASS_OF = {asset: name for name, assets in CLASSES.items() for asset in assets}
SMALL_CARS = ('Auto-Subcompact', 'Auto-Compact', 'Auto-Midsize', 'Plugin Hybrid')
COMBUSTION = ('Gasoline', '85% Ethanol', '85% Methanol', 'Diesel', 'Biodiesel', 'Renewable Diesel')
WITH_ENGINE = ('combustion', 'hybrid', 'plug-in hybrid')
EMERGENCY = 'law enf|emergency|fire'  # patrol cars, ambulances and fire engines
NOT_USED = (2015, 2019, 2021)
LIFETIME = {'miles': 40_000, 'share': 0.2}

# the state's names for classes of vehicle in its table of minimum mileages
RULE_CLASS = {
    'SEDAN': ('Auto-Subcompact', 'Auto-Compact', 'Auto-Midsize', 'Auto-Fullsize'),
    'SUV': ('SUV', 'SUV-LD', 'SUV-MD'),
    'PICKUP': ('Pickup', 'Pickup-LD', 'Pickup-MD'),
    'VLD': ('Van', 'Van-LD-Other'),
    'VMN': ('Van-LD-Minivan', 'Minivan'),
    'VMD': ('Van-MD',),
    'TLD': ('Truck-LD',),
    'TMD': ('Truck', 'Truck-MD'),
    'THD': ('Truck-HD',),
}
RULE_CLASS_OF = {asset: name for name, assets in RULE_CLASS.items() for asset in assets}
SHEETS = {  # sheet of the workbook of the eight largest departments: how the register calls the department
    'CalFire Thresholds': 'forestry and fire protection, department of',
    'CDCR Thresholds': 'corrections and rehabilitation, department of',
    'CHP Thresholds': 'california highway patrol, department of the',
    'DFW Thresholds': 'fish and wildlife, department of',
    'DGS Thresholds': 'general services, department of',
    'Parks and Recreation Thresholds': 'parks and recreation, department of',
    'CalTrans Thresholds': 'transportation, department of',
    'DWR Thresholds': 'water resources, department of',
}


def _number(text):
    return pd.to_numeric(text.str.replace(r'[,$ ]', '', regex=True), errors='coerce')


def _date(text):
    """Dates are written as month/day/year; the edition of 2025 gives them as day numbers of a spreadsheet."""
    day_number = pd.to_numeric(text, errors='coerce')
    written = pd.to_datetime(text.where(day_number.isna()), errors='coerce', format='mixed')
    return written.fillna(pd.Timestamp('1899-12-30') + pd.to_timedelta(day_number, unit='D'))


def _drive(d):
    electric = d.fuel.str.startswith('Electricity')
    plug_in = d.engine.eq('Plugin Hybrid')
    hybrid = d.engine.str.startswith('Hybrid')
    return np.select(
        [plug_in, electric, hybrid, d.fuel.isin(COMBUSTION)],
        ['plug-in hybrid', 'electric', 'hybrid', 'combustion'],
        'other',
    )


def read_register():
    """Every road vehicle with a number of its own, one row per agency, vehicle and year, as filed."""
    d = pd.read_csv(REGISTER, dtype=str, keep_default_na=False).rename(columns=COLUMNS)
    d = d.apply(lambda column: column.str.strip())
    d['class'] = d.asset.map(CLASS_OF)
    d = d[d['class'].notna() & d.vehicle.ne(NO_NUMBER)].copy()
    d['agency'], d['use'], d['model'] = d.agency.str.lower(), d.use.str.lower(), d.model.str.upper()
    d['year'] = d.year.astype(int)
    d['disposed'] = d.disposed.str.lower().eq('yes')
    for column in ('built', 'miles', 'miles_when_acquired', 'miles_when_disposed'):
        d[column] = _number(d[column])
    d['delivered_on'], d['disposed_on'] = _date(d.delivered_on), _date(d.disposed_on)
    d['delivered'] = d.delivered_on.dt.year
    d['drive'] = _drive(d)
    return d.drop_duplicates(['agency', 'vehicle', 'year']).drop(columns=['fuel', 'engine'])


def lifetime_readings(register):
    """Agency-years whose filed mileage is the lifetime of the vehicle, with the share above 40,000 miles."""
    filed = register[~register.disposed & register.miles.notna()]
    share = (filed.miles > LIFETIME['miles']).groupby([filed.agency, filed.year]).mean()
    patrol = share.index.get_level_values('agency').str.contains('highway patrol')
    return share[(share > LIFETIME['share']) & ~patrol]


def _minimums(sheet):
    """Class of vehicle: yearly minimum in miles."""
    return {
        str(row[0]).strip().upper(): float(row[3])
        for row in sheet.iter_rows(values_only=True)
        if row[0] and len(row) > 3 and str(row[2]).strip() == 'Miles'
    }


def minimum_mileage():
    """Yearly minimum in miles by department and class: a table for the eight largest and one for all the others."""
    largest = openpyxl.load_workbook(CALIFORNIA / 'minimum_mileage_eight_largest_departments.xlsx')
    others = openpyxl.load_workbook(CALIFORNIA / 'minimum_mileage_other_departments.xlsx')
    return (
        {department: _minimums(largest[sheet]) for sheet, department in SHEETS.items()},
        _minimums(others.worksheets[0]),
    )


def minimums_in_earlier_forms():
    """Were the minimums for road vehicles the same in the state's forms of 2017 and 2019?"""
    largest, others = minimum_mileage()
    present = {sheet.split()[0]: largest[department] for sheet, department in SHEETS.items()}
    present['Non-Big'] = others
    result = {}
    for path in sorted(CALIFORNIA.glob('utilization_form_*.xlsx')):
        form = openpyxl.load_workbook(path)
        earlier = {sheet.title.split()[0].replace('DPR', 'Parks'): _minimums(sheet) for sheet in form.worksheets[1:]}
        pairs = [
            (earlier[name].get(kind), table[kind])
            for name, table in present.items()
            for kind in RULE_CLASS
            if kind in table
        ]
        result[path.stem.split('_')[-1]] = {
            'the_same': sum(before == now for before, now in pairs),
            'different': sum(before is not None and before != now for before, now in pairs),
            'missing': sum(before is None for before, now in pairs),
        }
    return result


def load_state_fleet():
    """The cleaned register written by stage 01."""
    return pd.read_csv(DERIVED / 'state_vehicles_2016_2025.csv.gz', dtype={'vehicle': str, 'postcode': str})


def in_ordinary_use(fleet):
    """Vehicles on strength for the whole year, without patrol cars, ambulances and fire engines."""
    return fleet[~fleet.disposed & (fleet.delivered < fleet.year) & ~fleet.emergency]
