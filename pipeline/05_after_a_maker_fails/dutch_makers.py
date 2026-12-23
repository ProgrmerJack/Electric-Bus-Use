"""Did Dutch buses keep running when their maker stopped delivering parts (Ebusco) or went bankrupt (Van Hool)?

Being in service by noon, after against before, relative to VDL's electric buses at the same operators. Every
sampled day was read to noon, so all days count alike.

Reads   data/extracts/dutch_bus_days/ and data/coded/dutch_fleets.csv
Writes  results/dutch_makers.json
Paper   Section 2.5; Supplementary Note 3; Supplementary Figs. 2 and 3h; Supplementary Table 22
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from dutch_buses import load_bus_days
from estimation import fit_single_buses
from storage import save

# blocks of bus numbers: the maker's own and VDL's electric buses at the same operator
GRONINGEN_DRENTHE = ['QBUZZ 7001-7032', 'QBUZZ 7050-7061', 'QBUZZ 7301-7360', 'QBUZZ 7201-7230']
CONNEXXION_VDL = ['CXX 9751-9799', 'CXX 9490-9499', 'CXX 9700-9750']  # beside its Ebusco 2.2 buses

EBUSCO_PERIODS = {  # before until, after from, last day used
    'main': ('2023-06-30', '2024-01-01', '2030-01-01'),
    '2024 only': ('2023-06-30', '2024-01-01', '2024-12-31'),
    'August 2024 to July 2025': ('2023-06-30', '2024-08-01', '2025-07-31'),
    'from October 2024, before to June 2024': ('2024-06-30', '2024-10-01', '2030-01-01'),
    'from 2025': ('2023-06-30', '2025-01-01', '2030-01-01'),
}
VAN_HOOL_PERIOD = ('2024-03-31', '2024-04-01', '2030-01-01')
REFERENCE_YEAR = '2023'


def with_effects(days):
    days = days.assign(bus=days.operator + days.number.astype(str), operator_day=days.operator + days.date)
    return days.astype({'out_by_noon': float})


def after_against_before(days, maker, period):
    """Poisson models with effects for bus and for operator by day; errors clustered by bus."""
    before, after, end = period
    d = with_effects(days[((days.date <= before) | (days.date >= after)) & (days.date <= end)])
    d['change'] = (d.maker.eq(maker) & (d.date >= after)).astype(int)
    own = d.maker.eq(maker)
    return {
        'out_by_noon': fit_single_buses(d, 'out_by_noon ~ change | bus + operator_day', 'bus')['change'],
        'minutes_before_noon': fit_single_buses(d, 'minutes_before_noon ~ change | bus + operator_day', 'bus')[
            'change'
        ],
        'buses': d[own].bus.nunique(),
        'vdl_buses_compared': d[~own].bus.nunique(),
        'days_before': d[d.date <= before].date.nunique(),
        'days_after': d[d.date >= after].date.nunique(),
    }


def year_by_year(days, maker):
    """The same with one coefficient a year, 2023 = 1."""
    d = with_effects(days)
    d['year'] = d.date.str[:4]
    d = d[d.year.isin(d[d.maker == maker].year.unique())].copy()
    years = [year for year in sorted(d.year.unique()) if year != REFERENCE_YEAR]
    for year in years:
        d[f'in_{year}'] = (d.maker.eq(maker) & d.year.eq(year)).astype(int)
    terms = ' + '.join(f'in_{year}' for year in years)
    ratios = fit_single_buses(d, f'out_by_noon ~ {terms} | bus + operator_day', 'bus')
    result = {year: ratios[f'in_{year}'] for year in years}
    result[REFERENCE_YEAR] = {'ratio': 1.0, 'low': 1.0, 'high': 1.0}
    return dict(sorted(result.items()))


def main():
    days, dates = load_bus_days()
    in_groningen = days.block.isin(GRONINGEN_DRENTHE)
    ebusco_2_2 = days.maker.eq('Ebusco') & (' ' + days.model).str.contains(' 2.2', regex=False)
    in_connexxion = days.block.isin(CONNEXXION_VDL) | (days.operator.eq('CXX') & ebusco_2_2)
    ebusco_and_vdl = days.maker.isin(['Ebusco', 'VDL'])
    operators = {
        'both': days[ebusco_and_vdl & (in_groningen | in_connexxion)],
        'groningen_drenthe': days[ebusco_and_vdl & in_groningen],
        'connexxion': days[ebusco_and_vdl & in_connexxion],
    }
    van_hool = days[in_groningen & days.maker.isin(['Van Hool', 'VDL'])]

    def share_out(maker, first, last):
        d = operators['both']
        return d[d.maker.eq(maker) & (d.date >= first) & (d.date <= last)].out_by_noon.mean()

    save(
        'dutch_makers',
        {
            'sampled_days': len(dates),
            'first_day': dates[0],
            'last_day': dates[-1],
            'ebusco': {
                period: {name: after_against_before(d, 'Ebusco', limits) for name, d in operators.items()}
                for period, limits in EBUSCO_PERIODS.items()
            },
            'share_out_by_noon': {
                maker: {'before': share_out(maker, '2021', '2023-06-30'), 'after': share_out(maker, '2024', '2030')}
                for maker in ('Ebusco', 'VDL')
            },
            'van_hool': after_against_before(van_hool, 'Van Hool', VAN_HOOL_PERIOD),
            'van_hool_without_its_first_year': after_against_before(
                van_hool[van_hool.date >= '2022'], 'Van Hool', VAN_HOOL_PERIOD
            ),
            'by_year': {
                'ebusco': year_by_year(operators['both'], 'Ebusco'),
                'van_hool': year_by_year(van_hool, 'Van Hool'),
            },
        },
    )


if __name__ == '__main__':
    main()
