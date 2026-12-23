"""Keep the buses of Denmark's motor register that are licensed for scheduled service, with their last odometer reading.

Source  Danish Motor Vehicle Agency, statistical extract of the register ("Statistikudtræk"), renewed every
        week. The agency publishes the address and the common log-in of the server at motorst.dk for anyone to
        use. One zipped XML file of about 165 GB. It is read as a stream: parts are fetched side by side,
        unpacked in order, and only vehicles of the type "Stor personbil" (bus) with a licence for scheduled
        service are kept, without their number in the register: others of that type belong to private persons.
        The paper uses the file of 20 December 2026.
Writes  data/fresh/denmark_buses.csv.gz

    python danish_register.py FILE.zip [PARTS]     (PARTS: stop after so many parts of 24 MB, to try it out)
"""

import collections
import concurrent.futures
import csv
import gzip
import itertools
import pathlib
import re
import struct
import subprocess
import sys
import time
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from download import fresh

SERVER = 'ftp://dmr-ftp-user:dmrpassword@5.44.137.84/ESStatistikListeModtag/'  # as published at motorst.dk
PART = 24_000_000  # bytes
CHUNK = 2_000_000
IS_BUS = b'<ns:KoeretoejArtNummer>2<'
RECORD, RECORD_END = b'<ns:Statistik>', b'</ns:Statistik>'
ROUTE_LICENCES = ('Kun godkendt til rutekørsel', 'Rutekørsel')  # for scheduled service only, and also for other use
FIELDS = {
    'use': 'KoeretoejAnvendelseNavn',
    'first_registered': 'KoeretoejOplysningFoersteRegistreringDato',
    'status': 'KoeretoejRegistreringStatus',
    'status_date': 'KoeretoejRegistreringStatusDato',
    'total_weight': 'KoeretoejOplysningTotalVaegt',
    'own_weight': 'KoeretoejOplysningEgenVaegt',
    'passengers': 'KoeretoejOplysningPassagerAntal',
    'standing': 'KoeretoejOplysningStaapladserAntal',
    'length': 'KoeretoejOplysningLaengde',
    'make': 'KoeretoejMaerkeTypeNavn',
    'model': 'KoeretoejModelTypeNavn',
    'variant': 'KoeretoejVariantTypeNavn',
    'body': 'KarrosseriTypeNavn',
    'fuel': 'DrivkraftTypeNavn',
    'odometer': 'KoeretoejMotorKilometerstand',  # thousand km
    'inspected': 'SynResultatSynsDato',
}
PATTERNS = [re.compile(rb'<ns:' + tag.encode() + rb'>([^<]*)<') for tag in FIELDS.values()]


def fetch_part(url, first, last):
    for attempt in range(6):
        command = ['curl', '-sS', '--connect-timeout', '20', '--max-time', '300', '-r', f'{first}-{last}', url]
        reply = subprocess.run(command, capture_output=True)
        if len(reply.stdout) == last - first + 1:
            return reply.stdout
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f'part from byte {first}: {reply.stderr[:200]}')


def parts_in_order(url, size, limit=None):
    """The file in parts, four fetched side by side, given back in order."""
    starts = itertools.islice(range(0, size, PART), limit)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        waiting = collections.deque()
        for start in starts:
            waiting.append(pool.submit(fetch_part, url, start, min(start + PART, size) - 1))
            if len(waiting) == 6:
                yield waiting.popleft().result()
        while waiting:
            yield waiting.popleft().result()


def unpack(parts):
    """The text of the one file in the zip archive, in pieces that end with a complete record."""
    inflate = zlib.decompressobj(-15)
    rest, first = b'', True
    for part in parts:
        if first:  # skip the header of the archive
            name_length, extra_length = struct.unpack('<HH', part[26:30])
            part = part[30 + name_length + extra_length :]
            first = False
        for i in range(0, len(part), CHUNK):
            text = rest + inflate.decompress(part[i : i + CHUNK])
            cut = text.rfind(RECORD_END)
            if cut < 0:
                rest = text
                continue
            cut += len(RECORD_END)
            yield text[:cut]
            rest = text[cut:]
            if inflate.eof:
                return


def buses_in(text):
    """The FIELDS of every bus in a piece of text."""
    at = text.find(IS_BUS)
    while at >= 0:
        start, end = text.rfind(RECORD, 0, at), text.find(RECORD_END, at)
        record = text[start:end]
        found = (pattern.search(record) for pattern in PATTERNS)
        yield [match[1].decode('utf8', 'replace') if match else '' for match in found]
        at = text.find(IS_BUS, end)


def main():
    url = SERVER + sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
    header = subprocess.run(['curl', '-sSI', url], capture_output=True, text=True).stdout
    size = int(re.search(r'Content-Length: (\d+)', header)[1])
    kept = 0
    with gzip.open(fresh('denmark_buses.csv.gz'), 'wt', newline='', encoding='utf8') as file:
        table = csv.writer(file)
        table.writerow(FIELDS)
        for text in unpack(parts_in_order(url, size, limit)):
            for bus in buses_in(text):
                if bus[0] in ROUTE_LICENCES:
                    table.writerow(bus)
                    kept += 1
    print(f'written: data/fresh/denmark_buses.csv.gz, {kept} buses')


if __name__ == '__main__':
    main()
