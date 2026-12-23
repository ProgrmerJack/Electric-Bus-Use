"""Read and write result files."""

import json

import numpy as np

from paths import RESULTS


def tidy(value):
    """Plain Python numbers, with floats cut to ten significant digits so that a rerun writes the same file."""
    if isinstance(value, dict):
        return {str(k): tidy(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [tidy(v) for v in value]
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        return float(f'{value:.10g}')
    return value


def save(name, content):
    """Write results/<name>.json."""
    path = RESULTS / f'{name}.json'
    path.write_text(json.dumps(tidy(content), indent=1, ensure_ascii=False) + '\n', encoding='utf8')
    print(f'written: results/{path.name}')


def load(name):
    """Read results/<name>.json. Years and other keys come back as text."""
    return json.loads((RESULTS / f'{name}.json').read_text(encoding='utf8'))
