"""Read the open archive of US bus positions for 2026 and keep, for each bus and day, its time in service.

Source  gtfsrt.io, "Open GTFS-Realtime Data Archive" by Jarvus Innovations: the position feeds of transit agencies, a report about
        every 20 seconds, one file a day (20-190 MB). Files are read and dropped; the positions themselves are not kept.
Writes  data/fresh/us_bus_positions/autumn_2026_AGENCY.csv.gz: date, bus, route, minutes with positions on a trip, miles,
        and minutes_moving, the time over which distance could be measured

    python us_bus_positions_2026.py AGENCY [FIRST LAST]     (by default the period of the paper)

AGENCY is a key of FEEDS. A day begins at three in the morning, local time. Days already read are passed over.
"""

import base64
import concurrent.futures
import datetime
import io
import pathlib
import re
import sys

import pandas as pd
import pyarrow.parquet as parquet

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from download import fresh, get, store_table
from position_records import add_up, minutes_and_miles

ARCHIVE = 'http://parquet.gtfsrt.io/vehicle_positions/date={}/base64url={}/data.parquet'
FEEDS = {  # address of the feed, time zone, first and last day used in the paper
    'oakland': ('https://api.actransit.org/transit/gtfsrt/vehicles', 'America/Los_Angeles', '2026-09-01', '2026-12-20'),
    'santamonica': (
        'https://cleverapi.bigbluebus.com/gtfsrt/vehicles',
        'America/Los_Angeles',
        '2026-09-01',
        '2026-12-20',
    ),
    'seattle': (
        'https://s3.amazonaws.com/kcm-alerts-realtime-prod/vehiclepositions.pb',
        'America/Los_Angeles',
        '2026-09-09',  # the archive begins
        '2026-12-20',
    ),
    'madison': ('https://metromap.cityofmadison.com/gtfsrt/vehicles', 'America/Chicago', '2026-09-01', '2026-12-20'),
    'missoula': ('https://bt.mountainline.com/gtfsrt/vehicles', 'America/Denver', '2026-09-01', '2026-12-20'),
    # one day, to compare this archive with the Bus Observatory
    'newyork': ('https://gtfsrt.prod.obanyc.com/vehiclePositions', 'America/New_York', '2026-12-08', '2026-12-08'),
}
START_OF_DAY = pd.Timedelta(hours=3)
TEXT = ['vehicle_id', 'trip_id', 'route_id']
COLUMNS = [*TEXT, 'timestamp', 'latitude', 'longitude']


def number_at_the_end(name):
    """The fleet number in names like 'MTA NYCT_4950' or '1601'."""
    digits = re.search(r'(\d+)$', str(name))
    return int(digits[1]) if digits else None


def reports(address, day):
    """Every report of a bus on a trip in the file of one day (cut at midnight UTC)."""
    key = base64.urlsafe_b64encode(address.encode()).decode().rstrip('=')
    file = get(ARCHIVE.format(day, key), timeout=300)
    if file is None:
        return None
    # text columns stay in dictionary form: a day of New York holds more than ten million reports
    d = parquet.read_table(io.BytesIO(file), columns=COLUMNS, read_dictionary=TEXT).to_pandas()
    on_a_trip = d.trip_id.notna() & d.trip_id.ne('')
    located = d.latitude.abs().gt(1) & d.longitude.abs().gt(1) & d.timestamp.gt(0)
    d = d[on_a_trip & located]
    ends_in_number = {name: number_at_the_end(name) for name in d.vehicle_id.cat.categories}
    number = d.vehicle_id.astype(object).map(ends_in_number)
    d = pd.DataFrame(
        {
            'bus': number,
            'trip': d.trip_id.astype(object),
            'route': d.route_id.astype(object).fillna(''),
            'time': pd.to_datetime(d.timestamp.astype('int64'), unit='s', utc=True),
            'lat': d.latitude.astype(float),
            'lon': d.longitude.astype(float),
        }
    ).dropna(subset=['bus'])
    return d.astype({'bus': int})


def read_file(address, zone, day):
    """Sums per service day, bus and route from the file of one day."""
    d = reports(address, day)
    if d is None:
        return None
    d = minutes_and_miles(d)
    local = d.time.dt.tz_convert(zone).dt.tz_localize(None)
    d['date'] = (local - START_OF_DAY).dt.strftime('%Y-%m-%d')
    return add_up(d, 'date', 'bus', 'route')


def keep_file(agency, day):
    """Read one file unless that was done before."""
    kept = fresh('us_bus_positions_2026', agency, f'{day}.csv.gz')
    if not kept.exists():
        address, zone, *_ = FEEDS[agency]
        table = read_file(address, zone, day)
        if table is None:
            return None  # the archive has a gap
        unfinished = kept.with_name(f'unfinished_{day}.csv.gz')
        table.to_csv(unfinished, index=False)
        unfinished.replace(kept)  # so that a broken run leaves no half file behind
    return kept


def main(agency, first=None, last=None):
    first, last = (
        datetime.date.fromisoformat(given or usual) for given, usual in zip((first, last), FEEDS[agency][2:])
    )
    days = [first + datetime.timedelta(days) for days in range((last - first).days + 1)]
    service_days = [str(day) for day in days]
    files = [
        *service_days,
        str(last + datetime.timedelta(1)),
    ]  # a service day in America ends in the file of the next day
    with concurrent.futures.ProcessPoolExecutor(2) as pool:
        kept = list(pool.map(keep_file, [agency] * len(files), files))
    missing = [file for file, path in zip(files, kept) if path is None]
    table = pd.concat([pd.read_csv(path, dtype={'route': str}) for path in kept if path is not None])
    table = table.groupby(['date', 'bus', 'route'], dropna=False).sum().round(3).reset_index()
    store_table(table[table.date.isin(service_days)], 'us_bus_positions', f'autumn_2026_{agency}.csv.gz')
    print(f'{agency}: {len(service_days)} days, files not in the archive: {missing}')


if __name__ == '__main__':
    main(*sys.argv[1:4])
