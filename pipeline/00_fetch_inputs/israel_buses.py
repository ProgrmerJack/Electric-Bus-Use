"""Download Israel's list of public-transport buses with operator, drive, build year and odometer.

Source  data.gov.il, "bus_fleet" (Ministry of Transport and Road Safety), renewed every day. The paper uses the list as
        published on 22 December 2026, downloaded the day after.
Writes  data/fresh/israel_buses.csv.gz, with English column names and labels
"""

import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from download import get_json, store_table

SOURCE = 'https://data.gov.il/api/3/action/datastore_search'
RESOURCE = '91d298ed-a260-4f93-9d50-d5e3c5b82ce1'
COLUMNS = {
    'operator_nm': 'operator',
    'cluster_nm': 'cluster',
    'BusSize_nm': 'size',
    'BusType_nm': 'service',
    'production_year': 'built',
    'production_country': 'country_of_make',
    'PropulsionType_nm': 'drive',
    'total_kilometer': 'km',
}
LABELS = {
    'drive': {'דיזל': 'diesel', 'חשמל': 'electric', 'גז טבעי דחוס': 'gas'},
    'service': {'עירוני': 'city', 'בינעירוני': 'intercity'},
    'size': {
        'אוטובוס': 'standard',
        'מיניבוס': 'minibus',
        'מידיבוס': 'midibus',
        'מפרקי 3 דלתות': 'articulated, 3 doors',
        'מפרקי 4 דלתות': 'articulated, 4 doors',
        'מפרקי 5 דלתות': 'articulated, 5 doors',
    },
}


def tidy(records):
    """The columns used, with operators and clusters as numbers and plates left out."""
    d = pd.DataFrame(records)[list(COLUMNS)].rename(columns=COLUMNS)
    for column, names in LABELS.items():
        d[column] = d[column].map(names)
    for column in ('operator', 'cluster'):
        d[column] = pd.factorize(d[column], sort=True)[0] + 1
    d['country_of_make'] = d.country_of_make.eq('סין').map({True: 'China', False: 'other'})
    return d.sort_values(list(d.columns), ignore_index=True)


def main():
    answer = get_json(SOURCE, parameters={'resource_id': RESOURCE, 'limit': 32_000})
    store_table(tidy(answer['result']['records']), 'israel_buses.csv.gz')


if __name__ == '__main__':
    main()
