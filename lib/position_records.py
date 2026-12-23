"""From single position reports to minutes in service and miles, the same way for every archive (stage 00)."""

import numpy as np

EARTH_RADIUS_MILES = 3958.8
LONGEST_GAP = 5  # minutes between two reports that still count as continuous service
TOO_FAST = 70  # miles an hour: a jump of the position, not a movement


def great_circle_miles(lat, lon, lat_before, lon_before):
    lat, lon, lat_before, lon_before = (np.radians(x) for x in (lat, lon, lat_before, lon_before))
    a = np.sin((lat - lat_before) / 2) ** 2 + np.cos(lat) * np.cos(lat_before) * np.sin((lon - lon_before) / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(a))


def minutes_and_miles(reports):
    """Adds minutes, miles and minutes_moving to reports with the columns bus, time, lat and lon.

    One report per bus and minute is kept. A report after a longer gap stands for one minute. `minutes_moving` is the time over
    which distance could be measured, between two reports in a row.
    """
    d = reports.assign(minute=reports.time.dt.floor('min'))
    d = d.sort_values(['bus', 'time']).drop_duplicates(['bus', 'minute'])
    before = d.groupby('bus')[['time', 'lat', 'lon']].shift()
    gap = (d.time - before.time).dt.total_seconds() / 60
    step = great_circle_miles(d.lat, d.lon, before.lat, before.lon)
    measured = gap.gt(0) & gap.le(LONGEST_GAP) & (step / (gap / 60)).lt(TOO_FAST)
    return d.assign(
        minutes=np.where(gap.le(LONGEST_GAP), gap, 1.0),
        miles=step.where(measured, 0.0),
        minutes_moving=gap.where(measured, 0.0),
    )


def add_up(reports, *keys):
    """Sums for each combination of the keys, for example bus and route."""
    return reports.groupby(list(keys))[['minutes', 'miles', 'minutes_moving']].sum().round(3).reset_index()
