"""Does California's minimum mileage make underused state vehicles run more, or leave the fleet?

Each department has a yearly minimum for each class of vehicle, the same since August 2017 at the latest; 125 days of use
also pass. The state's forms of 2017 and 2019 ask a department to justify vehicles that fail before it may buy more. The
text archived in January 2025 is stricter: such a vehicle must be moved or disposed of unless a reason is accepted, and
one that reaches three-quarters of the minimum has a year's grace. If the rule made vehicles run more, those just below a
line would run more in the next edition of the register than those just above it, which are otherwise alike. The test
compares the two sides of either line, the minimum and three-quarters of it, with a straight line on each side (regression
discontinuity). Days of use are not in the register, so this is the effect of the lines in miles as the rule is applied,
not that of a strict minimum. The last pair of editions, 2024 and 2025, is the only one under the stricter text.

Every edition is paired with the next usable one: those of 2019 and 2021 repeat earlier miles. The editions of 2016-2018
record no departures, so whether a vehicle was kept is read from 2018 on.

Reads   data/derived/state_vehicles_2016_2025.csv.gz (stage 01)
Writes  results/minimum_mileage_rule.json
Paper   Section 3; Supplementary Note 4; Supplementary Fig. 4; Supplementary Table 34
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from estimation import jump_at_cut_off
from state_fleet import in_ordinary_use, load_state_fleet
from storage import save

NEXT_EDITION = ((2016, 2017), (2017, 2018), (2018, 2020), (2020, 2022), (2022, 2023), (2023, 2024), (2024, 2025))
TWO_YEARS_LATER = ((2016, 2018), (2018, 2020), (2020, 2022), (2022, 2024), (2023, 2025))
DEPARTURES_SINCE = 2018
LINES = {'at_the_minimum': 1.0, 'at_three_quarters': 0.75}
WINDOW, NARROWER = 0.25, 0.15  # of the minimum on either side; at 0.25 neither window holds the other line
STRICTER_SINCE = 2024  # the edition reviewed under the text of January 2025
WITHOUT_MEANING = (
    0.5,
    *(round(1.3 + 0.05 * i, 2) for i in range(15)),
)  # shares of the minimum at which nothing happens
MAX_MILES = 80_000


def pairs(fleet, years):
    """Vehicles of one edition with what became of them in the next."""
    result = []
    for first, second in years:
        now = in_ordinary_use(fleet[fleet.year == first])
        now = now[now.miles.notna() & now.minimum.gt(0)]
        later = fleet[fleet.year == second][['agency', 'vehicle', 'miles', 'disposed']]
        filed = later[~later.disposed].groupby('agency').miles.apply(lambda miles: miles.notna().mean())
        now = now[now.agency.map(filed) > 0.5]  # an agency that filed no mileage in the second edition says nothing
        later = later.rename(columns={'miles': 'next_miles', 'disposed': 'next_disposed'})
        result.append(now.merge(later, on=['agency', 'vehicle'], how='left'))
    d = pd.concat(result, ignore_index=True)
    d['share'] = d.miles / d.minimum
    d['kept'] = d.next_disposed.eq(False).astype(float)
    d['id'] = d.agency + '|' + d.vehicle
    return d


def next_miles(d):
    """Vehicles kept, with the log of their next yearly mileage over the minimum."""
    k = d[d.kept.eq(1) & d.next_miles.notna() & (d.next_miles <= MAX_MILES)]
    return k, np.log(k.next_miles.clip(lower=1) / k.minimum)


def as_change(x):
    """A jump in logs as a relative change."""
    return {**x, **{key: np.exp(x[key]) - 1 for key in ('jump', 'low', 'high')}}


def test(d, line, window=WINDOW):
    """Vehicles just below a line against those just above it: miles in the later edition, and still in the fleet."""
    kept, log_miles = next_miles(d)
    since = d[d.year >= DEPARTURES_SINCE]
    result = {'miles_next': as_change(jump_at_cut_off(log_miles, kept.share - line, window, kept.id))}
    if len(since):
        result['kept'] = jump_at_cut_off(since.kept, since.share - line, window, since.id)
    return result


def both_lines(d, window=WINDOW):
    return {name: test(d, line, window) for name, line in LINES.items()}


def under_the_stricter_text(d):
    """The last pair at three-quarters of the minimum: other windows, and miles themselves instead of their logs."""
    kept, log_miles = next_miles(d)
    distance = kept.share - LINES['at_three_quarters']
    levels = jump_at_cut_off(kept.next_miles / kept.minimum, distance, WINDOW, kept.id)
    meaningless = lines_without_meaning(d)
    return {
        'windows': {
            f'{window:.0%}': as_change(jump_at_cut_off(log_miles, distance, window, kept.id))
            for window in (0.1, 0.15, 0.2, 0.25, 0.3, 0.4)
        },
        'share_of_the_minimum': levels,
        'largest_t_at_lines_without_meaning': meaningless['largest_t'],
    }


def lines_without_meaning(d):
    """The same test where nothing happens. The t values should scatter with a standard deviation of about one."""
    found = {line: test(d, line)['miles_next'] for line in WITHOUT_MEANING}
    t = [np.log(1 + x['jump']) / x['se'] for x in found.values()]
    return {
        'lines': len(t),
        'standard_deviation_of_t': np.std(t, ddof=1),
        'mean_of_t': np.mean(t),
        'largest_t': np.max(np.abs(t)),
        'changes': {str(line): x['jump'] for line, x in found.items()},
    }


def crowding(fleet, line, window=WINDOW, width=0.01):
    """Do vehicles crowd just above a line? Numbers in narrow bins, just below against just above."""
    fleet = fleet[(fleet.minimum * line) % 500 != 0]  # filed figures heap on round numbers
    distance = fleet.miles / fleet.minimum - line
    edges = np.arange(-round(window / width), round(window / width) + 1) * width
    number, _ = np.histogram(distance, edges)
    middle = (edges[:-1] + edges[1:]) / 2
    below, weight = (middle < 0).astype(float), (1 - np.abs(middle) / window) * np.maximum(number, 1)
    columns = np.column_stack([below, np.ones_like(middle), middle, below * middle])
    weighted = columns * weight[:, None]
    bread = np.linalg.inv(weighted.T @ columns)
    log_number = np.log(np.maximum(number, 1))
    b = bread @ (weighted.T @ log_number)
    scores = weighted * (log_number - columns @ b)[:, None]
    se = np.sqrt((bread @ (scores.T @ scores) @ bread)[0, 0])
    return as_change({'jump': b[0], 'low': b[0] - 1.96 * se, 'high': b[0] + 1.96 * se, 'vehicle_years': number.sum()})


def what_becomes_of_them(d):
    """Cars, SUVs and pickups below and above their minimum, by drive."""
    d = d[d['class'].isin(['car', 'suv', 'pickup'])]
    result = {}
    for drive in ('electric', 'combustion'):
        x = d[d.drive == drive]
        below, above = x[x.share < 1], x[x.share >= 1]
        again = below[below.kept.eq(1) & below.next_miles.notna()]
        result[drive] = {
            'vehicle_years': len(x),
            'below_the_minimum': len(below) / len(x),
            'kept_if_below': below.kept.mean(),
            'kept_if_above': above.kept.mean(),
            'below_again_if_kept': (again.next_miles < again.minimum).mean(),
        }
    return result


def below_by_year(fleet):
    d = in_ordinary_use(fleet)
    d = d[d['class'].isin(['car', 'suv', 'pickup']) & d.miles.notna() & d.minimum.gt(0)]
    d = d[d.drive.isin(['electric', 'combustion', 'hybrid', 'plug-in hybrid'])]
    below = (d.miles < d.minimum).groupby([d.drive, d.year])
    return {
        drive: {
            str(year): {'share': below.mean()[drive, year], 'vehicles': int(below.size()[drive, year])}
            for year in sorted(d.year.unique())
        }
        for drive in ('electric', 'combustion', 'hybrid', 'plug-in hybrid')
    }


def fall_from_2023_to_2024(fleet):
    """Electric vehicles below their minimum at the department of transportation and elsewhere, and its new cars."""
    d = in_ordinary_use(fleet)
    d = d[d.drive.eq('electric') & d['class'].isin(['car', 'suv', 'pickup']) & d.miles.notna() & d.minimum.gt(0)]
    transportation = d.agency.str.startswith('transportation')

    def shares(q):
        return {str(y): (x.miles < x.minimum).mean() for y, x in q[q.year.isin([2023, 2024, 2025])].groupby('year')}

    new = d[transportation & d['class'].eq('car') & d.delivered.eq(2022)]
    return {
        'department_of_transportation': shares(d[transportation]),
        'elsewhere': shares(d[~transportation]),
        'its_cars_delivered_in_2022': {
            str(y): {'cars': len(x), 'miles': x.miles.mean()} for y, x in new.groupby('year')
        },
    }


def for_the_figure(d, width=0.05, reach=(0.25, 1.75)):
    """Averages in bins of miles over the minimum, and the lines fitted on either side of both cut-offs."""
    edges = np.round(np.arange(reach[0], reach[1] + width / 2, width), 3)
    kept, log_miles = next_miles(d)
    since = d[d.year >= DEPARTURES_SINCE]

    def mean(values, share):
        place = np.digitize(share, edges) - 1
        inside = (place >= 0) & (place < len(edges) - 1)
        total = np.bincount(place[inside], np.asarray(values, float)[inside], len(edges) - 1)
        return total / np.bincount(place[inside], minlength=len(edges) - 1)

    def fitted(outcome, sample, line, as_written=lambda y: y):
        x = jump_at_cut_off(outcome, sample.share - line, WINDOW, sample.id)
        below, above = x['just_above'] + x['jump'], x['just_above']
        left = [below - WINDOW * x['slope_below'], below]
        right = [above, above + WINDOW * x['slope_above']]
        return [as_written(np.array(left)), as_written(np.array(right))]

    return {
        'share_of_the_minimum': np.round((edges[:-1] + edges[1:]) / 2, 3),
        'miles_next': np.exp(mean(log_miles, kept.share)),
        'kept': mean(since.kept, since.share),
        'window': WINDOW,
        'lines': {
            name: {
                'miles_next': fitted(log_miles, kept, line, np.exp),
                'kept': fitted(since.kept, since, line),
            }
            for name, line in LINES.items()
        },
    }


def main():
    fleet = load_state_fleet()
    d = pairs(fleet, NEXT_EDITION)
    in_use = in_ordinary_use(fleet)
    in_use = in_use[in_use.miles.notna() & in_use.minimum.gt(0)]
    save(
        'minimum_mileage_rule',
        {
            'minimums_for_cars': sorted(fleet[fleet['class'] == 'car'].minimum.dropna().unique()),
            'next_edition': both_lines(d),
            'next_edition_narrower_window': both_lines(d, NARROWER),
            'two_years_later': both_lines(pairs(fleet, TWO_YEARS_LATER)),
            'before_the_stricter_text': both_lines(d[d.year < STRICTER_SINCE]),
            'under_the_stricter_text': under_the_stricter_text(d[d.year == STRICTER_SINCE]),
            'by_pair': {f'{a}-{b}': both_lines(d[d.year == a]) for a, b in NEXT_EDITION},
            'electric_only': both_lines(d[d.drive == 'electric']),
            'lines_without_meaning': lines_without_meaning(d),
            'crowding': {name: crowding(in_use, line) for name, line in LINES.items()},
            'what_becomes_of_them': what_becomes_of_them(d[d.year >= DEPARTURES_SINCE]),
            'below_the_minimum_by_year': below_by_year(fleet),
            'fall_from_2023_to_2024': fall_from_2023_to_2024(fleet),
            'figure': for_the_figure(d),
        },
    )


if __name__ == '__main__':
    main()
