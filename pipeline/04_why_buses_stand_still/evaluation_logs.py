"""Why were planned bus-days lost in fleets evaluated by the US national laboratory, and what does it explain?

Adds up the logs of seven electric fleets and of the buses beside them: diesel or gas, in King County hybrids, because
the three diesel buses there ran on one route on weekdays only (National Renewable Energy Laboratory, now National
Laboratory of the Rockies). The share of the gap in monthly miles that lost days
explain is the logarithm of the ratio of days available over the logarithm of the ratio of miles; likewise for
average speed.

Reads   data/coded/evaluation_logs.csv and evaluated_fleets.csv (typed from the reports named there)
Writes  results/evaluation_logs.json
Paper   Section 2.5; Supplementary Table 18
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import CODED
from storage import save


def add_up(logs):
    result = {}
    for kind, x in logs.groupby('kind'):
        days = x.groupby('cause').bus_days.sum()
        planned = days.pop('planned')
        result[kind] = {
            'planned': planned,
            'lost': days.sum(),
            'share_lost': days.sum() / planned,
            'causes': {cause: {'days': n, 'share_of_planned': n / planned} for cause, n in days.items()},
        }
    return result


def shares_of_gap(fleets):
    available_electric = 1 - fleets.lost_days_electric / fleets.planned_days_electric
    available_other = 1 - fleets.lost_days_other / fleets.planned_days_other
    gap = np.log(fleets.monthly_miles_electric / fleets.monthly_miles_other)
    lost_days = np.log(available_electric / available_other) / gap
    speed = np.log(fleets.mph_electric / fleets.mph_other) / gap
    return {
        name: {'lost_days': days, 'speed': None if np.isnan(slower) else slower}
        for name, days, slower in zip(fleets.fleet, lost_days, speed)
    }


def main():
    logs = pd.read_csv(CODED / 'evaluation_logs.csv')
    fleets = pd.read_csv(CODED / 'evaluated_fleets.csv')
    proterra = fleets.fleet.str.contains('Proterra')
    save(
        'evaluation_logs',
        {
            'sources': list(logs.source.unique()),
            'added_up': add_up(logs),
            'share_of_gap_in_miles': shares_of_gap(fleets),
            'proterra_share_of_electric_days': fleets.planned_days_electric[proterra].sum()
            / fleets.planned_days_electric.sum(),
        },
    )


if __name__ == '__main__':
    main()
