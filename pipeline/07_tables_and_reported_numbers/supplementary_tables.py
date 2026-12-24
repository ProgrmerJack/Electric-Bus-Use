"""Write the supplementary tables of the paper from the stored results, so that no number is copied by hand.

Reads   results/*.json (stages 01 to 06)
Writes  results/supplementary_tables.md

Each function returns one table: title, header, rows and note. TABLES, at the end, gives their order, which is
the order in which the paper cites them.
"""

import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import RESULTS
from positions import ALL_FLEETS, FLEETS, FLEETS_2026
from storage import load
from text import between, interval, minus, one, percent, percent_with_interval, thousands, two, with_interval

HEADING = """# Supplementary Tables

Ratios are distance per electric vehicle over distance per comparison vehicle unless stated. Square brackets \
hold 95% confidence intervals, clustered by agency unless stated."""
TRANSPORTATION = 'department_of_transportation'
NONE = '–'
IN_WORDS = {6: 'six'}


def ratio_or_dash(estimate):
    return with_interval(estimate) if estimate else NONE


def plain(estimate):
    """Estimate and interval stored under 'estimate', 'low' and 'high'."""
    return f'{two(estimate["estimate"])} {interval(estimate)}'


def en_dash(label):
    return label.replace('-', '–')


# ---- United States: distance


def in_2025():
    r = load('in_2025')
    rows = [
        ('Built 2016–2022, all makers', r['all_makers']),
        ('Without Proterra', r['without_proterra']),
        ('Buses listed as active only', r['per_active_bus']),
        ('Built 2018–2021', r['built_2018_2021']),
        ('Standard buses, 35–45 feet', r['standard_bus_35_to_45_ft']),
        ('Local bus service only', r['local_bus_service_only']),
        ('Against diesel only', r['against_diesel_only']),
        ('Against combustion buses of any age', r['against_combustion_buses_of_any_age']),
        ('Lifetime average instead of 2025', r['lifetime_average_instead_of_2025']),
        *r['by_maker'].items(),
        ('Run by the agency itself', r['run_by_the_agency']),
        ('Run by a contractor', r['run_by_a_contractor']),
        *((f'Bought with {source}', x) for source, x in r['by_source_of_funds'].items()),
        *((f'Agency owns {en_dash(n)} electric buses', x) for n, x in r['by_electric_buses_owned'].items()),
        *((f'Built {year}', x) for year, x in r['by_build_year'].items()),
    ]
    low, high = r['leave_out_each_of_the_25_largest_owners']
    regions = [x['ratio'] for x in r['by_federal_region'].values() if 'ratio' in x]
    return (
        'Electric against combustion buses in 2025, all comparisons',
        ['Comparison', 'Ratio [95% interval]', 'Agencies'],
        [[name, with_interval(x), thousands(x['agencies'])] for name, x in rows],
        'Effects for agency, build year and bus type. Leaving out each of the 25 largest owners in turn gives '
        f'{two(low)} to {two(high)}. Federal transit regions range from {two(min(regions))} to {two(max(regions))}.',
    )


def technologies():
    r = load('earlier_technologies')
    columns = ('gas', 'hybrid', 'battery_against_diesel', 'battery', 'hydrogen')
    years = sorted({year for c in columns for year in r[c]})
    pooled = {
        'natural gas 2002–2007': 'gas_2002_2007',
        'hybrid 2007–2012': 'hybrid_2007_2012',
        'hybrid with the older label "dual fuel" 2004–2012': 'hybrid_or_dual_fuel_2004_2012',
        'battery 2018–2025': 'battery_2018_2025',
        'battery without Proterra': 'battery_2018_2025_without_proterra',
        'hydrogen 2018–2025': 'hydrogen_2018_2025',
    }
    return (
        'New bus technologies relative to diesel, buses one to six years old',
        [
            'Report year',
            'Natural gas',
            'Hybrid',
            'Battery against diesel',
            'Battery against all combustion',
            'Hydrogen against all combustion',
        ],
        [[year, *(ratio_or_dash(r[c].get(year)) for c in columns)] for year in years],
        'Pooled: '
        + '; '.join(f'{name} {with_interval(r["pooled"][key])}' for name, key in pooled.items())
        + '. A dash means fewer than 50 buses or five agencies.',
    )


def since_purchase():
    r = load('since_purchase')
    rows = [
        ('2017–2022', r['all_makers']),
        ('2017–2022 without Proterra', r['without_proterra']),
        ('2022–2024', r['built_2022_to_2024']),
        *r['by_build_year'].items(),
    ]
    gone = r['share_gone_by_2025_built_2017_2019']
    return (
        'Distance since purchase, by build year',
        [
            'Built',
            'Ratio [95% interval]',
            'Electric buses bought',
            'Miles a year per electric bus bought',
            'Miles a year per combustion bus bought',
        ],
        [
            [
                name,
                with_interval(x),
                thousands(x['buses_bought']['electric']),
                *(thousands(x['miles_per_bus_bought_and_year'][kind]) for kind in ('electric', 'combustion')),
            ]
            for name, x in rows
        ],
        'Rows for single build years use only agencies that bought both kinds in that year, so they do not add '
        'up to the total. '
        f'Change in the ratio per later build year: {with_interval(r["change_in_ratio_per_later_build_year"])}. '
        'Only buses owned outright, or under lease-purchase, by a public agency: '
        f'{with_interval(r["owned_by_a_public_agency"])}. '
        'Without agency-years whose fleets exceed the service return by more than a quarter: '
        f'{with_interval(r["service_returns"]["since_purchase_without_them"])}. '
        'Share of buses gone by 2025, built 2017–2019: '
        + '; '.join(f'{kind} {percent(x["share_gone"])}% of {thousands(x["bought"])}' for kind, x in gone.items())
        + '.',
    )


def age_and_experience():
    r = load('age_and_experience')
    samples = (r['all_makers'], r['without_proterra'])
    trend = 'yearly_change_in_ratio_ages_1_to_6'
    rows = [[f'Age {age}', *(with_interval(s['by_age'][str(age)]) for s in samples)] for age in range(1, 9)]
    rows.append(['Yearly change, ages 1–6', *(with_interval(s[trend]) for s in samples)])
    for years, x in r['by_years_since_first_electric_bus'].items():
        rows.append([f'{en_dash(years)} years since the first electric bus', with_interval(x), NONE])
    return (
        'Battery-electric ratio by age and experience, 2018–2025',
        ['Group', 'All makers', 'Without Proterra'],
        rows,
        'Older ages are observed only for earlier models.',
    )


def share_and_need():
    r, need = load('share_of_fleet'), load('need_for_electric_buses')

    def in_class(sample, name):
        x = r[sample].get(name)
        return f'{with_interval(x)} ({x["agencies"]})' if x else NONE

    samples = ('against_national_average', 'without_proterra', 'without_antelope_valley', 'at_the_same_agency')
    rows = [
        [
            f'Electric share: {en_dash(name)}',
            *(in_class(sample, name) for sample in samples),
            f'{percent(share)}%',
        ]
        for name, share in r['where_battery_buses_were_in_2025'].items()
    ]
    cover = {
        'Combustion buses cover the peak with 20% to spare': 'covered_with_20_percent_to_spare',
        'Combustion buses cover the peak with less to spare': 'covered_with_less_to_spare',
        'Combustion buses do not cover the peak': 'not_covered',
    }
    for label, key in cover.items():
        x = need['by_cover_of_peak'][key]
        same = x['at_the_same_agency']
        rows.append(
            [
                label,
                two(x['against_national_average']),
                NONE,
                NONE,
                f'{with_interval(same)} ({same["agencies"]})',
                f'{percent(x["share_of_battery_buses_2025"])}%',
            ]
        )
    same_buses, valley = r['same_buses_per_ten_points'], r['antelope_valley']
    two_years = same_buses['share_of_this_and_the_next_year']
    owned = '; '.join(f'{en_dash(n)}, {with_interval(x)}' for n, x in r['by_electric_buses_owned'].items())
    return (
        'Distance by electric share of the fleet and by need, 2022–2025',
        [
            'Group',
            'Against the national combustion average',
            'Same, without Proterra',
            'Same, without Antelope Valley',
            'Against combustion buses at the same agency',
            'Share of all battery buses, 2025',
        ],
        rows,
        'Number of agencies in round brackets. Effect of ten more points of electric share within the same '
        'agency, 2018–2025: a factor of '
        f'{with_interval(r["within_agencies_per_ten_points"])} comparing all buses, '
        f'{with_interval(same_buses["share_of_this_year"]["now"])} following the same buses, '
        f'{with_interval(same_buses["every_agency_alike"]["now"])} following the same buses with every agency '
        'weighted alike, '
        f'{with_interval(same_buses["without_proterra"]["now"])} following the same buses without Proterra. '
        f"With this year's and next year's share together: {with_interval(two_years['now'])} and "
        f'{with_interval(two_years["next"])}, '
        'so the direction of the link is open. Need: the ratio where combustion buses do not cover the peak is '
        f'{with_interval(need["needed_over_spare"])} times that where they cover it with 20% to spare; within '
        'agencies over time each tenth of the peak less covered by combustion buses changes it by '
        f'{with_interval(need["within_agencies_per_tenth_of_peak_uncovered"])}. By number of electric buses '
        f'owned: {owned}. '
        f"Antelope Valley's electric buses up to six years old ran {thousands(valley['miles_per_bus'])} miles a "
        'year in 2022–2025, its own combustion buses of that age '
        f'{thousands(valley["own_combustion_miles_per_bus_2015_2019"])} in 2015–2019 (ratio '
        f'{two(valley["against_own_combustion_buses"])}). In 2024 it leased '
        f'{valley["leased_diesel_coaches_2024"]} '
        f'diesel coaches, which ran {thousands(valley["miles_of_the_leased_coaches"])} miles, "to temporarily replace" its '
        'electric coaches.',
    )


def spare_buses():
    r = load('need_for_electric_buses')['since_2017']
    now = r['agencies_with_battery_buses_2025']
    return (
        'Electric buses at agencies whose combustion buses cover the peak with 20% to spare',
        [
            'Year',
            'Electric buses',
            'Share, peak of the same year',
            'Share, peak of 2019',
            'Vehicles needed at peak, all agencies',
        ],
        [
            [
                year,
                thousands(x['battery_buses']),
                f'{percent(x["covered"])}%',
                f'{percent(x["covered_at_2019_peak"])}%',
                thousands(r['peak_vehicles_all_agencies'][year]),
            ]
            for year, x in r['by_year'].items()
        ],
        'At agencies with electric buses in 2025, both the peak and the number of combustion buses had fallen to '
        f'{two(now["peak_2025_over_2019"])} and {two(now["combustion_buses_2025_over_2019"])} of their 2019 level.',
    )


def replacement():
    r = load('fleet_replacement')
    x, range_ = r['replacement'], r['elasticity_to_combustion_miles']
    rows = {
        'Holding total bus miles fixed': 'holding_service_constant',
        'Not holding service fixed': 'not_holding_service_constant',
        'Weighted by the root of fleet size': 'weighted_by_root_of_fleet',
        'Only agencies with battery buses': 'only_agencies_with_battery_buses',
    }
    return (
        'Combustion buses leaving the fleet for each battery bus joining, 2018 to 2025',
        ['Specification', 'Estimate [95% interval]'],
        [[label, plain(x[key])] for label, key in rows.items()],
        f'{x["agencies"]} agencies with at least ten full-size buses in 2018, of which '
        f'{x["agencies_with_battery_buses"]} own battery buses. '
        'One is full replacement. The elasticity of battery-bus miles to combustion-bus miles across agencies is '
        f'{plain(range_)}, where 0 is a fixed ceiling set by range and 1 is proportional use: too wide an interval to tell '
        'the two apart. Supplementary Table 11 gives a closer test.',
    )


def editions():
    r = load('fleet_panel_log')
    without = r['rows_with_active_buses_and_no_mileage']
    return (
        'Editions of the federal vehicle inventory used',
        ['Report year', 'Rows in file', 'Bus rows without mileage, dropped'],
        [[year, thousands(rows), without[year]] for year, rows in r['rows_in_file'].items()],
        'Editions for 2008, 2013 and 2016 were not available. '
        f'Of {thousands(r["full_size_rows"])} rows for full-size buses, '
        f'{thousands(r["after_reporter_and_ownership_rules"])} remain after leaving out '
        f'reporters that never file mileage and buses reported by another agency; {r["implausible_rows_dropped"]} '
        'rows above 120,000 miles per bus were dropped.',
    )


# ---- other countries


def by_country():
    r, basis = load('national_statistics'), load('in_2025')['on_european_basis']
    countries = ('netherlands', 'sweden', 'norway', 'france', 'united_states')
    years = [str(year) for year in range(2015, 2026) if year != 2016]
    age = r['norway_by_age']
    names = ('Netherlands', 'Sweden', 'Norway', 'France', 'United States')
    latest = [
        f'{name} {thousands(r[c][max(r[c])]["electric_km"])} and {thousands(r[c][max(r[c])]["diesel_km"])}'
        for name, c in zip(names, countries)
    ]
    return (
        'Distance per electric bus over distance per diesel bus, by country and year',
        ['Year', 'Netherlands', 'Sweden', 'Norway', 'France, city buses', 'United States, transit fleets'],
        [[year, *(two(r[c][year]['ratio']) if year in r[c] else NONE for c in countries)] for year in years],
        'All registered buses of each fuel, any age. Netherlands: scheduled buses. Sweden and Norway: coaches '
        'included. '
        'United States: vehicles of the agencies in the federal inventory only. '
        f'In Norway in 2025 the ratio is {two(age["0-4 years"]["2025"]["ratio"])} for buses up to four years old '
        f'and {two(age["5-9 years"]["2025"]["ratio"])} '
        'for those of five to nine years; the US figures for those ages are '
        f'{two(basis["0_to_4_years"]["ratio"])} and {two(basis["5_to_9_years"]["ratio"])}. '
        f'Kilometres a year per electric and per diesel bus, latest year: {"; ".join(latest)}. '
        f'South Korea gives no ratio: its electric buses and vans averaged {r["south_korea"]["electric_km_a_day_2025"]:.0f} km a '
        'day in 2025 (Korea Transportation Safety Authority), but the official table by fuel joins electric with gas buses.',
    )


def finland_and_us():
    r = load('finland_and_us_odometers')
    fi, us = r['finland'], r['united_states']
    names = {'YUTONG': 'Yutong', 'VOLVO': 'Volvo'}
    decks = fi['with_other_single_deck_buses']

    def level(buses, km):
        return [thousands(buses), thousands(km)]

    rows = [
        [
            'Finland, all makers',
            with_interval(fi['same_municipality']),
            *level(fi['electric']['buses'], fi['electric']['km_a_year']),
        ],
        ['Against diesel only', with_interval(fi['against_diesel_only']), '', ''],
        ['Same municipality and registration year', with_interval(fi['same_municipality_and_year']), '', ''],
        *([f'Finland, {en_dash(ages)}', with_interval(x), '', ''] for ages, x in fi['by_age'].items()),
        *(
            [f'Finland, {names.get(m, m)}', two(x['ratio']), *level(x['buses'], x['km_a_year'])]
            for m, x in fi['by_maker'].items()
        ),
        [
            'Finland, against all city buses in the country',
            with_interval(fi['against_all_city_buses_in_the_country']),
            '',
            '',
        ],
        [
            'Finland, with other single-deck bodies of 11.5 m or more',
            with_interval(decks),
            *level(decks['electric_buses'], decks['electric_km_a_year']),
        ],
        *(
            [
                f'United States, {m}, same agency',
                with_interval(x['same_agency']),
                *level(x['electric_buses'], x['km_a_year']),
            ]
            for m, x in us.items()
        ),
        *(
            [f'United States, {m}, all buses in the country', with_interval(x['against_all_transit_buses']), '', '']
            for m, x in us.items()
        ),
    ]
    return (
        'Lifetime odometer per year of service, Finland and the United States',
        ['Group', 'Ratio to other buses [95% interval]', 'Electric buses', 'Kilometres a year per electric bus'],
        rows,
        'Buses two to nine years old. Finland: low-floor city buses, effects for municipality, years of service '
        'and articulation; the rows by maker compare with every '
        "city bus of the same years of service in the country, because makers have only one to six operators' "
        'seats; for the same reason no interval is given. '
        'United States: full-size transit buses, effects for agency, age and type, or age and type alone.',
    )


def denmark():
    r = load('denmark_odometers')
    routes, scheduled = r['all_route_licences'], r['scheduled_service_only']

    def level(x):
        return [thousands(x['buses']), thousands(x['km_a_year'])]

    def make(name):
        return name.title() if len(name) > 4 else name

    by_make = r['scheduled_service_by_make']
    rows = [
        ['Electric buses in route traffic', *level(routes['electric']), with_interval(routes['ratio'])],
        ['Other buses in route traffic', *level(routes['others']), '1'],
        [
            'Electric, vehicles limited to scheduled service',
            *level(scheduled['electric']),
            with_interval(scheduled['ratio']),
        ],
        ['Other, vehicles limited to scheduled service', *level(scheduled['others']), '1'],
        ['Electric against diesel only', '', '', with_interval(r['against_diesel_only'])],
        ['Vehicles still registered', '', '', with_interval(r['still_registered_only'])],
        *(
            [
                f'Electric, {make(m)}',
                *level(x),
                with_interval(by_make[m]['ratio_to_all_other_buses']) if m in by_make else '',
            ]
            for m, x in r['electric_by_make'].items()
        ),
    ]
    return (
        'Denmark: kilometres a year from first registration to the last inspection',
        ['Group', 'Buses', 'Kilometres a year', 'Ratio to other buses [95% interval]'],
        rows,
        'Buses of 15 tonnes or more first registered in 2016–2024, inspected at least a year later; buses since '
        'taken off the register are kept. '
        'Effects for year of first registration and years to the inspection; errors clustered by make and model. '
        'Single makers of electric buses are compared with all other buses of route traffic of the same age.',
    )


def netherlands():
    r = load('netherlands_bus_days')
    operators, rotterdam, gap = r['all_operators'], r['rotterdam'], r['rotterdam_battery_against_hybrid']

    def row(name, x):
        hours, km = x['hours_on_such_days'], x['km_a_day_per_bus']
        return [
            name,
            thousands(x['buses']),
            percent_with_interval(x['days_in_service']),
            f'{one(hours["value"])} {interval(hours, one)}',
            f'{thousands(km["value"])} {interval(km, thousands)}',
        ]

    measures = ('days_in_service', 'hours_on_such_days', 'km_a_day_per_bus')
    return (
        'The Netherlands: days in service and hours from bus messages',
        ['Buses', 'Number', 'Days in service', 'Hours on such days', 'Kilometres a day per bus'],
        [
            row('All operators: battery-electric, both makers', operators['battery']),
            row('Battery-electric, VDL', operators['battery_vdl']),
            row('Battery-electric, Ebusco', operators['battery_ebusco']),
            row('Hydrogen, Van Hool', operators['hydrogen_van_hool']),
            row('Combustion and hybrid, VDL', operators['combustion_and_hybrid_vdl']),
            row('Rotterdam: battery-electric', rotterdam['battery']),
            row('Rotterdam: hybrid', rotterdam['hybrid']),
            row('Rotterdam: diesel', rotterdam['combustion']),
            [
                'Rotterdam: battery-electric over hybrid',
                f'{gap["electric_buses"]} and {gap["other_buses"]}',
                *(with_interval(gap[m]) for m in measures),
            ],
        ],
        f'Six days read from morning to night: {", ".join(r["full_days"])}. In service on a day means 30 minutes '
        'or more of messages. '
        'A block of bus numbers counts from the day on which half of it has appeared to the last on which a '
        'quarter of it is out; buses of the block that stay in count as days without service. '
        'If blocks of electric buses that have gone from service were counted as idle, the share of days for all '
        'battery-electric buses would be '
        f'{percent(r["battery_days_in_service_if_gone_blocks_were_idle"])}%. In Rotterdam, lower speed accounts '
        f'for {percent(gap["share_of_gap"]["speed"])}% of the gap in distance.',
    )


def one_week():
    us, r = load('same_clock'), load('israel_bus_days')
    israel, alike, earlier = r['levels_built_since_2022'], r['built_since_2022'], r['built_2017_to_2021']
    odometers = load('israel_odometers')['built_since_2022_against_diesel']
    measures = ('days_in_service', 'hours_on_such_days', 'out_on_none_of_six_days')
    every, recent = us['all_electric_buses'], us['built_since_2022']

    def row(name, buses, electric, other):
        days, hours, none = ((electric[m], other[m]) for m in measures)
        return [
            name,
            buses,
            f'{percent(days[0])}% / {percent(days[1])}%',
            f'{one(hours[0])} / {one(hours[1])}',
            f'{percent(none[0])}% / {percent(none[1])}%',
        ]

    def variant(key):
        x = r[key]
        return f'{with_interval(x["days_in_service"])}, {with_interval(x["hours_on_such_days"])} and {with_interval(x["km_per_bus"])}'

    def us_ratios(x):
        days, hours, per_bus = (
            x['electric_over_other'][m] for m in ('days_in_service', 'hours_on_such_days', 'hours_per_bus')
        )
        of_these = (interval(y['among_these_buses']) for y in (days, hours, per_bus))
        return (
            f'days {with_interval(days)}, hours {with_interval(hours)} and hours a bus, days in the depot included, '
            f'{with_interval(per_bus)}, among these buses alone {", ".join(of_these)}'
        )

    parts = ', '.join(f'{ALL_FLEETS[fleet]["name"]} {x["buses"]}' for fleet, x in us['fleets_built_since_2022'].items())
    return (
        'Six days in Israel and the same measures in US cities',
        [
            'Buses',
            'Electric and other buses',
            'In service on a working day',
            'Hours on such a day',
            'Out on none of six days',
        ],
        [
            *(
                row(
                    ALL_FLEETS[fleet]['name'],
                    f'{x["electric"]["buses"]} and {x["combustion"]["buses"]}',
                    x['electric'],
                    x['combustion'],
                )
                for fleet, x in us['fleets'].items()
            ),
            row('Ten US fleets', f'{every["electric_buses"]} and others', every['electric'], every['combustion']),
            row(
                'Of these, electric buses built since 2022, in six fleets',
                f'{recent["electric_buses"]} and others',
                recent['electric'],
                recent['combustion'],
            ),
            row(
                'Israel, city buses built since 2022',
                f'{thousands(israel["electric"]["buses"])} and {thousands(israel["diesel"]["buses"])}',
                *(
                    {**israel[kind], 'out_on_none_of_six_days': israel[kind]['out_on_none_of_the_days']}
                    for kind in ('electric', 'diesel')
                ),
            ),
        ],
        'Electric / other buses. In service means 30 minutes or more on trips. United States: weekdays of the windows of '
        'Supplementary Tables 9 and 10; the last column takes all spells of six days that begin on a Thursday. In the rows for all '
        'fleets each electric bus counts alike and the other buses of a fleet get the weight of its electric ones. Electric over '
        f'other buses, with intervals from leaving out one city at a time: {us_ratios(every)}; built since 2022 ({parts}): '
        f'{us_ratios(recent)}. '
        'Israel: city buses built in 2022–2025, read every ten minutes from '
        f'{r["days_read"][0]} to {r["days_read"][-1]}: four working days (Sunday to Thursday), a Friday and a Saturday. The row '
        'takes electric buses for which there are diesel buses of the same operator, build year and size, and gives these diesel '
        f'buses the weight of the electric ones. The ratios rest on {thousands(alike["electric_buses"])} electric and '
        f'{thousands(alike["other_buses"])} diesel buses of the same operator and build year, adjusted for size, with intervals '
        f'clustered by {alike["days_in_service"]["agencies"]} operators: days {with_interval(alike["days_in_service"])}, hours '
        f'{with_interval(alike["hours_on_such_days"])}, speed {with_interval(alike["km_an_hour"])}, distance '
        f'{with_interval(alike["km_per_bus"])} on working days and {with_interval(alike["km_per_bus_on_all_days"])} on all six days; '
        f'the odometers of buses of the same build years give {with_interval(odometers)}. Hours a bus, days in the depot included: '
        f'{with_interval(alike["hours_per_bus"])} in all, {with_interval(alike["hours_per_bus_until_seven_in_the_evening"])} until seven in the evening and '
        f'{with_interval(alike["hours_per_bus_after_that"])} after that. Days, hours and distance within clusters of lines: '
        f'{variant("built_since_2022_same_cluster_of_lines")}; against diesel and gas buses: '
        f'{variant("built_since_2022_against_diesel_and_gas")}; built since 2018: {variant("built_since_2018")}. Of the '
        f'{earlier["electric"]["buses"]} electric city buses built in 2017–2021, {percent(earlier["electric"]["days_in_service"])}% '
        f'were in service on a working day, or {percent(earlier["electric_without_that_group"])}% without the '
        f'{earlier["largest_group_of_one_operator_with_none_out"]} buses of one operator none of which went out, against '
        f'{percent(earlier["diesel"]["days_in_service"])}% of {thousands(earlier["diesel"]["buses"])} diesel buses.',
    )


# ---- why buses stand still


def number_ranges(ranges):
    return ', '.join(f'{first}–{last}' for first, last in ranges)


def positions():
    r, needed = load('bus_positions')['fleets'], load('speed_needed')

    def pair(x, write):
        return f'{write(x["electric"])} / {write(x["other"])}; {with_interval(x)}'

    measures = (
        ('Share of days in service', 'days_in_service', two),
        ('Hours on such a day', 'hours_on_such_days', one),
        ('Speed, miles an hour', 'miles_an_hour', one),
        ('Hours a day per bus owned', 'hours_a_day_per_bus', one),
        ('Miles a day per bus owned', 'miles_a_day_per_bus', thousands),
    )
    numbers = '; '.join(
        f'{fleet["name"]} {number_ranges(fleet["electric"])} and {number_ranges(fleet["combustion"])}'
        for fleet in FLEETS.values()
    )
    slowest = needed['slowest_large_system']['miles_an_hour']
    return (
        'Days in service, hours and speed from bus positions',
        [
            '',
            *(f'{FLEETS[f]["name"]} ({x["electric_buses"]} electric, {x["other_buses"]} others)' for f, x in r.items()),
        ],
        [
            [
                'Days sampled',
                *(f'{x["days_sampled"]}, {x["first_day"][:7]} to {x["last_day"][:7]}' for x in r.values()),
            ],
            *([label, *(pair(x[measure], write) for x in r.values())] for label, measure, write in measures),
            [
                'Share of the gap: days, hours, speed',
                *(
                    ', '.join(f'{round(100 * x["share_of_gap"][k])}%' for k in ('days', 'hours', 'speed'))
                    for x in r.values()
                ),
            ],
            [
                "Speed of other buses on the electric buses' routes, against the comparison buses",
                *(two(x['speed_on_their_routes']['ratio']) for x in r.values()),
            ],
        ],
        'Electric / combustion; ratio with an interval from resampling buses. With fewer than about 20 electric '
        'buses the intervals are a rough guide. '
        'A bus is in service on a day when it reports positions on a trip for at least 30 minutes. For the whole '
        'country: agencies with both kinds of bus ran them at '
        f'{one(needed["miles_an_hour_at_agencies_with_both"])} miles an hour on average in 2025. To cover '
        f'{two(needed["distance_ratio_2025"])} of the distance in the same hours, '
        f'electric buses would have had to average {one(needed["miles_an_hour_needed"])}; the slowest of the '
        f'{needed["large_systems"]} bus systems with at least 200,000 vehicle hours, New York City Transit, '
        f'averaged {one(slowest)}. '
        f'Fleet numbers of the electric and of the comparison buses: {numbers}; Chicago, older diesel buses, '
        f'{number_ranges(FLEETS["chicago"]["older"])}.',
    )


def positions_against_inventory():
    r = load('bus_positions')['against_inventory']
    sources = ('positions', 'inventory')
    return (
        'Miles a year per bus: bus positions against the federal inventory, same report years',
        [
            'Fleet and report year',
            'Electric, positions',
            'Electric, inventory',
            'Others, positions',
            'Others, inventory',
            'Ratio, positions',
            'Ratio, inventory',
        ],
        [
            [
                f'{FLEETS[x["fleet"]]["name"]}, {x["year"]}',
                *(thousands(x[kind][source]) for kind in ('electric', 'other') for source in sources),
                *(two(x['ratio'][source]) for source in sources),
            ]
            for x in r
        ],
        'Report years run from January to December in Chicago and New York and from July to June in San '
        'Francisco and Boston. '
        'Positions cover trips in service only, so distance run empty is missing. In Chicago the others are the '
        '450 diesel buses built in 2014–2019. '
        "New York's entries in the inventory of 2025 are corrected as described in Methods: articulated buses "
        'listed twice are counted once, and the miles its 40 ft electric buses ran in 2024 are taken off.',
    )


def absences():
    r = load('long_absences')
    windows, distance = r['windows'], r['share_of_distance_gap']
    names = {'chicago_2023': 'Chicago, 2023', 'chicago': 'Chicago, 2025'}
    measures = (
        ('Days in service, electric', 'in_service', 'electric'),
        ('Days in service, others', 'in_service', 'other'),
        ('Days in absences of 14 days or more, electric', 'in_long_absences', 'electric'),
        ('The same, others', 'in_long_absences', 'other'),
        ('Days in shorter absences, electric', 'in_short_absences', 'electric'),
        ('The same, others', 'in_short_absences', 'other'),
        ('Share of the gap in days that long absences hold', 'share_of_gap_in_long_absences', None),
        ('A working bus goes out on a day, electric', 'working_bus_out', 'electric'),
        ('The same, others', 'working_bus_out', 'other'),
        ('A working bus goes out on a weekday, electric', 'working_bus_out_on_weekday', 'electric'),
        ('The same, others', 'working_bus_out_on_weekday', 'other'),
        ('A working bus goes out on a weekend day, electric', 'working_bus_out_on_weekend_day', 'electric'),
        ('The same, others', 'working_bus_out_on_weekend_day', 'other'),
    )

    def value(window, measure, group):
        x = window[measure][group] if group else window[measure]
        return minus(percent_with_interval(x))

    return (
        'Long and short absences, 1 February to 31 May',
        ['', *(names.get(w) or FLEETS[w]['name'] for w in windows)],
        [
            *([label, *(value(x, measure, group) for x in windows.values())] for label, measure, group in measures),
            [
                'Share of the gap in distance that long absences hold',
                *(f'{percent(distance[w])}%' if w in distance else NONE for w in windows),
            ],
            [
                'Buses, electric and others',
                *(f'{x["electric_buses"]} and {x["other_buses"]}' for x in windows.values()),
            ],
        ],
        'Every day of the window, 2025 unless stated. A bus is working outside its long absences. The share of days in service '
        'is the share of days outside long absences times the share of these on which the bus goes out; long absences '
        'hold the log of the ratio of the first over the log of the ratio of days in service. In Chicago the '
        'others are the 450 diesel buses built in 2014–2019. San Francisco: the ten buses in service there before 2025. '
        'Runs cut off by the ends of the window count as they appear, so long absences are understated for all '
        'buses alike.',
    )


NAMES = {'seattle40newflyer': 'of these, New Flyer', 'seattle40gillig': 'of these, Gillig'}


def autumn_2026():
    r, absences_ = load('bus_positions')['autumn_2026'], load('long_absences')
    order = ('oakland', 'santamonica', 'seattle40', 'seattle40newflyer', 'seattle40gillig', 'seattle60', 'madison')

    def pair(x, write):
        return f'{write(x["electric"])} / {write(x["other"])}; {with_interval(x)}'

    def row(fleet):
        x, away = r[fleet], absences_['autumn_2026'][fleet]['in_long_absences']
        return [
            NAMES.get(fleet, ALL_FLEETS[fleet]['name']),
            f'{x["electric_buses"]} and {x["other_buses"]}',
            pair(x['days_in_service'], two),
            pair(x['hours_on_such_days'], one),
            pair(x['miles_an_hour'], one),
            pair(x['miles_a_day_per_bus'], thousands),
            f'{percent_with_interval(away["electric"])} / {percent_with_interval(away["other"])}',
        ]

    def alone(fleet):
        x, away = r[fleet], absences_['autumn_2026'][fleet]['in_long_absences']['electric']
        return [
            ALL_FLEETS[fleet]['name'],
            f'{x["electric_buses"]}, no comparison',
            *(write(x[k]['electric']) for k, write in (('days_in_service', two), ('hours_on_such_days', one))),
            *(write(x[k]['electric']) for k, write in (('miles_an_hour', one), ('miles_a_day_per_bus', thousands))),
            percent_with_interval(away),
        ]

    days = absences_['days_in_autumn_2026']
    with_parked = r['madisonwithparked']
    parked = (
        "Madison's three 40 ft Proterra buses, parked under a recall, are left out; with them its ratios are "
        f'{two(with_parked["days_in_service"]["ratio"])} for days in service and '
        f'{two(with_parked["miles_a_day_per_bus"]["ratio"])} for distance, and '
        f'{percent(absences_["autumn_2026"]["madisonwithparked"]["in_long_absences"]["electric"]["value"])}% of the days of '
        'electric buses are in absences of 14 days or more. '
    )
    under_recall = ALL_FLEETS['seattle40newflyer']['electric'] + ALL_FLEETS['seattle60']['electric']
    numbers = '; '.join(
        f'{fleet["name"]} {number_ranges(fleet["electric"])}'
        + (f' and {number_ranges(fleet["combustion"])}' if fleet['combustion'] else '')
        for fleet in FLEETS_2026.values()
    )
    return (
        'Five more cities, every day of autumn 2026: service and long absences from bus positions',
        [
            'Fleet',
            'Electric and comparison buses',
            'Share of days in service',
            'Hours on such a day',
            'Speed, miles an hour',
            'Miles a day per bus owned',
            'Days in absences of 14 days or more',
        ],
        [*(row(fleet) for fleet in order), alone('missoula')],
        f'Electric / combustion; ratio with an interval from resampling buses. {days["oakland"]["days"]} days from '
        f'{days["oakland"]["first"]} to {days["oakland"]["last"]}, in Seattle {days["seattle40"]["days"]} from '
        f'{days["seattle40"]["first"]}. Buses delivered during the period count from their first appearance, and are '
        f"left out of the last column. Seattle's New Flyer buses ({number_ranges(under_recall)}) were parked under a "
        'battery recall in October 2025. Madison has no combustion bus of 60 ft, so buses of 40 ft are taken; '
        'Missoula runs almost only electric buses. '
        f'{parked}'
        f'Fleet numbers of the electric and of the comparison buses: {numbers}.',
    )


def parts_of_the_gap():
    r = load('what_holds_the_gap')
    parts, ranges, duties = r['parts_of_the_gap_in_logs'], r['range'], r['by_length_of_duties']
    columns = ('long_absences', 'kept_in_on_other_days', 'shorter_hours', 'lower_speed')
    upper = ('range_if_days_are_cut', 'range_if_duties_cannot_be_split')
    samples = {
        'All ten fleets, each counting once': r['pooled']['all_fleets'],
        'The same, each electric bus counting once': r['pooled_each_bus_alike'],
        'Without the buses under recall in Seattle': r['pooled']['without_buses_under_recall'],
        'Five fleets, 2023 to 2026': r['pooled']['four_cities_2023_to_2026'],
        'Five fleets, autumn 2026': r['pooled']['autumn_2026'],
        'The five fleets with a ratio of 0.3 or more': r['pooled']['better_used'],
        'The five fleets with a lower ratio': r['pooled']['worse_used'],
    }

    def in_percent(share):
        return minus(f'{round(100 * share) + 0:.0f}%')  # adding 0 turns -0 into 0

    def pooled(x):
        return minus(percent_with_interval(x, 'share'))

    def longest_day(fleet):
        return ' and '.join(thousands(x['longest_day']) for x in ranges[fleet]['series'].values())

    order = list(parts)
    order.insert(order.index('seattle40') + 1, order.pop(order.index('seattle40gillig')))
    difference = r['long_absences_minus_shorter_hours']['all_fleets']
    return (
        'The chain from a bus owned to a mile driven: what the gap in distance is made of, and what range could explain',
        [
            'Fleet',
            'Distance, electric over combustion',
            'Away for two weeks or more',
            'Kept in on other days',
            'Fewer hours on a day in service',
            'Lower speed',
            'Longest day of electric buses, miles',
            'Range, if longer days are cut',
            'Range, if duties cannot be split',
        ],
        [
            *(
                [
                    NAMES.get(fleet, ALL_FLEETS[fleet]['name']),
                    two(math.exp(parts[fleet]['gap'])),
                    *(in_percent(parts[fleet][c] / parts[fleet]['gap']) for c in columns),
                    longest_day(fleet),
                    *(in_percent(parts[fleet][c] / parts[fleet]['gap']) for c in upper),
                ]
                for fleet in order
            ),
            *(
                [label, NONE, *(pooled(x[c]) for c in columns), NONE, *(pooled(x[c]) for c in upper)]
                for label, x in samples.items()
            ),
        ],
        'Distance per bus owned is the share of days outside long absences (14 days or more), times the share of these on '
        'which the bus goes out, times hours on such a day, times speed. The log of the ratio is thus a sum of four parts, '
        'each given as a share of the whole. Below: sums of the logs over the fleets, with an interval from leaving out one '
        'city at a time. The part of long absences less that of shorter hours is '
        f'{pooled(difference)}. '
        'The longest day is the 95th percentile of the days in service of each series of electric buses. If every longer day '
        'of the comparison buses is cut off there, or replaced by an average day within that range, the distance lost is an '
        'upper estimate of what range and charging rules explain. '
        'For the whole country, buses one to eight years old in 2022–2025, agencies in thirds by the miles of their '
        f'combustion buses in 2017–2020: {with_interval(duties["short"])} where these buses run least '
        f'({thousands(duties["short"]["miles_a_day_per_bus"]["combustion"])} miles a day per bus in 2022–2025), '
        f'{with_interval(duties["middling"])} in the middle '
        f'({thousands(duties["middling"]["miles_a_day_per_bus"]["combustion"])} miles) and '
        f'{with_interval(duties["long"])} where they run furthest '
        f'({thousands(duties["long"]["miles_a_day_per_bus"]["combustion"])} miles).',
    )


def support_after_exits():
    others, proterra_, dutch = load('other_makers')['by_maker'], load('proterra'), load('dutch_makers')
    ise_ = load('ise_drives')['model']['each_agency_alike']
    ebusco = dutch['ebusco']['main']

    def maker(name):
        return with_interval(others[name]['each_agency_alike'])

    rows = [
        (
            'Neoplan USA, closed 2006 (a)',
            'Its parts business, sold in 2007 and run on as a parts distributor, Neopart (b)',
            maker('Neoplan USA'),
        ),
        (
            'Orion, closed 2012–2013 (c)',
            'The parent, Daimler, kept up warranties and service (c); New Flyer bought the parts business in 2013 (d)',
            maker('Orion'),
        ),
        ('NABI, sold 2013 (e)', 'The buyer, New Flyer, which went on with NABI Parts (e)', maker('NABI')),
        (
            'Nova, announced in 2023 that it would end US production (f)',
            'The maker itself, still producing in Canada (f)',
            maker('Nova'),
        ),
        (
            'ENC, to be closed by its parent in 2024 (g), then sold',
            'The parent, REV Group, said that all warranties, service and parts would be fulfilled (g); the buyer, Rivaz, '
            'restarted production in 2025 (n)',
            maker('ENC'),
        ),
        (
            'Van Hool, bankrupt 2024: hydrogen buses in the Netherlands',
            'At first none, and a Flemish operator had more than thirty buses idle for want of parts or software (h); then VDL took over the making of parts (h), but not the warranties (i)',
            with_interval(dutch['van_hool']['out_by_noon']),
        ),
        (
            'Ebusco, out of money 2024: the Netherlands',
            "None, and a tenth of its buses idle, according to a customer's lawyer in October 2024 (j); new capital then "
            'averted bankruptcy (k)',
            f'{with_interval(ebusco["groningen_drenthe"]["out_by_noon"])} and '
            f'{with_interval(ebusco["connexxion"]["out_by_noon"])}',
        ),
        (
            'ISE, hybrid drives, bankrupt 2010 (l)',
            'Not known',
            f'{with_interval(ise_)}, unstable: {ise_["agencies"]} agencies',
        ),
        (
            'Proterra, bankrupt 2023',
            'The buyer, Phoenix, took on some warranties (m); in the inventory of 2025 Racine writes that it "no longer '
            'maintains an inventory of parts"',
            with_interval(proterra_['each_agency_alike']),
        ),
    ]
    return (
        'Who went on supplying parts after a maker failed, closed or left, and what became of the use of its buses',
        ['Maker', 'Supply of parts afterwards', "Change in use, relative to other makers' buses"],
        rows,
        'United States: distance in the first two available report years after against the last three before, each agency '
        'weighted alike. Netherlands: days on which a bus is in service by noon, after against before. The table sets '
        'published statements beside estimates from Supplementary Tables 20, 21, 23 and 33. It was drawn up when the '
        'estimates were known, and nine cases are too few for a test. '
        'Sources: (a) Bus maker Neoplan to shut down Colorado plant, *Metro Magazine*, 16 November 2005. '
        '(b) Neopart purchased by Pinon LLC, *Metro Magazine*, 16 October 2007. '
        '(c) Daimler Buses reconfigures operations in North America, press release, PR Newswire, 25 April 2012. '
        '(d) New Flyer announces acquisition of aftermarket parts business from Daimler Buses North America, Torys LLP, '
        'March 2013. '
        '(e) New Flyer announces the acquisition of North American Bus Industries, *Mass Transit*, 21 June 2013. '
        '(f) Nova Bus to cease bus production in the U.S. in early 2025, *Mass Transit*, 22 June 2023. '
        '(g) Rev Group to close ENC by the end of 2024, *Mass Transit*, 29 January 2024. '
        "(h) Van Hool's take-over by VDL: only 250 Belgian jobs remain, *newmobility.news*, 12 June 2024. "
        '(i) VDL "has not taken over the warranty obligations on Van Hool buses and coaches already delivered", '
        '*Sustainable Bus*, 8 July 2024. '
        '(j) Rekeningen bevroren en orders geannuleerd: cruciale week voor busbouwer Ebusco, *NOS*, 21 October 2024. '
        '(k) Bussenbouwer Ebusco haalt 36 miljoen euro op en voorkomt faillissement, *NOS*, 20 November 2024. '
        '(l) ISE files for Chapter 11, *socalTECH*, 11 August 2010. '
        '(m) Federal Transit Administration, Dear Colleague letter, 16 December 2025. '
        '(n) ElDorado National California to restart bus production under new ownership, *Sustainable Bus*, 24 April 2025.',
    )


def duties_given():
    r = load('duties')
    pooled, traded, by_length = r['pooled'], r['if_duties_were_traded'], r['finished_by_length']
    names = {
        'chicago': 'Chicago',
        'newyork40': 'New York, 40 ft',
        'newyork60': 'New York, 60 ft',
        'boston': 'Boston, 60 ft',
        'oakland': 'Oakland',
        'seattle40': 'Seattle, 40 ft',
        'seattle60': 'Seattle, 60 ft',
        'madison': 'Madison, 60 ft',
    }

    def pair(x, write):
        return f'{write(x["electric"])} / {write(x["other"])}'

    def finished(x):
        if x['electric']['duties'] < 5:
            return f'too few / {percent(x["other"]["finished"])}%'
        return f'{percent(x["electric"]["finished"])}% / {percent(x["other"]["finished"])}%'

    def part(x):
        return minus(percent_with_interval(x, 'share'))

    def ratio(limit, offer, fleet):
        return two(traded[limit][offer]['fleets'][fleet]['after'])

    def share_on_the_road(hour):
        clock = r['on_the_road']
        i = clock['from_hour'].index(hour)
        return ' / '.join(f'{percent(clock["all_fleets"][kind][i])}%' for kind in ('electric', 'combustion'))

    short, long = by_length['up_to_nine_hours'], by_length['over_nine_hours']
    in_four, in_twenty = traded['one_day_in_four'], traded['one_day_in_twenty']
    rows = [
        [
            name,
            f'{x["electric_buses"]} and {x["other_buses"]}, {x["days_read"]}',
            pair(x['hours_on_days_in_service'], one),
            pair(x['duties_begun_a_day'], two),
            pair(x['hours_a_duty_holds'], one),
            finished(short['fleets'][fleet]),
            finished(long['fleets'][fleet]),
            part(x['part_that_lies_in_the_duties_given']),
            two(in_four['any_duty']['fleets'][fleet]['now']),
            ratio('one_day_in_four', 'any_duty', fleet),
            ratio('one_day_in_twenty', 'any_duty', fleet),
        ]
        for fleet, name in names.items()
        for x in [r['fleets'][fleet]]
    ]
    mean_short, mean_long = short['mean_of_fleets'], long['mean_of_fleets']
    without, ny60 = long['mean_without_newyork60'], long['fleets']['newyork60']['electric']['duties']
    alike, by_plan = pooled['by_all_buses_that_day'], pooled['by_the_timetable_or_as_usual']
    rows.append(
        [
            'All, each fleet alike',
            *[NONE] * 4,
            f'{percent(mean_short["electric"]["value"])}% / {percent(mean_short["other"]["value"])}%',
            f'{percent(mean_long["electric"]["value"])}% / {percent(mean_long["other"]["value"])}%',
            part(alike['each_fleet_alike']['duties_given']),
            two(in_four['any_duty']['mean_of_fleets']['now']),
            two(in_four['any_duty']['mean_of_fleets']['after']),
            two(in_twenty['any_duty']['mean_of_fleets']['after']),
        ]
    )
    return (
        'Duties: are the days of electric buses shorter because of the duties they are given?',
        [
            'Fleet',
            'Buses, days read',
            'Hours a day',
            'Duties a day',
            'Hours held',
            'Done, up to 9 h',
            'Done, over 9 h',
            'Due to the duties given',
            'Miles, ratio now',
            'Trade, 1 in 4',
            'Trade, 1 in 20',
        ],
        rows,
        'Electric / comparison buses: number seen in service, hours on a day in service, duties begun a day, hours that a duty '
        'holds, share finished of duties that hold up to nine hours and of longer ones; then the part of the shorter hours that '
        'lies in the duties given. A duty is what one vehicle is meant to do between leaving the depot and coming back. Days '
        'read: every 10th day from 2023 on in Chicago; in Boston the sampled days of 2024 and 2025 on which an electric bus went '
        'out; every eighth day of autumn 2026 in New York, Oakland and Seattle; 6 to 20 December 2026 in Madison. The first '
        'bus seen on a duty has begun it, and has finished it if it was still on it half an hour before the end by the '
        'timetable (in Chicago and Boston, before the last report of any bus on it). A duty holds what all buses together ran on it '
        'that day. Hours on a day in service are the hours held by the duties begun that day times what comes of them, so the two '
        'parts add up in logs. Intervals from resampling buses; for all fleets from leaving out one city at a time. With each '
        f'electric bus alike the part is {part(alike["each_electric_bus_alike"]["duties_given"])}; with what the timetable gives a '
        'duty (in Chicago and Boston, the median of like days) it is '
        f'{part(by_plan["each_fleet_alike"]["duties_given"])}. The means of duties finished are over the six fleets with at least '
        f'five long duties of electric buses; without New York, 60 ft, which has {ny60} of them, those of long duties are '
        f'{percent(without["electric"])}% / {percent(without["other"])}%. Last columns: miles on a day in service over those of the comparison buses, now and '
        'if duties were traded. Every electric bus that went out may take one duty of a comparison bus that brings it more miles, '
        'within the miles and the hours that its series exceeds in one outing on one day in four or in twenty; the duty counts '
        f'for the part that electric buses run of duties of that length. That would close {part(in_four["any_duty"]["part_closed"])} '
        f'and {part(in_twenty["any_duty"]["part_closed"])} of the shortfall in miles, or '
        f'{part(in_four["on_routes_served"]["part_closed"])} and {part(in_twenty["on_routes_served"]["part_closed"])} with duties '
        'only on routes that electric buses of the fleet served on the days read. On weekdays, from eight in the morning, '
        f'{share_on_the_road(8)} of the electric / other buses in service that day are on the road, from noon '
        f'{share_on_the_road(12)}, from nine in the evening {share_on_the_road(21)} (each electric bus alike). '
        "Santa Monica's timetable leaves the duty blank, and for San Francisco no timetable of the days read was found.",
    )


def agency_notes():
    r, boston = load('recorded_reasons')['agency_notes'], load('long_absences')['boston']
    editions_ = r['by_edition']
    makers = r['makers_2025']
    parts, repair, recall = 'parts or support missing', 'fault or major repair', 'recall'
    waiting = 'waiting for waiver or disposal'

    def row(label, kind, value):
        return [label, *(value(x[kind]) for x in editions_.values())]

    def reason(name):
        return lambda x: x['by_reason'].get(name, 0)

    days = boston['in_long_absences']
    less_used = editions_['2025']['electric']['used_less_for_want_of_parts']
    return (
        "Buses described as out of service in agencies' notes to the federal inventory, by edition",
        ['', *editions_],
        [
            row('Battery-electric buses in the inventory', 'electric', lambda x: thousands(x['buses'])),
            row('Listed as inactive', 'electric', lambda x: thousands(x['idle'])),
            row('Of these, in fleets with a note', 'electric', lambda x: thousands(x['idle_with_a_note'])),
            row('Described as out of service, with a reason', 'electric', lambda x: x['described_as_out_of_service']),
            row('Parts or support missing', 'electric', reason(parts)),
            row('Fault or major repair, parts not named', 'electric', reason(repair)),
            row('Recall', 'electric', reason(recall)),
            row('Waiting for leave to dispose of the bus, nothing else named', 'electric', reason(waiting)),
            row(
                'Agencies naming missing parts or support', 'electric', lambda x: x['agencies_naming_parts_or_support']
            ),
            row('Combustion buses in the inventory', 'combustion', lambda x: thousands(x['buses'])),
            row('Listed as inactive', 'combustion', lambda x: thousands(x['idle'])),
            row('Of these, in fleets with a note', 'combustion', lambda x: thousands(x['idle_with_a_note'])),
            row('Parts or support missing', 'combustion', lambda x: x[parts]),
        ],
        'Full-size buses. A fleet listed as active counts when its note says that it is out of service. Makers '
        'in 2025: parts or support missing, '
        f'Proterra {makers[parts]["Proterra"]}, New Flyer {makers[parts]["New Flyer"]}, maker not given '
        f'{makers[parts]["not given"]} (Park City, which names "the vendor\'s bankruptcy"); '
        f'fault or major repair, Proterra {makers[repair]["Proterra"]} of {sum(makers[repair].values())}; recall, '
        f'Proterra {makers[recall]["Proterra"]} and New Flyer {makers[recall]["New Flyer"]}; '
        f'waiting for leave, all Proterra. {({3: "Three"})[less_used]} more Proterra buses were used less for '
        'want of parts. Notes may be carried over from one edition to the next. '
        "The coded notes and their full text are deposited as agency_notes_on_electric_buses.csv. Boston's note "
        'names buses 1296, 1297 and 1299 as waiting for parts; '
        f'from 1 February to 31 May 2025 they spent {days["1296"]}, {days["1297"]} and {days["1299"]} of '
        f'{boston["days"]} days in long absences, and buses 1295 and 1298, not named, {days["1295"]} and '
        f'{days["1298"]}.',
    )


def evaluation_logs():
    r, oakland = load('evaluation_logs'), load('oakland_by_technology')
    kinds = [r['added_up'][kind] for kind in ('electric', 'combustion')]
    causes = {
        'general bus maintenance': 'General bus maintenance (doors, axles, suspension and other faults)',
        'electric drive': 'Electric drive',
        'hybrid drive': 'Hybrid drive',
        'battery': 'Battery',
        'charging': 'Charging, bus or charger',
        'engine': 'Engine',
        'transmission': 'Transmission',
        'planned maintenance': 'Planned maintenance',
    }

    def lost(kind, cause):
        x = kind['causes'].get(cause)
        return f'{thousands(x["days"])} ({one(100 * x["share_of_planned"])}%)' if x else NONE

    def explained(name, x):
        speed = '' if x['speed'] is None else f' and {minus(percent(x["speed"]))}%'
        return f'{name} {percent(x["lost_days"])}%{speed}'

    fleets, gap = oakland['fleets'], oakland['against_diesel']

    def in_oakland(name):
        return (
            f'{name} buses were ready {percent(fleets[name]["ready"])}% of the time and ran '
            f'{thousands(fleets[name]["miles_per_bus"])} miles each'
        )

    def part(name):
        return f'{percent(gap[name]["share_of_gap_from_readiness"])}%'

    return (
        'Why planned bus-days were lost: logs of seven evaluated fleets added up, and readiness in Oakland',
        ['Cause', 'Battery-electric buses', 'Diesel, gas and hybrid buses'],
        [
            *([label, *(lost(kind, cause) for kind in kinds)] for cause, label in causes.items()),
            [
                'All lost days',
                *(
                    f'{thousands(k["lost"])} of {thousands(k["planned"])} ({one(100 * k["share_lost"])}%)'
                    for k in kinds
                ),
            ],
        ],
        'Bus-days, with the share of planned bus-days. Sources: Foothill Transit, Pomona (NREL/TP-5400-80022, '
        'Table 5); Foothill Transit, 40 ft depot buses (same report, Table 18); '
        'Duluth Transit (NREL/TP-5400-83038, Table 5); Long Beach Transit (NREL/TP-5400-75582); County '
        'Connection (NREL/TP-5400-72864, Table 2-5); King County Metro (FTA Report 0118, Table 3-4), against ten hybrids. '
        'Repair after accidents is not counted by the evaluators. General bus maintenance holds everything '
        'outside the other classes. '
        f'Proterra buses supply {percent(r["proterra_share_of_electric_days"])}% of the electric bus-days. '
        'Share of the gap in monthly miles that lost days explain, and lower average speed where given: '
        + '; '.join(explained(name, x) for name, x in r['share_of_gap_in_miles'].items())
        + '. The evaluators call the lower mileage a result of the planned operation of the fleets at Pomona, Long '
        'Beach, County Connection and King County. There the electric buses ran 1.20 times as far as three diesel buses, '
        'which were used on one route on weekdays only. In Oakland in 2025 (AC Transit, *Zero Emission Program Annual Progress Report*, 24 June '
        f'2026) {in_oakland("diesel")}, {in_oakland("battery-electric")}, and {in_oakland("hydrogen")}. Lack of '
        f'readiness explains {part("battery-electric")} of the gap to diesel buses for battery-electric and '
        f'{part("hydrogen")} for hydrogen buses.',
    )


def miami_dade():
    r = load('recorded_reasons')['miami_dade']
    makers = ('Proterra', 'New Flyer')
    labels = {
        'gearbox': 'Waiting for parts: gearbox',
        'battery': 'Waiting for parts: battery',
        'battery and gearbox': 'Waiting for parts: battery and gearbox',
        'other part': 'Waiting for parts: other',
        'warranty repair, part not named': 'Waiting for warranty repair',
    }
    proterra, new_flyer = r['county_report']['proterra'], r['county_report']['new_flyer']
    miles = r['miles_per_proterra_bus']
    return (
        'Miami-Dade: electric buses out of service on 1 March 2026, by cause',
        ['Cause', *makers],
        [
            *([label, *(r['reasons'][m].get(reason, 0) for m in makers)] for reason, label in labels.items()),
            ['Listed', *(r['listed'][m] for m in makers)],
        ],
        "From Attachment 2 of the county's report of 16 April 2026, which counts a bus as out of service after "
        '30 days. '
        f'The text of the report gives {proterra["out_of_service"]} of {proterra["fleet"]} Proterra buses out of '
        f'service and {new_flyer["in_service"]} of {new_flyer["fleet"]} '
        f'New Flyer buses in service ({percent(new_flyer["in_service"] / new_flyer["fleet"])}%). In the federal '
        f'inventory the Proterra buses ran {thousands(miles["2023"])} miles each in 2023, '
        f'{thousands(miles["2024"])} in 2024 and {thousands(miles["2025"])} in 2025.',
    )


# ---- after a maker fails


def proterra():
    r = load('proterra')
    age, test, la, trend = r['at_given_age'], r['agency_level_test'], r['los_angeles_record'], r['beyond_the_trend']
    rows = [
        ('Weighting each bus alike', r['each_bus_alike']),
        ('Weighting each agency alike', r['each_agency_alike']),
        ('Without Los Angeles', r['without_los_angeles']),
        ('Without BYD in the comparison', r['without_byd']),
        ('Only buses built to 2020', r['built_to_2020']),
        ('Only buses built to 2020, without Los Angeles', r['built_to_2020_without_los_angeles']),
        ('Buses still owned only', r['buses_still_owned']),
        ('Before the failure: 2022–2023 against 2019–2021, each bus alike', r['before_the_failure']['each_bus_alike']),
        (
            'Before the failure: 2022–2023 against 2019–2021, each agency alike',
            r['before_the_failure']['each_agency_alike'],
        ),
        ('Beyond a straight trend from 2018, each agency alike', trend['each_agency_alike']['break']),
        ('Beyond a straight trend from 2020, each agency alike', trend['each_agency_alike_from_2020']['break']),
        ('Beyond a straight trend from 2018, each bus alike', trend['each_bus_alike']['break']),
        ('Beyond a straight trend from 2018, without Los Angeles', trend['without_los_angeles']['break']),
        ('At a given age, each agency alike: Proterra', age['each_agency_alike']['proterra']),
        ('At a given age, each agency alike: other electric makers', age['each_agency_alike']['other_electric_makers']),
        ('  Proterra against these makers', age['each_agency_alike']['proterra_against_other_makers']),
        *(
            (f'{label}: {kind}', age[key][column])
            for label, key in {
                'The same, electric buses three to seven years old': 'ages_3_to_7',
                'At a given age, effects for each kind of bus at an agency instead of each fleet': 'across_build_years',
                'The same, electric buses three to seven years old, effects for each kind': 'across_build_years_ages_3_to_7',
            }.items()
            for kind, column in {
                'Proterra': 'proterra',
                'other electric makers': 'other_electric_makers',
                'Proterra against these makers': 'proterra_against_other_makers',
            }.items()
        ),
        ('At a given age, each bus alike: Proterra', age['each_bus_alike']['proterra']),
        ('  Proterra against other makers', age['each_bus_alike']['proterra_against_other_makers']),
        ('At a given age, each bus alike, without Los Angeles: Proterra', age['without_los_angeles']['proterra']),
        ('  Proterra against other makers', age['without_los_angeles']['proterra_against_other_makers']),
        *((f'Same test for {m}, still trading', x) for m, x in r['same_test_for_makers_still_trading'].items()),
        *((f'Each agency alike, {year} against 2023', x) for year, x in r['each_agency_alike_by_year'].items()),
    ]
    own, others = test['only_proterra'], test['only_other_makers']
    miles = la['miles_per_proterra_bus']
    before = [miles[year] for year in ('2022', '2023', '2024')]

    def rounded(value):
        return thousands(round(value, -2))

    return (
        'Proterra: distance in 2024–2025 against 2021–2023, relative to other battery buses',
        ['Specification', 'Ratio [95% interval]'],
        [
            *([label, with_interval(x)] for label, x in rows),
            *(
                [
                    f'Against combustion buses of the same age, {years} years old: {kind}, 2019–2023 and 2024–2025',
                    f'{with_interval(x["2019-2023"])} and {with_interval(x["2024-2025"])}',
                ]
                for kind, key in {'Proterra': 'proterra', 'other electric makers': 'other_electric_makers'}.items()
                for years, x in r['ratio_by_age'][key].items()
            ),
        ],
        f'Los Angeles reports {thousands(miles["2025"])} miles per Proterra bus in 2025, after '
        f'{rounded(min(before))} to {rounded(max(before))} in each of the three years before: '
        f'about {thousands(la["hours_a_day_needed_in_2025"])} hours of service a day at the average speed of the '
        f"city's local buses, on {two(la['kwh_per_mile_2025'])} kWh a mile. "
        'The record is implausible, so the estimate without it is the one to read when buses are weighted alike. '
        f'Without a model: at the median of {own["agencies"]} agencies with only Proterra electric buses, '
        f"distance relative to the agency's combustion buses fell to {two(own['median'])} of its earlier level, "
        f'against {two(others["median"])} at {others["agencies"]} agencies with only other makers (permutation p '
        f'= {test["permutation_p"]:.4f}); '
        f'it fell below half at {percent(own["share_below_half"])}% and {percent(others["share_below_half"])}%. '
        "The straight trend is fitted to the relative distance of Proterra's buses up to 2023 only: "
        f'{with_interval(trend["each_agency_alike"]["trend_a_year"])} a year from 2018, each agency alike.',
    )


def other_makers():
    r = load('other_makers')
    makers = r['by_maker']
    rows = {
        'Weighting each bus alike': 'each_bus_alike',
        'Weighting each agency alike': 'each_agency_alike',
        'Bus-type trends': 'trends_by_bus_type',
        'Buses built in the last seven years': 'built_in_last_seven_years',
        'Buses still owned only': 'buses_still_owned',
        'Four to seven years after, each bus alike': 'later_each_bus_alike',
        'Four to seven years after, each agency alike': 'later_each_agency_alike',
        'Only buses built to 2021, each agency alike': 'built_to_2021_each_agency_alike',
    }
    agencies, buses, beyond = r['together_each_agency_alike'], r['together_each_bus_alike'], r['proterra_beyond']
    exits = {'Neoplan USA': 2006, 'Orion': 2012, 'NABI': 2013, 'Nova': 2023, 'ENC': 2024}
    return (
        'Makers of diesel and gas buses that closed, were sold or announced their exit',
        ['Specification', *(f'{maker} ({year})' for maker, year in exits.items())],
        [
            *([label, *(ratio_or_dash(makers[m].get(key)) for m in exits)] for label, key in rows.items()),
            ['Buses of the maker held at the exit', *(thousands(makers[m]['buses_held_at_exit']) for m in exits)],
            ['Agencies', *(thousands(makers[m]['each_bus_alike']['agencies']) for m in exits)],
        ],
        'First two available report years after the exit against the last three before. In one model with errors '
        'clustered by agency across exits, each agency weighted alike: '
        f'all five {with_interval(agencies["all_five"])}; the three earlier exits '
        f'{with_interval(agencies["three_earlier"])}; Nova and ENC {with_interval(agencies["nova_and_enc"])}. '
        f"Proterra's change over that of the five: {with_interval(beyond['the_five'])}; over that of Nova and "
        f'ENC: {with_interval(beyond["nova_and_enc"])}. '
        'Four to seven years after, each agency alike, the three earlier exits together: '
        f'{with_interval(agencies["three_earlier_later_years"])}. '
        'Only agencies that held buses of the maker and of a comparison maker enter. '
        f'Weighting each bus alike: the three earlier exits {with_interval(buses["three_earlier"])}; Nova and ENC '
        f'{with_interval(buses["nova_and_enc"])}.',
    )


def ise():
    r = load('ise_drives')
    model, change = r['model'], r['agency_by_agency']
    columns = {
        'All ISE buses built 2004–2009': 'all_ise_buses',
        'ISE buses in Long Beach': 'long_beach_ise_buses',
        'Other buses in Long Beach built 1999–2009': 'long_beach_other_buses',
    }
    years = ('2009', '2010', '2011', '2012', '2014', '2015', '2017', '2018', '2019')

    def cell(column, year):
        x = r['mileage'][column].get(year)
        return f'{thousands(x["miles_per_bus"])} ({x["buses"]})' if x else NONE

    return (
        'Gasoline-electric hybrids with drives by ISE, bankrupt in August 2010: miles a year per bus',
        ['Report year', *columns],
        [[year, *(cell(column, year) for column in columns.values())] for year in years],
        'Number of buses in round brackets. The buses were built by New Flyer and NABI. The model used for bus '
        'makers gives '
        f'{with_interval(model["each_bus_alike"])} weighting buses alike and '
        f'{with_interval(model["each_agency_alike"])} weighting agencies alike, but rests on '
        f'{model["each_bus_alike"]["agencies"]} agencies, '
        'several with two to six such buses, and whether the decline began before 2010 is unclear (2007 against 2010: '
        f'{with_interval(model["each_agency_alike_2007"])}). '
        f'Agency by agency, the change relative to conventional buses was {two(change["ise"]["median"])} at the '
        f'median of {change["ise"]["agencies"]} agencies, '
        f'against {two(change["other_hybrids"]["median"])} for hybrids with other drives at '
        f'{change["other_hybrids"]["agencies"]} agencies. '
        'ISE hybrids thus lost ground to other hybrids, but the main fleets kept running.',
    )


def dutch_makers():
    r = load('dutch_makers')
    ebusco, out = r['ebusco'], r['share_out_by_noon']
    operators = {'both operators': 'both', 'Groningen–Drenthe': 'groningen_drenthe', 'Connexxion': 'connexxion'}

    def row(label, x):
        return [
            label,
            with_interval(x['out_by_noon']),
            with_interval(x['minutes_before_noon']),
            f'{x["buses"]} and {x["vdl_buses_compared"]}',
            f'{x["days_before"]} and {x["days_after"]}',
        ]

    def by_year(maker):
        def one_year(year, x):
            return f'{year} {two(x["ratio"])}' if x['low'] == x['high'] else f'{year} {with_interval(x)}'

        return ', '.join(one_year(year, x) for year, x in r['by_year'][maker].items())

    return (
        'Dutch buses whose maker stopped delivering parts or went bankrupt, after against before, relative to '
        'VDL electric buses of the same operator',
        [
            'Comparison',
            'In service by noon',
            'Minutes in service before noon',
            'Buses, and VDL buses compared',
            'Sampled days before and after',
        ],
        [
            *(row(f'Ebusco, {name}', ebusco['main'][key]) for name, key in operators.items()),
            row('Van Hool (hydrogen), Groningen–Drenthe', r['van_hool']),
            row('Van Hool, without its first year in service', r['van_hool_without_its_first_year']),
            *(
                row(f'Ebusco, {period}: {name}', ebusco[period][key])
                for period in ebusco
                if period != 'main'
                for name, key in operators.items()
            ),
        ],
        f'{r["sampled_days"]} sampled days, {r["first_day"]} to {r["last_day"]}, each to noon. Ebusco: before is '
        'up to June 2023, after is from January 2024. '
        'Van Hool: before and after April 2024. Poisson models with bus and operator-by-day effects, errors '
        'clustered by bus. '
        f"Before and after, Ebusco's buses were in service by noon on {percent(out['Ebusco']['before'])}% and "
        f"{percent(out['Ebusco']['after'])}% of days, VDL's on "
        f'{percent(out["VDL"]["before"])}% and {percent(out["VDL"]["after"])}%. Year by year, 2023 = 1: Ebusco, '
        f'both operators {by_year("ebusco")}; Van Hool {by_year("van_hool")}.',
    )


def toronto():
    r = load('toronto')
    groups = {
        'proterra': 'Proterra (25)',
        'new_flyer_electric': 'New Flyer (25)',
        'byd': 'BYD (10)',
        'hybrid_2018_19': 'Hybrids built 2018–2019 (255)',
    }
    change = r['change_relative_to_hybrids']
    return (
        'Toronto: days a year on which a bus appears in an incident that is not a fault of the vehicle, per bus',
        ['Year', *groups.values()],
        [
            *(
                [year, *(one(r['days_a_year_per_bus'][g].get(str(year), 0)) for g in groups)]
                for year in range(2020, 2027)
            ),
            [
                '2024–2025 against January 2021 to July 2023, relative to the hybrids',
                *(with_interval(change[g]) if g in change else '1' for g in groups),
            ],
        ],
        'Such incidents (security, emergencies, collisions, diversions, staff) happen to buses on the street, so '
        'their number traces use. '
        f'In 2021–2025 the electric buses appeared {two(r["electric_over_hybrid_2021_2025"])} times as often as '
        'the hybrids. The buses of the maker that failed did not fall behind those of the two that did not: '
        'this test does not repeat the US result. By 2026 the electric buses of all three makers had almost left '
        'the street: '
        f'{r["buses_seen_in_2026"]["new_flyer_electric"]} of 25 from New Flyer appear that year, none of the '
        'others. 2026 runs to November.',
    )


def further_checks():
    explained = load('shortfall')['share_of_gap_explained_by_availability']
    all_makers, others = explained['all_makers'], explained['without_proterra']
    first = load('finland_and_us_odometers')['finlands_first_electric_buses']
    california = 'survey_of_californian_agencies'
    return (
        'Further checks',
        ['Question', 'Result'],
        [
            [
                'How much of the gap is availability?',
                'Availability is 73% for battery buses against 87% for diesel buses in published evaluations, and 70% '
                'against 85% in a survey of Californian agencies '
                "(both from *Comprehensive Review of California's Zero-Emission Bus Program Readiness: Phase II Summary Report*, "
                f'2026). That accounts for {percent(all_makers["evaluations"])}% and '
                f'{percent(all_makers[california])}% of the gap since purchase, '
                f'and for {percent(others["evaluations"])}% and {percent(others[california])}% of the gap without '
                'Proterra.',
            ],
            [
                'What became of the first electric buses in Finland?',
                'The Finnish maker Linkker had ten electric buses in service in Helsinki in January 2019 (Yle, 3 January '
                '2019) and ceased operating in August 2023 (Yle, 24 October 2023). '
                f'At the end of 2018, {first["electric_buses_in_traffic_end_of_2018"]} electric buses were in traffic in '
                'the country. '
                'Of the full-size electric buses first used before 2019, '
                f'{first["of_electric_buses_first_used_before_2019_still_in_traffic"]} is still in traffic, a Linkker bus '
                'of 2016 registered anew in 2020; '
                'most other buses of those years still run. When and why they left is not recorded in the register.',
            ],
        ],
        '',
    )


# ---- state vehicles, other owners, and a rule


def vehicles_and_miles(x):
    miles = x['miles_a_year']
    return [
        thousands(x['electric_vehicles']),
        thousands(x['other_vehicle_years']),
        f'{thousands(miles["electric"])} and {thousands(miles["other"])}',
    ]


def state_vehicles():
    r, log = load('state_vehicles'), load('state_fleet_log')
    rows = [
        ('All, 2022–2025', r['all']),
        ('Against combustion vehicles only', r['against_combustion_only']),
        ('Against hybrids', r['against_hybrids']),
        ('Against plug-in hybrids', r['against_plug_in_hybrids']),
        ('Same class and postcode', r['same_postcode']),
        ('Same class, use and postcode', r['same_postcode_and_use']),
        ('Same size of vehicle and use', r['same_size_of_vehicle']),
        ('Exactly the same age, class and use', r['exactly_the_same_age']),
        ('All, not adjusted for age', r['not_adjusted_for_age']),
        ('Cars', r['by_class']['car']),
        ('Small and midsize cars', r['small_and_midsize_cars']),
        ('Sport utility vehicles', r['by_class']['suv']),
        ('Pickups', r['by_class']['pickup']),
        ('Models rated above 200 miles a charge', r['long_range']),
        ('Models of shorter range', r['short_range']),
        ('Without the transportation department', r['without_the_department_of_transportation']),
        ('First full year after delivery', r['first_full_year']),
        ('Second to eighth year', r['later_years']),
        ('All usable editions since 2016', r['all_years_since_2016']),
        *r['by_year'].items(),
    ]
    odometer = log['filed_miles_against_odometers_at_disposal']
    at_disposal = 'odometer_miles_a_year_at_the_same_agencies'
    agencies = '; '.join(
        f'{name.split(",")[0]} {two(x["ratio_of_means"])}'
        for name, x in sorted(r['by_agency'].items(), key=lambda item: -item[1]['electric_vehicle_years'])
    )
    lifetime = log['agency_years_with_lifetime_readings']
    plain, cars = r['by_class_not_adjusted_for_age'], r['cars_of_the_department_of_transportation_2025']
    suv = r['suv_leaving_out_one_agency_at_a_time']
    return (
        "Electric cars, sport utility vehicles and pickups of California's state agencies",
        [
            'Comparison',
            'Ratio [95% interval]',
            'Agencies',
            'Electric vehicles',
            'Other vehicle-years',
            'Miles a year, electric and others',
        ],
        [[name, with_interval(x), x['agencies'], *vehicles_and_miles(x)] for name, x in rows],
        'Vehicles with an engine (combustion, hybrid, plug-in hybrid) of the same agency, year, class and use unless '
        'stated, with effects for years since delivery by year. Patrol cars, ambulances and fire engines are left out. '
        f'In the edition of 2021 {percent(log["edition_2021_against_2020"]["share_repeated"])}% of vehicles repeat the '
        f'miles of 2020, in that of 2019 {percent(log["edition_2019_against_2018"]["share_repeated"])}% repeat 2018; '
        f'neither is used. Lifetime readings were found, outside 2019, in {len([k for k in lifetime if "2019" not in k])} '
        'agency-years. '
        'Median of filed yearly miles over the yearly miles that follow from the odometer at disposal: '
        f'{two(odometer["combustion"]["median_filed_over_odometer"])} for {thousands(odometer["combustion"]["vehicles"])} '
        f'combustion vehicles and {two(odometer["electric"]["median_filed_over_odometer"])} for '
        f'{odometer["electric"]["vehicles"]} electric ones, which had run {thousands(odometer["electric"][at_disposal])} '
        f'miles a year by their odometers, against {thousands(odometer["combustion"][at_disposal])} for combustion '
        'vehicles of the same agencies. Mean miles of electric over other vehicles, not adjusted, at agencies with 20 or '
        f'more vehicle-years of both: {agencies}. Not adjusted for age, the ratio is {with_interval(plain["car"])} for cars, '
        f'{with_interval(plain["suv"])} for sport utility vehicles, of which hardly any others are of the same age and most '
        'others at the transportation department are a larger model (Chevrolet Tahoe); their ratio rests on '
        f'{IN_WORDS[suv["agencies"]]} agencies, and leaving out one at a time widens its interval to {interval(suv)}. It is '
        f'{with_interval(plain["pickup"])} for pickups. The transportation department has no other cars of the age of most of its '
        f'electric ones either; in 2025 its {cars["electric"]["cars"]} electric cars, {cars["electric"]["age"]:.1f} years '
        f'old on average, ran {two(cars["electric"]["miles"] / cars["other"]["miles"])} of the miles of its '
        f'{cars["other"]["cars"]} others, {cars["other"]["age"]:.1f} years old.',
    )


def israel():
    r = load('israel_odometers')
    rows = [
        ('City buses built 2018–2025, against diesel', r['against_diesel']),
        ('The same, against diesel and gas', r['against_diesel_and_gas']),
        ('Against diesel in the same cluster of lines', r['same_cluster_of_lines']),
        ('Built 2022–2025, against diesel', r['built_since_2022_against_diesel']),
        ('Built 2022–2025, against diesel and gas', r['built_since_2022_against_diesel_and_gas']),
        *((f'Built {year}, against diesel', x) for year, x in r['by_build_year'].items()),
    ]
    return (
        'Israel: odometers of electric and other city buses',
        [
            'Comparison',
            'Ratio [95% interval]',
            'Electric buses',
            'Other buses',
            'Kilometres a year, electric and others',
        ],
        [
            [
                name,
                with_interval(x),
                thousands(x['electric_buses']),
                thousands(x['other_buses']),
                f'{thousands(x["km_a_year"]["electric"])} and {thousands(x["km_a_year"]["other"])}',
            ]
            for name, x in rows
        ],
        f'{thousands(r["electric_buses_listed"])} of {thousands(r["buses_listed"])} buses in public transport were electric '
        'on 22 December 2026. Effects for operator by build year and for size by build year, errors clustered by '
        f'{r["against_diesel"]["agencies"]} operators. Kilometres a year count from the middle of the build year. '
        'Before 2022 operators had few electric buses.',
    )


def owners():
    r = load('owners_in_new_york')
    sizes, over, teslas = r['vehicles'], r['government_over_private'], r['share_of_teslas']

    def model(name, x):
        return f'{name}: ' + ', '.join(
            f'{owner} {thousands(q["miles_a_year"])} ({q["vehicles"]})' for owner, q in x.items()
        )

    def row(owner, name):
        size = sizes[owner]
        return [
            name,
            *(with_interval(r[key][owner]) for key in ('electric_over_other', 'without_regions', 'same_station')),
            f'{thousands(size["electric"]["vehicles"])} and {thousands(size["other"]["vehicles"])}',
            f'{thousands(size["electric"]["miles_a_year"])} and {thousands(size["other"]["miles_a_year"])}',
        ]

    return (
        'New York State: electric against other cars and sport utility vehicles, by owner',
        [
            'Owner',
            'Ratio [95% interval]',
            'Without regions',
            'Same station',
            'Electric and other vehicles',
            'Miles a year, electric and others',
        ],
        [
            row('private', 'Private'),
            ['  Teslas only', with_interval(r['by_make']['private Teslas']), NONE, NONE, NONE, NONE],
            ['  Other makes', with_interval(r['by_make']['private cars of other makes']), NONE, NONE, NONE, NONE],
            row('ride-hail', 'Ride-hail'),
            row('government', 'Governments, state and local'),
        ],
        'Miles between the first and the last inspection, at least 200 days apart, vehicles built from 2016 on. Effects for '
        'body type by build year and for body type by owner by region; errors clustered by '
        f'{r["electric_over_other"]["stations"]} stations. Governments: every vehicle with a mark of government, the police '
        'included; police models are left out, and with them the ratio would be '
        f'{with_interval(r["with_police_models"]["government"])}. Others: random stations. Teslas are '
        f'{percent(teslas["private"])}% of private, {percent(teslas["ride-hail"])}% of ride-hail and '
        f'{percent(teslas["government"])}% of government electric cars. Ratio of governments over that of private owners: '
        f'{with_interval(over["all"])}; without Teslas {with_interval(over["without_teslas"])}; on the four models that '
        f'governments own most ({", ".join(r["most_common_models_of_governments"])}) '
        f'{with_interval(over["most_common_models_of_governments"])}. Over that of ride-hail cars: '
        f'{with_interval(r["government_over_ride_hail"])}. Miles a year by model, with the number of cars in brackets: '
        + '; '.join(model(name, x) for name, x in r['same_model'].items())
        + '.',
    )


def massachusetts():
    r, crude = load('owners_in_massachusetts'), load('owners_in_new_york')['as_in_massachusetts']
    against, one_out, miles = r['against'], r['leaving_out_one_municipality_at_a_time'], r['miles_a_year']
    in_boston = r['share_of_electric_cars_in_boston']

    def cell(x):
        return with_interval(x) if 'ratio' in x else NONE

    def by_year(use):
        return ', '.join(f'{two(x[use]["ratio"])} in {year}' for year, x in r['by_year'].items() if 'ratio' in x[use])

    return (
        'Massachusetts: electric against other cars by use, 2023–2025',
        [
            'Use',
            'Against all others',
            'Against cars with an engine only',
            'Against hybrids',
            'Against plug-in hybrids',
            'Two to five years old, against all others',
            'Electric and other car-years',
            'Miles a year, electric and engine only',
        ],
        [
            [
                use.capitalize(),
                *(cell(against[others][use]) for others in ('all_others', 'combustion', 'hybrids', 'plug_in_hybrids')),
                cell(r['two_to_five_years_old'][use]),
                f'{thousands(against["all_others"][use]["electric_car_years"])} and '
                f'{thousands(against["all_others"][use]["other_car_years"])}',
                f'{thousands(miles[use]["electric"])} and {thousands(miles[use]["combustion"])}',
            ]
            for use in ('private', 'commercial', 'municipal', 'state')
        ],
        'Light vehicles of the census type "passenger" (cars, sport utility vehicles and pickups) registered on 1 October of '
        'each year; effects for municipality and for age class by year, errors clustered by municipality. A dash means fewer '
        'than ten municipalities with both kinds of car. The census gives neither make nor body type, and patrol cars are among '
        'the others, so public cars are not compared like with like, and only the ratio of private cars is used in the text. '
        'New York shows what such a crude comparison does. There, against cars with an engine only and with effects for region '
        f'and for age class by year, it gives {with_interval(crude["private"])} for private cars, close to the full model in '
        f'Supplementary Table 25, but {with_interval(crude["government"])} for government cars; without police models that is '
        f'{with_interval(crude["government_without_police_models"])}, and within body types as well '
        f'{with_interval(crude["government_without_police_models_by_body_type"])}. Commercial vehicles of '
        'the census type "anonymous" are left out, 1,905 electric ones against 1,391 of the type "passenger". Leaving out one '
        f'municipality at a time gives wider intervals against all others: {interval(one_out["all_others"]["municipal"])} for '
        f'municipal cars and {interval(one_out["all_others"]["state"])} for those of the state; against plug-in hybrids '
        f'{interval(one_out["plug_in_hybrids"]["municipal"])} and {interval(one_out["plug_in_hybrids"]["state"])}. Of the '
        f'electric cars of the state {percent(in_boston["state"])}% are registered in Boston. By year, against all others: '
        f'private {by_year("private")}; municipal {by_year("municipal")}; state {by_year("state")}.',
    )


def in_points(x):
    return minus(f'{100 * x["jump"]:+.1f} {between(100 * x["low"], 100 * x["high"], one)}')


def in_change(x):
    return f'{in_points(x)}%'


def minimum_mileage():
    r = load('minimum_mileage_rule')
    tests = [
        ('Next edition, all seven pairs', r['next_edition']),
        ('The same, within 15% of the line', r['next_edition_narrower_window']),
        *((en_dash(pair), x) for pair, x in r['by_pair'].items()),
        ('Two years later', r['two_years_later']),
        ('Electric vehicles only, next edition', r['electric_only']),
    ]
    below = r['below_the_minimum_by_year']
    crowding, meaningless = r['crowding'], r['lines_without_meaning']
    changes = [100 * x for x in meaningless['changes'].values()]
    before, latest = r['before_the_stricter_text'], r['under_the_stricter_text']
    single = [
        (en_dash(pair), line, x[line]['miles_next'])
        for pair, x in r['by_pair'].items()
        for line in ('at_the_minimum', 'at_three_quarters')
    ]
    apart = [
        f'{pair} {line.replace("_", " ").replace("three quarters", "three-quarters of it")}'
        for pair, line, x in single
        if x['low'] > 0 or x['high'] < 0
    ]
    fate = r['what_becomes_of_them']
    fall, log = r['fall_from_2023_to_2024'], load('state_fleet_log')
    new, filed = fall['its_cars_delivered_in_2022'], log[f'same_combustion_vehicles_of_the_{TRANSPORTATION}']['miles']
    higher = filed['2024'] / ((filed['2023'] + filed['2025']) / 2)

    def shares(drive):
        return ', '.join(f'{percent(x["share"])}% in {year}' for year, x in below[drive].items())

    return (
        "California's minimum mileage: vehicles just below a line against vehicles just above it",
        [
            'Sample',
            'At the minimum: miles a year',
            'Still in the fleet, points',
            'At three-quarters of it: miles a year',
            'Still in the fleet, points',
            'Vehicles with miles, at each line',
        ],
        [
            [
                name,
                *(
                    cell
                    for line in ('at_the_minimum', 'at_three_quarters')
                    for cell in (
                        in_change(x[line]['miles_next']),
                        in_points(x[line]['kept']) if 'kept' in x[line] else NONE,
                    )
                ),
                ' and '.join(
                    thousands(x[line]['miles_next']['observations']) for line in ('at_the_minimum', 'at_three_quarters')
                ),
            ]
            for name, x in tests
        ],
        'Regression discontinuity: a straight line on either side, triangular weights, within 25% of the minimum unless '
        'stated; errors clustered by vehicle. Cars, sport utility vehicles, pickups, vans and trucks in ordinary use. The '
        f'same test at {meaningless["lines"]} lines without meaning (50% and 130–200% of the minimum) gives changes in miles '
        f'between {minus(f"{min(changes):+.1f}")}% and {max(changes):+.1f}%, with a standard deviation of the t values of '
        f'{two(meaningless["standard_deviation_of_t"])}. Vehicles just below against just above, in bins of 1% at '
        f'lines that are not round numbers: {in_change(crowding["at_the_minimum"])} at the minimum, '
        f'{in_change(crowding["at_three_quarters"])} at three-quarters of it. Of the {len(single)} changes in miles for single '
        f'pairs, the interval excludes zero for {", ".join(apart)}, where vehicles below the line ran less, not more. That is the only '
        'pair under the stricter text of the rule; with windows of 10–40% its change is '
        f'{minus(percent(max(x["jump"] for x in latest["windows"].values())))}% to '
        f'{minus(percent(min(x["jump"] for x in latest["windows"].values())))}%, and in miles themselves '
        f'{in_points(latest["share_of_the_minimum"])} points of the minimum. The six pairs before give '
        f'{in_change(before["at_three_quarters"]["miles_next"])} at three-quarters. '
        f'Cars, sport utility vehicles and pickups below their minimum: electric {shares("electric")}; combustion '
        f'{shares("combustion")}. Of electric vehicles below it in 2018–2024, {percent(fate["electric"]["kept_if_below"])}% '
        f'were in the fleet one edition later, and {percent(fate["electric"]["below_again_if_kept"])}% of these were below it '
        f'again; for combustion vehicles {percent(fate["combustion"]["kept_if_below"])}% and '
        f'{percent(fate["combustion"]["below_again_if_kept"])}%. The editions of 2016–2018 record no departures. '
        'The fall in the share of electric vehicles below their minimum from 2023 to 2024 comes from the transportation '
        f'department ({percent(fall[TRANSPORTATION]["2023"])}% to {percent(fall[TRANSPORTATION]["2024"])}%); elsewhere the '
        f'share was {percent(fall["elsewhere"]["2023"])}%, {percent(fall["elsewhere"]["2024"])}% and '
        f'{percent(fall["elsewhere"]["2025"])}% in 2023, 2024 and 2025. The {new["2023"]["cars"]} electric cars that the '
        f'department received in 2022 ran {thousands(new["2023"]["miles"])} miles in their first full year and '
        f'{thousands(new["2024"]["miles"])} in the next, and its miles for 2024 are {percent(higher - 1)}% above the mean of '
        '2023 and 2025 for the same combustion vehicles too. The test at the line would not show a department that '
        'raises the use of all its electric vehicles at once.',
    )


def fisker():
    r = load('fisker')
    hail, private, plain = r['ride_hail'], r['private'], r['private_without_teslas']
    settled, engines = hail['against_other_electric'], hail['against_cars_with_an_engine']
    seen = hail['seen_again_since_april_2026']
    return (
        "Fisker's electric cars in New York after the bankruptcy of June 2024",
        [
            'Ride-hail cars, quarter',
            'Fisker, miles a year',
            'Other electric',
            'With an engine',
            'Fisker over other electric',
        ],
        [
            *(
                [
                    f'{quarter[:4]}, {quarter[4:]}',
                    *(thousands(x['miles_a_year'][g]) for g in ('Fisker', 'other electric', 'with an engine')),
                    with_interval(x['against_other_electric']),
                ]
                for quarter, x in hail['by_quarter'].items()
            ),
            ['Since July 2025', NONE, NONE, NONE, with_interval(settled)],
        ],
        f'Ride-hail: {thousands(settled["fisker_cars"])} Fisker cars and {thousands(settled["other_cars"])} other electric cars '
        'built from 2022 on; effects for the quarter, errors clustered by car. Against cars with an engine: '
        f'{with_interval(engines)}; against electric cars other than Teslas: '
        f'{with_interval(hail["against_other_electric_without_teslas"])}. Of the cars seen before July 2025, {percent(seen["Fisker"]["share"])}% of the Fiskers and '
        f'{percent(seen["other electric"]["share"])}% of the other electric cars were inspected again after March 2026. '
        f'Private owners: {private["fisker_cars"]} Fisker cars ran {thousands(private["miles_a_year"]["Fisker"])} miles a year, '
        f'{thousands(private["other_cars"])} other electric sport utility vehicles built in 2023 '
        f'{thousands(private["miles_a_year"]["other electric"])}: {with_interval(private)}, with an interval from resampling '
        f'cars; against the {thousands(plain["other_cars"])} that are not Teslas {with_interval(plain)}.',
    )


TABLES = [
    in_2025,
    technologies,
    by_country,
    finland_and_us,
    denmark,
    israel,
    positions,
    positions_against_inventory,
    absences,
    autumn_2026,
    parts_of_the_gap,
    netherlands,
    one_week,
    duties_given,
    share_and_need,
    spare_buses,
    replacement,
    agency_notes,
    evaluation_logs,
    proterra,
    other_makers,
    support_after_exits,
    dutch_makers,
    state_vehicles,
    owners,
    massachusetts,
    editions,
    since_purchase,
    age_and_experience,
    further_checks,
    toronto,
    miami_dade,
    ise,
    fisker,
    minimum_mileage,
]


def markdown(number, title, header, rows, note):
    lines = [
        f'\n## Supplementary Table {number}. {title}\n',
        f'| {" | ".join(header)} |',
        '|' + '---|' * len(header),
        *(f'| {" | ".join(str(cell) for cell in row)} |' for row in rows),
    ]
    if note:
        lines.append(f'\n{note}')
    return '\n'.join(lines)


def main():
    tables = [markdown(number, *table()) for number, table in enumerate(TABLES, start=1)]
    (RESULTS / 'supplementary_tables.md').write_text('\n'.join([HEADING, *tables]) + '\n', encoding='utf8')
    print(f'written: results/supplementary_tables.md, {len(tables)} tables')


if __name__ == '__main__':
    main()
