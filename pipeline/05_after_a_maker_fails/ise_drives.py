"""What became of petrol-electric hybrids when ISE, the maker of their drives, went bankrupt in August 2010?

The buses were built by New Flyer and NABI, which stayed in business. Few agencies had them, so the model is
shown beside the mileage of the main fleet, in Long Beach, and an agency-by-agency comparison with other
hybrids.

Writes  results/ise_drives.json
Paper   Section 2.6; Supplementary Note 3; Supplementary Fig. 2; Supplementary Table 33
"""

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from fleets import agencies_alike, change_after_exit, change_by_year, follow_fleets, load_panel, sample_around_exit
from storage import save

ISE = 'ISE drive'
LONG_BEACH = '90023'
BASE, BEFORE, AFTER = 2010, (2007, 2009, 2010), (2011, 2012)
YEARS = [2006, 2007, 2009, 2010, 2011, 2012, 2014, 2015, 2017, 2018, 2019]
BUILT = (1999, 2010)


def model(fleets):
    """As for the makers of buses: agencies with ISE buses only, relative to their other combustion buses."""
    c = fleets[fleets.combustion & fleets.built.between(*BUILT)]
    c = c[c.agency.isin(c[(c.maker == ISE) & (c.year == BASE)].agency)]
    sample = sample_around_exit(fleets, BASE, YEARS, c[c.year == BASE].fleet.unique())
    alike = agencies_alike(sample, sample.maker.eq(ISE), BASE)
    return {
        'each_bus_alike': change_after_exit(sample, ISE, BEFORE, AFTER),
        'each_agency_alike': change_after_exit(alike, ISE, BEFORE, AFTER),
        'each_agency_alike_2007': change_by_year(alike, ISE, BASE)[2007],
    }


def mileage(panel):
    """Miles a year per bus as filed, with the number of buses."""

    def by_year(rows):
        rows = rows[~rows.missing & (rows.year > rows.built) & rows.year.between(2009, 2019)]
        sums = rows.groupby('year')[['miles', 'buses']].sum()
        return {
            year: {'miles_per_bus': row.miles / row.buses, 'buses': int(row.buses)} for year, row in sums.iterrows()
        }

    ise = panel[panel.drive.eq('ISE') & panel.built.between(2004, 2009)]
    others = panel[panel.combustion & panel.drive.ne('ISE') & panel.built.between(1999, 2009)]
    return {
        'all_ise_buses': by_year(ise),
        'long_beach_ise_buses': by_year(ise[ise.agency == LONG_BEACH]),
        'long_beach_other_buses': by_year(others[others.agency == LONG_BEACH]),
    }


def agency_by_agency(panel, fleets):
    """Change in miles per bus over that of conventional buses at the same agency: ISE hybrids and other hybrids."""
    recent = panel[panel.combustion & panel.built.between(2004, 2010) & panel.year.isin([2010, 2011, 2012])]
    # fleets that are mostly hybrid; the label "dual fuel" was used for hybrids in the early editions
    hybrid = recent.drive.eq('ISE') | recent.fuel.isin(['hybrid', 'dual'])
    identity = ['agency', 'maker', 'built']
    share = (
        recent.buses.where(hybrid, 0).groupby([recent[c] for c in identity]).sum()
        / recent.groupby(identity).buses.sum()
    )
    hybrid_fleets = set(share.index[share > 0.8])

    ids = fleets[fleets.combustion & fleets.built.between(*BUILT) & (fleets.year == BASE)].fleet.unique()
    d = sample_around_exit(fleets, BASE, YEARS, ids)
    d = d[d.year.isin([*BEFORE, *AFTER])]
    is_hybrid = np.array([key in hybrid_fleets for key in zip(d.agency, d.maker, d.built)])
    kind = np.select([d.maker.eq(ISE), is_hybrid], ['ise', 'other hybrid'], 'conventional')
    sums = d.groupby(['agency', kind, d.year.isin(AFTER)])[['miles', 'buses']].sum()
    per_bus = (sums.miles / sums.buses).unstack()
    change = (per_bus[True] / per_bus[False]).unstack()

    def describe(name):
        relative = (change[name] / change.conventional).replace(np.inf, np.nan).dropna()
        return {'agencies': len(relative), 'median': relative.median()}

    return {'ise': describe('ise'), 'other_hybrids': describe('other hybrid')}


def main():
    panel = load_panel()
    panel['maker'] = panel.maker.mask(panel.drive.eq('ISE'), ISE)
    fleets = follow_fleets(panel)
    save(
        'ise_drives',
        {'model': model(fleets), 'mileage': mileage(panel), 'agency_by_agency': agency_by_agency(panel, fleets)},
    )


if __name__ == '__main__':
    main()
