"""Miles between inspections of cars and SUVs in New York State, by who owns them; and of the cars of the maker Fisker.

Source  data.ny.gov, "Department of Motor Vehicles Vehicle Inspections" (vezn-fmmk), August 2021 to December 2026: one
        row per inspection with vehicle number, odometer, station, class of registration and, for vehicles without an
        ordinary registration, a mark for a local government (or the police) or the state. The two marks are not kept
        apart in the analysis: many vehicles carry both, and many cars marked as the state's are inspected at garages
        of New York City. Some inspections of public vehicles carry no mark and are not in the sample. The table has 65 million rows,
        so these parts are read:
          - every inspection marked as that of a government vehicle;
          - at 64 stations drawn at random (in proportion to the electric private cars inspected there), every vehicle
            built from 2015 on; at 40 stations drawn in the same way for ride-hail cars, every ride-hail car and taxi
            built from 2018 on;
          - every electric ride-hail car and taxi, every car by Fisker, and the private electric cars whose vehicle number
            ends in 3.
        The region follows from the county of the station: the table's own field for the metropolitan area is wrong for
        electric cars (88% are marked as outside, though 85% of them are inspected inside).
        Body type and model are decoded from the vehicle number by the federal service vpic.nhtsa.dot.gov, to which
        only the part that names the model is sent, never the serial number.
Writes  data/fresh/new_york/, the raw parts, and from them data/fresh/new_york_vehicles.csv.gz and
        new_york_electric_cars.csv.gz, which hold no vehicle numbers and no exact dates

    python new_york_inspections.py            downloads (about half an hour) and builds
    python new_york_inspections.py build      builds from the parts already in data/fresh/new_york/
"""

import json
import pathlib
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import FRESH
from download import get, store, store_table

INSPECTIONS = 'https://data.ny.gov/resource/vezn-fmmk.csv'
FACILITIES = 'https://data.ny.gov/resource/nhjr-rpi2.csv'  # licensed stations with their county
DECODER = 'https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVINValuesBatch/'
FIELDS = (
    'vin,model_year,make_code,model_name,registration_class,no_registration_reason,inspection_date,'
    'dmv_facility_number,odometer_reading,fuel_type,hybrid,vehicle_weight_class'
)
GOVERNMENT = {'LOCAL GOVERNMENT OR POLICE VEHICLE': 'local government', 'NYS GOVERNMENT VEHICLE': 'state government'}
STATIONS = json.loads((pathlib.Path(__file__).parent / 'new_york_stations.json').read_text())
CITY = ('NEWY', 'BRON', 'KING', 'QUEE', 'RICH')
SUBURBS = ('NASS', 'SUFF', 'WEST', 'ROCK')
LIGHT = '0-8,500'  # pounds
DAYS = 200  # between the first and the last inspection
MAX_MILES = {'private': 80_000, 'local government': 80_000, 'state government': 80_000, 'ride-hail': 150_000}
POLICE = r'olice|ursuit|nforcer|SSV|PPV|pecial Service'
POLICE_MODELS = ('Charger', 'Tahoe', 'Caprice', 'Durango')


# ---- download


def fetch(name, where):
    if not (FRESH / 'new_york' / name).exists():
        store(get(INSPECTIONS, {'$select': FIELDS, '$where': where, '$limit': 200_000}, timeout=300), 'new_york', name)


def download():
    if not (FRESH / 'new_york' / 'facilities.csv.gz').exists():
        store(get(FACILITIES, {'$limit': 60_000}), 'new_york', 'facilities.csv.gz')
    ride_hail = "registration_class='OMNIBUS TAXI'"
    jobs = [
        *((f'government_{i}.csv.gz', f"no_registration_reason='{label}'") for i, label in enumerate(GOVERNMENT)),
        *((f'station_{s}.csv.gz', f"dmv_facility_number='{s}' and model_year>=2015") for s in STATIONS['all_vehicles']),
        *(
            (f'ride_hail_station_{s}.csv.gz', f"dmv_facility_number='{s}' and {ride_hail} and model_year>=2018")
            for s in STATIONS['ride_hail']
        ),
        ('ride_hail_electric.csv.gz', f"{ride_hail} and fuel_type='ELECTRIC'"),
        ('fisker.csv.gz', "make_code='FISKE' and model_year>=2022"),
        ('private_electric.csv.gz', "registration_class='PASSENGER' and fuel_type='ELECTRIC' and vin like '%3'"),
    ]
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda job: fetch(*job), jobs))


def pattern(vin):
    """What names the model in a vehicle number: digits 1-8 and 10-11. The check digit and the serial are left out."""
    return vin.str[:8] + '*' + vin.str[9:11]


def decode(patterns):
    """Make, model, trim and body type for each pattern, from the federal service, 50 at a time."""
    path = FRESH / 'new_york' / 'vehicle_types.json'
    known = json.loads(path.read_text()) if path.exists() else {}
    missing = sorted(set(patterns) - set(known))
    wanted = ('Make', 'Model', 'Series', 'Trim', 'BodyClass')

    def ask(batch):
        form = urllib.parse.urlencode({'format': 'json', 'data': ';'.join(batch)}).encode()
        results = json.loads(get(DECODER, data=form))['Results']
        return {p: {key: r.get(key, '') for key in wanted} for p, r in zip(batch, results)}

    with ThreadPoolExecutor(3) as pool:
        for answer in pool.map(ask, [missing[i : i + 50] for i in range(0, len(missing), 50)]):
            known.update(answer)
    if missing:
        store(json.dumps(known), 'new_york', 'vehicle_types.json')
    return known


# ---- from inspections to vehicles


def read(*names):
    folder = FRESH / 'new_york'
    files = sorted(path for name in names for path in folder.glob(name))
    d = pd.concat([pd.read_csv(path, dtype=str) for path in files], ignore_index=True)
    d = d[d.vin.str.len() == 17].drop_duplicates(['vin', 'inspection_date', 'odometer_reading'])
    d['odometer'] = pd.to_numeric(d.odometer_reading, errors='coerce')
    d['day'] = pd.to_datetime(d.inspection_date).dt.normalize()
    d['built'] = pd.to_numeric(d.model_year, errors='coerce')
    return d[d.odometer > 0].sort_values(['vin', 'day', 'odometer'])


def drive(d):
    electric = d.fuel_type.eq('ELECTRIC') & d.hybrid.ne('TRUE')
    return np.select(
        [electric, d.hybrid.eq('TRUE'), d.fuel_type.isin(['GASOLINE', 'FLEX-FUEL', 'DIESEL'])],
        ['electric', 'hybrid', 'combustion'],
        'other',
    )


def between_first_and_last(d, owner, sample):
    """One row per vehicle: days and miles between its first and its last inspection."""
    d = d.assign(drive=drive(d))
    g = d.groupby('vin')
    v = g.agg(
        first=('day', 'first'),
        last=('day', 'last'),
        start=('odometer', 'first'),
        end=('odometer', 'last'),
        built=('built', 'first'),
        drive=('drive', 'last'),
        weight=('vehicle_weight_class', 'last'),
        station=('dmv_facility_number', 'last'),
    ).reset_index()
    v['owner'] = v.vin.map(owner) if isinstance(owner, pd.Series) else owner
    v['sample'], v['days'], v['miles'] = sample, (v['last'] - v['first']).dt.days, v.end - v.start
    v = v[(v.days >= DAYS) & (v.miles >= 0) & v.weight.eq(LIGHT) & v.drive.ne('other')]
    return v[v.miles / v.days * 365.25 < v.owner.map(MAX_MILES)]


def add_types(v, types):
    facts = pattern(v.vin).map(types)
    part = {key: facts.map(lambda x, key=key: x[key] if isinstance(x, dict) else '') for key in ('Make', 'Model')}
    trim = facts.map(lambda x: f'{x["Series"]} {x["Trim"]}' if isinstance(x, dict) else '')
    body = facts.map(lambda x: x['BodyClass'] if isinstance(x, dict) else '')
    v = v.assign(
        make=part['Make'].str.title(),
        model=part['Model'],
        police=trim.str.contains(POLICE) | part['Model'].isin(POLICE_MODELS),
        body=np.select(
            [body.str.contains('Sedan|Hatch|Coupe|Wagon'), body.str.contains('Sport Utility|Crossover')],
            ['car', 'suv'],
            '',
        ),
    )
    return v[v.body.ne('')]


def vehicles():
    government = read('government_*.csv.gz')
    owner = government.groupby('vin').no_registration_reason.first().map(GOVERNMENT)
    stations = read('station_*.csv.gz')
    ride_hail = read('ride_hail_station_*.csv.gz')
    v = pd.concat(
        [
            between_first_and_last(government, owner, 'government'),
            between_first_and_last(stations[stations.registration_class == 'PASSENGER'], 'private', 'stations'),
            between_first_and_last(ride_hail, 'ride-hail', 'stations'),
            between_first_and_last(read('private_electric.csv.gz'), 'private', 'electric cars'),
            between_first_and_last(read('ride_hail_electric.csv.gz'), 'ride-hail', 'electric cars'),
        ],
        ignore_index=True,
    )
    v = v[v.built >= 2016]
    return add_types(v, decode(pattern(v.vin)))


def intervals(d, group):
    """One row per vehicle and pair of consecutive inspections, 45 to 400 days apart."""
    g = d.groupby('vin')
    d = d.assign(start=g.odometer.shift(), since=g.day.shift()).dropna(subset=['start'])
    d['days'], d['miles'] = (d.day - d.since).dt.days, d.odometer - d.start
    d = d[d.days.between(45, 400) & (d.miles >= 0) & (d.miles / d.days * 365.25 < MAX_MILES['ride-hail'])]
    middle = d.since + (d.day - d.since) / 2
    return d.assign(group=group, quarter=middle.dt.year.astype(str) + 'Q' + middle.dt.quarter.astype(str))


def electric_cars():
    """Ride-hail cars from inspection to inspection, and private electric SUVs built in 2023: Fisker, Tesla and others."""
    fisker = read('fisker.csv.gz')
    fisker = fisker[fisker.fuel_type.eq('ELECTRIC') & fisker.model_name.ne('KARMA')]
    hailed = fisker[fisker.registration_class == 'OMNIBUS TAXI']
    others = read('ride_hail_electric.csv.gz')
    others = others[~others.make_code.isin(['FISKE', 'FISK']) & (others.built >= 2022)]
    engines = read('ride_hail_station_*.csv.gz')
    engines = engines[(engines.built >= 2022) & (drive(engines) != 'electric') & engines.fuel_type.ne('OTHER')]
    tesla = others.make_code.eq('TESLA')
    rows = pd.concat(
        [
            intervals(hailed, 'Fisker'),
            intervals(others[tesla], 'Tesla'),
            intervals(others[~tesla], 'other electric'),
            intervals(engines, 'with an engine'),
        ]
    )
    rows['owner'] = 'ride-hail'

    private = ['PASSENGER', 'SPECIAL REGISTRATION FEE', 'MEDICAL DOCTOR', 'ORGANIZATIONS', 'REGIONAL', 'SPORTS']
    own = fisker[fisker.registration_class.isin(private) & ~fisker.vin.isin(hailed.vin)]
    own = between_first_and_last(own, 'private', 'electric cars').assign(group='Fisker')
    peers = read('private_electric.csv.gz')
    peers = between_first_and_last(
        peers[peers.make_code.ne('FISKE') & (peers.built == 2023)], 'private', 'electric cars'
    )
    peers = add_types(peers, decode(pattern(peers.vin)))
    peers = peers[(peers.body == 'suv') & (peers['first'] >= own['first'].min())]
    peers['group'] = peers.make.eq('Tesla').map({True: 'Tesla', False: 'other electric'})
    owned = pd.concat([own, peers])
    owned['quarter'] = owned['first'].dt.year.astype(str) + 'Q' + owned['first'].dt.quarter.astype(str)
    return pd.concat([rows, owned], ignore_index=True)


def region(stations):
    """New York City, its suburbs, or the rest of the state, by the county of the inspection station."""
    listed = pd.read_csv(FRESH / 'new_york' / 'facilities.csv.gz', dtype=str).drop_duplicates('facility')
    county = stations.str.lstrip('0').map(
        listed.assign(id=listed.facility.str.lstrip('0')).set_index('id').facility_county
    )
    return np.select([county.isin(CITY), county.isin(SUBURBS)], ['New York City', 'suburbs'], 'rest of the state')


def anonymous(d, columns):
    """Running numbers instead of vehicle and station numbers."""
    d = d.copy()
    d['vehicle'] = pd.factorize(d.vin, sort=False)[0] + 1
    if 'station' in d:
        d['station'] = pd.factorize(d.station.fillna(''), sort=False)[0] + 1
    return d[columns].sort_values(columns, ignore_index=True)


def build():
    rng = np.random.default_rng(20261223)
    v = vehicles()
    v = v.iloc[rng.permutation(len(v))]  # so that running numbers do not follow the order of vehicle numbers
    v['region'] = region(v.station)
    v['since'] = v['first'].dt.year
    v[['make', 'model']] = v[['make', 'model']].where(v.drive.eq('electric'), '')
    columns = ['sample', 'owner', 'drive', 'body', 'built', 'since', 'region', 'police', 'make', 'model']
    store_table(anonymous(v, [*columns, 'station', 'vehicle', 'days', 'miles']), 'new_york_vehicles.csv.gz')
    e = electric_cars()
    e = e.iloc[rng.permutation(len(e))]
    store_table(
        anonymous(e, ['owner', 'group', 'quarter', 'vehicle', 'days', 'miles']), 'new_york_electric_cars.csv.gz'
    )


if __name__ == '__main__':
    if sys.argv[1:] != ['build']:
        download()
    build()
