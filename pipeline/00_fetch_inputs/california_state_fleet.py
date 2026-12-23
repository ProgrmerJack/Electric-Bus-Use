"""Download California's register of state vehicles and the state's tables of minimum mileages.

Source  Register: data.ca.gov, "California State Fleet" (Department of General Services), edition of 1 October 2026,
        one row per vehicle and year, 2015-2025.
        Minimum mileages: dgs.ca.gov, Office of Fleet and Asset Management, "Fleet Asset Utilization Analysis and
        Underutilized Assets", tables of 3 November 2020.
        The state's forms for the yearly review, of 24 August 2017 and 2 October 2019, from the Internet Archive. They
        hold the same minimums and show that a vehicle passes with either the miles or 125 days of use.
Writes  data/fresh/california/, and data/fresh/california_state_fleet.csv.gz, the columns that are used

The register as published names the buyers of vehicles that were sold, many of them private persons, and holds the
identification numbers of some vehicles. The extract leaves out the names and gives every vehicle a running number.
"""

import gzip
import io
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from download import fresh, get, get_json, store, store_table
from state_fleet import COLUMNS, NO_NUMBER

PORTAL = 'https://data.ca.gov/api/3/action/package_show'
TABLES = 'https://www.dgs.ca.gov/-/media/Divisions/OFAM/FAMS_FARS/'
ARCHIVE = 'https://web.archive.org/web/{}id_/https://www.dgs.ca.gov/-/media/Divisions/OFAM/'
FORMS = {
    'utilization_form_2017-08-24.xlsx': ARCHIVE.format('20190224092810')
    + 'Guides/Fleet-Guides/AbbrFAPProcessUtilizAnaTemplateR08-23-17.ashx?la=en&hash=B4137499198C22951C89082BD8C36EBA124E3B7F',
    'utilization_form_2019-10-02.xlsx': ARCHIVE.format('20191116023843')
    + 'FAMS_FARS/Utilization-Analysis-Template.xlsx?la=en&hash=30960699F2841E01CF666635FB4D80EF04344D52',
}


def extract(published):
    """The columns that are used, as filed, with running numbers in the order of the numbers they stand for."""
    text = gzip.decompress(published).decode('cp1252')
    d = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    d = d.rename(columns=str.strip)[list(COLUMNS)]
    number = d.Equipment_Number.str.strip()
    running = {name: f'{i:06d}' for i, name in enumerate(sorted(set(number) - {NO_NUMBER, ''}), start=1)}
    d['Equipment_Number'] = number.map(running).fillna(number)
    return d


def main():
    files = get_json(PORTAL, parameters={'id': 'california-state-fleet'})['result']['resources']
    register = next(file for file in files if file['format'] == 'CSV')
    url = register['url'].replace('publish.data.ca.gov', 'data.ca.gov')
    store(get(url, timeout=600), 'california', 'state_fleet_2015_2025.csv.gz')
    register = fresh('california', 'state_fleet_2015_2025.csv.gz').read_bytes()
    store_table(extract(register), 'california_state_fleet.csv.gz')
    store(get(TABLES + 'Big8_UtilizationTable.xlsx'), 'california', 'minimum_mileage_eight_largest_departments.xlsx')
    store(get(TABLES + 'NonBig8_UtilizationTable.xlsx'), 'california', 'minimum_mileage_other_departments.xlsx')
    for name, address in FORMS.items():
        store(get(address), 'california', name)


if __name__ == '__main__':
    main()
