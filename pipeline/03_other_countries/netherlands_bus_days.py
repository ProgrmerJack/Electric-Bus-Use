"""How often and how long are electric buses in service in the Netherlands?

Reads   data/extracts/dutch_bus_days/ (from the messages Dutch buses send) and data/coded/dutch_fleets.csv
Writes  results/netherlands_bus_days.json
Paper   Section 2.4; Fig. 3a; Supplementary Note 2; Supplementary Table 12

Uses the six days read from morning to night. In Rotterdam electric buses are set against hybrids of the same maker.
"""

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from dutch_buses import FULL_DAYS, IN_SERVICE, load_bus_days
from storage import save

SEED = 1


def totals_per_bus(days):
    """Days observed, days in service, minutes on such days, and km, one row per bus."""
    days = days.assign(minutes_in_service=days.minutes.where(days.minutes >= IN_SERVICE, 0.0))
    buses = days.groupby(['operator', 'number'])
    totals = buses.agg(
        days=('in_service', 'size'),
        service=('in_service', 'sum'),
        minutes=('minutes_in_service', 'sum'),
        km=('km', 'sum'),
    )
    return totals.to_numpy(float)


def use(totals):
    """Share of days in service, hours on such days, km an hour, and km a day per bus owned."""
    days, service, minutes, km = totals.sum(axis=0)
    hours = minutes / 60
    return np.array([service / days, hours / service, km / hours, km / days])


NAMES = ('days_in_service', 'hours_on_such_days', 'km_an_hour', 'km_a_day_per_bus')


def summary(days, draws=500):
    """Use of a group of buses, with intervals from resampling buses."""
    totals = totals_per_bus(days)
    rng = np.random.default_rng(SEED)
    n = len(totals)
    resampled = np.array([use(totals[rng.integers(0, n, n)]) for _ in range(draws)])
    low, high = np.percentile(resampled, [2.5, 97.5], axis=0)
    values = zip(use(totals), low, high)
    return {'buses': n, **{k: {'value': v, 'low': a, 'high': b} for k, (v, a, b) in zip(NAMES, values)}}


def interval_with_days_resampled(days, draws=1000):
    """Interval of the share of days in service when the few sampled days are resampled as well as the buses."""
    table = days.assign(bus=days.operator + days.number.astype(str)).pivot_table(
        index='bus', columns='date', values='in_service', aggfunc='max'
    )
    observed = table.notna().to_numpy(float)
    service = table.fillna(0).to_numpy(float)
    rng = np.random.default_rng(SEED)
    n_buses, n_days = table.shape
    shares = []
    for _ in range(draws):
        i, j = rng.integers(0, n_buses, n_buses), rng.integers(0, n_days, n_days)
        shares.append(service[i][:, j].sum() / observed[i][:, j].sum())
    low, high = np.percentile(shares, [2.5, 97.5])
    return {'low': low, 'high': high}


def compare(electric, other, draws=1000):
    """Electric over other buses in each factor, and each factor's share of the gap in distance."""
    a, b = totals_per_bus(electric), totals_per_bus(other)
    use_a, use_b = use(a), use(b)
    rng = np.random.default_rng(SEED)
    resampled = np.array(
        [
            use(a[rng.integers(0, len(a), len(a))]) / use(b[rng.integers(0, len(b), len(b))])
            for _ in range(draws)
        ]
    )  # fmt: skip
    low, high = np.percentile(resampled, [2.5, 97.5], axis=0)
    logs = np.log(use_a / use_b)
    result = {
        'electric_buses': len(a),
        'other_buses': len(b),
        'share_of_gap': dict(zip(('days', 'hours', 'speed'), logs[:3] / logs[3])),
    }
    for i, name in enumerate(NAMES):
        result[name] = {
            'electric': use_a[i],
            'other': use_b[i],
            'ratio': use_a[i] / use_b[i],
            'low': low[i],
            'high': high[i],
        }
    return result


def share_if_gone_blocks_were_idle(days):
    """Share of days in service if electric blocks last seen after June 2024 stood idle since, instead of being sold or moved."""
    electric = days[days.drive == 'battery']
    blocks = electric.groupby('block').agg(last=('date', 'max'), buses=('number', 'nunique'))
    blocks = blocks[blocks['last'] > '2024-06-29']
    missing_days = sum(b.buses * sum(day > b.last for day in FULL_DAYS) for b in blocks.itertuples())
    full = electric[electric.full_day]
    return full.in_service.sum() / (len(full) + missing_days)


def main():
    days, dates = load_bus_days()
    full = days[days.full_day]
    battery, vdl = full.drive.eq('battery'), full.maker.eq('VDL')
    rotterdam = full[full.operator == 'RET']
    save(
        'netherlands_bus_days',
        {
            'sampled_days': len(dates),
            'first_day': dates[0],
            'last_day': dates[-1],
            'full_days': [date for date in dates if date in FULL_DAYS],
            'all_operators': {
                'battery': summary(full[battery]),
                'battery_vdl': summary(full[battery & vdl]),
                'battery_ebusco': summary(full[full.maker.eq('Ebusco')]),
                'hydrogen_van_hool': summary(full[full.maker.eq('Van Hool')]),
                'combustion_and_hybrid_vdl': summary(full[~battery & vdl]),
            },
            'battery_days_in_service_with_days_resampled': interval_with_days_resampled(full[battery]),
            'battery_days_in_service_if_gone_blocks_were_idle': share_if_gone_blocks_were_idle(days),
            'rotterdam': {drive: summary(buses) for drive, buses in rotterdam.groupby('drive')},
            'rotterdam_battery_against_hybrid': compare(
                rotterdam[rotterdam.drive == 'battery'], rotterdam[rotterdam.drive == 'hybrid']
            ),
        },
    )


if __name__ == '__main__':
    main()
