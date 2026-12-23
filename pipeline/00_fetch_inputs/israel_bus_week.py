"""Read one week of Israel's bus positions and keep, for each city bus and day, when it was on the road.

Sources The messages that every bus in Israel sends (standard SIRI, Ministry of Transport and Road Safety), as kept by the Open Bus
        Stride project of the Public Knowledge Workshop: open-bus-siri-requester.hasadna.org.il, one file a minute for the last
        seven days. Read every ten minutes, over one connection.
        The ministry's list of buses, data.gov.il, "bus_fleet": drive, operator, cluster of lines, size, build year.
Writes  data/fresh/israel_snapshots/: the files as downloaded
        data/fresh/israel_week_buses.csv.gz: city buses, with running numbers instead of their registration numbers
        data/fresh/israel_week.csv.gz: for each bus and day the ten-minute slots with a fresh message on a trip, and kilometres

    python israel_bus_week.py FIRST LAST     (the paper uses 2026-12-17 2026-12-22; needs brotli)

A day runs from three in the morning to three the next, local time. The 144 slots of a day are written as 36 hexadecimal
figures, the first slot first. Kilometres are the speeds in the messages times ten minutes, added up.
"""

import concurrent.futures
import datetime
import json
import pathlib
import subprocess
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from download import fresh, get, get_json, store_table
from israel_buses import LABELS, RESOURCE, SOURCE

ARCHIVE = 'https://open-bus-siri-requester.hasadna.org.il'
STEP = 10  # minutes
SLOTS = 24 * 60 // STEP
LOCAL = pd.Timedelta(hours=2)  # winter time
START_OF_DAY = pd.Timedelta(hours=3)
FRESH_FOR, LONGEST_TRIP = 6, 240  # minutes since the message was written, and since the trip was to begin


def moments(first, last):
    """Every tenth minute (UTC) from three in the morning of the first day to three in the morning after the last."""
    start = pd.Timestamp(first) + START_OF_DAY - LOCAL
    return pd.date_range(start, pd.Timestamp(last) + datetime.timedelta(1) + START_OF_DAY - LOCAL, freq=f'{STEP}min')[
        :-1
    ]


def file_of(moment):
    return fresh('israel_snapshots', f'{moment:%Y-%m-%d-%H-%M}.br')


def download(moment):
    file = file_of(moment)
    if not file.exists():
        content = get(f'{ARCHIVE}/{moment:%Y/%m/%d/%H/%M}.br')
        if content:
            file.write_bytes(content)


def on_a_trip(moment):
    """The buses with a fresh message on a trip that has begun: one row each."""
    file = file_of(moment)
    if not file.exists():
        return None
    unpacked = subprocess.run(['brotli', '-dc', str(file)], capture_output=True, check=True).stdout
    visits = json.loads(unpacked)['Siri']['ServiceDelivery']['StopMonitoringDelivery'][0].get('MonitoredStopVisit', [])
    rows = []
    for visit in visits:
        journey = visit['MonitoredVehicleJourney']
        rows.append(
            (
                visit['RecordedAtTime'],
                journey.get('OriginAimedDepartureTime'),
                journey['VehicleRef'],
                journey.get('Velocity'),
            )
        )
    d = pd.DataFrame(rows, columns=['written', 'departure', 'plate', 'km_an_hour'])
    for column in ('written', 'departure'):
        d[column] = pd.to_datetime(d[column], utc=True, errors='coerce').dt.tz_localize(None)
    age = (moment - d.written).dt.total_seconds() / 60
    under_way = (d.written - d.departure).dt.total_seconds() / 60
    d = d[age.between(-3, FRESH_FOR) & under_way.between(-1, LONGEST_TRIP)].assign(under_way=under_way)
    d = d.sort_values('under_way').drop_duplicates('plate')
    return d.assign(moment=moment, km=pd.to_numeric(d.km_an_hour).fillna(0) * STEP / 60)[['plate', 'moment', 'km']]


def city_buses():
    """The ministry's list with English labels; operators and clusters as numbers."""
    records = get_json(SOURCE, parameters={'resource_id': RESOURCE, 'limit': 32_000})['result']['records']
    d = pd.DataFrame(records).drop_duplicates('bus_license_id')
    buses = pd.DataFrame(
        {
            'plate': d.bus_license_id.astype(str),
            'operator': pd.factorize(d.operator_nm, sort=True)[0] + 1,
            'cluster': pd.factorize(d.cluster_nm, sort=True)[0] + 1,
            'size': d.BusSize_nm.map(LABELS['size']),
            'built': pd.to_numeric(d.production_year, errors='coerce'),
            'drive': d.PropulsionType_nm.map(LABELS['drive']),
        }
    )
    buses = buses[d.BusType_nm.map(LABELS['service']).eq('city') & buses.drive.notna() & buses.built.notna()]
    buses = buses.astype({'built': int}).sort_values(['operator', 'cluster', 'built', 'drive', 'size', 'plate'])
    return buses.assign(bus=range(1, len(buses) + 1))


def by_day(messages):
    """One row per bus and day: the slots with a message, as hexadecimal figures, and the kilometres."""
    local = messages.moment + LOCAL - START_OF_DAY
    slot = (local - local.dt.normalize()).dt.total_seconds() // (60 * STEP)
    d = messages.assign(date=local.dt.date.astype(str), bit=[1 << (SLOTS - 1 - int(s)) for s in slot])
    sums = d.groupby(['bus', 'date']).agg(slots=('bit', 'sum'), km=('km', 'sum')).reset_index()
    return sums.assign(slots=[f'{bits:036x}' for bits in sums.slots], km=sums.km.round(1))


def main(first, last):
    times = list(moments(first, last))
    for moment in times:
        download(moment)
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        parts = [part for part in pool.map(on_a_trip, times, chunksize=16) if part is not None]
    print(f'{len(parts)} of {len(times)} files')
    buses = city_buses()
    messages = pd.concat(parts, ignore_index=True).merge(buses[['plate', 'bus']], on='plate')
    store_table(buses[['bus', 'operator', 'cluster', 'size', 'built', 'drive']], 'israel_week_buses.csv.gz')
    store_table(by_day(messages), 'israel_week.csv.gz')


if __name__ == '__main__':
    main(*sys.argv[1:])
