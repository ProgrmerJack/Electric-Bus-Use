"""Fleets of the US panel: loading, following them over time, and the comparisons that several scripts share.

Columns used throughout: buses (owned, the exposure of every model), active, miles (run in the report year), missing
(active buses but no mileage filed), electric (battery-electric) and combustion.
"""

import numpy as np
import pandas as pd

from estimation import drop_groups_without_miles, fit_ratio, fit_ratios, group_id
from inventory import COMBUSTION
from paths import DERIVED

LOS_ANGELES = '90147'  # its record for Proterra buses in 2025 is implausible (see Methods)
FAILURE = {'before': (2021, 2022, 2023), 'after': (2024, 2025)}  # report years around Proterra's bankruptcy


def load_panel():
    """The panel of stage 01, with a number for each fleet: agency, maker, fuel, build year and bus type."""
    panel = pd.read_csv(DERIVED / 'bus_panel_2002_2025.csv.gz', dtype={'agency': str})
    panel['fleet'] = group_id(panel.agency, panel.maker, panel.fuel, panel.built, panel.type)
    panel['electric'] = panel.fuel.eq('battery')
    panel['combustion'] = panel.fuel.isin(COMBUSTION)
    return panel


def follow_fleets(panel):
    """Fleets that can be followed from edition to edition: agency, maker, battery-electric or not, build year.

    Labels of fuel and bus type changed between editions (that of 2014 turned "dual fuel" into "hybrid diesel"),
    so they cannot identify a fleet. The bus type given here is the one with most bus-years.
    """
    identity = ['agency', 'maker', 'electric', 'built']
    panel = panel[panel.electric | panel.combustion]
    types = panel.groupby([*identity, 'type']).buses.sum().reset_index().sort_values([*identity, 'buses', 'type'])
    main_type = types.groupby(identity).type.last().reset_index()
    fleets = panel.groupby([*identity, 'year']).agg(
        buses=('buses', 'sum'), active=('active', 'sum'), miles=('miles', 'sum'), missing=('missing', 'any')
    )
    fleets = fleets.reset_index().merge(main_type, on=identity)
    fleets['combustion'] = ~fleets.electric
    fleets['fleet'] = group_id(fleets.agency, fleets.maker, fleets.electric, fleets.built)
    return fleets


# ---- one edition, or several pooled: a technology against another at the same agency


def same_agency_ratio(panel, technology, reference):
    """Miles per bus of `technology` over `reference` (lists of fuels), at equal agency, build year, type and edition."""
    d = panel[panel.fuel.isin(technology) | panel.fuel.isin(reference)].copy()
    d['of_technology'] = d.fuel.isin(technology)
    d = d[d.groupby(['agency', 'year']).of_technology.transform('nunique') > 1]
    ours = d[d.of_technology]
    if ours.buses.sum() < 50 or ours.agency.nunique() < 5:
        return None  # too few to compare
    d['agency_year'] = group_id(d.agency, d.year)
    d['built_year'] = group_id(d.built, d.year)
    d['type_year'] = group_id(d.type, d.year)
    return fit_ratio(d, 'of_technology', ['agency_year', 'built_year', 'type_year'])


def fleet_sizes(panel):
    """Electric and combustion buses owned by each agency in each year, and the electric share."""
    kept = panel[panel.electric | panel.combustion]
    sizes = kept.groupby(['agency', 'year', 'electric']).buses.sum().unstack(fill_value=0)
    sizes = sizes.rename(columns={True: 'electric', False: 'combustion'})
    sizes.columns.name = None
    sizes['share'] = sizes.electric / (sizes.electric + sizes.combustion)
    return sizes


def look_up(table, agency, year):
    """Values of a table indexed by agency and year, in the order of the two columns given."""
    return table.reindex(pd.MultiIndex.from_arrays([agency, year])).to_numpy()


def with_expected_miles(electric, combustion):
    """Miles each electric fleet would have run at the national average of combustion buses of its build year
    and type.

    The comparison for agencies that have no combustion buses of their own.
    """
    average = combustion.groupby(['built', 'type', 'year'])[['miles', 'buses']].sum()
    average = (average.miles / average.buses).rename('average')
    fleets = electric.join(average, on=['built', 'type', 'year']).dropna(subset=['average'])
    return fleets.assign(expected=fleets.average * fleets.buses)


# ---- since purchase


def since_purchase(fleets, built=(2017, 2022), last=2025):
    """Buses bought and miles run in each year after the year of manufacture.

    Build years are relabelled between editions (Chicago's 23 Proterra buses are filed as built in 2020, 2021
    and 2022), so buses bought are counted over all these build years of one agency, maker and technology
    together: the largest number owned up to each year. Buses no longer owned stay in the count and run nothing.
    """
    bought = fleets[fleets.built.between(*built)]
    info = bought.drop_duplicates('fleet').set_index('fleet')[['agency', 'maker', 'built', 'type', 'electric']]
    years = range(built[0] + 1, last + 1)
    grid = pd.MultiIndex.from_product([info.index, years], names=['fleet', 'year']).to_frame(index=False)
    filed = bought[['fleet', 'year', 'buses', 'miles', 'missing']].rename(columns={'buses': 'owned'})
    g = grid.join(info, on='fleet').merge(filed, on=['fleet', 'year'], how='left')
    g = g[g.year > g.built]

    # an agency absent from an edition has not lost its buses: those years are left out
    editions_of_agency = set(zip(fleets.agency, fleets.year))
    g = g[[pair in editions_of_agency for pair in zip(g.agency, g.year)]].copy()
    g['missing'] = g.missing.fillna(False).astype(bool)
    g['owned'] = g.owned.fillna(0.0)
    g['miles'] = g.miles.fillna(0.0)

    g['group'] = group_id(g.agency, g.maker, g.electric)
    owned_by_group = g.groupby(['group', 'year']).owned.sum().sort_index()
    most_so_far = owned_by_group.groupby(level=0).cummax()
    at = pd.MultiIndex.from_arrays([g.group, g.year])
    g['group_owns'] = owned_by_group.reindex(at).to_numpy()
    g['group_bought'] = most_so_far.reindex(at).to_numpy()
    g = g[g.group_bought > 0].sort_values(['fleet', 'year'])

    # spread the group over its build years as they were last filed
    share = g.owned.where(g.group_owns > 0) / g.group_owns.where(g.group_owns > 0)
    g['buses'] = share.groupby(g.fleet).ffill().fillna(0.0) * g.group_bought
    return g[(g.buses > 0) & ~g.missing].copy()


def number_bought(g):
    """Buses bought in a table of since_purchase()."""
    return int(round(g.groupby(['group', 'year']).buses.sum().groupby(level=0).max().sum()))


def sum_since_purchase(g):
    """One row per fleet with bus-years and miles since purchase, at agencies that bought both kinds of bus."""
    fleets = (
        g.groupby(['fleet', 'agency', 'maker', 'built', 'type', 'electric'])[['miles', 'buses']].sum().reset_index()
    )
    return fleets[fleets.groupby('agency').electric.transform('nunique') > 1]


def ratio_since_purchase(g):
    """Miles per bus bought and year, electric over combustion: same agency, build year and bus type."""
    effects = ['agency', 'built', 'type']
    fleets = drop_groups_without_miles(sum_since_purchase(g), effects)
    kinds = {'electric': fleets[fleets.electric], 'combustion': fleets[~fleets.electric]}
    return {
        **fit_ratio(fleets, 'electric', effects),
        'miles_per_bus_bought_and_year': {k: x.miles.sum() / x.buses.sum() for k, x in kinds.items()},
        'buses_bought': {k: number_bought(g[g.fleet.isin(x.fleet)]) for k, x in kinds.items()},
    }


# ---- before and after a maker leaves the market


def sample_around_exit(fleets, base, years, ids):
    """The fleets `ids` over `years`, so that a bus retired after `base` counts as a bus that runs nothing.

    Up to the year `base`, buses are those owned in the year; after it, at least those owned in `base`.
    """
    fleets = fleets[fleets.fleet.isin(ids)]
    owned_at_base = fleets[fleets.year == base].set_index('fleet').buses
    info = fleets.drop_duplicates('fleet').set_index('fleet')
    info = info[['agency', 'maker', 'built', 'type', 'electric', 'combustion']]
    grid = pd.MultiIndex.from_product([owned_at_base.index, years], names=['fleet', 'year']).to_frame(index=False)
    s = grid.join(info, on='fleet').merge(
        fleets[['fleet', 'year', 'buses', 'miles', 'missing']], on=['fleet', 'year'], how='left'
    )
    editions_of_agency = set(zip(fleets.agency, fleets.year))
    agency_reports = np.array([pair in editions_of_agency for pair in zip(s.agency, s.year)])
    not_filed = s.buses.isna()
    after = s.year > base
    s = s[(~not_filed | (after & agency_reports)) & (s.year > s.built)].copy()
    s = s[~s.missing.fillna(False).astype(bool)]
    at_least = np.maximum(s.buses.fillna(0), s.fleet.map(owned_at_base))
    s['buses'] = np.where(s.year > base, at_least, s.buses)
    s['miles'] = s.miles.fillna(0.0)
    return s


def electric_sample(fleets, built=(2014, 2021), base=2023, years=range(2018, 2026)):
    """All buses built in 2014-2021 at agencies that held electric ones in 2023: the sample for Proterra's failure."""
    candidates = fleets[fleets.built.between(*built)]
    holders = candidates[candidates.electric & (candidates.year == base)].agency.unique()
    candidates = candidates[candidates.agency.isin(holders)]
    ids = candidates[candidates.year == base].fleet.unique()
    return sample_around_exit(fleets, base, list(years), ids)


def agencies_alike(sample, followed, base):
    """Weights that give every agency the same say: one over the number of `followed` buses it held in `base`."""
    held = sample[followed & (sample.year == base)].groupby('agency').buses.sum()
    s = sample[sample.agency.isin(held.index)].copy()
    weight = 1 / s.agency.map(held)
    s['buses'] *= weight
    s['miles'] *= weight
    return s


def _exit_effects(d, trends_by):
    d['agency_year'] = group_id(d.agency, d.year)
    d['cohort_year'] = group_id(d[trends_by], d.built, d.year)
    return ['fleet', 'agency_year', 'cohort_year']


def change_after_exit(sample, maker, before, after, trends_by='electric'):
    """Miles per bus after over before for the buses of `maker`, relative to other makers' buses.

    Effects for fleet, for agency by year, and for build year by year (separately for electric buses or, with
    trends_by='type', for each bus type).
    """
    d = sample[sample.year.isin([*before, *after])].copy()
    d['of_maker'] = d.maker.eq(maker)
    d['change'] = d.of_maker & d.year.isin(after)
    effects = _exit_effects(d, trends_by)
    d = drop_groups_without_miles(d, effects)
    d = d[d.groupby('fleet').year.transform('nunique') > 1]
    return fit_ratio(d, 'change', effects)


def change_by_year(sample, maker, base):
    """The same for each year, relative to the year `base`."""
    d = sample.copy()
    effects = _exit_effects(d, 'electric')
    d = drop_groups_without_miles(d, effects)
    years = [int(year) for year in sorted(d.year.unique()) if year != base]
    for year in years:
        d[f'in_{year}'] = d.maker.eq(maker) & (d.year == year)
    ratios, _ = fit_ratios(d, [f'in_{year}' for year in years], effects)
    return {year: ratios[f'in_{year}'] for year in years}
