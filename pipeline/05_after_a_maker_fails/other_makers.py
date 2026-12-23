"""Did buses run less when makers of diesel and gas buses closed, were sold or announced their exit?

Five cases: Neoplan USA (2006), Orion (2012), NABI (2013), Nova (2023) and ENC (2024). For each, miles per bus
after the exit over before, relative to other makers' buses at agencies that held both. Then all cases in one
model, and Proterra beside them.

Writes  results/other_makers.json
Paper   Section 2.5; Supplementary Figs. 2 and 3a-e; Supplementary Tables 20 and 21
"""

import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from estimation import drop_groups_without_miles, fit_ratios, group_id
from fleets import (
    FAILURE, agencies_alike, change_after_exit, change_by_year, electric_sample, follow_fleets, load_panel,
    sample_around_exit,
)  # fmt: skip
from storage import save

TRADING = ['Gillig', 'New Flyer', 'MCI', 'ENC', 'Prevost']  # makers in business before and after the first three exits
TRADING_NOW = ['Gillig', 'New Flyer', 'MCI', 'Prevost']

# base: last report year before the exit. The editions of 2008, 2013 and 2016 are missing.
AROUND_2012 = {
    'base': 2012,
    'before': (2010, 2011, 2012),
    'after': (2014, 2015),
    'later': (2017, 2018, 2019),
    'years': [2009, 2010, 2011, 2012, 2014, 2015, 2017, 2018, 2019],
    'built': (2001, 2012),
    'others': [*TRADING, 'Nova', 'Van Hool'],
}
AROUND_2023 = {
    'base': 2023,
    **FAILURE,
    'years': list(range(2018, 2026)),
    'built': (2012, 2023),
    'others': TRADING_NOW,
}
EXITS = {
    'Neoplan USA': {
        'base': 2005,
        'before': (2003, 2004, 2005),
        'after': (2007, 2009),
        'later': (2010, 2011, 2012),
        'years': [2002, 2003, 2004, 2005, 2006, 2007, 2009, 2010, 2011, 2012],
        'built': (1994, 2005),
        'others': [*TRADING, 'Orion', 'NABI', 'Van Hool'],
    },
    'Orion': AROUND_2012,
    'NABI': AROUND_2012,
    'Nova': AROUND_2023,
    'ENC': AROUND_2023,
}
EARLIER = ['Neoplan USA', 'Orion', 'NABI']
SAME_TIME = ['Nova', 'ENC']  # the same years as Proterra


def sample_of(fleets, maker):
    """Combustion buses of the maker and of comparison makers, at agencies that held both in the base year."""
    case = EXITS[maker]
    base = case['base']
    c = fleets[fleets.combustion & fleets.built.between(*case['built']) & fleets.maker.isin([maker, *case['others']])]
    c = c[c.agency.isin(c[(c.maker == maker) & (c.year == base)].agency)]
    sample = sample_around_exit(fleets, base, case['years'], c[c.year == base].fleet.unique())
    at_base = sample[sample.year == base]
    own = at_base.maker.eq(maker).groupby(at_base.agency).mean()
    return sample[sample.agency.isin(own.index[own.between(0, 1, inclusive='neither')])]


def weigh_alike(sample, maker):
    return agencies_alike(sample, sample.maker.eq(maker), EXITS[maker]['base'])


def one_exit(fleets, sample, maker):
    case = EXITS[maker]
    before, after = case['before'], case['after']
    alike = weigh_alike(sample, maker)
    held = sample[sample.maker.eq(maker) & (sample.year == case['base'])]
    result = {
        'buses_held_at_exit': int(held.buses.sum()),
        'each_bus_alike': change_after_exit(sample, maker, before, after),
        'each_agency_alike': change_after_exit(alike, maker, before, after),
        'each_agency_alike_by_year': change_by_year(alike, maker, case['base']),
    }
    if maker in SAME_TIME:
        older = sample[sample.built <= 2021]
        result['built_to_2021_each_agency_alike'] = change_after_exit(weigh_alike(older, maker), maker, before, after)
        return result

    still_owned = fleets[
        fleets.fleet.isin(sample.fleet)
        & fleets.year.isin([*before, *after])
        & ~fleets.missing
        & (fleets.year > fleets.built)
    ]
    recent = sample[sample.built > case['base'] - 7]
    result.update(
        {
            'trends_by_bus_type': change_after_exit(sample, maker, before, after, trends_by='type'),
            'built_in_last_seven_years': change_after_exit(recent, maker, before, after),
            'buses_still_owned': change_after_exit(still_owned, maker, before, after),
            'later_each_bus_alike': change_after_exit(sample, maker, before, case['later']),
            'later_each_agency_alike': change_after_exit(alike, maker, before, case['later']),
        }
    )
    return result


def one_model(samples, terms, period='after'):
    """Several exits in one model: every effect belongs to one exit, and errors are clustered by agency across
    exits.

    `samples`: maker -> sample; `terms`: name of the coefficient -> makers it covers.
    """
    parts = []
    for maker, sample in samples.items():
        case = EXITS.get(maker, FAILURE)
        after = case[period]
        part = sample[sample.year.isin([*case['before'], *after])]
        parts.append(part.assign(exit=maker, changed=part.maker.eq(maker) & part.year.isin(after)))
    d = pd.concat(parts, ignore_index=True)
    d['exit_fleet'] = group_id(d.exit, d.fleet)
    d['exit_agency_year'] = group_id(d.exit, d.agency, d.year)
    d['exit_cohort_year'] = group_id(d.exit, d.electric, d.built, d.year)
    effects = ['exit_fleet', 'exit_agency_year', 'exit_cohort_year']
    d = drop_groups_without_miles(d, effects)
    d = d[d.groupby('exit_fleet').year.transform('nunique') > 1].copy()
    for name, makers in terms.items():
        d[name] = d.changed & d.exit.isin(makers)
    return fit_ratios(d, list(terms), effects)[0]


def main():
    fleets = follow_fleets(load_panel())
    samples = {maker: sample_of(fleets, maker) for maker in EXITS}
    alike = {maker: weigh_alike(sample, maker) for maker, sample in samples.items()}
    electric = electric_sample(fleets)
    alike['Proterra'] = agencies_alike(electric, electric.electric, base=2023)

    def together(makers, of=alike, period='after'):
        return one_model({m: of[m] for m in makers}, {'change': makers}, period)['change']

    def beyond(makers):
        """Proterra's change over the common change of the other makers."""
        everyone = [*makers, 'Proterra']
        terms = {'change': everyone, 'proterra_beyond': ['Proterra']}
        return one_model({m: alike[m] for m in everyone}, terms)['proterra_beyond']

    five = [*EARLIER, *SAME_TIME]
    save(
        'other_makers',
        {
            'by_maker': {maker: one_exit(fleets, sample, maker) for maker, sample in samples.items()},
            'together_each_agency_alike': {
                'all_five': together(five),
                'three_earlier': together(EARLIER),
                'three_earlier_later_years': together(EARLIER, period='later'),
                'nova_and_enc': together(SAME_TIME),
            },
            'together_each_bus_alike': {
                'three_earlier': together(EARLIER, of=samples),
                'nova_and_enc': together(SAME_TIME, of=samples),
            },
            'proterra_beyond': {'the_five': beyond(five), 'nova_and_enc': beyond(SAME_TIME)},
        },
    )


if __name__ == '__main__':
    main()
