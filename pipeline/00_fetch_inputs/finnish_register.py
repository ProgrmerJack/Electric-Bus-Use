"""Keep the heavy buses of Finland's open vehicle register.

Source  Finnish Transport and Communications Agency (Traficom), open data for vehicles, CC BY 4.0: one zipped
        CSV file with every vehicle in traffic use, about 200 MB packed. Issued four times a year; the paper
        uses the state of 30 September 2026.
Writes  data/fresh/finland_buses.csv.gz and finland_buses.source.json

    python finnish_register.py [REGISTER.zip]     (downloads the current file if none is given)
"""

import csv
import io
import json
import pathlib
import sys
import zipfile

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from download import fresh, get, store, store_table

URL = 'https://opendata.traficom.fi/Content/Ajoneuvorekisteri.zip'
HEAVY_BUSES = ('M3', 'M3G')
KEEP = [  # names as in the register
    'ajoneuvoluokka',  # vehicle class
    'ensirekisterointipvm',  # date of first registration
    'kayttoonottopvm',  # date of first use
    'ajoneuvonkaytto',  # use
    'korityyppi',  # body type
    'istumapaikkojenLkm',  # seats
    'omamassa',  # own weight, kg
    'ajonKokPituus',  # length, mm
    'kayttovoima',  # fuel
    'sahkohybridi',  # hybrid
    'merkkiSelvakielinen',  # make
    'mallimerkinta',  # model
    'kaupallinenNimi',  # trade name
    'kunta',  # municipality
    'matkamittarilukema',  # odometer at the last inspection, km
]


def main():
    if len(sys.argv) > 1:
        register = pathlib.Path(sys.argv[1])
    else:
        register = fresh('Ajoneuvorekisteri.zip')
        register.write_bytes(get(URL, timeout=1800))
    archive = zipfile.ZipFile(register)
    name = archive.namelist()[0]
    vehicles, buses = 0, []
    with archive.open(name) as file:
        rows = csv.reader(io.TextIOWrapper(file, encoding='latin-1', newline=''), delimiter=';')
        header = [column.strip() for column in next(rows)]
        columns = [header.index(column) for column in KEEP]
        for row in rows:
            vehicles += 1
            if row and row[0] in HEAVY_BUSES:
                buses.append([row[i] for i in columns])
    store_table(pd.DataFrame(buses, columns=KEEP), 'finland_buses.csv.gz')
    source = {'member': name, 'rows': vehicles, 'heavy_buses': len(buses)}
    store(json.dumps(source, indent=1), 'finland_buses.source.json')


if __name__ == '__main__':
    main()
