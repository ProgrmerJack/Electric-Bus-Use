"""Does the ratio of electric to combustion buses change with the age of the bus or the experience of the agency?

Report years 2018-2025, buses one to eight years old, at agencies with both kinds.

Writes  results/age_and_experience.json
Paper   Table 1; Methods, "Distance since purchase"; Supplementary Table 29
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from estimation import fit_ratios, group_id
from fleets import load_panel
from storage import save

EFFECTS = ['agency_year', 'built_year', 'type_year']
AGES = range(1, 9)
YEARS_SINCE_FIRST = {'0-1': (0, 1), '2-3': (2, 3), '4-5': (4, 5), '6+': (6, 7)}


def load_buses():
    panel = load_panel()
    first_electric = panel[panel.electric].groupby('agency').year.min()
    d = panel[~panel.missing & (panel.electric | panel.combustion) & panel.year.between(2018, 2025)].copy()
    d['age'] = d.year - d.built
    d = d[d.age.between(1, 8)]
    d = d[d.groupby(['agency', 'year']).electric.transform('nunique') > 1].copy()
    d['agency_year'] = group_id(d.agency, d.year)
    d['built_year'] = group_id(d.built, d.year)
    d['type_year'] = group_id(d.type, d.year)
    d['experience'] = (d.year - d.agency.map(first_electric)).clip(0, 7)
    return d


def by_age(buses):
    d = buses.copy()
    for age in AGES:
        d[f'electric_{age}'] = d.electric & (d.age == age)
    ratios, _ = fit_ratios(d, [f'electric_{age}' for age in AGES], EFFECTS)
    return {age: ratios[f'electric_{age}'] for age in AGES}


def yearly_change(buses):
    """Factor by which the ratio changes from one report year to the next, buses one to six years old."""
    d = buses[buses.age <= 6].copy()
    d['electric_trend'] = d.electric * (d.year - 2025)
    ratios, _ = fit_ratios(d, ['electric', 'electric_trend'], EFFECTS)
    return ratios['electric_trend']


def by_experience(buses):
    d = buses.copy()
    for name, limits in YEARS_SINCE_FIRST.items():
        d[name] = d.electric & d.experience.between(*limits)
    ratios, _ = fit_ratios(d, list(YEARS_SINCE_FIRST), EFFECTS)
    return ratios


def main():
    buses = load_buses()
    samples = {'all_makers': buses, 'without_proterra': buses[buses.maker != 'Proterra']}
    result = {
        name: {'by_age': by_age(d), 'yearly_change_in_ratio_ages_1_to_6': yearly_change(d)}
        for name, d in samples.items()
    }
    result['by_years_since_first_electric_bus'] = by_experience(buses)
    save('age_and_experience', result)


if __name__ == '__main__':
    main()
