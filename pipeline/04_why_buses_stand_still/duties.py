"""Do electric buses work shorter days because they are given shorter duties, or because they do not finish them?

A duty is what one vehicle is meant to do between leaving the depot and coming back. In eight fleets of six cities the duties of
each bus are known (stage 00, us_bus_duties.py). The hours a bus works on a day in service are the hours held by the duties it
begins, times the part that comes of them: hours run, on duties of its own or taken over from others, over hours held. So
the log of the ratio of hours is the sum of two parts. A duty holds what all buses together ran on it that day; as a check,
what the timetable gives it or, in Chicago and Boston, what it holds on most days of the same kind.

Planners may have a reason: the share of duties that buses finish is given for short and for long ones.

Then a calculation, not a test: what if duties were traded? Every electric bus that went out may trade its day for one duty of a
comparison bus that brings it more miles. The duty must lie within the miles and the hours that buses of its series exceed, in
a single outing, on one day in four, or one in twenty; and it counts for the part that electric buses of the fleet run of duties of
that length. A stricter version allows only duties on routes that electric buses of the fleet served on the days read. Depots
and chargers are not in the data.

Reads   data/extracts/us_bus_duties/
Writes  results/duties.json
Paper   Abstract; section 2.4; Fig. 3d; Table 1; Supplementary Table 14
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import DUTIES
from estimation import pooled_shares
from positions import ALL_FLEETS, DRAWS, IN_SERVICE, SEED, city_of, expand, numbers
from storage import save

KNOWN = ('chicago', 'newyork40', 'newyork60', 'boston', 'oakland', 'seattle40', 'seattle60', 'madison')
GROUPS = ('electric', 'combustion')
HELD = {'by_all_buses_that_day': 'duty_minutes', 'by_the_timetable_or_as_usual': 'planned_minutes'}
EXCEEDED = {'one_day_in_four': 0.75, 'one_day_in_twenty': 0.95}
CLOCK = range(4, 25)
LONG = 9 * 60  # minutes: a long duty
LENGTHS = [0, 180, 360, 540, 720, 1800]  # classes of duties, for the part of them that electric buses run
FEWEST = 5  # duties of electric buses, for a share of them


def load_duties(fleet):
    d = pd.read_csv(DUTIES / f'duties_{city_of(fleet)}.csv.gz', dtype={'duty': str, 'route': str})
    return d[d.date >= ALL_FLEETS[fleet]['start']]


# ---- duties given and duties run


def totals(d, buses, held):
    """Per bus, over its days in service: minutes, duties begun, what these hold and what the bus ran of them."""
    d = d[d.bus.isin(buses)]
    began = d.began.eq(1)
    d = pd.DataFrame(
        {
            'bus': d.bus,
            'date': d.date,
            'minutes': d.minutes,
            'begun': began,
            'held': d[held].where(began, 0),
            'finished': began & d.finished.eq(1),
            'trips_held': d.duty_trips.where(began, 0),
            'trips_run': d.trips.where(began, 0),
        }
    )
    days = d.groupby(['bus', 'date']).sum()
    return days[days.minutes >= IN_SERVICE].assign(days=1).groupby('bus').sum()


def measures(t):
    """`t` holds the sums of a group in the order of the columns of totals()."""
    minutes, begun, held, finished, trips_held, trips_run, days = t
    return np.array(
        [minutes / days / 60, held / days / 60, minutes / held, begun / days, held / begun / 60, finished / begun,
         trips_run / trips_held]
    )  # fmt: skip


MEASURES = (
    'hours_on_days_in_service',
    'hours_of_the_duties_given',
    'part_run',
    'duties_begun_a_day',
    'hours_a_duty_holds',
    'duties_finished',
    'trips_run_of_duties_begun',
)


def split(d, fleet, held):
    """Each measure for both groups with its ratio, and the part of the shorter hours that lies in the duties given."""
    a, b = (totals(d, numbers(fleet, group), held).to_numpy(float) for group in GROUPS)
    rng = np.random.default_rng(SEED)
    drawn = np.array(
        [
            measures(a[rng.integers(0, len(a), len(a))].sum(axis=0)) / measures(b[rng.integers(0, len(b), len(b))].sum(axis=0))
            for _ in range(DRAWS)
        ]
    )  # fmt: skip
    ours, theirs = measures(a.sum(axis=0)), measures(b.sum(axis=0))
    low, high = np.percentile(drawn, [2.5, 97.5], axis=0)
    result = {
        name: {'electric': ours[i], 'other': theirs[i], 'ratio': ours[i] / theirs[i], 'low': low[i], 'high': high[i]}
        for i, name in enumerate(MEASURES)
    }
    share = np.log(drawn[:, 1]) / np.log(drawn[:, 0])
    result['part_that_lies_in_the_duties_given'] = {
        'share': np.log(ours[1] / theirs[1]) / np.log(ours[0] / theirs[0]),
        'low': np.percentile(share, 2.5),
        'high': np.percentile(share, 97.5),
    }
    result['electric_buses'], result['other_buses'] = len(a), len(b)
    result['electric_days'], result['other_days'] = int(a[:, -1].sum()), int(b[:, -1].sum())
    return {**result, 'days_read': d.date.nunique()}


def pooled(fleets):
    """All fleets together: the parts of the shorter hours, leaving out one city at a time for the interval."""
    logs = {
        'gap': 'hours_on_days_in_service',
        'duties_given': 'hours_of_the_duties_given',
        'part_run': 'part_run',
        'number_of_duties': 'duties_begun_a_day',
        'length_of_duties': 'hours_a_duty_holds',
    }
    table = pd.DataFrame(
        {
            fleet: {
                **{name: np.log(x[measure]['ratio']) for name, measure in logs.items()},
                'electric_buses': x['electric_buses'],
            }
            for fleet, x in fleets.items()
        }
    ).T
    table['city'] = [city_of(fleet) for fleet in table.index]
    columns = [name for name in logs if name != 'gap']
    return {
        'each_fleet_alike': pooled_shares(table, columns),
        'each_electric_bus_alike': pooled_shares(table, columns, weight='electric_buses'),
        'fleets': len(table),
        'cities': table.city.nunique(),
        'electric_buses': int(table.electric_buses.sum()),
    }


# ---- short and long duties


def finished_by_length(duties):
    """The share of duties begun that are finished, for duties that hold up to nine hours and for longer ones.

    The mean over fleets takes those with at least five long duties of electric buses; interval from resampling buses.
    """
    begun = {fleet: d[d.began.eq(1)].assign(long=lambda x: x.duty_minutes > LONG) for fleet, d in duties.items()}
    result = {name: {'fleets': {}} for name in ('up_to_nine_hours', 'over_nine_hours')}
    per_bus = {name: [] for name in result}
    enough = [fleet for fleet, d in begun.items() if (d.long & d.bus.isin(numbers(fleet, 'electric'))).sum() >= FEWEST]
    for fleet, d in begun.items():
        for name, some in (('up_to_nine_hours', d[~d.long]), ('over_nine_hours', d[d.long])):
            groups = [some[some.bus.isin(numbers(fleet, group))] for group in GROUPS]
            result[name]['fleets'][fleet] = {
                group: {'finished': x.finished.mean() if len(x) else None, 'duties': len(x)}
                for group, x in zip(('electric', 'other'), groups)
            }
            if fleet in enough:
                per_bus[name].append([x.groupby('bus').finished.agg(['sum', 'count']).to_numpy(float) for x in groups])
    rng = np.random.default_rng(SEED)

    def mean_of_fleets(fleets, draw):
        shares = []
        for groups in fleets:
            sums = [x[rng.integers(0, len(x), len(x))].sum(axis=0) if draw else x.sum(axis=0) for x in groups]
            shares.append([finished / begun for finished, begun in sums])
        electric, other = np.mean(shares, axis=0)
        return np.array([electric, other, electric - other])

    for name, fleets in per_bus.items():
        central = mean_of_fleets(fleets, draw=False)
        low, high = np.percentile([mean_of_fleets(fleets, draw=True) for _ in range(DRAWS)], [2.5, 97.5], axis=0)
        result[name]['mean_of_fleets'] = {
            part: {'value': central[i], 'low': low[i], 'high': high[i]}
            for i, part in enumerate(('electric', 'other', 'difference'))
        }
    # New York's 60 ft fleet has hardly more long duties than are asked for
    others = [fleets for fleet, fleets in zip(enough, per_bus['over_nine_hours']) if fleet != 'newyork60']
    electric, other, _ = mean_of_fleets(others, draw=False)
    result['over_nine_hours']['mean_without_newyork60'] = {'electric': electric, 'other': other}
    return {**result, 'fleets_in_the_mean': enough}


# ---- what if duties were traded?


def trade(d, fleet, exceeded, only_routes_served=False):
    """Miles on a day in service over those of the comparison buses, now and after trading."""
    of_electric = d.bus.isin(numbers(fleet, 'electric'))
    days = d.groupby(['bus', 'date'])[['minutes', 'miles']].sum().reset_index()
    days = days[days.minutes >= IN_SERVICE]
    # the longest single outing of each electric bus on each day in service, and what its series exceeds
    outings = (
        d[of_electric].merge(days[['bus', 'date']]).groupby(['bus', 'date'])[['minutes', 'miles']].max().reset_index()
    )
    series = []
    for ends in ALL_FLEETS[fleet]['electric']:
        limit = outings[outings.bus.between(*ends)][['minutes', 'miles']].quantile(exceeded)
        series.append((limit.miles, limit.minutes, days[days.bus.between(*ends)]))
    series.sort(key=lambda x: x[0])  # the series with the shortest range chooses first
    # the part of a duty that electric buses run, by the length of the duty
    begun = d[of_electric & d.began.eq(1) & d.duty_miles.gt(0)]
    part, length = (begun.miles / begun.duty_miles).clip(upper=1), pd.cut(begun.duty_minutes, LENGTHS)
    by_length = part.groupby(length, observed=False).agg(['mean', 'size'])
    run = by_length['mean'].where(by_length['size'] >= FEWEST, part.mean())

    others = days[days.bus.isin(numbers(fleet, 'combustion'))]
    offered = d[d.bus.isin(numbers(fleet, 'combustion')) & d.began.eq(1)]
    dates = offered.date.unique()
    if only_routes_served:
        offered = offered[offered.route.isin(d[of_electric].route)]
    before = after = out = 0
    for date in dates:
        duties = offered[offered.date == date]
        for miles, minutes, buses in series:
            own = np.sort(buses[buses.date == date].miles.to_numpy())
            within = duties[(duties.duty_miles <= miles) & (duties.duty_minutes <= minutes)]
            taken = within.nlargest(len(own), 'duty_miles')
            duties = duties.drop(taken.index)
            likely = taken.duty_miles.to_numpy() * run.reindex(pd.cut(taken.duty_minutes, LENGTHS)).to_numpy(float)
            new = np.zeros(len(own))
            new[: len(likely)] = np.sort(likely)[::-1]
            before, after, out = before + own.sum(), after + np.maximum(own, new).sum(), out + len(own)
    theirs = others[others.date.isin(dates)].miles.mean()
    return {'now': before / out / theirs, 'after': after / out / theirs}


def traded(duties, exceeded, only_routes_served):
    """All fleets, and the part of the shortfall in miles on a day in service that trading would close."""
    fleets = {fleet: trade(d, fleet, exceeded, only_routes_served) for fleet, d in duties.items()}
    table = pd.DataFrame(fleets).T
    table['city'] = [city_of(fleet) for fleet in table.index]
    table['gap'], table['closed'] = 1 - table.now, table.after - table.now
    return {
        'fleets': fleets,
        'mean_of_fleets': {'now': table.now.mean(), 'after': table.after.mean()},
        'part_closed': pooled_shares(table, ['closed'])['closed'],
    }


# ---- on the road by hour of the clock


def on_the_road():
    """The share of the buses in service that day which are on the road, weekdays, from each hour to the next.

    For all fleets together each day in service of an electric bus counts alike, and the comparison buses of a fleet get the
    weight of its electric ones.
    """
    fleets, weights = {}, []
    for fleet in KNOWN:
        hours = pd.read_csv(DUTIES / f'hours_{city_of(fleet)}.csv.gz')
        groups = {group: hours[hours.bus.isin(expand(ALL_FLEETS[fleet][group]))] for group in GROUPS}
        fleets[fleet] = {
            group: [x[str(hour)].sum() / 60 / x.days.sum() for hour in CLOCK] for group, x in groups.items()
        }
        weights.append(groups['electric'].days.sum())
    return {
        'from_hour': list(CLOCK),
        'fleets': fleets,
        'electric_weekdays': dict(zip(KNOWN, weights)),
        'all_fleets': {
            group: np.average([fleets[fleet][group] for fleet in KNOWN], axis=0, weights=weights) for group in GROUPS
        },
    }


def main():
    duties = {fleet: load_duties(fleet) for fleet in KNOWN}
    fleets = {name: {fleet: split(d, fleet, held) for fleet, d in duties.items()} for name, held in HELD.items()}
    save(
        'duties',
        {
            'fleets': fleets['by_all_buses_that_day'],
            'pooled': {name: pooled(x) for name, x in fleets.items()},
            'part_in_the_duties_given_by_the_timetable_or_as_usual': {
                fleet: x['part_that_lies_in_the_duties_given']
                for fleet, x in fleets['by_the_timetable_or_as_usual'].items()
            },
            'finished_by_length': finished_by_length(duties),
            'if_duties_were_traded': {
                name: {
                    'any_duty': traded(duties, quantile, only_routes_served=False),
                    'on_routes_served': traded(duties, quantile, only_routes_served=True),
                }
                for name, quantile in EXCEEDED.items()
            },
            'on_the_road': on_the_road(),
        },
    )


if __name__ == '__main__':
    main()
