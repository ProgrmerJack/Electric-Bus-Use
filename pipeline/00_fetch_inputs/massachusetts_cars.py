"""Cars registered in Massachusetts by use, drive, age and place, with their daily miles.

Source  Massachusetts Vehicle Census, "MVC_Snapshot_Municipality" (Department of Transportation, geodot.mass.gov), every
        registered vehicle at the start of each quarter since April 2020, added up by municipality, use (passenger,
        commercial, municipal, state), drive, type, age class and weight. Miles a day are the difference between two yearly
        inspections over the days between them.
        Vehicles without two readings are filled in: among rows of a single vehicle some values recur many times. Nearly all
        of these values (98-99%) belong to one use, one drive and one type of vehicle, but to many ages and places: they are
        the averages of such groups. So electric cars are not mixed with others, but the filled-in values blur ages.
Kept    light vehicles of the type "Passenger" on 1 October of each year: cars, sport utility vehicles and also pickups,
        since no private light vehicle has the type "Truck". Vehicles of the type "Anonymous" are left out: 1,905 of
        the commercial electric ones in 2023-2025, against 1,391 of the type "Passenger"
Writes  data/fresh/massachusetts_cars.csv.gz

    python massachusetts_cars.py            downloads (139 MB) and builds
    python massachusetts_cars.py build      builds from the file already in data/fresh/massachusetts/
"""

import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import FRESH
from download import get, store, store_table

CENSUS = 'https://www.arcgis.com/sharing/rest/content/items/a07d1c0d09e546acb24a1b757c0fd7a9/data'
DRIVES = {
    'Electric Vehicle': 'electric',
    'Plug-in Hybrid Electric': 'plug-in hybrid',
    'Hybrid Electric Vehicle': 'hybrid',
    'Not Advanced': 'combustion',
}
USES = {'Passenger': 'private', 'Commercial': 'commercial', 'Municipal': 'municipal', 'State': 'state'}
AGES = {'New': 'new', '1 Year': '1', '2-5 Years': '2-5', '5-10 Years': '5-10', '10 Years +': '10+'}


def build():
    d = pd.read_csv(FRESH / 'massachusetts' / 'snapshot.csv.gz')
    d = d[d.DATE.str.endswith('-10-01') & d.GVWRSUMMARY.eq('Light Duty') & d.VEHICLE_TYPE.eq('Passenger')]
    d = pd.DataFrame(
        {
            'year': d.DATE.str[:4].astype(int),
            'municipality': d.MUNICIPALITY,
            'use': d.VEHICLEUSE.map(USES),
            'drive': d.ADVANCEDVEHICLETYPE.map(DRIVES),  # a few fuel-cell cars are left out
            'age': d.VEHICLEAGE.map(AGES),
            'vehicles': d.COUNT,
            'miles_a_day': d.DAILYVMT,
        }
    ).dropna()
    keys = ['year', 'municipality', 'use', 'drive', 'age']
    cars = d.groupby(keys, as_index=False)[['vehicles', 'miles_a_day']].sum().round({'miles_a_day': 4})
    store_table(cars, 'massachusetts_cars.csv.gz')


if __name__ == '__main__':
    if sys.argv[1:] != ['build']:
        store(get(CENSUS, timeout=600), 'massachusetts', 'snapshot.csv.gz')
    build()
