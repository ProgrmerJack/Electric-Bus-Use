"""Yearly distance per electric bus over that per diesel bus, in official road statistics of six countries.

Reads   data/raw/national_statistics/, tables as downloaded on 22 December 2026; for the United States, the panel

    Netherlands   Statistics Netherlands, table 86405NED: scheduled buses
    Norway        Statistics Norway, tables 12577 (buses and coaches) and 12578 (all buses, by age)
    Sweden        Trafikanalys, Körsträckor, table BU4: all buses; the unit is 10 km
    France        kilometres: Eurostat, road_tf_vehage; number of city buses on 1 January: SDES
    South Korea   Korea Transportation Safety Authority: electric buses and vans, kilometres a day

Writes  results/national_statistics.json
Paper   Abstract; section 2.2; Fig. 2b; Supplementary Table 3
"""

import itertools
import json
import pathlib
import sys

import openpyxl

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import STATISTICS
from fleets import load_panel
from storage import save

KM_PER_MILE = 1.609344


def compare(electric_km, diesel_km, electric_vehicles, diesel_vehicles):
    return {
        'electric_km': electric_km,
        'diesel_km': diesel_km,
        'electric_vehicles': electric_vehicles,
        'diesel_vehicles': diesel_vehicles,
        'ratio': electric_km / diesel_km,
    }


def read_json(name):
    return json.loads((STATISTICS / name).read_text(encoding='utf8'))


def netherlands():
    scheduled_bus, fuels = 'A069742', {'A019275': 'diesel', 'A041293': 'electric'}
    years = {}
    for row in read_json('netherlands_cbs_86405NED_buses.json'):
        fuel = fuels.get(row['Voertuigkenmerken'].strip())
        if row['Voertuigsoort'].strip() == scheduled_bus and fuel:
            year = years.setdefault(int(row['Perioden'][:4]), {})
            year[fuel] = row['GemiddeldJaarkilometrage_2'], row['NederlandseWegvoertuigenInGebruik_3']
    return {
        year: compare(v['electric'][0], v['diesel'][0], v['electric'][1], v['diesel'][1])
        for year, v in sorted(years.items())
    }


def read_ssb(table):
    """A table of Statistics Norway as {(label, label, ...): value}."""
    cube = read_json(f'norway_ssb_{table}.json')
    labels = []
    for dimension in cube['id']:
        category = cube['dimension'][dimension]['category']
        labels.append([category['label'][key] for key in sorted(category['index'], key=category['index'].get)])
    return dict(zip(itertools.product(*labels), cube['value']))


NORWEGIAN_YEARS = [str(year) for year in range(2017, 2026)]
MEAN_KM, TOTAL_KM = 'Average road traffic volumes per vehicle (km)', 'Road traffic volumes (million km)'


def norway():
    table = read_ssb('12577')
    years = {}
    for year in NORWEGIAN_YEARS:
        km, vehicles = {}, {}
        for fuel in ('Electricity', 'Diesel'):
            km[fuel] = table['Buses and coaches', fuel, MEAN_KM, year]
            vehicles[fuel] = round(table['Buses and coaches', fuel, TOTAL_KM, year] * 1e6 / km[fuel])
        years[int(year)] = compare(km['Electricity'], km['Diesel'], vehicles['Electricity'], vehicles['Diesel'])
    return years


def norway_by_age():
    table = read_ssb('12578')
    result = {}
    for age in ('0-4 years', '5-9 years'):
        result[age] = {}
        for year in NORWEGIAN_YEARS:
            electric, diesel = (table.get(('All buses', f, age, MEAN_KM, year)) for f in ('Electricity', 'Diesel'))
            if electric and diesel:
                result[age][int(year)] = {'electric_km': electric, 'diesel_km': diesel, 'ratio': electric / diesel}
    return result


def cells(sheet):
    """The rows of a sheet without their empty cells."""
    for row in sheet.iter_rows(values_only=True):
        yield [cell for cell in row if cell is not None]


def sweden():
    years = {}
    for year in (2023, 2024, 2025):
        book = openpyxl.load_workbook(STATISTICS / f'sweden_korstrackor_{year}.xlsx', read_only=True, data_only=True)
        sheet = next(book[name] for name in book.sheetnames if name.startswith('BU Tab 2'))
        in_table, km, vehicles = False, {}, {}
        for row in cells(sheet):
            in_table = in_table or (row and str(row[0]).startswith('Tabell BU4'))
            fuel = str(row[0]).strip() if row else ''
            if in_table and fuel in ('Diesel', 'El'):
                km[fuel], vehicles[fuel] = float(row[3]) * 10, int(float(row[2]))
        years[year] = compare(km['El'], km['Diesel'], vehicles['El'], vehicles['Diesel'])
    return years


def france():
    """City buses, 2024: kilometres of the year over the mean number of vehicles on 1 January 2024 and 2025."""
    stock = {'Diesel': [], 'Electrique': []}
    for year in (2024, 2025):
        file = STATISTICS / f'france_sdes_buses_{year}-01-01.xlsx'
        sheet = openpyxl.load_workbook(file, read_only=True, data_only=True)['parc_motorisation']
        for row in cells(sheet):
            fuel = str(row[0]).replace('É', 'E') if len(row) > 2 else ''
            if fuel in stock:
                stock[fuel].append(float(row[1]))
    mean_stock = {fuel: sum(numbers) / 2 for fuel, numbers in stock.items()}
    rows = read_json('eurostat_bus_km_by_energy.json')['rows']
    million_km = {(r['country'], r['energy'], r['year']): r['million_km'] for r in rows}
    electric = million_km['FR', 'ELC', 2024] * 1e6 / mean_stock['Electrique']
    diesel = million_km['FR', 'DIE', 2024] * 1e6 / mean_stock['Diesel']
    return {2024: compare(electric, diesel, round(mean_stock['Electrique']), round(mean_stock['Diesel']))}


def united_states():
    """Every full-size bus of each fuel in the federal inventory, any age."""
    panel = load_panel()
    panel = panel[~panel.missing & (panel.electric | panel.fuel.eq('diesel')) & (panel.year >= 2015)]
    sums = panel.groupby(['year', 'electric'])[['miles', 'buses']].sum()
    km = (sums.miles / sums.buses * KM_PER_MILE).unstack()
    buses = sums.buses.unstack()
    return {
        year: compare(km[True][year], km[False][year], int(buses[True][year]), int(buses[False][year]))
        for year in km.index
    }


def south_korea():
    table = read_json('korea_bus_km_by_fuel.json')
    return {'electric_km_a_day_2025': table['electric_2025']['km_per_day']}


def main():
    save(
        'national_statistics',
        {
            'netherlands': netherlands(),
            'sweden': sweden(),
            'norway': norway(),
            'norway_by_age': norway_by_age(),
            'france': france(),
            'united_states': united_states(),
            'south_korea': south_korea(),
        },
    )


if __name__ == '__main__':
    main()
