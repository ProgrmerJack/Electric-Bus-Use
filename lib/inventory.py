"""The federal Revenue Vehicle Inventory (National Transit Database): reading and classifying.

Column names, layouts and labels changed between the editions of 2002 to 2025; the tables below map them to one set.
"""

import re
import warnings

import numpy as np
import openpyxl
import pandas as pd

from paths import RETURNS

# our name -> names used in the editions
COLUMNS = {
    'old_id': ['TRS_ID', 'trs_id', 'Trs_Id', '4 Digit NTDID', 'Legacy NTD ID'],
    'new_id': ['5 Digit NTDID', '5 Digit NTD ID', 'NTD ID'],
    'agency_name': ['Agency Name', 'Reporter Name'],
    'reporter': ['Reporter Type'],
    'buses': [
        'FLEET_VEHICLES_NUM', 'total_fleet', 'Total_Fleet', 'Fleet_Vehicles_Num', 'Total Fleet Vehicles',
    ],
    'active': [
        'ACTV_FLEET_NUM', 'active_fleet', 'Active_Fleet', 'Actv_Fleet_Num', 'Active Fleet Vehicles',
    ],
    'type': [
        'INVENTORY_VEHICLE_TYPE_DESC', 'vehicle_type', 'Vehicle_Type', 'Inventory_Vehicle_Type_Desc', 'Vehicle Type',
    ],
    'built': ['MANUFACTURE_YR', 'year_manufacture', 'Year_Manufacture', 'Manufacture_Yr', 'Manufacture Year'],
    'maker': ['MANUFACTURER_TYPE_DESC', 'manufacturer', 'Manufacturer', 'Manufacturer_Type_Desc'],
    'other_maker': ['Other Man. Desc', 'Other Manufacturer Description'],
    'model': ['MODEL_NUM', 'model_number', 'Model_Number', 'Model_Num', 'Model'],
    'fuel': ['FUEL_TYPE_DESC', 'fuel_type', 'Fuel_Type', 'Fuel_Type_Desc', 'Fuel Type'],
    'other_fuel': ['Other Fuel Description'],
    'miles': [
        'MILEAGE_NUM', 'mileage_during_period', 'Mileage_During_Period', 'Mileage_Num',
        'Total Miles on Active Vehicles During Period',
    ],
    'lifetime_miles': [
        'MILEAGE_AVG_NUM', 'avg_lifetime_mileage_per_veh', 'Avg_Lifetime_Mileage_Per_Veh', 'Mileage_Avg_Num',
        'Average Lifetime Miles per Active Vehicles', 'Avg Lifetime Miles per Active Vehicle',
    ],
    'ownership': ['OWNERSHIP_TYPE_DESC', 'ownership_type', 'Ownership_Type', 'Ownership_Type_Desc', 'Ownership Type'],
    'inventory_id': [
        'VEHICLE_ID', 'vehicle_id', 'Vehicle_Id', 'Revenue_Vehicle_Inventory_Id', 'Revenue Vehicle Inventory ID',
    ],
    'reported_by_another_agency': ['Separate Asset Flag'],
    'note': ['Notes'],
}  # fmt: skip

FULL_SIZE_TYPES = {
    'bus': 'bus',
    'buses': 'bus',
    'articulated bus': 'articulated',
    'articulated buses': 'articulated',
    'double decker bus': 'double deck',
    'double decked buses': 'double deck',
    'over-the-road bus': 'over the road',
}

MAKERS = {
    'Proterra': 'proterra',
    'BYD': r'build your dreams|\bbyd\b',
    'NABI': 'north american bus industries',
    'New Flyer': 'flyer industries|new flyer',
    'Gillig': 'gillig',
    'Nova': 'nova bus',
    'Orion': 'orion bus|bus industries of america',
    'Neoplan USA': r'neoplan\s*-?\s*usa',
    'MCI': 'motor coach industries',
    'Van Hool': 'van hool',
    'ENC': 'eldorado|el dorado',
    'Prevost': 'prevost',
    'Flxible': 'flexible corp|flxible',
    'TMC': 'transportation manufacturing',
    'GMC': 'general motors',
}

COMBUSTION = ['diesel', 'hybrid', 'gas', 'lng', 'dual', 'gasoline', 'propane']
FILES_MILEAGE = ['Full Reporter', 'Reduced Reporter']  # rural and asset-only reporters never do
TOO_FAR = 120_000  # miles a year per bus, over 330 every day: a reporting error


def lower_text(column):
    return column.astype('string').fillna('').str.lower().str.strip()


def is_yes(column):
    return column.astype(str).str.lower().isin(['true', 'y', 'yes', '1'])


def fuel_class(label):
    """One of ten classes for the fuel labels of all editions (lower case)."""
    rules = [
        ('battery', label.eq('electric battery')),
        ('hydrogen', label.str.contains('hydrogen')),
        ('hybrid', label.str.contains('hybrid|hybird')),
        ('gas', label.str.startswith('compressed natural gas')),
        ('lng', label.str.contains('natural gas') & label.str.startswith('liq')),
        ('diesel', label.isin(['diesel fuel', 'bio-diesel(bd)', 'bio-diesel', 'biodiesel'])),
        ('dual', label.eq('dual fuel')),
        ('gasoline', label.isin(['gasoline', 'gasoline/ethanol'])),
        ('propane', label.str.contains('petroleum')),
    ]
    return np.select([rule for _, rule in rules], [name for name, _ in rules], 'other')


def is_renewable_diesel(label, description):
    """From 2023 on, three agencies file buses on renewable diesel as "Other", with a description."""
    return label.eq('other') & lower_text(description).str.contains(r'renewable\s*-?diesel|r-?\s?99')


def maker_name(maker, other_maker):
    text = maker.astype('string').fillna('') + ' ' + other_maker.astype('string').fillna('')
    text = text.str.lower()
    return np.select([text.str.contains(p) for p in MAKERS.values()], list(MAKERS), 'other or not stated')


def edition_year(path):
    return int(re.search(r'20\d\d', path.name)[0])


def read_edition(path):
    """One yearly workbook with our column names, and its number of rows. Columns an edition lacks are empty."""
    warnings.simplefilter('ignore')
    sheets = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets
    rows = max(([tuple(row) for row in sheet.iter_rows(values_only=True)] for sheet in sheets), key=len)

    # the header is the row with most text among the first twelve
    def words(row):
        return sum(isinstance(cell, str) and cell.strip() != '' for cell in row)

    top = max(range(min(12, len(rows))), key=lambda i: words(rows[i]))
    header = [re.sub(r'\s+', ' ', str(cell)).strip() if cell is not None else '' for cell in rows[top]]

    table = pd.DataFrame(rows[top + 1 :])
    edition = pd.DataFrame({'year': edition_year(path)}, index=table.index)
    for name, options in COLUMNS.items():
        found = [header.index(option) for option in options if option in header]
        edition[name] = table[found[0]] if found else None
    return edition[table.notna().sum(axis=1) > 3], len(table)


def inventory_2025():
    """Full-size buses of agencies that file mileage, in the 2025 inventory as published by data.transportation.gov.

    This copy is used where fields matter that the panel does not keep: length, mode of service, source of funds.
    """
    r = pd.read_csv(RETURNS / 'vehicle_inventory_2025.csv.gz', dtype=str, low_memory=False)
    r = pd.DataFrame(
        {
            'agency': r.ntd_id,
            'reporter': r.reporter_type,
            'type': r.vehicle_type.str.lower().map(FULL_SIZE_TYPES),
            'built': pd.to_numeric(r.manufacture_year, errors='coerce'),
            'maker': maker_name(r.manufacturer, r.other_manufacturer_description),
            'fuel': fuel_class(
                lower_text(r.fuel_type).mask(
                    is_renewable_diesel(lower_text(r.fuel_type), r.other_fuel_description), 'diesel fuel'
                )
            ),
            'length': pd.to_numeric(r.vehicle_length, errors='coerce'),
            'modes': r.modes.fillna(''),
            'funds': r.funding_source,
            'buses': pd.to_numeric(r.total_fleet_vehicles, errors='coerce'),
            'active': pd.to_numeric(r.active_fleet_vehicles, errors='coerce'),
            'miles': pd.to_numeric(r.total_miles_on_active_vehicles, errors='coerce'),
            'lifetime_miles': pd.to_numeric(r.average_lifetime_miles_per, errors='coerce'),
            'reported_by_another_agency': is_yes(r.separate_asset_flag),
        }
    )
    r = r[r.type.notna() & r.reporter.isin(FILES_MILEAGE)].copy()
    r['electric'] = r.fuel.eq('battery')
    r['combustion'] = r.fuel.isin(COMBUSTION)
    return r
