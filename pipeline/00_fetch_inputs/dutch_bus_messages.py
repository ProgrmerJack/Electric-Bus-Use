"""Read the messages Dutch buses send and keep, for each bus and day, its time in service.

Source  "Onofficieel archief reisinformatie Nederlands Openbaar Vervoer", A. van Natijne, trein.fwrite.org (CC
        BY 4.0): every message in the BISON KV6 standard, with operator, bus number, time and position. A day is
        150-390 MB packed and several GB unpacked. It is read as a stream and dropped.
Writes  data/fresh/dutch_bus_days/DATE.csv.gz: operator, bus, minutes with messages, km, minutes before noon

    python dutch_bus_messages.py [DATE ...]     (by default every 64th day since 2021 that is not there yet)
    python dutch_bus_messages.py check          reads part of one day with a second parser and compares

Needs curl, xz, ripgrep and awk. Every 64th day is a different weekday each time. To spare the server, all days
but the six in FULL_DAYS are read only to past noon. Files are fetched in pieces, each on a new connection,
because long connections stall.
"""

import concurrent.futures
import datetime
import itertools
import lzma
import pathlib
import re
import subprocess
import sys
import threading
import time

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from download import fresh, get, store_table
from dutch_buses import FULL_DAYS

SITE = 'https://trein.fwrite.org'
MIRRORS = ('DE-Co', 'DT-RPi', 'FR-Sw', 'AMS-Aurora')  # copies of the same archive, fastest first
FIRST_DAY, STEP = datetime.date(2020, 2, 5), 64
PIECE = 16_000_000  # bytes
TO_PAST_NOON = 0.47  # share of a file that reaches past noon
NOON, PAST_NOON = 720, 725  # minutes after midnight
BUSES_ON_A_GOOD_DAY = 2500

# the fields wanted from each message, and the last position of every bus in every minute
TAGS = r'<(?:\w+:)?(dataownercode|timestamp|vehiclenumber|rd-x|rd-y)>\s*([^<\s]*)'
LAST_IN_MINUTE = r"""
$1 == "dataownercode" {operator = $2; bus = ""; minute = ""; x = ""; next}
$1 == "timestamp"     {minute = substr($2, 1, 16); next}
$1 == "vehiclenumber" {bus = $2; k = operator " " bus " " minute
                       if (bus != "" && minute != "" && !(k in at)) at[k] = ""; next}
$1 == "rd-x"          {x = $2; next}
$1 == "rd-y"          {if (bus != "" && minute != "" && x != "") at[operator " " bus " " minute] = x " " $2; next}
END                   {for (k in at) print k, at[k]}
"""


def archive_index():
    """Files of the archive by date."""
    html = get(f'{SITE}/idx/BISON.html').decode('utf8', 'ignore')
    files = {}
    for path in re.findall(r'href="(/[^"]+\.csv\.xz)"', html):
        files.setdefault(re.search(r'\d{4}-\d\d-\d\d', path)[0], []).append(path)
    return files


def by_mirror(files):
    return sorted(files, key=lambda path: next((i for i, m in enumerate(MIRRORS) if m in path), len(MIRRORS)))


def fetch_piece(url, first, last):
    """Bytes first to last. If an attempt stalls, what it brought is kept and the rest is asked for again."""
    received = b''
    for attempt in range(80):
        start = first + len(received)
        command = [
            'curl', '-sS', '--http1.1', '-4', '--connect-timeout', '15', '--speed-limit', '200000', '--speed-time', '5',
            '--max-time', '240', '-r', f'{start}-{last}', url,
        ]  # fmt: skip
        received += subprocess.run(command, capture_output=True).stdout
        if len(received) == last - first + 1:
            return received
        time.sleep(1 + min(attempt // 8, 8))
    raise RuntimeError(f'{url} from byte {first}')


def pieces(url, size):
    """The first `size` bytes of a file in order, two pieces fetched side by side."""
    starts = iter(range(0, size, PIECE))
    with concurrent.futures.ThreadPoolExecutor(2) as pool:

        def submit(start):
            return pool.submit(fetch_piece, url, start, min(start + PIECE, size) - 1)

        waiting = [submit(start) for start in itertools.islice(starts, 3)]
        while waiting:
            yield waiting.pop(0).result()
            waiting += [submit(start) for start in itertools.islice(starts, 1)]


def positions(packed, date):
    """One row per operator, bus and minute, from the packed messages of one day."""
    command = (
        f"xz -dc 2>/dev/null | rg -a -o --no-filename --no-line-number -r '$1 $2' '{TAGS}' | awk '{LAST_IN_MINUTE}'"
    )
    process = subprocess.Popen(['bash', '-c', command], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def feed():
        try:
            for piece in packed:
                process.stdin.write(piece)
        except BrokenPipeError:
            pass
        finally:
            process.stdin.close()

    feeder = threading.Thread(target=feed)
    feeder.start()
    names = ['operator', 'bus', 'time', 'x', 'y']
    table = pd.read_csv(
        process.stdout, sep=' ', header=None, names=names, dtype=dict.fromkeys(names, str), on_bad_lines='skip'
    )
    feeder.join()
    process.wait()
    table = table[table.time.str[:10] == date].copy()
    table['minute'] = minute_of_day(table.time)
    for axis in ('x', 'y'):
        table[axis] = pd.to_numeric(table[axis], errors='coerce')
    return table.sort_values(['operator', 'bus', 'minute'])


def minute_of_day(time_text):
    return time_text.str[11:13].astype(int) * 60 + time_text.str[14:16].astype(int)


def bus_days(table, date):
    """Minutes in service and kilometres of every bus. Positions are in metres on the Dutch national grid."""
    before = table.groupby(['operator', 'bus'])[['minute', 'x', 'y']].shift()
    gap = table.minute - before.minute
    km = np.hypot(table.x - before.x, table.y - before.y) / 1000
    measured = gap.between(1, 5) & (km / (gap / 60)).lt(120) & table.x.gt(1000) & before.x.gt(1000)
    table = table.assign(minutes=np.where(gap.le(5), gap, 1.0), km=km.where(measured, 0.0))
    table['minutes_before_noon'] = table.minutes.where(table.minute < NOON, 0.0)
    sums = table.groupby(['operator', 'bus'])[['minutes', 'km', 'minutes_before_noon']].sum().round(2)
    return sums.reset_index().assign(date=date, read_until_minute=int(table.minute.max()))


def read_day(files, date):
    """The first copy of the day that is complete enough."""
    for path in by_mirror(files):
        url = SITE + path
        header = subprocess.run(['curl', '-sSI', '--max-time', '30', url], capture_output=True, text=True).stdout
        size = int(re.search(r'(?i)content-length: (\d+)', header)[1])
        if date not in FULL_DAYS:
            size = int(size * TO_PAST_NOON)
        table = bus_days(positions(pieces(url, size), date), date)
        if len(table) > BUSES_ON_A_GOOD_DAY and table.read_until_minute.max() >= PAST_NOON:
            return table
    return None


def second_parser(date='2023-04-02', size=48_000_000):
    """Reads whole messages instead of single fields. Does it find the same buses and minutes in the same bytes?"""
    path = by_mirror(archive_index()[date])[0]
    packed = b''.join(pieces(SITE + path, size))
    text = lzma.LZMADecompressor().decompress(packed)
    kinds = b'ARRIVAL|DEPARTURE|ONSTOP|ONROUTE|OFFROUTE|ONPATH|INIT|END|DELAY|CANCEL|CUT'
    message = re.compile(rb'<(?:\w+:)?(' + kinds + rb')>(.*?)</(?:\w+:)?\1>', re.S)
    wanted = [b'dataownercode', b'vehiclenumber', b'timestamp']
    fields = [re.compile(rb'<(?:\w+:)?' + name + rb'>\s*([^<\s]*)') for name in wanted]
    seen = set()
    for match in message.finditer(text):
        operator, bus, at = (field.search(match[2]) for field in fields)
        if bus and at and bus[1]:
            seen.add((operator[1].decode(), bus[1].decode(), at[1][:16].decode()))

    other = pd.DataFrame(sorted(seen), columns=['operator', 'bus', 'time'])
    other = other[other.time.str[:10] == date]
    other['minute'] = minute_of_day(other.time)
    other = other.sort_values(['operator', 'bus', 'minute'])
    gap = other.groupby(['operator', 'bus']).minute.diff()
    other = other.assign(minutes=np.where(gap.le(5), gap, 1.0)).groupby(['operator', 'bus']).minutes.sum()
    first = bus_days(positions([packed], date), date).set_index(['operator', 'bus']).minutes
    both = pd.concat([first, other], axis=1, keys=['first', 'second']).fillna(0)
    print(f'{date}, {len(text) / 1e9:.1f} GB of messages: {len(first)} and {len(other)} buses')
    print(f'minutes in service: {first.sum():.0f} and {other.sum():.0f}')
    print(f'buses that differ: {((both["first"] - both["second"]).abs() > 0.01).sum()}')


def main(dates):
    index = archive_index()
    if not dates:
        last = datetime.date.fromisoformat(max(index))
        steps = range(0, (last - FIRST_DAY).days + 1, STEP)
        dates = [str(FIRST_DAY + datetime.timedelta(days)) for days in steps]
        dates = [date for date in dates if date >= '2021' and date in index]
    for date in dates:
        if fresh('dutch_bus_days', f'{date}.csv.gz').exists():
            continue
        table = read_day(index[date], date)
        if table is None:
            print(f'{date}: no complete copy')
        else:
            store_table(table, 'dutch_bus_days', f'{date}.csv.gz')


if __name__ == '__main__':
    if sys.argv[1:] == ['check']:
        second_parser()
    else:
        main(sys.argv[1:])
