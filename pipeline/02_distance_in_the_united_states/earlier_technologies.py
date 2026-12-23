"""Did earlier bus technologies also start slowly? Gas, hybrid and other buses against diesel, 2002 to 2025.

Buses one to six years old, compared within each edition with buses of the same agency, build year and type.

Writes  results/earlier_technologies.json
Paper   Abstract; section 2.2; Fig. 2a; Supplementary Table 2
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from fleets import load_panel, same_agency_ratio
from inventory import COMBUSTION
from storage import save

DIESEL = ['diesel']

# technology -> its fuels, the reference, the first edition with enough buses
BY_YEAR = {
    'gas': (['gas'], DIESEL, 2002),
    'hybrid': (['hybrid'], DIESEL, 2007),
    'battery': (['battery'], COMBUSTION, 2015),
    'battery_against_diesel': (['battery'], DIESEL, 2015),
    'hydrogen': (['hydrogen'], COMBUSTION, 2015),
}
POOLED = {
    'gas_2002_2007': (['gas'], DIESEL, 2002, 2007),
    'hybrid_2007_2012': (['hybrid'], DIESEL, 2007, 2012),
    # hybrids of the first years were filed as "dual fuel"
    'hybrid_or_dual_fuel_2004_2012': (['hybrid', 'dual'], DIESEL, 2004, 2012),
    'battery_2018_2025': (['battery'], COMBUSTION, 2018, 2025),
    'battery_2018_2025_without_proterra': (['battery'], COMBUSTION, 2018, 2025),
    'hydrogen_2018_2025': (['hydrogen'], COMBUSTION, 2018, 2025),
}


def miles_a_day(panel):
    """Miles a day per active bus: battery buses, and diesel buses at the agencies that own battery buses."""
    filed = panel[~panel.missing]
    result = {'battery': {}, 'diesel_at_the_same_agencies': {}}
    for year in range(2018, 2026):
        now = filed[filed.year == year]
        owners = panel[panel.electric & (panel.year == year)].agency
        diesel = now[now.fuel.eq('diesel') & now.agency.isin(owners)]
        for name, x in (('battery', now[now.electric]), ('diesel_at_the_same_agencies', diesel)):
            result[name][year] = x.miles.sum() / x.active.sum() / 365
    return result


def main():
    panel = load_panel()
    young = panel[~panel.missing & (panel.year - panel.built).between(1, 6)]
    result = {}
    for name, (technology, reference, first) in BY_YEAR.items():
        ratios = {
            year: same_agency_ratio(young[young.year == year], technology, reference)
            for year in sorted(young.year.unique())
            if year >= first
        }
        result[name] = {year: ratio for year, ratio in ratios.items() if ratio}
    result['pooled'] = {}
    for name, (technology, reference, first, last) in POOLED.items():
        buses = young[young.year.between(first, last)]
        if name.endswith('without_proterra'):
            buses = buses[buses.maker != 'Proterra']
        result['pooled'][name] = same_agency_ratio(buses, technology, reference)
    result['miles_a_day_per_active_bus'] = miles_a_day(panel)
    save('earlier_technologies', result)


if __name__ == '__main__':
    main()
