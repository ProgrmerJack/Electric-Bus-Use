"""How far do private electric cars run? Every light vehicle registered in Massachusetts.

Miles a day per electric over miles a day per other car (cars, sport utility vehicles and pickups), for each use on its
own: the model used for buses, with the number of cars as exposure and effects for municipality and for age class by
year. Errors are clustered by municipality.

Only the ratio of private cars is used in the text. The census gives neither make nor body type, and patrol cars are among
the others. For public cars that matters: the same crude comparison gives 0.53 for New York's government cars, where a
like-for-like one gives 0.88, but it hardly changes the ratio of private cars (owners_in_new_york.py). The other uses are
given in the supplement; those of public cars, many of which are registered in Boston, with an interval from leaving out
one municipality at a time.

The edition of October 2026 is not used: it mostly repeats that of 2025. In the census of single public cars 93-94% of the
values since April 2026 were already there a quarter before, against 47-81% earlier.

Reads   data/extracts/massachusetts_cars.csv.gz (stage 00, massachusetts_cars.py)
Writes  results/owners_in_massachusetts.json
Paper   Section 2.7; Fig. 5c; Supplementary Table 26
"""

import pathlib
import sys

import numpy as np
import pandas as pd
from scipy.stats import t as student_t

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import EXTRACTS
from estimation import fit_ratio, group_id
from storage import save

USES = ('private', 'commercial', 'municipal', 'state')
PUBLIC = ('municipal', 'state')
RECENT, REPEATED = 2023, 2026  # first year of the ratio; first edition that repeats the one before
FEWEST = 10  # municipalities with both kinds of car, for an estimate
OTHERS = {
    'all_others': ['combustion', 'hybrid', 'plug-in hybrid'],
    'combustion': ['combustion'],
    'plug_in_hybrids': ['plug-in hybrid'],
    'hybrids': ['hybrid'],
}


def load_cars():
    d = pd.read_csv(EXTRACTS / 'massachusetts_cars.csv.gz')
    d['miles'], d['buses'], d['agency'] = d.miles_a_day * 365.25, d.vehicles.astype(float), d.municipality
    d['is_electric'] = d.drive.eq('electric')
    return d[d.year < REPEATED]


def sample(d, others, use):
    d = d[d.drive.isin(['electric', *others]) & d.use.eq(use)]
    return d.assign(place=group_id(d.municipality), age_and_year=group_id(d.age, d.year))


def places_with_both(x):
    kinds = x.groupby('municipality').is_electric.nunique()
    return kinds.index[kinds > 1]


def by_use(d, others):
    result = {}
    for use in USES:
        x = sample(d, others, use)
        places = len(places_with_both(x))
        result[use] = {
            **(fit_ratio(x, 'is_electric', ['place', 'age_and_year']) if places >= FEWEST else {}),
            'municipalities_with_both': places,
            'electric_car_years': int(x[x.is_electric].vehicles.sum()),
            'other_car_years': int(x[~x.is_electric].vehicles.sum()),
        }
    return result


def leaving_out_places(d, others, use):
    """The ratio without one municipality at a time, for those with both kinds of car, and the interval that follows."""
    x = sample(d, others, use)
    places = places_with_both(x)

    def log_ratio(q):
        return np.log(fit_ratio(q, 'is_electric', ['place', 'age_and_year'])['ratio'])

    whole = log_ratio(x)
    left_out = np.array([log_ratio(x[x.municipality != place]) for place in places])
    n = len(places)
    width = student_t.ppf(0.975, n - 1) * np.sqrt((n - 1) / n * ((left_out - left_out.mean()) ** 2).sum())
    return {'places': n, 'ratio': np.exp(whole), 'low': np.exp(whole - width), 'high': np.exp(whole + width)}


def main():
    d = load_cars()
    recent = d[d.year >= RECENT]
    electric = recent[recent.is_electric].groupby(['use', 'municipality']).vehicles.sum()
    kinds = recent.groupby(['use', 'drive'])[['miles', 'vehicles']].sum()
    save(
        'owners_in_massachusetts',
        {
            'against': {name: by_use(recent, others) for name, others in OTHERS.items()},
            'two_to_five_years_old': by_use(recent[recent.age == '2-5'], OTHERS['all_others']),
            'by_year': {int(year): by_use(x, OTHERS['all_others']) for year, x in d.groupby('year')},
            'leaving_out_one_municipality_at_a_time': {
                name: {use: leaving_out_places(recent, OTHERS[name], use) for use in PUBLIC}
                for name in ('all_others', 'plug_in_hybrids')
            },
            'miles_a_year': {use: (kinds.loc[use].miles / kinds.loc[use].vehicles).to_dict() for use in USES},
            'share_of_electric_cars_in_boston': {use: electric[use]['BOSTON'] / electric[use].sum() for use in PUBLIC},
        },
    )


if __name__ == '__main__':
    main()
