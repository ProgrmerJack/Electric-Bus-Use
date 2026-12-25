"""How far did electric buses run in 2025, compared with combustion buses, in all agencies and in subgroups?

Buses built in 2016-2022, from the 2025 inventory of data.transportation.gov.

Writes  results/in_2025.json
Paper   Section 2.1; Table 1; Fig. 1b; Supplementary Note 1; Supplementary Table 1
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from estimation import drop_groups_without_miles, fit_ratio
from inventory import TOO_FAR, inventory_2025
from storage import save
from transit_returns import energy_returns

EFFECTS = ['agency', 'built', 'type']
KM_PER_MILE = 1.609344


def load_fleets():
    """Fleets of the 2025 inventory under the rules of the panel (stage 01)."""
    r = inventory_2025()
    r = r[(r.buses > 0) & ~r.reported_by_another_agency].copy()
    # New York lists its articulated buses on rapid routes twice
    twice = r.agency.eq('20008') & r.type.eq('articulated') & (r.buses > r.active) & (r.active > 0)
    r.loc[twice, 'buses'] = r.active[twice]
    r['active'] = r.active.fillna(0)
    r = r[~(r.miles.isna() & (r.active > 0))]  # active buses without mileage: a missing report
    r['miles'] = r.miles.fillna(0)
    r = r[(r.electric | r.combustion) & r.built.between(1990, 2025)]
    return r[r.miles / r.buses <= TOO_FAR]


def ratio(fleets, effects=EFFECTS):
    """Miles per bus owned, electric over combustion."""
    kept = drop_groups_without_miles(fleets, effects)
    both = kept.groupby('agency').electric.nunique() > 1
    return {**fit_ratio(kept, 'electric', effects), 'agencies': int(both.sum())}


def subgroup(fleets, effects=EFFECTS):
    """The same within a subgroup, at agencies that have both kinds of bus in it."""
    fleets = fleets[fleets.groupby('agency').electric.transform('nunique') > 1]
    agencies = fleets.agency.nunique()
    if fleets.electric.sum() < 10 or agencies < 8:
        return {'agencies': agencies, 'note': 'too few'}
    return ratio(fleets, effects)


def main_comparison(recent):
    """All agencies that own both kinds of bus."""
    kinds = recent.groupby('agency')[['electric', 'combustion']].transform('max')
    fleets = recent[kinds.electric & kinds.combustion]
    owners = fleets[fleets.electric].groupby('agency').buses.sum().nlargest(25).index
    without_one = [ratio(fleets[fleets.agency != agency])['ratio'] for agency in owners]

    per_bus = fleets.groupby(['agency', 'electric'])[['miles', 'buses']].sum()
    per_bus = (per_bus.miles / per_bus.buses).unstack()
    by_agency = (per_bus[True] / per_bus[False]).replace([np.inf, -np.inf], np.nan).dropna()
    active = fleets[fleets.active > 0]
    return {
        'all_makers': ratio(fleets),
        'without_proterra': ratio(fleets[fleets.maker.ne('Proterra') | fleets.combustion]),
        'per_active_bus': ratio(active.assign(buses=active.active)),
        'built_2018_2021': ratio(fleets[fleets.built.between(2018, 2021)]),
        'leave_out_each_of_the_25_largest_owners': [min(without_one), max(without_one)],
        'agency_by_agency': {
            'agencies': len(by_agency),
            'median': by_agency.median(),
            'share_below_half': (by_agency < 0.5).mean(),
            'share_at_or_above_one': (by_agency >= 1).mean(),
        },
    }


def subgroups(fleets, recent):
    local_bus = recent.modes.str.contains('MB') & ~recent.modes.str.contains('CB|RB')
    direct, contracted = recent.modes.str.contains('DO'), recent.modes.str.contains('PT')
    any_age = fleets[
        (fleets.electric & fleets.built.between(2016, 2022)) | (fleets.combustion & (fleets.built <= 2022))
    ]

    # average miles a year over the life of the bus instead of the miles of 2025
    life = recent[(recent.active > 0) & (recent.lifetime_miles > 0) & (recent.built <= 2021)]
    life = life.assign(miles=life.lifetime_miles / (2025 - life.built) * life.active, buses=life.active)
    life = life[life.miles / life.buses < TOO_FAR]

    owned = recent[recent.electric].groupby('agency').buses.sum()
    electric_owned = recent.agency.map(owned)
    sizes = {'1-5': (1, 5), '6-15': (6, 15), '16-40': (16, 40), '41+': (41, 9999)}
    funds = {
        'federal formula funds': 'Urbanized Area Formula Program (UA)',
        'other federal funds': 'Other Federal Funds (OF)',
        'non-federal public funds': 'Non-Federal Public Funds (NFPA)',
    }
    region = recent.agency.str.zfill(5).str[0]  # the first digit of the agency number
    makers = ('New Flyer', 'Gillig', 'BYD', 'Proterra')
    return {
        'standard_bus_35_to_45_ft': subgroup(recent[recent.type.eq('bus') & recent.length.between(35, 45)]),
        'local_bus_service_only': subgroup(recent[local_bus]),
        'against_diesel_only': subgroup(recent[recent.electric | recent.fuel.eq('diesel')]),
        'against_combustion_buses_of_any_age': subgroup(any_age, ['agency', 'type']),
        'lifetime_average_instead_of_2025': subgroup(life),
        'by_maker': {m: subgroup(recent[recent.combustion | recent.maker.eq(m)]) for m in makers},
        'run_by_the_agency': subgroup(recent[direct & ~contracted]),
        'run_by_a_contractor': subgroup(recent[contracted & ~direct]),
        'by_source_of_funds': {
            name: subgroup(recent[recent.combustion | recent.funds.eq(label)]) for name, label in funds.items()
        },
        'by_electric_buses_owned': {
            name: subgroup(recent[electric_owned.between(*limits)]) for name, limits in sizes.items()
        },
        'by_build_year': {
            year: subgroup(recent[recent.built == year], ['agency', 'type']) for year in range(2016, 2023)
        },
        'by_federal_region': {r: subgroup(recent[region == r]) for r in sorted(region.unique())},
    }


def on_european_basis(fleets):
    """Mean yearly distance per bus of each fuel, as European road statistics give it."""

    def km(x):
        return x.miles.sum() / x.buses.sum() * KM_PER_MILE

    result = {}
    for name, built in (('0_to_4_years', (2021, 2025)), ('5_to_9_years', (2016, 2020))):
        x = fleets[fleets.built.between(*built)]
        electric, diesel = km(x[x.electric]), km(x[x.fuel.eq('diesel')])
        result[name] = {'electric_km': electric, 'diesel_km': diesel, 'ratio': electric / diesel}
    return result


def checks(fleets, recent):
    """Is the reported use of buses credible, and are the comparison buses ordinary?"""
    active = recent[recent.active > 0]
    rarely_used = active.miles / active.active < 5000

    def share_rarely_used(which):
        return active.active[which & rarely_used].sum() / active.active[which].sum()

    owns_electric = recent.agency.isin(recent[recent.electric].agency)
    combustion = recent[recent.combustion].groupby(owns_electric)[['miles', 'buses']].sum()
    combustion = combustion.miles / combustion.buses

    # electric miles per agency: the inventory against the separately filed energy return
    inventory = fleets[fleets.electric & fleets.reporter.eq('Full Reporter')].groupby('agency').miles.sum()
    energy = energy_returns()
    energy = energy[energy.year == 2025].groupby('agency').electric_miles.sum()
    both = pd.concat([inventory, energy], axis=1, keys=['inventory', 'energy']).dropna()
    both = both[(both > 0).all(axis=1)]
    return {
        'listed_active_but_under_5000_miles_a_year': {
            'proterra': share_rarely_used(active.electric & active.maker.eq('Proterra')),
            'combustion': share_rarely_used(active.combustion),
        },
        'combustion_miles_per_bus': {
            'agencies_with_electric_buses': combustion[True],
            'agencies_without': combustion[False],
        },
        'inventory_against_energy_return': {
            'agencies': len(both),
            'share_within_10pct': (both.inventory / both.energy).between(0.9, 1.1).mean(),
        },
    }


def main():
    fleets = load_fleets()
    recent = fleets[fleets.built.between(2016, 2022)]
    save(
        'in_2025',
        {
            **main_comparison(recent),
            **subgroups(fleets, recent),
            'on_european_basis': on_european_basis(fleets),
            'checks': checks(fleets, recent),
        },
    )


if __name__ == '__main__':
    main()
