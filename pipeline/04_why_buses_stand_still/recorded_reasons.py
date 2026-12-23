"""Which reasons do agencies record for electric buses that stand idle?

Two sources: the agencies' notes to the federal inventory (those on electric buses were read and coded by hand), and
Miami-Dade County's list of electric buses out of service for 30 days or more on 1 March 2026.

Reads   data/derived/inventory_notes_2021_2025.csv.gz, inventory_totals_2021_2025.csv
        data/coded/agency_notes_on_electric_buses.csv, miami_dade_electric_buses_out_2026-03-01.csv
Writes  results/recorded_reasons.json
Paper   Section 2.6; Supplementary Note 3; Supplementary Fig. 3i; Supplementary Tables 18 and 32
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import CODED, DERIVED
from fleets import load_panel
from storage import save

MISSING_PARTS = 'parts or support missing'
STILL_USED = 'less used, parts'  # buses that ran, but less than planned for want of parts

# Notes on combustion buses were searched for missing parts or support, and every hit was read. Buses found:
# Oklahoma City 1 (parts on back order) from 2022 on; St. Bernard Parish 2, and 1 in 2025 (product line
# discontinued); Baldwin Park 1 in 2022.
COMBUSTION_BUSES_WITHOUT_PARTS = {2021: 0, 2022: 4, 2023: 3, 2024: 3, 2025: 2}

MIAMI_DADE = '40034'
MIAMI_REPORT = {  # the text of the county's report counts 66 idle Proterra buses, its list 62
    'proterra': {'fleet': 69, 'out_of_service': 66},
    'new_flyer': {'fleet': 92, 'in_service': 86},
}


def idle(fleets):
    """Buses owned but not active."""
    return (fleets.buses - fleets.active).clip(lower=0).sum()


def notes_by_edition():
    notes = pd.read_csv(
        DERIVED / 'inventory_notes_2021_2025.csv.gz',
        dtype={'agency': str},
        keep_default_na=False,
        na_values={column: '' for column in ('buses', 'active', 'miles', 'built')},
    )
    totals = pd.read_csv(DERIVED / 'inventory_totals_2021_2025.csv')
    coded = pd.read_csv(CODED / 'agency_notes_on_electric_buses.csv', dtype={'agency': str})
    electric = notes.fuel.eq('Electric Battery')
    combustion = ~notes.fuel.str.contains('Electric|Hydrogen|Other') & notes.fuel.ne('')

    def listed(kind, rows, year):
        owned = totals[(totals.year == year) & totals[kind]].buses.sum()
        rows = rows[rows.year == year]
        return {'buses': owned, 'idle': idle(rows), 'idle_with_a_note': idle(rows[rows.note != ''])}

    result = {}
    for year, without_parts in COMBUSTION_BUSES_WITHOUT_PARTS.items():
        now = coded[coded.year == year]
        out = now[now.reason != STILL_USED]
        result[year] = {
            'electric': {
                **listed('electric', notes[electric], year),
                'described_as_out_of_service': out.idle_buses.sum(),
                'by_reason': out.groupby('reason').idle_buses.sum().to_dict(),
                'agencies_naming_parts_or_support': out[out.reason == MISSING_PARTS].agency.nunique(),
                'used_less_for_want_of_parts': now[now.reason == STILL_USED].idle_buses.sum(),
            },
            'combustion': {**listed('combustion', notes[combustion], year), MISSING_PARTS: without_parts},
        }
    in_2025 = coded[(coded.year == 2025) & (coded.reason != STILL_USED)]
    makers = {reason: x.groupby('maker').idle_buses.sum().to_dict() for reason, x in in_2025.groupby('reason')}
    return {'by_edition': result, 'makers_2025': makers}


def miami_dade():
    listed = pd.read_csv(CODED / 'miami_dade_electric_buses_out_2026-03-01.csv')
    cause = listed.cause.str.lower()
    battery, gearbox = cause.str.contains('batter'), cause.str.contains('gearbox')
    listed['reason'] = np.select(
        [battery & gearbox, battery, gearbox, cause.eq('awaiting warranty repair')],
        ['battery and gearbox', 'battery', 'gearbox', 'warranty repair, part not named'],
        'other part',
    )
    panel = load_panel()
    own = panel[(panel.agency == MIAMI_DADE) & panel.electric & panel.maker.eq('Proterra') & (panel.year >= 2023)]
    sums = own.groupby('year')[['miles', 'buses']].sum()
    return {
        'listed': listed.maker.value_counts().to_dict(),
        'reasons': {maker: x.reason.value_counts().to_dict() for maker, x in listed.groupby('maker')},
        'county_report': MIAMI_REPORT,
        'miles_per_proterra_bus': (sums.miles / sums.buses).to_dict(),
    }


def main():
    save('recorded_reasons', {'agency_notes': notes_by_edition(), 'miami_dade': miami_dade()})


if __name__ == '__main__':
    main()
