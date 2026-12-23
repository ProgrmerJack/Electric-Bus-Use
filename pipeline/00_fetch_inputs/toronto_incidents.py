"""Download Toronto's record of bus delays and keep the incidents of the buses compared in the paper.

Source  City of Toronto Open Data, "TTC bus delay data" (Open Government Licence - Toronto): one workbook a year
        to 2024, one table since 2025
Writes  data/fresh/toronto_bus_incidents_2019_2026.csv.gz: date, bus, group, reason
"""

import io
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from download import get, get_json, store_table

CATALOGUE = 'https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/package_show?id=ttc-bus-delay-data'
YEARS = range(2019, 2025)
GROUPS = {  # fleet numbers
    'new_flyer_electric': (3700, 3724),
    'proterra': (3725, 3749),
    'byd': (3750, 3759),
    'hybrid_2018_19': (3400, 3654),
    'diesel_2018': (3100, 3369),
}


def incidents(sheet):
    """Date, bus and reason, from a sheet whose column names vary from month to month."""
    names = {str(column).strip().lower(): column for column in sheet.columns}

    def column(*starts):
        return next((names[n] for start in starts for n in names if n.startswith(start)), None)

    date, reason, bus = column('report date', 'date'), column('incident', 'code'), column('vehicle')
    if None in (date, reason, bus):
        return None  # a sheet with notes
    return pd.DataFrame(
        {
            'date': pd.to_datetime(sheet[date], errors='coerce'),
            'bus': pd.to_numeric(sheet[bus], errors='coerce'),
            'reason': sheet[reason].astype(str).str.strip(),
        }
    )


def main():
    resources = {r['name'].lower(): r for r in get_json(CATALOGUE)['result']['resources']}
    parts = []
    for name, resource in sorted(resources.items()):
        if any(f'data-{year}' in name for year in YEARS) and resource['format'].upper() == 'XLSX':
            sheets = pd.read_excel(io.BytesIO(get(resource['url'])), sheet_name=None)
            parts += [incidents(sheet) for sheet in sheets.values()]
        elif 'since-2025' in name.replace(' ', '-') and resource['format'].upper() == 'CSV':
            parts.append(incidents(pd.read_csv(io.BytesIO(get(resource['url'])), dtype=str)))
    table = pd.concat([part for part in parts if part is not None])
    table = table[table.date.notna() & table.bus.gt(0)].astype({'bus': int})
    table['group'] = None
    for group, limits in GROUPS.items():
        table.loc[table.bus.between(*limits), 'group'] = group
    table = table[table.group.notna()].sort_values(['date', 'bus', 'reason'])
    table['date'] = table.date.dt.strftime('%Y-%m-%d')
    store_table(table[['date', 'bus', 'group', 'reason']], 'toronto_bus_incidents_2019_2026.csv.gz')


if __name__ == '__main__':
    main()
