"""Read archives of bus positions in four US cities and keep, for each bus and day, its time in service.

Chicago: archive of the transit agency's bus tracker by Chi Hack Night and the Mansueto Institute
(github.com/chihacknight/chn-ghost-buses), one file a day, a position every five minutes.
New York, San Francisco, Boston: Bus Observatory, Jacobs Urban Tech Hub, Cornell Tech (CC BY-NC 4.0), one file for every
24 hours, a position every minute; read with DuckDB, which fetches only the columns needed. A day begins at about three in the
morning, local time; in Chicago it is the calendar day.
The positions themselves are not kept.

    python us_bus_positions.py sampled CITY [DAYS]       every 10th to 22nd day: minutes, miles and routes of each bus
    python us_bus_positions.py every_day CITY YEAR       every day from 1 February to 31 May: minutes only

CITY is chicago, newyork, sanfrancisco or boston; DAYS stops after so many days, to try it out.
Writes  data/fresh/us_bus_positions/sampled_days_CITY.csv.gz or every_day_CITY_YEAR.csv.gz
"""

import concurrent.futures
import datetime
import io
import itertools
import pathlib
import sys
import tempfile

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from download import get, get_json, store_table
from position_records import add_up, minutes_and_miles

CHICAGO = 'https://d2v7z51jmtm0iq.cloudfront.net/cta-stop-watch/full_day_data/{}.csv'
CHICAGO_PERIOD = datetime.date(2022, 5, 20), datetime.date(2026, 10, 14)
CHICAGO_STEP = 10  # days
CHICAGO_INTERVAL = 5  # minutes between two reports

OBSERVATORY = 'https://busobservatory-lake.s3.amazonaws.com/index/data-inventory.json'
FEEDS = {'newyork': 'nyct_mta_bus_gtfsrt', 'sanfrancisco': 'sf_muni', 'boston': 'mbta_all'}
STEPS = {'newyork': 22, 'sanfrancisco': 15, 'boston': 15}  # days between samples; each covers all weekdays evenly
BUS_IDS = {'boston': '^y[0-9]+$'}  # Boston's feed also holds trains
HOURS_FROM_UTC = {'newyork': 8, 'sanfrancisco': 10, 'boston': 8}  # to a service day that begins at three in the morning
DAY = datetime.timedelta(days=1)

FEET_PER_MILE = 5280
KEEP = ['date', 'bus', 'route', 'minutes', 'miles', 'minutes_moving']


def dates(first, last, step=1):
    return [str(first + datetime.timedelta(days)) for days in range(0, (last - first).days + 1, step)]


# ---- minutes, miles and routes


def by_bus_and_route(reports, day):
    return add_up(reports, 'bus', 'route').assign(date=day)[KEEP]


def chicago_reports(day):
    """Distance along the route comes with each report, in feet; so does the vehicle's duty (tablockid)."""
    file = get(CHICAGO.format(day))
    if file is None:
        return None  # not in the archive
    columns = ['vid', 'tmstmp', 'pid', 'rt', 'pdist', 'tatripid', 'tablockid']
    text = {'rt': str, 'tatripid': str, 'tablockid': str}
    d = pd.read_csv(io.BytesIO(file), usecols=columns, dtype=text, low_memory=False)
    d['time'] = pd.to_datetime(d.tmstmp, format='%Y%m%d %H:%M', errors='coerce')
    d['bus'] = pd.to_numeric(d.vid, errors='coerce')
    d = d.dropna(subset=['bus', 'time']).astype({'bus': int}).rename(columns={'rt': 'route'})
    d = d.drop_duplicates(['bus', 'time']).sort_values(['bus', 'time'])
    before = d.groupby('bus')[['time', 'pid', 'tatripid', 'pdist']].shift()
    gap = (d.time - before.time).dt.total_seconds() / 60
    continuous = gap.le(2 * CHICAGO_INTERVAL + 1)
    d['minutes'] = np.where(continuous, gap, CHICAGO_INTERVAL)  # a first report stands for one interval
    step = (d.pdist - before.pdist) / FEET_PER_MILE
    measured = continuous & before.pid.eq(d.pid) & before.tatripid.eq(d.tatripid) & step.between(0, 11)
    d['miles'], d['minutes_moving'] = step.where(measured, 0.0), gap.where(measured, 0.0)
    return d


def chicago_day(day):
    d = chicago_reports(day)
    return None if d is None else by_bus_and_route(d, day)


def query(sql):
    import duckdb

    connection = duckdb.connect()
    connection.execute(f"SET home_directory='{tempfile.gettempdir()}'; INSTALL httpfs; LOAD httpfs; SET threads=2")
    return connection.execute(sql).df()


def quoted(urls):
    """Addresses as DuckDB needs them."""
    return [url.replace(' ', '%20').replace(':', '%3A').replace('https%3A', 'https:') for url in urls]


def files_of_service_day(files, city, day):
    """The files that hold a service day, and its first and last moment.

    A file of the observatory holds the 24 hours before it was made, and the hour at which files are made changed: until
    February 2025 it was 4:00 UTC for San Francisco and 13:40 for the others, since then 18:00. So a service day is spread
    over two files.
    """
    begins = datetime.datetime.fromisoformat(day) + datetime.timedelta(hours=HOURS_FROM_UTC[city])
    ends = begins + DAY
    urls = []
    for file in itertools.chain.from_iterable(files.values()):
        made = datetime.datetime.strptime(file['timestamp'], '%Y-%m-%d_%H:%M:%S')
        if begins < made < ends + DAY:
            urls.append(file['url'])
    return urls, begins, ends


ON_A_TRIP = '"vehicle.trip.trip_id" IS NOT NULL AND "vehicle.trip.route_id" IS NOT NULL'


def observatory_reports(city, day, files):
    """Distance is measured between successive positions."""
    urls, begins, ends = files_of_service_day(files, city, day)
    d = query(
        f"""SELECT "vehicle.vehicle.id" AS id, "vehicle.timestamp" AS time, "vehicle.trip.route_id" AS route,
                   "vehicle.trip.trip_id" AS trip,
                   "vehicle.position.latitude" AS lat, "vehicle.position.longitude" AS lon
            FROM read_parquet({quoted(urls)}) WHERE {ON_A_TRIP}
            AND "vehicle.timestamp" >= TIMESTAMP '{begins}' AND "vehicle.timestamp" < TIMESTAMP '{ends}'"""
    )
    d['bus'] = pd.to_numeric(d.id.astype(str).str.extract(r'(\d+)$')[0], errors='coerce')
    d = d.dropna(subset=['bus', 'time', 'lat', 'lon'])
    if city in BUS_IDS:
        d = d[d.id.astype(str).str.match(BUS_IDS[city])]
    return minutes_and_miles(d.astype({'bus': int}))


def observatory_day(city, day, files):
    return by_bus_and_route(observatory_reports(city, day, files), day)


def sampled(city, limit=None):
    if city == 'chicago':
        jobs = [(day,) for day in dates(*CHICAGO_PERIOD, CHICAGO_STEP)][:limit]
        read = chicago_day
    else:
        files = get_json(OBSERVATORY)['feeds'][FEEDS[city]]['dates']
        first, last = (datetime.date.fromisoformat(day) for day in (min(files), max(files)))
        days = [day for day in dates(first, last - 2 * DAY, STEPS[city]) if day in files][:limit]
        jobs = [(city, day, files) for day in days]
        read = observatory_day
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        tables = list(pool.map(lambda job: read(*job), jobs))
    table = pd.concat([table for table in tables if table is not None])
    store_table(table, 'us_bus_positions', f'sampled_days_{city}.csv.gz')


# ---- every day of a window, minutes only


def chicago_minutes(day):
    file = get(CHICAGO.format(day))
    if file is None:
        return None
    d = pd.read_csv(io.BytesIO(file), usecols=['vid', 'tmstmp'], low_memory=False)
    d['bus'] = pd.to_numeric(d.vid, errors='coerce')
    d = d.dropna().drop_duplicates().astype({'bus': int})
    return (d.groupby('bus').size() * CHICAGO_INTERVAL).rename('minutes').reset_index().assign(date=day)


def observatory_minutes(city, urls):
    return query(
        f"""SELECT CAST(regexp_extract("vehicle.vehicle.id", '([0-9]+)$', 1) AS INT) AS bus,
                   CAST(CAST("vehicle.timestamp" - INTERVAL {HOURS_FROM_UTC[city]} HOUR AS DATE) AS VARCHAR) AS date,
                   count(DISTINCT date_trunc('minute', "vehicle.timestamp")) AS minutes
            FROM read_parquet({quoted(urls)})
            WHERE {ON_A_TRIP} AND regexp_matches("vehicle.vehicle.id", '{BUS_IDS.get(city, '[0-9]+$')}')
            GROUP BY 1, 2"""
    )


def every_day(city, year, last=(5, 31)):
    first, last = datetime.date(year, 2, 1), datetime.date(year, *last)
    if city == 'chicago':
        jobs, read = [(day,) for day in dates(first, last)], chicago_minutes
    else:  # the last service day ends in the file of the next day
        files = get_json(OBSERVATORY)['feeds'][FEEDS[city]]['dates']
        days = [day for day in dates(first, last + datetime.timedelta(1)) if day in files]
        jobs, read = [(city, [file['url'] for file in files[day]]) for day in days], observatory_minutes
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        tables = list(pool.map(lambda job: read(*job), jobs))
    table = pd.concat([table for table in tables if table is not None])
    table = table.groupby(['date', 'bus']).minutes.sum().reset_index()
    table = table[table.date.between(str(first), str(last))]
    store_table(table, 'us_bus_positions', f'every_day_{city}_{year}.csv.gz')


if __name__ == '__main__':
    kind, place, *number = sys.argv[1:]
    if kind == 'sampled':
        sampled(place, *map(int, number))
    else:
        every_day(place, *map(int, number))
