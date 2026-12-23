"""Could the fuel that agencies stopped burning confirm the odometers of electric buses? These returns cannot decide.

If an electric bus runs k times as far as another bus of its agency, an agency with a share s of electric buses burns
(1 - s) / (1 - s + k * s) of the fuel per mile of service that it would burn without them. k is estimated from the returns of
2022-2025: a Poisson model of fuel, with the miles of the service return as exposure and effects for agency and year, so that
every agency is compared with itself. Buses arrive in the course of a year, so s is the mean of the shares at its beginning and end;
with the share at the end of the year k is lower. The odometers of the inventory are put into the same model for comparison.

Agencies are left out if their fuel per mile of COMBUSTION buses is implausible or jumps. A limit on fuel per mile of all buses
would shut out agencies whose electric buses do much of the work, and bias k downwards.

Reads   data/raw/us_transit_returns/, data/derived/bus_panel_2002_2025.csv.gz
Writes  results/fuel_not_burned.json
Paper   Supplementary Note 1
"""

import pathlib
import sys

import numpy as np
import pandas as pd
from scipy.stats import t as student_t

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from estimation import poisson
from fleets import load_panel
from storage import save
from transit_returns import fuel_returns, service_returns

YEARS = range(2022, 2026)
LEAST_MILES = 1e6  # of service in every year
PLAUSIBLE = (0.08, 0.5)  # gallons a mile of combustion buses
STEADY = 1.5  # largest over smallest fuel per mile of combustion buses in the four years
CONTROLS = ('gas_share', 'hybrid_share')


def agency_years(panel):
    """Fuel, miles and the make-up of the fleet, by agency and year."""
    p = panel[panel.year.between(min(YEARS) - 1, max(YEARS))]
    kinds = {'electric': p.electric, 'gas': p.fuel.isin(['gas', 'lng']), 'hybrid': p.fuel.isin(['hybrid', 'dual'])}
    fleet = p[['agency', 'year', 'buses']].assign(
        **{name: p.buses.where(which, 0.0) for name, which in kinds.items()},
        miles_filed=p.miles,
        combustion_miles_filed=p.miles.where(~p.electric, 0.0),
    )
    fleet = fleet.groupby(['agency', 'year']).sum()
    shares = pd.DataFrame({f'{name}_share': fleet[name] / fleet.buses for name in kinds})
    before = shares.electric_share.rename(index=lambda year: year + 1, level='year')
    shares['mid_year_share'] = (shares.electric_share + before) / 2
    d = fuel_returns().join(service_returns()[['miles']], how='inner').join(shares, how='inner')
    d = d.join(fleet[['miles_filed', 'combustion_miles_filed']]).reset_index()
    return d[d.year.isin(YEARS) & (d.miles > 0) & (d.combustion_miles > 0) & (d.electric_share < 1)]


def usable(d, least_miles=LEAST_MILES):
    per_mile = d.fuel / d.combustion_miles
    g = d.assign(per_mile=per_mile).groupby('agency')
    of_agency = g.agg(
        years=('year', 'size'), miles=('miles', 'min'), least=('per_mile', 'min'), most=('per_mile', 'max')
    )
    keep = (
        (of_agency.years == len(YEARS))
        & (of_agency.miles >= least_miles)
        & (of_agency.least >= PLAUSIBLE[0])
        & (of_agency.most <= PLAUSIBLE[1])
        & (of_agency.most <= STEADY * of_agency.least)
    )
    d = d[d.agency.isin(of_agency.index[keep])]
    return d[d.groupby('agency').mid_year_share.transform('count') == len(YEARS)]


def relative_use(d, share, burned='fuel', driven='miles', controls=CONTROLS, alike=False):
    """k with its interval, clustered by agency; `alike` gives every agency the same size."""
    size = d.groupby('agency')[driven].transform('mean') if alike else d[driven].mean()
    y, miles, s = d[burned] / size, d[driven] / size, d[share]
    k = 0.5
    for _ in range(100):
        of_all = 1 - s + k * s
        regressors = np.column_stack([-s / of_all, *(d[name] for name in controls)])
        b, se, agencies = poisson(y, miles * (1 - s) / of_all, regressors, [d.agency, d.year], d.agency)
        k += b[0]
        if abs(b[0]) < 1e-8:
            break
    width = student_t.ppf(0.975, agencies - 1) * se[0]
    return {'ratio': k, 'low': k - width, 'high': k + width, 'agencies': agencies}


def fuel_and_odometers(d, share):
    filed = d[d.combustion_miles_filed > 0]
    odometers = {'burned': 'combustion_miles_filed', 'driven': 'miles_filed', 'controls': ()}
    return {
        'fuel': relative_use(d, share),
        'fuel_every_agency_alike': relative_use(d, share, alike=True),
        'odometers': relative_use(filed, share, **odometers),
        'odometers_every_agency_alike': relative_use(filed, share, alike=True, **odometers),
    }


def main():
    everything = agency_years(load_panel())
    d = usable(everything)
    save(
        'fuel_not_burned',
        {
            'share_of_bus_miles': d.miles.sum() / everything.miles.sum(),
            'share_at_mid_year': fuel_and_odometers(d, 'mid_year_share'),
            'share_at_the_end_of_the_year': fuel_and_odometers(d, 'electric_share'),
            'above_5_million_miles': fuel_and_odometers(usable(everything, least_miles=5e6), 'mid_year_share'),
        },
    )


if __name__ == '__main__':
    main()
