"""Did electric buses by Proterra run less after their maker went bankrupt in August 2023?

Miles per Proterra bus in 2024-2025 against 2021-2023, relative to other makers' electric buses at agencies that
held electric buses in 2023. Combustion buses at the same agencies carry the agency's changes over time.

Writes  results/proterra.json
Paper   Section 2.5; Supplementary Note 3; Supplementary Figs. 2 and 3f; Supplementary Table 20
"""

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from estimation import drop_groups_without_miles, fit_ratio, fit_ratios, group_id
from fleets import (
    FAILURE, LOS_ANGELES, agencies_alike, change_after_exit, change_by_year, electric_sample, follow_fleets, load_panel,
)  # fmt: skip
from storage import save
from transit_returns import energy_returns, service_returns

SEED = 20261222
SHUFFLES = 10_000
AGES_SEEN_TWICE = (3, 4, 5, 6)  # ages that at least five agencies' Proterra buses had both before and after


def change(sample, maker='Proterra', before=FAILURE['before'], after=FAILURE['after']):
    return change_after_exit(sample, maker, before, after)


def change_at_given_age(sample, ages=None, unit='fleet'):
    """Wear or date? At a given age, how far did buses run from 2024 on, compared with earlier years?

    Proterra's, other electric and combustion buses each have their own age profile; agency-by-year effects
    carry the calendar. Electric buses can be limited to some ages. `unit` is what is compared with itself: a fleet, or all
    buses of a kind at an agency, which also compares later with earlier build years.
    """
    d = sample[sample.year.between(2019, 2025)].copy()
    if ages:
        d = d[d.combustion | (d.year - d.built).between(*ages)].copy()
    of_proterra = d.maker.eq('Proterra')
    d['kind_at_agency'] = group_id(d.agency, d.electric, of_proterra)
    d['agency_year'] = group_id(d.agency, d.year)
    d['kind_age'] = group_id(d.electric, of_proterra, d.year - d.built)
    d['proterra'] = of_proterra & (d.year >= 2024)
    d['other_electric_makers'] = d.electric & ~of_proterra & (d.year >= 2024)
    effects = [unit, 'agency_year', 'kind_age']
    result, _ = fit_ratios(d, ['proterra', 'other_electric_makers'], effects)
    # the same model, with all electric buses and Proterra's on top: the change of Proterra's against that of the others
    d['every_electric_bus'] = d.electric & (d.year >= 2024)
    against, _ = fit_ratios(d, ['every_electric_bus', 'proterra'], effects)
    return {**result, 'proterra_against_other_makers': against['proterra']}


def ratio_by_age(sample):
    """Distance over that of combustion buses of the same age, agency and year, before and after the failure."""
    d = sample[sample.year.between(2019, 2025)].copy()
    d['age'], d['after'] = d.year - d.built, d.year >= 2024
    d['agency_year'] = group_id(d.agency, d.year)
    of_proterra = d.maker.eq('Proterra')
    kinds = {'proterra': d[of_proterra | d.combustion], 'other_electric_makers': d[~of_proterra]}

    def ratio(buses, age, after):
        x = buses[(buses.age == age) & (buses.after == after)]
        x = x[x.groupby('agency_year').electric.transform('nunique') > 1]
        return fit_ratio(x, 'electric', ['agency_year', 'type'])

    return {
        kind: {age: {'2019-2023': ratio(x, age, False), '2024-2025': ratio(x, age, True)} for age in AGES_SEEN_TWICE}
        for kind, x in kinds.items()
    }


def beyond_the_trend(sample, first=2018):
    """The break in 2024-2025 against a straight line through the relative distance of Proterra's buses up to 2023.

    The years after the failure get a slope of their own. With one slope for all years, the steep fall from 2024 to 2025 would
    pass for an earlier trend and make the break look smaller.
    """
    d = sample[sample.year >= first].copy()
    of_proterra = d.maker.eq('Proterra')
    d['agency_year'] = group_id(d.agency, d.year)
    d['cohort_year'] = group_id(d.electric, d.built, d.year)
    effects = ['fleet', 'agency_year', 'cohort_year']
    d = drop_groups_without_miles(d, effects)
    d['trend'] = of_proterra * (d.year - 2023.0)
    d['after'] = of_proterra & (d.year >= 2024)
    d['slope_after'] = d.after * (d.year - 2024.5)
    ratios, _ = fit_ratios(d, ['after', 'trend', 'slope_after'], effects)
    return {'break': ratios['after'], 'trend_a_year': ratios['trend']}


def agency_level_test(sample):
    """A second way without a model: the change in each agency's electric miles per bus over that of its
    combustion buses.

    Compares agencies whose electric buses are all Proterra's with those that have none, and shuffles the labels.
    """
    d = sample[sample.year.between(2021, 2025)]
    after = d.year.isin(FAILURE['after'])

    def change_per_bus(buses):
        sums = buses.groupby(['agency', after.loc[buses.index]])[['miles', 'buses']].sum()
        per_bus = (sums.miles / sums.buses).unstack()
        return per_bus[True] / per_bus[False]

    electric = d[d.electric]
    proterra_share = electric.maker.eq('Proterra').groupby(electric.agency).mean()
    relative = change_per_bus(electric) / change_per_bus(d[d.combustion])
    relative = relative.replace([np.inf, -np.inf], np.nan).dropna()
    relative = relative[relative.index.isin(proterra_share[proterra_share.isin([0, 1])].index)]
    only_proterra = proterra_share[relative.index].eq(1).to_numpy()
    values = relative.clip(upper=3).to_numpy()  # a few agencies start from almost nothing

    observed = values[only_proterra].mean() - values[~only_proterra].mean()
    n = only_proterra.sum()
    order = np.random.default_rng(SEED).random((SHUFFLES, len(values))).argsort(axis=1)[:, :n]
    sums = values[order].sum(axis=1)
    shuffled = sums / n - (values.sum() - sums) / (len(values) - n)
    as_extreme = (np.abs(shuffled) >= abs(observed) - 1e-12).sum()

    def describe(x):
        return {'agencies': len(x), 'median': np.median(x), 'share_below_half': (x < 0.5).mean()}

    return {
        'only_proterra': describe(values[only_proterra]),
        'only_other_makers': describe(values[~only_proterra]),
        'permutation_p': (1 + as_extreme) / (SHUFFLES + 1),
    }


def los_angeles_record(panel):
    """Is the mileage Los Angeles filed for its Proterra buses in 2025 credible?"""
    agency = panel.agency == LOS_ANGELES
    own = panel[agency & panel.electric & panel.maker.eq('Proterra') & panel.year.between(2022, 2025) & ~panel.missing]
    sums = own.groupby('year')[['miles', 'buses']].sum()
    miles = sums.miles / sums.buses
    local = service_returns(modes=['MB']).loc[(LOS_ANGELES, 2025)]  # local bus, the service these buses run
    energy = energy_returns()
    energy = energy[(energy.agency == LOS_ANGELES) & (energy.year == 2025)]
    return {
        'miles_per_proterra_bus': miles.to_dict(),
        'hours_a_day_needed_in_2025': miles[2025] / 365 / (local.miles / local.hours),
        'kwh_per_mile_2025': energy.electric_kwh.sum() / energy.electric_miles.sum(),
    }


def proterra_buses(panel, sample):
    """Proterra's share of all battery buses, and the use of its buses by build year."""
    battery = panel[panel.electric].groupby(['year', 'maker']).buses.sum().unstack(fill_value=0)
    share = battery.Proterra / battery.sum(axis=1)
    sums = sample[sample.maker.eq('Proterra')].groupby(['built', 'year'])[['miles', 'buses']].sum()
    miles = sums.miles / sums.buses
    return {
        'share_of_battery_buses': share.loc[2019:].to_dict(),
        'miles_per_bus_by_build_year': {built: miles[built].to_dict() for built in miles.index.levels[0]},
    }


def main():
    panel = load_panel()
    fleets = follow_fleets(panel)
    sample = electric_sample(fleets)
    alike = agencies_alike(sample, sample.electric, base=2023)
    no_los_angeles = sample[sample.agency != LOS_ANGELES]
    others = sample[sample.maker != 'Proterra']

    # buses still owned in the year only, so that retired buses leave the sample instead of counting as idle
    still_owned = fleets[
        fleets.fleet.isin(sample.fleet)
        & fleets.year.between(2021, 2025)
        & ~fleets.missing
        & (fleets.year > fleets.built)
    ]
    save(
        'proterra',
        {
            'each_bus_alike': change(sample),
            'each_agency_alike': change(alike),
            'each_agency_alike_by_year': change_by_year(alike, 'Proterra', base=2023),
            'without_los_angeles': change(no_los_angeles),
            'without_byd': change(sample[sample.maker != 'BYD']),
            'built_to_2020': change(sample[sample.built <= 2020]),
            'built_to_2020_without_los_angeles': change(no_los_angeles[no_los_angeles.built <= 2020]),
            'buses_still_owned': change(still_owned),
            'before_the_failure': {
                'each_bus_alike': change(sample, before=(2019, 2020, 2021), after=(2022, 2023)),
                'each_agency_alike': change(alike, before=(2019, 2020, 2021), after=(2022, 2023)),
            },
            'beyond_the_trend': {
                'each_bus_alike': beyond_the_trend(sample),
                'without_los_angeles': beyond_the_trend(no_los_angeles),
                'each_agency_alike': beyond_the_trend(alike),
                'each_agency_alike_from_2020': beyond_the_trend(alike, first=2020),
            },
            'at_given_age': {
                'each_bus_alike': change_at_given_age(sample),
                'without_los_angeles': change_at_given_age(no_los_angeles),
                'each_agency_alike': change_at_given_age(alike),
                'ages_3_to_7': change_at_given_age(alike, ages=(3, 7)),
                'across_build_years': change_at_given_age(alike, unit='kind_at_agency'),
                'across_build_years_ages_3_to_7': change_at_given_age(alike, ages=(3, 7), unit='kind_at_agency'),
            },
            'ratio_by_age': ratio_by_age(alike),
            'same_test_for_makers_still_trading': {m: change(others, maker=m) for m in ('New Flyer', 'BYD', 'Gillig')},
            'agency_level_test': agency_level_test(sample),
            'los_angeles_record': los_angeles_record(panel),
            **proterra_buses(panel, sample),
        },
    )


if __name__ == '__main__':
    main()
