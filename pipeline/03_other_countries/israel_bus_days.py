"""Are electric buses in Israel away more, and out for shorter hours, than diesel buses? Six days, every city bus of the country.

Buses built since 2022, when electric buses came in number, are compared with diesel buses of the same operator and build year,
by the rules used for US cities: a bus is in service on a day with 30 minutes or more on trips. The work of a bus is taken apart
into days, hours on such a day and speed, each with the Poisson model of the odometers; intervals are clustered by operator. The
odometers of buses of the same build years check the result (israel_odometers.py). The few electric buses built before 2022 are
measured apart.

Reads   data/extracts/israel_week.csv.gz, israel_week_buses.csv.gz (stage 00, israel_bus_week.py)
Writes  results/israel_bus_days.json
Paper   Abstract; section 2.4; Fig. 4c; Methods, "Israel"; Supplementary Table 13
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import EXTRACTS
from estimation import fit_ratio, group_id
from storage import save

STEP, IN_SERVICE = 10, 30  # minutes between two readings; minutes that make a day in service
SLOTS = 24 * 60 // STEP
WEEKEND = ('Friday', 'Saturday')
CLOCK = range(4, 25)  # hours of the clock shown
EVENING = 19  # hours before and after are also compared apart
A_BREAK = 120  # minutes off the road between two spells of a day
OUTCOMES = {  # link: what is counted, over what
    'days_in_service': ('days', 'working_days'),
    'hours_on_such_days': ('hours', 'days'),
    'km_an_hour': ('km', 'hours'),
    'hours_per_bus': ('hours', 'working_days'),
    'km_per_bus': ('km', 'working_days'),
    'hours_per_bus_until_seven_in_the_evening': ('early_hours', 'working_days'),
    'hours_per_bus_after_that': ('late_hours', 'working_days'),
    'km_per_bus_on_all_days': ('km_on_all_days', 'all_days'),
}


def load_week():
    """Every city bus of the list, and for each day on which it was seen its ten-minute slots."""
    buses = pd.read_csv(EXTRACTS / 'israel_week_buses.csv.gz')
    days = pd.read_csv(EXTRACTS / 'israel_week.csv.gz', dtype={'slots': str})
    slots = np.array([[int(bit) for bit in f'{int(x, 16):0{SLOTS}b}'] for x in days.slots], dtype=np.int8)
    days['minutes'] = slots.sum(axis=1) * STEP
    days['late_minutes'] = slots[:, (EVENING - 3) * 60 // STEP :].sum(axis=1) * STEP
    days['in_service'] = days.minutes >= IN_SERVICE
    days['working_day'] = ~pd.to_datetime(days.date).dt.day_name().isin(WEEKEND)
    return buses, days, slots


def longest_break(slots):
    """Minutes between the first and the last reading of a day in the longest stretch without one."""
    result = []
    for row in slots:
        seen = np.flatnonzero(row)
        result.append((np.diff(seen).max() - 1) * STEP if len(seen) > 1 else 0)
    return np.array(result)


def per_bus(buses, days):
    """Days, hours and kilometres on working days, and whether the bus was out at all."""
    out = days[days.in_service]
    working = out[out.working_day].groupby('bus')
    d = buses.set_index('bus')
    d['days'], d['hours'], d['km'] = working.size(), working.minutes.sum() / 60, working.km.sum()
    d['late_hours'] = working.late_minutes.sum() / 60
    d['out_at_all'], d['km_on_all_days'] = out.groupby('bus').size(), out.groupby('bus').km.sum()
    d = d.fillna({name: 0.0 for name in ('days', 'hours', 'km', 'late_hours', 'out_at_all', 'km_on_all_days')})
    d['early_hours'] = d.hours - d.late_hours
    d['working_days'], d['all_days'] = float(days[days.working_day].date.nunique()), float(days.date.nunique())
    d['is_electric'] = d.drive.eq('electric')
    d['operator_built'], d['cluster_built'] = group_id(d.operator, d.built), group_id(d.cluster, d.built)
    d['size_built'], d['alike'] = group_id(d['size'], d.built), group_id(d.operator, d.built, d['size'])
    return d.reset_index()


def with_both_kinds(d, same='operator_built'):
    return d[d.groupby(same).is_electric.transform('nunique') > 1]


def like_for_like(d, same='operator_built'):
    """Electric over other buses of the same operator (or cluster of lines), build year and size, link by link."""
    d = with_both_kinds(d, same)
    result = {'electric_buses': int(d.is_electric.sum()), 'other_buses': int((~d.is_electric).sum())}
    for link, (outcome, exposure) in OUTCOMES.items():
        x = d[d[exposure] > 0]
        x = with_both_kinds(x.assign(miles=x[outcome], buses=x[exposure], agency=x.operator), same)
        result[link] = fit_ratio(x, 'is_electric', [same, 'size_built'])
    return result


def weights(d):
    """Diesel buses get the mix of operators, build years and sizes of the electric ones."""
    number = d.groupby(['alike', 'is_electric']).size().unstack()
    return np.where(d.is_electric, 1.0, d.alike.map(number[True] / number[False]))


def levels(d, days, slots):
    """Shares and means behind the ratios, diesel buses weighted; the share on the road by the clock; breaks in the day."""
    d = with_both_kinds(d, 'alike')
    d = d.assign(weight=weights(d))
    spells = days.assign(longest_break=longest_break(slots))
    # a few minutes are missing from the archive: a slot counts on the days on which any bus has a message in it
    read = sum(slots[(days.date == date).to_numpy()].any(axis=0) for date in days[days.working_day].date.unique())
    result = {}
    for name, group in (('electric', d[d.is_electric]), ('diesel', d[~d.is_electric])):
        w = group.set_index('bus').weight
        rows = (days.bus.isin(w.index) & days.working_day).to_numpy()
        by_slot = w.loc[days.bus[rows]].to_numpy() @ slots[rows] / (w.sum() * np.maximum(read, 1))
        seen = spells[rows & spells.in_service]
        seen_weight = w.loc[seen.bus].to_numpy()
        result[name] = {
            'buses': len(group),
            'days_in_service': np.average(group.days / group.working_days, weights=group.weight),
            'hours_on_such_days': np.average(seen.minutes, weights=seen_weight) / 60,
            'out_on_none_of_the_days': np.average(group.out_at_all == 0, weights=group.weight),
            'days_with_a_break_of_two_hours': np.average(seen.longest_break >= A_BREAK, weights=seen_weight),
            'on_the_road': by_slot.reshape(-1, 60 // STEP).mean(axis=1)[[hour - 3 for hour in CLOCK]],
        }
    return {'from_hour': list(CLOCK), **result}


def built_earlier(d):
    """The few electric city buses built in 2017-2021 beside all diesel ones of those years, without a model."""
    d = d[d.built.between(2017, 2021) & (d.drive != 'gas')]
    result = {}
    for name, group in (('electric', d[d.is_electric]), ('diesel', d[~d.is_electric])):
        result[name] = {'buses': len(group), 'days_in_service': (group.days / group.working_days).mean()}
    electric = d[d.is_electric]
    idle = electric.groupby('operator').agg(buses=('bus', 'size'), out=('out_at_all', 'sum'))
    largest = idle[idle.out == 0].buses.max()
    result['largest_group_of_one_operator_with_none_out'] = largest
    rest = electric[~electric.operator.isin(idle[(idle.out == 0) & (idle.buses == largest)].index)]
    result['electric_without_that_group'] = (rest.days / rest.working_days).mean()
    return result


def main():
    buses, days, slots = load_week()
    every = per_bus(buses, days)
    d = every[every.built.between(2018, 2025)]
    diesel, recent = d[d.drive != 'gas'], d.built >= 2022
    save(
        'israel_bus_days',
        {
            'days_read': sorted(days.date.unique()),
            'working_days': sorted(days[days.working_day].date.unique()),
            'built_since_2022': like_for_like(diesel[diesel.built >= 2022]),
            'built_since_2022_same_cluster_of_lines': like_for_like(diesel[diesel.built >= 2022], 'cluster_built'),
            'built_since_2022_against_diesel_and_gas': like_for_like(d[recent]),
            'built_since_2018': like_for_like(diesel),
            'electric_buses_built_2022_to_2025': int((recent & d.is_electric).sum()),
            'built_2017_to_2021': built_earlier(every),
            'levels_built_since_2022': levels(diesel[diesel.built >= 2022], days, slots),
        },
    )


if __name__ == '__main__':
    main()
