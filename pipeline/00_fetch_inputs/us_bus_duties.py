"""Which duties were electric buses and their comparison buses given, and how much of them did they run?

A duty (a "block") is what one vehicle is meant to do between leaving the depot and coming back. Chicago's archive of positions
names the duty in every report. For the other cities the archive names the trip, and the public timetable the duty of the trip.

Positions   Chicago: every 10th day; Boston: the sampled days on which an electric bus went out (us_bus_positions.py)
            Oakland, Seattle, New York: every 8th day of autumn 2026; Madison: every day since its timetable of 6 December
            began (us_bus_positions_2026.py)
Timetables  GTFS as published on 23 December 2026 by King County Metro, Madison Metro and New York's transit authority, for
            Oakland through the Mobility Database; for Boston the one in force on each day (cdn.mbta.com/archive).
            Santa Monica's leaves the duty blank; for San Francisco no timetable of the sampled days was found without a key
Writes  data/fresh/us_bus_duties/days/CITY_DATE.csv.gz   minutes and miles of every bus on every trip
        data/fresh/us_bus_duties/duties_CITY.csv.gz      one row per day, duty and bus compared in the paper
        data/fresh/us_bus_duties/hours_CITY.csv.gz       minutes on the road by hour of the clock, one row per bus, weekdays

    python us_bus_duties.py CITY [DAY ...]     reads the days (by default those of the paper) that are not there yet
    python us_bus_duties.py CITY build         writes the two tables from the days read
"""

import datetime
import io
import pathlib
import sys
import zipfile

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import FRESH, POSITIONS
from download import fresh, get, get_json, store, store_table
from position_records import minutes_and_miles
from positions import ALL_FLEETS, IN_SERVICE, city_of, expand, numbers
from us_bus_positions import FEEDS as OBSERVED, OBSERVATORY, chicago_reports, dates, observatory_reports
from us_bus_positions_2026 import FEEDS, START_OF_DAY, reports

NEW_YORK = 'https://rrgtfsfeeds.s3.amazonaws.com/gtfs_{}.zip'
TIMETABLES = {
    'seattle': ['https://metro.kingcounty.gov/GTFS/google_transit.zip'],
    'madison': ['https://transitdata.cityofmadison.com/GTFS/mmt_gtfs.zip'],
    'oakland': ['https://files.mobilitydatabase.org/mdb-2455/latest.zip'],
    'newyork': [NEW_YORK.format(part) for part in ('m', 'bx', 'b', 'q', 'si', 'busco')],
}
BOSTON = 'https://cdn.mbta.com/archive/archived_feeds.txt'
SAMPLE = {  # first and last day, and days from one to the next
    'chicago': ('2022-05-20', '2026-10-14', 10),
    'oakland': ('2026-09-10', '2026-12-20', 8),
    'seattle': ('2026-09-14', '2026-12-20', 8),
    'newyork': ('2026-10-12', '2026-12-20', 8),
    'madison': ('2026-12-06', '2026-12-20', 1),
}
CITIES = ('chicago', 'newyork', 'boston', 'oakland', 'seattle', 'madison')
A_SPELL = 5  # minutes: shorter spells of a bus on a duty are left out
NEAR_THE_END = 30  # minutes before the end of a duty: a bus still on it then has finished it
LATE = 60  # minutes: the first bus seen on a duty later than this after its start is not taken to have begun it
LIKE_DAYS = 45  # days to either side, for the usual length of a duty in Chicago


# ---- one day of positions: every bus on every trip


def by_trip(d, clock, *more):
    """Minutes, miles, first and last report (minutes after midnight) of each bus on each trip."""
    d = d.assign(at=clock)
    sums = {'minutes': ('minutes', 'sum'), 'miles': ('miles', 'sum'), 'first': ('at', 'min'), 'last': ('at', 'max')}
    return d.groupby(['bus', *more, 'trip', 'route'], observed=True, dropna=False).agg(**sums).round(3).reset_index()


def minutes_since(time, midnight):
    return (time - midnight).dt.total_seconds() / 60


def read_chicago(day):
    d = chicago_reports(day)
    if d is None:
        return None
    d['duty'] = d.tablockid.fillna('').str.replace(' ', '')
    d = d.rename(columns={'tatripid': 'trip'})
    return by_trip(d, minutes_since(d.time, d.time.dt.normalize().mode()[0]), 'duty')


def read_boston(day):
    """With the duty from the timetable that was in force."""
    feeds = pd.read_csv(io.BytesIO(get(BOSTON)))
    number = int(day.replace('-', ''))
    address = feeds[(feeds.feed_start_date <= number) & (feeds.feed_end_date >= number)].iloc[0].archive_url
    trips = pd.read_csv(zipfile.ZipFile(io.BytesIO(get(address))).open('trips.txt'), dtype=str)
    d = observatory_reports('boston', day, get_json(OBSERVATORY)['feeds'][OBSERVED['boston']]['dates'])
    begins = pd.Timestamp(day) + pd.Timedelta(hours=8)  # three in the morning in Boston's winter, in UTC
    d = by_trip(d, minutes_since(d.time, begins) + START_OF_DAY.total_seconds() / 60)
    return d.merge(trips[['trip_id', 'block_id']].set_axis(['trip', 'duty'], axis=1), on='trip', how='left')


def read_2026(city, day):
    """A service day runs from three in the morning to three the next, so it is spread over two files."""
    address, zone, *_ = FEEDS[city]
    begins = pd.Timestamp(day, tz=zone) + START_OF_DAY
    files = [reports(address, file) for file in (day, str(datetime.date.fromisoformat(day) + datetime.timedelta(1)))]
    d = pd.concat([d for d in files if d is not None], ignore_index=True)
    # ten minutes more at the front, so that the first report of the day has one before it
    d = d[(d.time >= begins - pd.Timedelta(minutes=10)) & (d.time < begins + pd.Timedelta(hours=24))]
    d = minutes_and_miles(d)
    local = d.time.dt.tz_convert(zone).dt.tz_localize(None)
    of_the_day = local >= pd.Timestamp(day) + START_OF_DAY
    return by_trip(d[of_the_day], minutes_since(local[of_the_day], pd.Timestamp(day)))


READ = {'chicago': read_chicago, 'boston': read_boston}


def usual_days(city):
    if city != 'boston':
        first, last, step = SAMPLE[city]
        return dates(datetime.date.fromisoformat(first), datetime.date.fromisoformat(last), step)
    d = pd.read_csv(POSITIONS / 'sampled_days_boston.csv.gz')
    d = d[d.bus.isin(numbers('boston', 'electric')) & (d.date >= ALL_FLEETS['boston']['start'])]
    out = d.groupby(['date', 'bus']).minutes.sum() >= IN_SERVICE
    return sorted(out[out].reset_index().date.unique())


def read_days(city, days):
    for day in days:
        if not fresh('us_bus_duties', 'days', f'{city}_{day}.csv.gz').exists():
            table = READ[city](day) if city in READ else read_2026(city, day)
            if table is not None:
                store_table(table, 'us_bus_duties', 'days', f'{city}_{day}.csv.gz')
    for number, address in enumerate(TIMETABLES.get(city, [])):
        if not fresh('us_bus_duties', 'timetables', f'{city}_{number}.zip').exists():
            store(get(address), 'us_bus_duties', 'timetables', f'{city}_{number}.zip')


# ---- the tables


def timetable(city):
    """One row per trip: its duty, the service it belongs to, and when it starts and ends (minutes after midnight)."""
    parts = []
    for path in sorted((FRESH / 'us_bus_duties' / 'timetables').glob(f'{city}_*.zip')):
        files = zipfile.ZipFile(path)
        trips = pd.read_csv(files.open('trips.txt'), dtype=str, usecols=['trip_id', 'block_id', 'service_id'])
        times = ['arrival_time', 'departure_time']
        stops = pd.read_csv(files.open('stop_times.txt'), dtype=str, usecols=['trip_id', *times]).dropna()
        for column in times:
            clock = stops[column].str.strip().str.split(':', expand=True).astype(float)
            stops[column] = clock[0] * 60 + clock[1] + clock[2] / 60
        ends = stops.groupby('trip_id').agg(start=('departure_time', 'min'), end=('arrival_time', 'max'))
        parts.append(trips.join(ends, on='trip_id', how='inner').assign(part=path.stem))
    table = pd.concat(parts, ignore_index=True).rename(columns={'trip_id': 'trip'})
    table['duty'] = table.part.str.extract(r'(\d+)$')[0] + '-' + table.block_id
    table['service'] = table.part + table.service_id
    return table.drop_duplicates('trip')


def planned(trips, table):
    """Duties by day as the timetable has them: number of trips, their minutes, start and end.

    A service runs on a day if more than half of its trips were seen.
    """
    seen = trips.groupby(['date', 'service']).trip.nunique().rename('seen').reset_index()
    runs = seen[seen.seen > 0.5 * seen.service.map(table.groupby('service').trip.size())]
    table = runs[['date', 'service']].merge(table, on='service')
    table['minutes'] = table.end - table.start
    groups = table.groupby(['date', 'duty'])
    return groups.agg(
        duty_trips=('trip', 'size'), planned_minutes=('minutes', 'sum'), begins=('start', 'min'), ends=('end', 'max')
    )


def as_seen(trips):
    """Duties by day where only the archive tells them: they end with the last report of any bus on them."""
    duties = trips.groupby(['date', 'duty']).agg(
        duty_trips=('trip', 'nunique'), minutes=('minutes', 'sum'), begins=('first', 'min'), ends=('last', 'max')
    )
    d = duties.reset_index()
    day = pd.to_datetime(d.date)
    d['number'], d['kind'] = (day - day.min()).dt.days, day.dt.day_of_week.clip(lower=4)  # Monday to Friday are alike
    usual = np.full(len(d), np.nan)
    for rows in d.groupby(['duty', 'kind']).indices.values():
        number, minutes = d.number.to_numpy()[rows], d.minutes.to_numpy()[rows]
        near = np.abs(number[:, None] - number[None, :]) <= LIKE_DAYS
        usual[rows] = [np.median(minutes[like]) for like in near]
    duties['planned_minutes'] = usual
    return duties.drop(columns='minutes')


def build(city):
    files = sorted((FRESH / 'us_bus_duties' / 'days').glob(f'{city}_*.csv.gz'))
    text = {'trip': str, 'route': str, 'duty': str}
    trips = pd.concat([pd.read_csv(f, dtype=text).assign(date=f.name[-17:-7]) for f in files], ignore_index=True)
    followed = sorted(
        {bus for fleet in ALL_FLEETS if city_of(fleet) == city for group in ('electric', 'combustion') for bus in numbers(fleet, group)}
        | set(expand(ALL_FLEETS.get(city, {}).get('older', [])))
    )  # fmt: skip
    since = min(fleet['start'] for name, fleet in ALL_FLEETS.items() if city_of(name) == city)
    counted = trips[trips.bus.isin(followed) & (trips.date >= since)]
    store_table(by_hour(counted), 'us_bus_duties', f'hours_{city}.csv.gz')

    every = trips.minutes.sum()
    if city in TIMETABLES:
        table = timetable(city)
        trips = trips.merge(table[['trip', 'duty', 'service']], on='trip')
        duties = planned(trips, table)
    else:
        trips = trips[trips.duty.notna() & trips.duty.ne('')]
        duties = as_seen(trips)
    print(f'{city}: {len(files)} days, {trips.minutes.sum() / every:.1%} of the time in service with a known duty')
    spells = trips.groupby(['date', 'duty', 'bus']).agg(
        minutes=('minutes', 'sum'), miles=('miles', 'sum'), trips=('trip', 'nunique'),
        first=('first', 'min'), last=('last', 'max'),
    ).reset_index()  # fmt: skip
    together = spells.groupby(['date', 'duty'])[['minutes', 'miles']].sum().add_prefix('duty_')
    spells = spells.join(together, on=['date', 'duty']).join(duties, on=['date', 'duty'], how='inner')
    spells = spells.join(main_route(trips), on=['date', 'duty'])
    first_seen = spells.groupby(['date', 'duty'])['first'].transform('min')
    spells = spells[spells.minutes >= A_SPELL].sort_values(['date', 'duty', 'first', 'bus'])
    is_first = spells.groupby(['date', 'duty']).cumcount() == 0
    spells['began'] = (is_first & (first_seen[spells.index] <= spells.begins + LATE)).astype(int)
    spells['finished'] = (spells['last'] >= spells.ends - NEAR_THE_END).astype(int)
    columns = ['date', 'duty', 'route', 'bus', 'began', 'finished', 'minutes', 'miles', 'trips']
    columns += ['duty_minutes', 'duty_miles', 'duty_trips', 'planned_minutes']
    spells = spells[spells.bus.isin(followed)][columns].round(
        {'duty_minutes': 3, 'duty_miles': 3, 'planned_minutes': 1}
    )
    store_table(spells, 'us_bus_duties', f'duties_{city}.csv.gz')


def main_route(trips):
    """The route on which the buses of a duty spent most of their time that day."""
    minutes = trips.groupby(['date', 'duty', 'route'], dropna=False).minutes.sum().reset_index()
    minutes = minutes.sort_values(['date', 'duty', 'minutes', 'route'], ascending=[True, True, False, True])
    return minutes.drop_duplicates(['date', 'duty']).set_index(['date', 'duty']).route


def by_hour(trips):
    """Weekdays in service of each bus, and its minutes on the road from each hour of the clock to the next.

    The minutes of a trip are spread evenly between its first and last report.
    """
    d = trips[pd.to_datetime(trips.date).dt.day_of_week < 5]
    d = d[d.groupby(['bus', 'date']).minutes.transform('sum') >= IN_SERVICE]
    lasted = (d['last'] - d['first']).clip(lower=1)
    table = d.groupby('bus').date.nunique().rename('days').to_frame()
    for hour in range(27):
        overlap = (np.minimum(d['last'], 60 * hour + 60) - np.maximum(d['first'], 60 * hour)).clip(lower=0)
        table[str(hour)] = (d.minutes * overlap / lasted).groupby(d.bus).sum().round(2)
    return table.reset_index()


def main(city, *days):
    if days == ('build',):
        build(city)
    else:
        read_days(city, days or usual_days(city))


if __name__ == '__main__':
    main(*sys.argv[1:])
