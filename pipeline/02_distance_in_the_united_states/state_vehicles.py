"""How far do electric cars, SUVs and pickups of California's state agencies run, against others of the same agency?

The model is the one used for buses, with one vehicle as the unit: miles in the year, effects for agency by year by
class by use and for years since delivery by year. "Others" are vehicles with an engine: combustion, hybrid and plug-in
hybrid. Patrol cars, ambulances and fire engines are left out, and so is a vehicle's year of delivery.

Reads   data/derived/state_vehicles_2016_2025.csv.gz (stage 01)
Writes  results/state_vehicles.json
Paper   Abstract; section 2.7; Fig. 5a and b; Supplementary Table 24
"""

import pathlib
import sys

import numpy as np
from scipy.stats import t as student_t

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from estimation import fit_ratio, group_id
from state_fleet import SMALL_CARS, WITH_ENGINE, in_ordinary_use, load_state_fleet
from storage import save

MAX_MILES = 80_000  # a year
OLDEST = 8  # years since delivery; hardly any electric vehicle is older
RECENT = 2022
LONG_RANGE = (  # every version sold in the United States is rated above 200 miles a charge (Natural Resources Canada)
    'TESLA MODEL 3',
    'CHEVROLET BOLT',
    'CHEVROLET BOLT EV',
    'CHEVROLET EQUINOX',
    'CHEVROLET SILVERADO',
    'VOLKSWAGEN ID.4',
    'FORD MUSTANG MACH-E',
    'FORD F150',
    'RIVIAN R1S',
    'RIVIAN R1T',
    'HYUNDAI IONIQ 5',
    'TOYOTA BZ4X',
    'AUDI Q4 E-TRON',
)
SAME_USE = ('agency', 'year', 'class', 'use')
FEWEST = 25  # electric vehicle-years for an estimate


def sample():
    fleet = in_ordinary_use(load_state_fleet())
    fleet = fleet[fleet['class'].isin(['car', 'suv', 'pickup']) & fleet.miles.notna() & (fleet.miles <= MAX_MILES)]
    fleet = fleet.assign(buses=1.0, age=(fleet.year - fleet.delivered).clip(lower=1))
    return fleet[fleet.age <= OLDEST]


def compare(fleet, others=WITH_ENGINE, same=SAME_USE, adjust_for_age=True):
    """Miles per electric vehicle over miles per other vehicle in cells that hold both."""
    d = fleet[fleet.drive.isin(['electric', *others])].copy()
    d['is_electric'] = d.drive.eq('electric')
    d['cell'] = group_id(*(d[column] for column in same))
    d = d[d.groupby('cell').is_electric.transform('nunique') > 1]
    electric, other = d[d.is_electric], d[~d.is_electric]
    size = {
        'electric_vehicles': electric.groupby(['agency', 'vehicle']).ngroups,
        'electric_vehicle_years': len(electric),
        'other_vehicle_years': len(other),
        'miles_a_year': {'electric': electric.miles.mean(), 'other': other.miles.mean()},
    }
    if len(electric) < FEWEST:
        return size
    d['age_and_year'] = group_id(d.age, d.year) if adjust_for_age else 0
    estimate = fit_ratio(d, 'is_electric', ['cell', 'age_and_year'])
    if estimate['agencies'] < 2:  # no interval from a single agency
        estimate = {'ratio': estimate['ratio'], 'agencies': estimate['agencies']}
    return {**estimate, **size}


def leaving_out_agencies(fleet):
    """An interval for a ratio that rests on a handful of agencies: leaving out one at a time (jackknife, t distribution)."""
    d = fleet[fleet.drive.isin(['electric', *WITH_ENGINE])].copy()
    d['is_electric'], d['cell'] = d.drive.eq('electric'), group_id(*(d[column] for column in SAME_USE))
    d = d[d.groupby('cell').is_electric.transform('nunique') > 1]
    d['age_and_year'] = group_id(d.age, d.year)

    def log_ratio(q):
        return np.log(fit_ratio(q, 'is_electric', ['cell', 'age_and_year'])['ratio'])

    agencies = d.agency.unique()
    n, whole = len(agencies), log_ratio(d)
    left_out = np.array([log_ratio(d[d.agency != agency]) for agency in agencies])
    width = student_t.ppf(0.975, n - 1) * np.sqrt((n - 1) / n * ((left_out - left_out.mean()) ** 2).sum())
    return {'ratio': np.exp(whole), 'low': np.exp(whole - width), 'high': np.exp(whole + width), 'agencies': n}


def cars_of_one_agency(fleet, agency, year):
    """Where an agency has no other cars of the age of its electric ones: number, mean miles and mean age of both."""
    d = fleet[fleet.agency.str.startswith(agency) & (fleet['class'] == 'car') & (fleet.year == year)]
    d = d[d.drive.isin(['electric', *WITH_ENGINE])]
    return {
        name: {'cars': len(q), 'miles': q.miles.mean(), 'age': q.age.mean()}
        for name, q in (('electric', d[d.drive == 'electric']), ('other', d[d.drive != 'electric']))
    }


def by_agency(fleet, fewest=20):
    """Mean miles by agency and drive, for agencies with enough of both."""
    d = fleet[fleet.drive.isin(['electric', *WITH_ENGINE])]
    means = d.groupby(['agency', d.drive.eq('electric')]).miles.agg(['mean', 'size']).unstack()
    means = means[(means['size'] >= fewest).all(axis=1)]
    return {
        agency: {
            'electric_vehicle_years': int(row['size'][True]),
            'electric': row['mean'][True],
            'other': row['mean'][False],
            'ratio_of_means': row['mean'][True] / row['mean'][False],
        }
        for agency, row in means.iterrows()
    }


def main():
    fleet = sample()
    recent = fleet[fleet.year >= RECENT]
    long_range = recent.drive.ne('electric') | recent.model.isin(LONG_RANGE)
    short_range = recent.drive.ne('electric') | ~recent.model.isin(LONG_RANGE)
    transportation = recent.agency.str.startswith('transportation')
    electric = recent[recent.drive == 'electric']
    save(
        'state_vehicles',
        {
            'all': compare(recent),
            'against_combustion_only': compare(recent, ['combustion']),
            'against_hybrids': compare(recent, ['hybrid']),
            'against_plug_in_hybrids': compare(recent, ['plug-in hybrid']),
            'same_postcode': compare(recent, same=('agency', 'year', 'class', 'postcode')),
            'same_postcode_and_use': compare(recent, same=('agency', 'year', 'class', 'postcode', 'use')),
            'exactly_the_same_age': compare(recent, same=(*SAME_USE, 'age'), adjust_for_age=False),
            'not_adjusted_for_age': compare(recent, adjust_for_age=False),
            'by_class_not_adjusted_for_age': {
                name: compare(recent[recent['class'] == name], adjust_for_age=False)
                for name in ('car', 'suv', 'pickup')
            },
            'cars_of_the_department_of_transportation_2025': cars_of_one_agency(recent, 'transportation', 2025),
            'same_size_of_vehicle': compare(recent, same=('agency', 'year', 'asset', 'use')),
            'small_and_midsize_cars': compare(recent[recent.asset.isin(SMALL_CARS)]),
            'by_class': {name: compare(recent[recent['class'] == name]) for name in ('car', 'suv', 'pickup')},
            'suv_leaving_out_one_agency_at_a_time': leaving_out_agencies(recent[recent['class'] == 'suv']),
            'long_range': compare(recent[long_range]),
            'short_range': compare(recent[short_range]),
            'without_the_department_of_transportation': compare(recent[~transportation]),
            'first_full_year': compare(recent[recent.age == 1]),
            'later_years': compare(recent[recent.age > 1]),
            'all_years_since_2016': compare(fleet),
            'by_year': {year: compare(fleet[fleet.year == year]) for year in sorted(fleet.year.unique())},
            'by_agency': by_agency(recent),
            'models': electric.groupby('model').vehicle.nunique().sort_values(ascending=False).head(12).to_dict(),
            'share_of_vehicles_below_1000_miles': {
                name: (q.miles < 1000).mean()
                for name, q in recent[recent.drive.isin(['electric', 'combustion'])].groupby('drive')
            },
        },
    )


if __name__ == '__main__':
    main()
