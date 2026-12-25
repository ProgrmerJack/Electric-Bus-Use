"""Lifetime odometer per year of service: electric against other buses in Finland and, the same way, in the US.

Reads   data/extracts/finland_buses_2026-09-30.csv.gz: heavy buses in the open vehicle register of Finland
        the 2025 inventory of US transit agencies (average lifetime miles of active buses)
Writes  results/finland_and_us_odometers.json
Paper   Abstract; sections 2.2 and 2.4; Methods, "Israel"; Fig. 2b; Supplementary Fig. 1; Supplementary Tables 4 and 30

The Finnish register gives the odometer at the last inspection, not its date. Heavy buses are inspected every
year, so the reading is divided by the completed years since first use. The rule is the same for every fuel.
"""

import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import EXTRACTS, STATISTICS
from estimation import drop_groups_without_miles, fit_ratio, group_id
from inventory import TOO_FAR, inventory_2025
from storage import save

REGISTER_DATE = pd.Timestamp('2026-09-30')
AGES = (2, 9)  # completed years of service
KM_PER_MILE = 1.609344

# codes of the register (Traficom, Ajoneuvotiedot, avoin data, luokitukset)
ELECTRIC = '04'
COMBUSTION_CODES = ['02', '10', '48', '44', '06', '13', '59', '60']  # diesel, biodiesel, both, hybrid, and gases
DIESEL_CODES = ['02', '10']
LOW_FLOOR = {'CE', 'CF', 'CG', 'CH', 'CM', 'CN', 'CO', 'CP', 'CV'}  # body types of city buses
ARTICULATED = {'CG', 'CH', 'CO', 'CP'}
SINGLE_DECK = {'CA'}


# ---- Finland


def load_register():
    d = pd.read_csv(EXTRACTS / 'finland_buses_2026-09-30.csv.gz', dtype=str)
    # first use as year, month, day; unknown months and days are stored as 00: take the middle of the year or month
    first_use = d.kayttoonottopvm.fillna('')
    first_use = first_use.str.replace(r'0000$', '0701', regex=True).str.replace(r'00$', '15', regex=True)
    registered = pd.to_datetime(d.ensirekisterointipvm, format='%d.%m.%Y', errors='coerce')
    start = pd.to_datetime(first_use, format='%Y%m%d', errors='coerce').fillna(registered)
    fuel = d.kayttovoima.str.zfill(2)
    buses = pd.DataFrame(
        {
            'municipality': d.kunta,
            'make': d.merkkiSelvakielinen.fillna('').str.upper().str.strip(),
            'body': d.korityyppi,
            'length': pd.to_numeric(d.ajonKokPituus, errors='coerce'),
            'fuel': fuel,
            'electric': fuel.eq(ELECTRIC),
            'articulated': d.korityyppi.isin(ARTICULATED),
            'years': np.floor((REGISTER_DATE - start).dt.days / 365.25),
            'km': pd.to_numeric(d.matkamittarilukema, errors='coerce'),
            'first_registered': registered.dt.year,
            'first_used': pd.to_numeric(d.kayttoonottopvm.str[:4], errors='coerce'),
        }
    )
    # the shared model works with the columns miles and buses: here kilometres, and years of service
    return buses.assign(miles=buses.km, buses=buses.years, km_a_year=buses.km / buses.years)


def in_service(buses, bodies):
    known = buses.electric | buses.fuel.isin(COMBUSTION_CODES)
    return buses[buses.body.isin(bodies) & buses.years.between(*AGES) & known]


def counts(buses):
    return {'electric_buses': int(buses.electric.sum()), 'other_buses': int((~buses.electric).sum())}


def same_municipality(buses, effects=('municipality', 'years', 'articulated')):
    """Electric over other buses of the same municipality, years of service and body."""
    effects = list(effects)
    both = buses[buses.groupby('municipality').electric.transform('nunique') > 1]
    both = drop_groups_without_miles(both, effects)
    ratio = fit_ratio(both, 'electric', effects, cluster='municipality')
    return {**ratio, 'municipalities': ratio.pop('agencies'), **counts(both)}


def whole_country(buses):
    """Electric over all other city buses of the same years of service, wherever registered."""
    ratio = fit_ratio(buses, 'electric', ['years', 'articulated'], cluster='municipality')
    return {**ratio, 'municipalities': ratio.pop('agencies'), **counts(buses)}


def level(buses):
    return {'buses': len(buses), 'km_a_year': buses.km.sum() / buses.years.sum()}


def by_maker(city):
    """Makers have one to six operators' seats, too few for an interval: only the ratio is kept."""
    result = {}
    makes = city[city.electric].make.value_counts()
    for make in makes.index[makes >= 8]:
        own = city[city.electric & city.make.eq(make)]
        result[make] = {
            **level(own),
            'municipalities': own.municipality.nunique(),
            'ratio': whole_country(city[~city.electric | city.make.eq(make)])['ratio'],
        }
    return result


def finland(register):
    city = in_service(register, LOW_FLOOR)
    odometer_known = city.groupby('electric').km.apply(lambda km: km.notna().mean())
    city = city[(city.km >= 1000) & (city.km_a_year <= 200_000)]
    single_deck = in_service(register, LOW_FLOOR | SINGLE_DECK)
    single_deck = single_deck[
        (single_deck.length >= 11_500) & (single_deck.km >= 1000) & (single_deck.km_a_year <= 200_000)
    ]
    diesel = city[city.electric | city.fuel.isin(DIESEL_CODES)]
    same_year = city.assign(municipality_year=city.municipality + '|' + city.years.astype(int).astype(str))
    return {
        'odometer_known': {'electric': odometer_known[True], 'others': odometer_known[False]},
        'electric': level(city[city.electric]),
        'others': level(city[~city.electric]),
        'same_municipality': same_municipality(city),
        'against_diesel_only': same_municipality(diesel),
        'same_municipality_and_year': same_municipality(same_year, ['municipality_year', 'articulated']),
        'by_age': {
            f'{low}-{high} years': same_municipality(city[city.years.between(low, high)])
            for low, high in ((2, 3), (4, 5), (6, 9))
        },
        'against_all_city_buses_in_the_country': whole_country(city),
        'with_other_single_deck_buses': {
            **same_municipality(single_deck, ['municipality', 'years', 'body']),
            **{f'electric_{k}': v for k, v in level(single_deck[single_deck.electric]).items()},
        },
        'by_maker': by_maker(city),
    }


def first_electric_buses(register):
    """What became of the electric buses first used before 2019?"""
    statistics = json.loads((STATISTICS / 'finland_bus_registrations.json').read_text(encoding='utf8'))
    registered = register.first_registered
    return {
        'electric_buses_in_traffic_end_of_2018': statistics['electric_buses_in_traffic']['2018Q4'],
        'of_electric_buses_first_used_before_2019_still_in_traffic': int(
            (register.electric & (register.first_used <= 2018)).sum()
        ),
        'all_buses_first_registered_2016_2018': {
            'registered': sum(statistics['first_registrations'][str(year)] for year in (2016, 2017, 2018)),
            'full_size_still_in_traffic': int(registered.between(2016, 2018).sum()),
        },
    }


# ---- United States


def us_lifetime_miles(ages=AGES):
    """US transit buses with the average lifetime miles of active buses over years since manufacture."""
    r = inventory_2025()
    r = r[(r.electric | r.combustion) & (r.active > 0) & (r.lifetime_miles > 0)]
    r = r.assign(years=2025 - r.built)
    r = r[r.years.between(*ages) & (r.lifetime_miles / r.years < TOO_FAR)]
    return r.assign(miles=r.lifetime_miles * r.active, buses=r.active * r.years)


def like_israel(r):
    """US buses built since 2022 in the model of israel_odometers.py: same agency and build year, size by build year."""
    d = r.assign(agency_built=group_id(r.agency, r.built), type_built=group_id(r.type, r.built))
    d = d[d.groupby('agency_built').electric.transform('nunique') > 1]
    return {
        **fit_ratio(d, 'electric', ['agency_built', 'type_built']),
        'electric_buses': int(d[d.electric].active.sum()),
    }


def united_states(r):
    """The same measure as for Finland, by maker."""
    result = {}
    for maker in ('all makers', 'BYD', 'Proterra', 'New Flyer', 'Gillig'):
        d = r if maker == 'all makers' else r[r.combustion | r.maker.eq(maker)]
        electric = d[d.electric]
        both = d[d.groupby('agency').electric.transform('nunique') > 1]
        result[maker] = {
            'electric_buses': int(electric.active.sum()),
            'km_a_year': electric.miles.sum() / electric.buses.sum() * KM_PER_MILE,
            'same_agency': fit_ratio(both, 'electric', ['agency', 'years', 'type']),
            'against_all_transit_buses': fit_ratio(d, 'electric', ['years', 'type']),
        }
    return result


def main():
    register = load_register()
    save(
        'finland_and_us_odometers',
        {
            'finland': finland(register),
            'finlands_first_electric_buses': first_electric_buses(register),
            'united_states': united_states(us_lifetime_miles()),
            'united_states_built_2022_to_2024': like_israel(us_lifetime_miles(ages=(1, 3))),
        },
    )


if __name__ == '__main__':
    main()
