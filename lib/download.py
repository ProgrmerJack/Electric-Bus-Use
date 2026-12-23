"""Downloads for stage 00. They go to data/fresh/, so that the inputs behind the paper are never overwritten."""

import gzip
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from paths import FRESH

HEADERS = {'User-Agent': 'python-research'}


def get(url, parameters=None, data=None, headers=None, tries=3, timeout=120):
    """The bytes at a URL; None if the server says that there is no such file."""
    if parameters:
        url = f'{url}?{urllib.parse.urlencode(parameters)}'
    if isinstance(data, dict):
        data = json.dumps(data).encode()
        headers = {'Content-Type': 'application/json', **(headers or {})}
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, data=data, headers={**HEADERS, **(headers or {})})
            with urllib.request.urlopen(request, timeout=timeout) as reply:
                return reply.read()
        except urllib.error.HTTPError as error:
            if error.code in (403, 404):
                return None
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            pass
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f'no answer from {url}')


def get_json(url, **options):
    return json.loads(get(url, **options))


def fresh(*parts):
    """A path below data/fresh/, with its folder made."""
    path = FRESH.joinpath(*parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def store(content, *parts):
    """Write bytes or text to data/fresh/, compressed if the name ends in .gz."""
    path = fresh(*parts)
    content = content.encode() if isinstance(content, str) else content
    path.write_bytes(gzip.compress(content, mtime=0) if path.suffix == '.gz' else content)
    print(f'written: {path.relative_to(FRESH.parent.parent)}')


def store_table(table, *parts):
    path = fresh(*parts)
    table.to_csv(path, index=False, compression={'method': 'gzip', 'mtime': 0})
    print(f'written: {path.relative_to(FRESH.parent.parent)}, {len(table)} rows')
