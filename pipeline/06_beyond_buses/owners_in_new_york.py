"""How far do electric cars run in private, ride-hail and government hands? New York State.

Miles between the first and the last inspection of each car or SUV, with the days between them as exposure. One model for
all owners gives the ratio of electric to other vehicles for each kind of owner, with effects for body type by build year
(governments and other owners apart) and for body type by owner by region. Police models are left out.

Owners differ in the cars they buy: most private electric cars are Teslas, hardly any public ones are. So the ratio is
also given for Teslas and for other makes, and public owners are compared with private ones on the same models.

The state and local governments are one group, because the marks that tell them apart are not reliable (see stage 00).

Reads   data/extracts/new_york_vehicles.csv.gz (stage 00, new_york_inspections.py)
Writes  results/owners_in_new_york.json
Paper   Abstract; section 2.7; Fig. 5c; Supplementary Note 4; Supplementary Tables 25 and 26
"""

import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import EXTRACTS
from estimation import fit_ratio, fit_ratios, group_id
from storage import save

OWNERS = ('private', 'ride-hail', 'government')
MODELS = {'Bolt EV': 'Chevrolet Bolt EV', 'Leaf': 'Nissan Leaf', 'Mustang Mach-E': 'Ford Mustang Mach-E'}
FEWEST = 20  # cars of a model for an average


def cars(police=False):
    v = pd.read_csv(EXTRACTS / 'new_york_vehicles.csv.gz', keep_default_na=False)
    v = v if police else v[~v.police]
    v = v.assign(mark=v.owner, owner=v.owner.where(~v.owner.str.contains('government'), 'government'))
    v['is_electric'], v['tesla'] = v.drive.eq('electric'), v.make.eq('Tesla')
    v['buses'], v['agency'] = v.days / 365.25, v.station  # the names the model expects: exposure and cluster
    v['side'] = v.owner.where(v.owner.eq('government'), 'other owners')
    v['body_built'] = group_id(v.body, v.built, v.side)
    v['body_owner'] = group_id(v.body, v.owner)
    v['body_owner_region'] = group_id(v.body, v.owner, v.region)
    v['body_owner_station'] = group_id(v.body, v.owner, v.station)
    return v


def at_random(v):
    """Vehicles at the stations drawn at random and the marked government vehicles, without the extra electric cars."""
    return v[v['sample'].isin(['stations', 'government'])]


def ratios(sample, groups, place='body_owner_region'):
    """Miles per electric over miles per other vehicle for groups of electric cars, given as name: owner and make."""
    sample = sample.copy()
    for name, (owner, make) in groups.items():
        chosen = sample.is_electric & sample.owner.eq(owner)
        sample[name] = chosen if make is None else chosen & sample.tesla.eq(make == 'Tesla')
    result, stations = fit_ratios(sample, list(groups), ['body_built', place])
    return {**result, 'stations': stations}


def government_against(sample, owner):
    """The ratio of governments over that of another owner."""
    sample = sample.assign(
        government=sample.is_electric & sample.owner.eq('government'),
        third=sample.is_electric & ~sample.owner.isin(['government', owner]),
    )
    result, _ = fit_ratios(sample, ['is_electric', 'government', 'third'], ['body_built', 'body_owner_region'])
    return result['government']


def as_in_massachusetts(owner, police=True, body=False):
    """The crude comparison that the census of Massachusetts allows: no body type, no make, patrol cars among the others.

    Effects for region and for age class by year. Leaving out police models and adding body types shows what they do.
    """
    v = at_random(cars(police=police))
    v = v[v.owner.eq(owner) & v.drive.isin(['electric', 'combustion'])].copy()
    age = pd.cut(v.since - v.built, [-9, 0, 1, 5, 10, 99], labels=['new', '1', '2-5', '5-10', '10+']).astype(str)
    kind = v.body if body else v.owner  # one owner only, so the same for all
    v['place'], v['age_and_year'] = group_id(v.region, kind), group_id(age, v.since, kind)
    return fit_ratio(v, 'is_electric', ['place', 'age_and_year'])


def level(q):
    return {'vehicles': len(q), 'miles_a_year': q.miles.sum() / q.days.sum() * 365.25}


def main():
    v = cars()
    sample = at_random(v)
    by_owner = {owner: (owner, None) for owner in OWNERS}
    by_make = {
        'private Teslas': ('private', 'Tesla'),
        'private cars of other makes': ('private', 'other'),
        'ride-hail': ('ride-hail', None),
        'government': ('government', None),
    }
    same_station = sample[sample.groupby('body_owner_station').is_electric.transform('nunique') > 1]
    electric = sample[sample.is_electric]
    public = electric[electric.owner == 'government']
    common = public.groupby(['make', 'model']).size().sort_values(ascending=False).head(4)
    of_common_models = pd.Series([key in common.index for key in zip(sample.make, sample.model)], sample.index)
    # every electric car of a model, not only those at the sampled stations
    every = v[v.is_electric & (v['sample'].eq('electric cars') | v.owner.eq('government'))]
    save(
        'owners_in_new_york',
        {
            'electric_over_other': ratios(sample, by_owner),
            'by_make': ratios(sample, by_make),
            'without_regions': ratios(sample, by_owner, 'body_owner'),
            'same_station': ratios(same_station, by_owner, 'body_owner_station'),
            'with_police_models': ratios(at_random(cars(police=True)), by_owner),
            'as_in_massachusetts': {
                'government': as_in_massachusetts('government'),
                'government_without_police_models': as_in_massachusetts('government', police=False),
                'government_without_police_models_by_body_type': as_in_massachusetts(
                    'government', police=False, body=True
                ),
                'private': as_in_massachusetts('private'),
            },
            'share_of_teslas': electric.groupby('owner').tesla.mean().to_dict(),
            'most_common_models_of_governments': {' '.join(key): int(n) for key, n in common.items()},
            'government_over_private': {
                'all': government_against(sample, 'private'),
                'without_teslas': government_against(sample[~sample.tesla], 'private'),
                'most_common_models_of_governments': government_against(
                    sample[~sample.is_electric | of_common_models], 'private'
                ),
            },
            'government_over_ride_hail': government_against(sample, 'ride-hail'),
            'vehicles': {
                owner: {
                    'electric': level(q[q.is_electric]),
                    'other': level(q[~q.is_electric]),
                    'share_hybrid_of_others': q[~q.is_electric].drive.eq('hybrid').mean(),
                }
                for owner, q in sample.groupby('owner')
            },
            'same_model': {
                name: {
                    owner: level(every[every.model.eq(model) & every.owner.eq(owner)])
                    for owner in OWNERS
                    if (every.model.eq(model) & every.owner.eq(owner)).sum() >= FEWEST
                }
                for model, name in MODELS.items()
            },
        },
    )


if __name__ == '__main__':
    main()
