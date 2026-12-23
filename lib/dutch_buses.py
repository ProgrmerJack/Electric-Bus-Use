"""Dutch buses followed by number: which bus was in service on which of the sampled days, and for how long.

The daily files (stage 00) hold, for every bus of every operator, the minutes with messages, the kilometres
between positions and the minutes before noon. Most days were read only to past noon; the FULL_DAYS were read to
the end.
"""

import numpy as np
import pandas as pd

from paths import CODED, DUTCH_DAYS

# a Thursday, a Saturday, a Monday, a Wednesday, a Friday and a Sunday
FULL_DAYS = ('2025-03-06', '2025-07-12', '2025-11-17', '2026-03-25', '2026-07-31', '2026-12-06')
IN_SERVICE = 30  # minutes of messages that make a day (or a morning) in service
KEYS = ['operator', 'number', 'date']


def read_days():
    days = pd.concat([pd.read_csv(file, dtype={'bus': str}) for file in sorted(DUTCH_DAYS.glob('*.csv.gz'))])
    days['number'] = pd.to_numeric(days.bus, errors='coerce')
    days = days.dropna(subset=['number'])
    return days.astype({'number': int})


def by_bus_and_day(days, column, numbers, dates):
    """A table with one row per bus number and one column per sampled day; zero where a bus sent nothing."""
    table = days.pivot_table(index='number', columns='date', values=column, aggfunc='sum')
    return table.reindex(index=numbers, columns=dates).fillna(0)


def days_in_use(minutes_before_noon):
    """First and last sampled day of a block of numbers, as positions in the list of days (None if it was never
    in use).

    A block counts from the day on which half of it has appeared to the last on which a quarter of it is out. A
    bus of the block counts on all these days, so that one that stands still for good is not lost from sight.
    """
    out = minutes_before_noon >= IN_SERVICE
    appeared = out.cummax(axis=1).mean().to_numpy()
    if not (appeared >= 0.5).any():
        return None
    first = np.argmax(appeared >= 0.5)
    share_out = out.mean().to_numpy()
    enough_out = np.nonzero(share_out >= 0.25)[0]
    last = enough_out[-1] if len(enough_out) else first
    return (first, last) if last > first else None


def load_bus_days():
    """One row per listed bus and sampled day on which its block of numbers was in use; and the list of sampled days."""
    days = read_days()
    dates = sorted(days.date.unique())
    blocks = []
    for fleet in pd.read_csv(CODED / 'dutch_fleets.csv').itertuples():
        numbers = np.arange(fleet.first_number, fleet.last_number + 1)
        own = days[(days.operator == fleet.operator) & days.number.isin(numbers)]
        if own.empty:
            continue

        before_noon = by_bus_and_day(own, 'minutes_before_noon', numbers, dates)
        used = days_in_use(before_noon)
        if used is None:
            continue
        period = slice(used[0], used[1] + 1)
        block = before_noon.iloc[:, period].stack().rename('minutes_before_noon').reset_index()
        for column in ('minutes', 'km'):
            block[column] = by_bus_and_day(own, column, numbers, dates).iloc[:, period].stack().to_numpy()
        for column in ('operator', 'maker', 'drive', 'model'):
            block[column] = getattr(fleet, column)
        block['block'] = f'{fleet.operator} {fleet.first_number}-{fleet.last_number}'
        blocks.append(block)
    table = pd.concat(blocks, ignore_index=True).drop_duplicates(KEYS)  # twelve buses are listed under two regions
    table['out_by_noon'] = table.minutes_before_noon >= IN_SERVICE
    table['in_service'] = table.minutes >= IN_SERVICE
    table['full_day'] = table.date.isin(FULL_DAYS)
    return table, dates
