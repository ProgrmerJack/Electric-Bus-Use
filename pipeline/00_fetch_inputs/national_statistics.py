"""Download the national statistics on the distance of buses by fuel.

Writes to data/fresh/national_statistics/. The offices revise their figures; the copies behind the paper, in
data/raw/national_statistics/, are of 22 December 2026.

    python national_statistics.py [netherlands norway sweden france eurostat korea finland]     (all by default)
"""

import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from download import get, get_json, store


def save(content, name):
    text = content if isinstance(content, bytes) else json.dumps(content, ensure_ascii=False, indent=1)
    store(text, 'national_statistics', name)


def netherlands():
    """Statistics Netherlands, table 86405NED: scheduled buses."""
    url = 'https://opendata.cbs.nl/ODataApi/odata/86405NED/TypedDataSet'
    save(
        get_json(url, parameters={'$filter': "Voertuigsoort eq 'A069742'"})['value'],
        'netherlands_cbs_86405NED_buses.json',
    )


def ask_ssb(table, wanted):
    """Statistics Norway: the cells of a table whose labels are wanted."""
    url = f'https://data.ssb.no/api/v0/en/table/{table}'
    query = []
    for variable in get_json(url)['variables']:
        code, labels = variable['code'], wanted.get(variable['code'])
        values = [v for v, text in zip(variable['values'], variable['valueTexts']) if labels is None or text in labels]
        query.append({'code': code, 'selection': {'filter': 'item', 'values': values}})
    return get_json(url, data={'query': query, 'response': {'format': 'json-stat2'}})


def norway():
    common = {'DrivstoffType': ['Diesel', 'Electricity'], 'Tid': [str(year) for year in range(2017, 2026)]}
    save(ask_ssb('12577', {**common, 'Kjoretoytype': ['Buses and coaches']}), 'norway_ssb_12577.json')
    ages = ['0-4 years', '5-9 years']
    save(ask_ssb('12578', {**common, 'Kjoretoytype': ['All buses'], 'Alder': ages}), 'norway_ssb_12578.json')


def sweden():
    """Trafikanalys, Körsträckor: one workbook a year."""
    folder = 'https://www.trafa.se/globalassets/statistik/vagtrafik/korstrackor'
    files = {
        2023: '2023/korstrackor-2023---2024-09-19.xlsx',
        2024: '2024/korstrackor--2024---2025-09-18.xlsx',
        2025: '2025/korstrackor-2025---2026-09-21.xlsx',
    }
    for year, file in files.items():
        save(get(f'{folder}/{file}'), f'sweden_korstrackor_{year}.xlsx')


def france():
    """SDES: buses and coaches on 1 January; the first file offered on the page of each year."""
    site = 'https://www.statistiques.developpement-durable.gouv.fr'
    pages = {
        2024: '66-100-autocars-et-27-800-autobus-en-circulation-au-1er-janvier-2024',
        2025: '66-600-autocars-et-28-000-autobus-en-circulation-au-1er-janvier-2025',
    }
    for year, page in pages.items():
        html = get(f'{site}/{page}').decode('utf8')
        for link in dict.fromkeys(re.findall(r'/media/\d+/download\?inline', html)):
            file = get(site + link)
            if file[:2] == b'PK':  # a workbook
                save(file, f'france_sdes_buses_{year}-01-01.xlsx')
                break


def eurostat():
    """Table road_tf_vehage: vehicle-kilometres of buses by motor energy, all ages."""
    url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/road_tf_vehage'
    cube = get_json(url, parameters={'vehicle': 'BUS', 'age': 'TOTAL', 'lang': 'EN'})
    labels = [sorted(cube['dimension'][d]['category']['index'].items(), key=lambda x: x[1]) for d in cube['id']]
    rows = []
    for position, value in cube['value'].items():
        rest, cell = int(position), {}
        for name, size, label in reversed(list(zip(cube['id'], cube['size'], labels))):
            rest, i = divmod(rest, size)
            cell[name] = label[i][0]
        rows.append({'country': cell['geo'], 'energy': cell['mot_nrg'], 'year': int(cell['time']), 'million_km': value})
    rows.sort(key=lambda row: (row['energy'], row['country'], row['year']))
    source = 'Eurostat road_tf_vehage, buses (BUS), all ages, million vehicle-km by motor energy'
    save({'source': source, 'rows': rows}, 'eurostat_bus_km_by_energy.json')


def korea():
    """Korea Transportation Safety Authority: kilometres a day of buses and vans in business use, by fuel.

    The table joins electric with gas buses. The figure for electric buses alone is in the authority's press
    release of July 2026 (as printed by Hankil News on 9 July 2026) and was added by hand.
    """
    site = 'https://tmacs.kotsa.or.kr/web/TG/TG200/TG2200'
    fuels = {
        '평균': 'all',
        '계': 'all',
        '휘발유': 'petrol',
        '경유': 'diesel',
        'LPG': 'LPG',
        '기타연료': 'other fuels (gas, electric, hydrogen, hybrid)',
    }
    headers = {
        'Referer': f'{site}/Tg1700_02.jsp?mid=S3080',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
    }
    years = {}
    for year in range(2018, 2026):
        form = f'gubun=Tg1700_03&year={year}&carUse=%EC%82%AC%EC%97%85%EC%9A%A9'.encode()  # carUse: for business
        rows = json.loads(get(f'{site}/Tg2119_AJAX.jsp', data=form, headers=headers).decode('utf8').strip())
        years[year] = {fuels[r['FUEL_CLS_NM']]: r['ALL'] for r in rows if r['CAR_CLS_NM'] == '승합차'}
    electric = {'km_per_day': 200.3, 'note': 'electric buses and vans of all uses; press release of July 2026'}
    save({'km_per_day': years, 'electric_2025': electric}, 'korea_bus_km_by_fuel.json')


def finland():
    """Finnish Transport and Communications Agency: first registrations and electric buses in traffic."""
    database = 'https://trafi2.stat.fi/PXWeb/api/v1/en/TraFi'

    def ask(table, wanted):
        """One series; for every variable the labels wanted, or else its first value (the total)."""
        variables = get_json(f'{database}/{table}')['variables']
        query, labels = [], []
        for v in variables:
            pick = wanted.get(v['code'], lambda text, first=v['valueTexts'][0]: text == first)
            chosen = [(value, text) for value, text in zip(v['values'], v['valueTexts']) if pick(text)]
            query.append({'code': v['code'], 'selection': {'filter': 'item', 'values': [value for value, _ in chosen]}})
            if len(chosen) > 1:
                labels = [text for _, text in chosen]
        cube = get_json(f'{database}/{table}', data={'query': query, 'response': {'format': 'json-stat2'}})
        return dict(zip(labels, cube['value']))

    def buses(text):
        return 'uses' in text

    def mainland(text):
        return text == 'MAINLAND FINLAND'

    registrations = ask(
        'Ensirekisteroinnit/030_ensirek_tau_103.px',
        {'Maakunta': mainland, 'Ajoneuvoluokka': buses, 'Vuosi': lambda text: '2014' <= text <= '2019'},
    )
    in_traffic = ask(
        'Liikennekaytossa_olevat_ajoneuvot/040_kanta_tau_104.px',
        {
            'Maakunta': mainland,
            'Ajoneuvoluokka': buses,
            'Käyttövoima': lambda text: text == 'Electricity',
            'Vuosineljännes': lambda text: '2016Q4' <= text and (text.endswith('Q4') or text == '2026Q3'),
        },
    )
    save(
        {'first_registrations': registrations, 'electric_buses_in_traffic': in_traffic},
        'finland_bus_registrations.json',
    )


SOURCES = (netherlands, norway, sweden, france, eurostat, korea, finland)

if __name__ == '__main__':
    for source in SOURCES:
        if len(sys.argv) == 1 or source.__name__ in sys.argv[1:]:
            source()
