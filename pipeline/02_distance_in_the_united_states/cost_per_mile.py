"""What does the short distance of electric buses do to their cost per mile, and per tonne of carbon dioxide avoided?

Two national studies give all costs of an electric and of a diesel bus, and assume that both run the same distance. Here each bus
gets the distance that buses bought in 2017-2022 have run since purchase; then the electric bus gets that of the combustion bus.
Prices are those of the studies, held constant; grants, the harm done by emissions and differences in drivers' pay are left out.

Reads   results/since_purchase.json, results/shortfall.json
Writes  results/cost_per_mile.json
Paper   Abstract; section 3; Methods, "Cost per mile"
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from storage import load, save

YEARS = 12
MARTINEZ_AND_SAMARAS = {  # Environ. Sci. Technol. 58, 4137 (2024), Table 1, dollars of 2023
    'discount_rate': 0.05,
    'electric': {'price': 745_000 + 56_000, 'a_mile': 1.58 + 4.82 / 22.0},  # with charger; upkeep; energy
    'diesel': {'price': 557_000, 'a_mile': 1.83 + 4.58 / 4.7},
}
NATIONAL_LABORATORY = {  # Johnson et al., NREL/TP-5400-74832 (2020), Table 2, depot charging, dollars of 2018
    'discount_rate': 0.036,
    'electric': {
        'price': 887_308 + 50_000 + 17_050,
        'resale': 0.15 * 887_308,
        'a_year': 70 * 3.45 * 12,  # peak draw of a charger, kW, times the monthly charge for it
        'a_mile': 0.64 + 1.82 / 0.914 * 0.1275,
    },
    'diesel': {'price': 480_000, 'resale': 0.15 * 480_000, 'a_mile': 0.88 + 3.18 / 4.4},
}
STUDIES = {'martinez_and_samaras_2024': MARTINEZ_AND_SAMARAS, 'national_laboratory_2020': NATIONAL_LABORATORY}


def a_year(bus, rate):
    """What a bus costs in a year whether it runs or not."""
    worth_later = (1 + rate) ** -YEARS
    annuity = rate / (1 - worth_later)
    return (bus['price'] - bus.get('resale', 0) * worth_later) * annuity + bus.get('a_year', 0)


def cost_per_mile(study, kind, miles):
    bus = study[kind]
    return a_year(bus, study['discount_rate']) / miles + bus['a_mile']


def with_the_costs_of(study, miles, ratio, tonnes):
    """The electric bus at its own distance and at that of combustion buses, against a diesel bus at the latter."""
    diesel = cost_per_mile(study, 'diesel', miles['combustion'])
    extra = a_year(study['electric'], study['discount_rate']) - a_year(study['diesel'], study['discount_rate'])
    saved = study['diesel']['a_mile'] - study['electric']['a_mile']
    result = {
        'diesel_dollars_a_mile': diesel,
        'running_cost_saved_a_mile': saved,
        'extra_cost_a_year_before_running_cost': extra,
    }
    for name, distance, avoided in (
        ('at_own_distance', miles['electric'], tonnes['at_own_distance']),
        ('at_the_distance_of_combustion_buses', miles['combustion'], tonnes['at_combustion_distance']),
    ):
        electric = cost_per_mile(study, 'electric', distance)
        result[name] = {
            'dollars_a_mile': electric,
            'over_diesel': electric / diesel,
            'dollars_per_tonne_avoided': (extra - saved * distance) / avoided,
        }
    low, high = (cost_per_mile(study, 'electric', ratio[x] * miles['combustion']) / diesel for x in ('high', 'low'))
    result['at_own_distance'].update({'low': low, 'high': high})  # with the interval of the ratio of distance
    return result


def main():
    purchase, shortfall = load('since_purchase')['all_makers'], load('shortfall')
    miles = purchase['miles_per_bus_bought_and_year']
    tonnes = shortfall['carbon']['average_grid']['tonnes_a_year']
    save('cost_per_mile', {name: with_the_costs_of(study, miles, purchase, tonnes) for name, study in STUDIES.items()})


if __name__ == '__main__':
    main()
