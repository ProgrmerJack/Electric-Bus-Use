"""Rebuild every number that the paper reports from the stored results, and list them with their source.

Reads   results/*.json and, if they are there, manuscript/main.tex and supplementary.tex
Writes  docs/FINDINGS.md: the statements of the paper that carry a result, each with the file and key it comes from

Each statement below is put together from the results, in the words of the paper. If the text of the paper is
present, every statement must appear in it word for word; numbers in the text that no statement covers are
printed, so that none slips in unchecked. The exit code is 1 if anything does not match.
"""

import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from paths import DOCS, MANUSCRIPT
from storage import load
from text import between, interval, minus, one, percent, percent_with_interval, span, thousands, two, with_interval

KM_PER_MILE = 1.609344
FIVE_FLEETS = ('chicago', 'newyork40', 'newyork60', 'sanfrancisco', 'boston')
AUTUMN_FLEETS = ('oakland', 'santamonica', 'seattle40', 'seattle60', 'madison')
NOT_AWAY = ('santamonica', 'madison')  # fleets whose electric buses are in long absences no more often than others
LINKS = ('long_absences', 'kept_in_on_other_days', 'shorter_hours', 'lower_speed')
ISRAEL = ('against_diesel', 'against_diesel_and_gas', 'same_cluster_of_lines', 'built_since_2022_against_diesel')
IN_WORDS = {1: 'one', 2: 'two', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}


def nearest(value, digits=-3):
    return f'{round(value, digits):,.0f}'


def change(estimate):
    """Change in percent implied by a ratio."""
    return minus(percent(estimate['ratio'] - 1))


def percent_span(values):
    return span(values, percent)


def ten_fleets():
    """Bus positions of the ten fleets that have a comparison, and their windows of absences."""
    positions, absences = load('bus_positions'), load('long_absences')
    return (
        {**positions['fleets'], **{fleet: positions['autumn_2026'][fleet] for fleet in AUTUMN_FLEETS}},
        {fleet: {**absences['windows'], **absences['autumn_2026']}[fleet] for fleet in (*FIVE_FLEETS, *AUTUMN_FLEETS)},
    )


def buses_compared():
    """Electric buses of the ten fleets that have a comparison."""
    return sum(x['electric_buses'] for x in ten_fleets()[0].values())


def buses_followed():
    """The same with Missoula, which has none."""
    return buses_compared() + load('bus_positions')['autumn_2026']['missoula']['electric_buses']


def miles_on_a_day_out():
    """Of a combustion bus in the third of agencies with the shortest duties."""
    r = load('what_holds_the_gap')
    return (
        r['by_length_of_duties']['short']['miles_a_day_per_bus']['combustion'] / r['comparison_buses_days_in_service']
    )


def longest_day(fleet):
    """Of the electric buses of a fleet; the farthest-running series counts."""
    return max(x['longest_day'] for x in load('what_holds_the_gap')['range'][fleet]['series'].values())


def change_at_each_age(proterra, kind):
    by_age = proterra['ratio_by_age'][kind].values()
    return [x['2024-2025']['ratio'] / x['2019-2023']['ratio'] - 1 for x in by_age]


def share_with_interval(x):
    """39 [26, 52]%"""
    return minus(percent_with_interval(x, 'share'))


# ---- the statements: section of the paper, words of the paper, source in results/


def abstract():
    p, state = load('since_purchase')['all_makers'], load('state_vehicles')['all']
    by_odometer = load('finland_and_us_odometers')['united_states_built_2022_to_2024']
    return [
        (
            f'have covered {percent(p["ratio"])}% (95% interval {percent(p["low"])}–{percent(p["high"])}%) of the '
            'distance of combustion buses bought beside them',
            'since_purchase: all_makers',
        ),
        (
            f'Estimates that assume equal distance overstate the carbon avoided {one(1 / p["ratio"])}-fold',
            'since_purchase: all_makers; shortfall: carbon',
        ),
        (
            f'By odometer, electric buses built since 2022 have run {percent(by_odometer["ratio"])}% as far as others in the '
            f'United States and {percent(load("israel_odometers")["built_since_2022_against_diesel"]["ratio"])}% in Israel',
            'finland_and_us_odometers: united_states_built_2022_to_2024; israel_odometers: built_since_2022_against_diesel',
        ),
        (
            f"California's electric state vehicles lag too ({percent(state['ratio'])}%), New York's electric government cars less clearly",
            'state_vehicles: all; owners_in_new_york: electric_over_other',
        ),
    ]


def ratios_abroad(samples=(('scheduled_service_only', 'all_route_licences'), ISRAEL)):
    """Two decimals first, as printed, for seven countries, with every version reported for Denmark and Israel."""
    statistics = load('national_statistics')
    ratios = [
        statistics['netherlands']['2025']['ratio'],
        statistics['sweden']['2025']['ratio'],
        statistics['norway']['2025']['ratio'],
        statistics['france']['2024']['ratio'],
        load('finland_and_us_odometers')['finland']['same_municipality']['ratio'],
        *(load('denmark_odometers')[sample]['ratio']['ratio'] for sample in samples[0]),
        *(load('israel_odometers')[sample]['ratio'] for sample in samples[1]),
    ]
    return [round(ratio, 2) for ratio in ratios]


def part_that_goes_without_proterra(estimates):
    """By how much the log of the ratio shrinks when Proterra's buses are left out."""
    return 1 - math.log(estimates['without_proterra']['ratio']) / math.log(estimates['all_makers']['ratio'])


def since_purchase():
    r, now = load('since_purchase'), load('in_2025')
    p = r['all_makers']
    bought, miles = p['buses_bought'], p['miles_per_bus_bought_and_year']
    trend = r['change_in_ratio_per_later_build_year']
    by_build_year = [x['ratio'] for x in r['by_build_year'].values()]
    makers = now['by_maker']
    return [
        (
            f'The {p["agencies"]} agencies that bought both kinds of bus in 2017–2022 acquired '
            f'{thousands(bought["electric"])} battery-electric and {thousands(bought["combustion"])} combustion buses',
            'since_purchase: all_makers',
        ),
        (
            f'each electric bus covered {thousands(miles["electric"])} miles a year and each combustion bus '
            f'{thousands(miles["combustion"])}',
            'since_purchase: all_makers',
        ),
        (
            f'electric buses ran {with_interval(p)} of the distance (brackets give 95% intervals throughout)',
            'since_purchase: all_makers',
        ),
        (
            f'Without buses by Proterra the ratio is {with_interval(r["without_proterra"])}',
            'since_purchase: without_proterra',
        ),
        (
            f'One combustion bus did the work of {one(load("shortfall")["electric_buses_per_combustion_bus"])} electric ones',
            'shortfall: electric_buses_per_combustion_bus',
        ),
        (
            f'The ratio is {two(min(by_build_year))}–{two(max(by_build_year))} by build year, with later years somewhat better '
            f'(+{change(trend)} {between(trend["low"] - 1, trend["high"] - 1, percent)}% a year) but no gain after 2020; '
            f'buses built in 2022–2024 stand at {with_interval(r["built_2022_to_2024"])}',
            'since_purchase: by_build_year, change_in_ratio_per_later_build_year, built_2022_to_2024',
        ),
        (
            f'electric buses built in 2016–2022 ran {with_interval(now["all_makers"])} of the distance of their combustion '
            'counterparts',
            'in_2025: all_makers',
        ),
        (
            f'and {percent(now["agency_by_agency"]["share_at_or_above_one"])}% reached parity',
            'in_2025: agency_by_agency',
        ),
        (
            f'The ratio was {two(makers["Gillig"]["ratio"])} for Gillig, {two(makers["BYD"]["ratio"])} for BYD, '
            f'{two(makers["New Flyer"]["ratio"])} for New Flyer and {two(makers["Proterra"]["ratio"])} for Proterra',
            'in_2025: by_maker',
        ),
        (
            f'The ratio is {with_interval(r["owned_by_a_public_agency"])} both for buses owned by a public agency and '
            'without agencies whose fleets report more miles than their service returns allow',
            'since_purchase: owned_by_a_public_agency, service_returns',
        ),
        (
            f'the logarithm of the ratio is {percent(part_that_goes_without_proterra(r))}% smaller since purchase and '
            f'{percent(part_that_goes_without_proterra(now))}% smaller in 2025',
            'since_purchase, in_2025: all_makers, without_proterra',
        ),
    ]


def state_vehicles():
    r = load('state_vehicles')
    everything, by_year = r['all'], r['by_year']
    return [
        (
            f'its {thousands(everything["electric_vehicles"])} electric cars, sport utility vehicles and pickups, at '
            f'{everything["agencies"]} agencies, ran {with_interval(everything)} of the distance of vehicles with an engine of '
            'the same class and use at the same agency, adjusted for age',
            'state_vehicles: all',
        ),
        (
            f'the ratio is {two(r["exactly_the_same_age"]["ratio"])} among vehicles of exactly the same age, and '
            f'{with_interval(r["long_range"])} for models rated above 200 miles a charge',
            'state_vehicles: exactly_the_same_age, long_range',
        ),
        (
            f'The ratio rose from {two(by_year["2016"]["ratio"])} in 2016 to {two(by_year["2022"]["ratio"])} in 2022 and has not '
            'risen since',
            'state_vehicles: by_year',
        ),
    ]


def technologies():
    r = load('earlier_technologies')
    battery, pooled = r['battery_against_diesel'], r['pooled']
    highest = max(x['ratio'] for x in battery.values())

    def a_year(sample):
        x = load('age_and_experience')[sample]['yearly_change_in_ratio_ages_1_to_6']
        return minus(f'{percent(x["ratio"] - 1)} {between(x["low"] - 1, x["high"] - 1, percent)}%')

    return [
        (
            f'Hybrid buses up to six years old ran {with_interval(pooled["hybrid_or_dual_fuel_2004_2012"])} of the '
            'distance of comparable diesel buses in 2004–2012',
            'earlier_technologies: pooled',
        ),
        (
            f'natural-gas buses, already common in 2002, {with_interval(pooled["gas_2002_2007"])} in 2002–2007',
            'earlier_technologies: pooled',
        ),
        (
            f'their ratio to diesel was {two(battery["2018"]["ratio"])} in 2018, {two(battery["2020"]["ratio"])} '
            f'in 2020 and {two(battery["2025"]["ratio"])} in 2025, and never above {two(highest)}',
            'earlier_technologies: battery_against_diesel',
        ),
        (
            'Without Proterra the ratio to all combustion buses may be rising slowly, by '
            f'{a_year("without_proterra")} a year since 2018, against {a_year("all_makers")} for all makers',
            'age_and_experience: yearly_change_in_ratio_ages_1_to_6',
        ),
    ]


def other_countries():
    r, israel = load('national_statistics'), load('israel_odometers')
    odometers, danish = load('finland_and_us_odometers'), load('denmark_odometers')
    finnish, us = odometers['finland'], odometers['united_states']

    def in_2025(country):
        return two(r[country]['2025']['ratio'])

    def over_years(country, first, last):
        return span([r[country][str(year)]['ratio'] for year in range(first, last + 1)], two)

    def kilometres(country, fuel='electric'):
        return nearest(r[country]['2025'][f'{fuel}_km'])

    before_2020 = span([x['ratio'] for year, x in r['united_states'].items() if int(year) < 2020], two)
    return [
        (
            f'US electric buses ran {in_2025("united_states")} of the distance of diesel buses in 2025, against '
            f'{in_2025("netherlands")} in the Netherlands, {in_2025("sweden")} in Sweden and {in_2025("norway")} in '
            'Norway',
            'national_statistics',
        ),
        (f'French city buses reached {two(r["france"]["2024"]["ratio"])} in 2024', 'national_statistics: france'),
        (
            f'In 2025 the average electric bus ran {kilometres("netherlands")} km in the Netherlands and {kilometres("sweden")} in Sweden, '
            f'as far as the average US diesel bus ({kilometres("united_states", "diesel")}) or further, against '
            f'{kilometres("united_states")} in the United States',
            'national_statistics: netherlands, sweden, united_states',
        ),
        (
            f'The Dutch ratio was {over_years("netherlands", 2018, 2020)} until 2020 and '
            f'{over_years("netherlands", 2021, 2025)} since, the US one {before_2020} before 2020 and '
            f'{over_years("united_states", 2020, 2025)} since',
            'national_statistics: netherlands, united_states',
        ),
        (
            f'at equal age the ratio is {two(finnish["same_municipality"]["ratio"])} in Finland, '
            f'{two(danish["scheduled_service_only"]["ratio"]["ratio"])} in Denmark and '
            f'{two(israel["against_diesel"]["ratio"])} in Israel, against '
            f'{two(us["all makers"]["same_agency"]["ratio"])} in the United States',
            'finland_and_us_odometers; denmark_odometers; israel_odometers',
        ),
        (
            f'Electric city buses ran {with_interval(finnish["same_municipality"])} of the yearly distance of others with the '
            'same years of service in the same municipality',
            'finland_and_us_odometers: finland',
        ),
        (
            f'there electric buses ran {with_interval(us["all makers"]["same_agency"])} of the distance of others at the same '
            'agency',
            'finland_and_us_odometers: united_states',
        ),
        (
            f'Electric buses ran {with_interval(danish["scheduled_service_only"]["ratio"])} of the distance of others at the same '
            f'age, or {two(danish["all_route_licences"]["ratio"]["ratio"])} when buses also licensed for other use are included',
            'denmark_odometers',
        ),
        (
            f'They ran {with_interval(israel["against_diesel"])} of the distance of diesel buses of the same operator and build '
            f'year, and {with_interval(israel["built_since_2022_against_diesel"])} of it if built since 2022',
            'israel_odometers',
        ),
    ]


def owners_in_two_states():
    ratio, census = load('owners_in_new_york')['electric_over_other'], load('owners_in_massachusetts')
    return [
        (
            f'the electric ones ran {with_interval(ratio["government"])} of the distance of others',
            'owners_in_new_york: electric_over_other',
        ),
        (
            f'Private electric cars there ran {with_interval(ratio["private"])} times as far as others, and in the census of '
            f'Massachusetts {with_interval(census["against"]["all_others"]["private"])} times',
            'owners_in_new_york: electric_over_other; owners_in_massachusetts: against',
        ),
        (
            f'ride-hail cars, also private, ran {with_interval(ratio["ride-hail"])} of the distance of others',
            'owners_in_new_york: electric_over_other',
        ),
    ]


def where_the_distance_is_lost():
    fleets, windows = ten_fleets()
    gap = load('what_holds_the_gap')
    pooled, better, duties = gap['pooled']['all_fleets'], gap['pooled']['better_used'], gap['by_length_of_duties']
    others = [fleet for fleet in fleets if fleet not in NOT_AWAY]

    def distance(some):
        return [fleets[fleet]['miles_a_day_per_bus']['ratio'] for fleet in some]

    def away(group):
        return percent_span([windows[fleet]['in_long_absences'][group]['value'] for fleet in others])

    def miles(third):
        return thousands(duties[third]['miles_a_day_per_bus']['combustion'])

    return [
        (f'We followed {buses_followed()} electric buses in nine US cities', 'bus_positions'),
        (
            f'The electric fleets covered {span(distance(fleets))} of the distance of the others',
            'bus_positions: fleets, autumn_2026',
        ),
        (
            f'Absences of two weeks or more make up {share_with_interval(pooled["long_absences"])} of it, and shorter hours '
            f'on days in service {share_with_interval(pooled["shorter_hours"])}. Staying in on other days makes up '
            f'{share_with_interval(pooled["kept_in_on_other_days"])} and lower speed '
            f'{share_with_interval(pooled["lower_speed"])}',
            'what_holds_the_gap: pooled',
        ),
        (
            f'In {IN_WORDS[len(others)]} fleets long absences took up {away("electric")}% of electric bus-days, against '
            f'{away("other")}% for others, and the ratio of distance was {span(distance(others))}. Such absences are not '
            'inevitable: in Santa Monica, and in Madison apart from three buses parked under a recall, they were no more '
            'frequent than among other buses, and the ratio was '
            f'{two(distance(NOT_AWAY)[0])} and {two(distance(NOT_AWAY)[1])}',
            'bus_positions, long_absences: autumn_2026, windows',
        ),
        (
            f'in thirds of agencies whose combustion buses averaged {miles("short")}, {miles("middling")} and {miles("long")} '
            f'miles a day, the ratio is {two(duties["short"]["ratio"])}, {two(duties["middling"]["ratio"])} and '
            f'{two(duties["long"]["ratio"])}',
            'what_holds_the_gap: by_length_of_duties',
        ),
        (
            f'would produce {share_with_interval(pooled["range_if_days_are_cut"])} of the gap, or '
            f'{share_with_interval(pooled["range_if_duties_cannot_be_split"])} if duties cannot be split, and up to '
            f'{percent(better["range_if_duties_cannot_be_split"]["share"])}% in the {IN_WORDS[better["fleets"]]} better-used fleets',
            'what_holds_the_gap: pooled',
        ),
        (
            f'Even {miles("short")} miles, though, mean about {thousands(miles_on_a_day_out())} on a day in service',
            'what_holds_the_gap: by_length_of_duties, comparison_buses_days_in_service',
        ),
        (
            f'range could explain {percent(pooled["range_if_days_are_cut"]["share"])}–'
            f'{percent(pooled["range_if_duties_cannot_be_split"]["share"])}% of the whole gap',
            'what_holds_the_gap: pooled',
        ),
    ]


def the_same_clock():
    r, us, dutch = load('israel_bus_days'), load('same_clock'), load('netherlands_bus_days')['rotterdam']
    alike, israel, earlier = r['built_since_2022'], r['levels_built_since_2022'], r['built_2017_to_2021']
    every, recent = us['all_electric_buses'], us['built_since_2022']
    ratio = recent['electric_over_other']
    clusters, longer = r['built_since_2022_same_cluster_of_lines'], r['built_since_2018']
    odometers = load('israel_odometers')['built_since_2022_against_diesel']
    us_by_odometer = load('finland_and_us_odometers')['united_states_built_2022_to_2024']
    fleets = load('share_of_fleet')
    valley, mostly_electric = fleets['antelope_valley'], fleets['without_antelope_valley']['above 80%']
    return [
        (
            f'In Rotterdam they were in service on {percent(dutch["battery"]["days_in_service"]["value"])}% of days and hybrids by the '
            f'same maker on {percent(dutch["hybrid"]["days_in_service"]["value"])}%, though, running more slowly, the electric ones covered '
            f'{with_interval(load("netherlands_bus_days")["rotterdam_battery_against_hybrid"]["km_a_day_per_bus"])} of the distance',
            'netherlands_bus_days: rotterdam',
        ),
        (
            'electric buses built since 2022 went out as often as diesel buses of the same operator and age, for '
            f'{two(alike["hours_on_such_days"]["ratio"])} of the hours',
            'israel_bus_days: built_since_2022',
        ),
        (
            f'the {us["newer_than_the_inventory_of_2025"]} buses that came later count as new',
            'same_clock: newer_than_the_inventory_of_2025',
        ),
        (
            f'found for {thousands(alike["electric_buses"])} of the {thousands(r["electric_buses_built_2022_to_2025"])}',
            'israel_bus_days: built_since_2022, electric_buses_built_2022_to_2025',
        ),
        (
            f'On working days they were in service (30 minutes or more on trips) {with_interval(alike["days_in_service"])} times as often, for '
            f'{with_interval(alike["hours_on_such_days"])} of the hours and at {with_interval(alike["km_an_hour"])} of the speed',
            'israel_bus_days: built_since_2022',
        ),
        (
            f'until 19:00 they were on the road for {with_interval(alike["hours_per_bus_until_seven_in_the_evening"])} of the time of '
            f'diesel buses, after that for {with_interval(alike["hours_per_bus_after_that"])}',
            'israel_bus_days: built_since_2022',
        ),
        (
            f'They ran {with_interval(alike["km_per_bus"])} of the distance, by odometer {with_interval(odometers)} '
            f'(United States: {with_interval(us_by_odometer)})',
            'israel_bus_days: built_since_2022; israel_odometers; finland_and_us_odometers: united_states_built_2022_to_2024',
        ),
        (
            f'US electric buses built in 2022–2024 ran {with_interval(us_by_odometer)} of the distance of others at the same agency',
            'finland_and_us_odometers: united_states_built_2022_to_2024',
        ),
        (
            f'The {earlier["electric"]["buses"]} electric buses built in 2017–2021 did worse, in service on '
            f'{percent(earlier["electric"]["days_in_service"])}% of working days against '
            f'{percent(earlier["diesel"]["days_in_service"])}% for diesel buses of those years',
            'israel_bus_days: built_2017_to_2021',
        ),
        (
            f'{percent(every["electric"]["days_in_service"])}% of the {every["electric_buses"]} electric buses in ten fleets went out on '
            f'a weekday, against {percent(every["combustion"]["days_in_service"])}% of the other buses',
            'same_clock: all_electric_buses',
        ),
        (
            f'Of the {recent["electric_buses"]} electric buses built since 2022 it was '
            f'{percent(recent["electric"]["days_in_service"])}%; per bus owned they were on the road for '
            f'{with_interval(ratio["hours_per_bus"])} of the hours of the others, against {with_interval(alike["hours_per_bus"])} in '
            'Israel',
            'same_clock: built_since_2022',
        ),
        (
            f'Over six days {percent(recent["electric"]["out_on_none_of_six_days"])}% of them never went out, in Israel '
            f'{percent(israel["electric"]["out_on_none_of_the_days"])}%',
            'same_clock: built_since_2022; israel_bus_days: levels_built_since_2022',
        ),
        (
            f'at {IN_WORDS[mostly_electric["agencies"]]} of the {IN_WORDS[mostly_electric["agencies"] + 1]} agencies above 80% '
            f'electric they reach {two(mostly_electric["ratio"])} of the distance of like combustion buses nationally; at the tenth, '
            f'Antelope Valley in California, {two(valley["against_national_average"])}, but '
            f'{two(valley["against_own_combustion_buses"])} against its own former combustion buses',
            'share_of_fleet: antelope_valley',
        ),
        (
            f'Within clusters of lines the ratio of days is {with_interval(clusters["days_in_service"])}, and for buses built since 2018 '
            f'{with_interval(longer["days_in_service"])}',
            'israel_bus_days',
        ),
        (
            f'Israel, {thousands(israel["electric"]["buses"])} electric and {thousands(israel["diesel"]["buses"])} diesel city buses built '
            'in 2022–2025',
            'israel_bus_days: levels_built_since_2022',
        ),
    ]


def cost():
    r = load('cost_per_mile')
    now, alike = (
        [x[key]['over_diesel'] for x in r.values()]
        for key in ('at_own_distance', 'at_the_distance_of_combustion_buses')
    )
    low_use = [x['own_distance_over_equal_distance'] for x in r.values()]
    miles = load('since_purchase')['all_makers']['miles_per_bus_bought_and_year']
    return [
        (
            f'about doubles the cost per mile of an electric bus ({one(low_use[0])} and {one(low_use[1])} times). It then costs '
            f'{one(now[0])} and {one(now[1])} times as much per mile as a diesel bus, instead of {one(alike[0])} and {one(alike[1])} '
            'times at equal distance',
            'cost_per_mile',
        ),
        (
            f'{thousands(miles["electric"])} miles a year for the electric and {thousands(miles["combustion"])} for the diesel bus',
            'since_purchase: all_makers',
        ),
        (
            f'An electric bus then costs {two(now[0])} and {two(now[1])} times as much per mile as a diesel bus, and '
            f'{two(alike[0])} and {two(alike[1])} times at equal distance',
            'cost_per_mile',
        ),
    ]


def duties_given():
    r = load('duties')
    fleets, pooled, traded, by_length = r['fleets'], r['pooled'], r['if_duties_were_traded'], r['finished_by_length']
    part = pooled['by_all_buses_that_day']['each_fleet_alike']['duties_given']
    planned = pooled['by_the_timetable_or_as_usual']['each_fleet_alike']['duties_given']
    each_bus = pooled['by_all_buses_that_day']['each_electric_bus_alike']['duties_given']
    in_four, in_twenty = traded['one_day_in_four'], traded['one_day_in_twenty']
    short, long = by_length['up_to_nine_hours']['mean_of_fleets'], by_length['over_nine_hours']['mean_of_fleets']
    read = {fleet: x['days_read'] for fleet, x in fleets.items()}
    without = by_length['over_nine_hours']['mean_without_newyork60']
    few = by_length['over_nine_hours']['fleets']['newyork60']['electric']['duties']

    def points(x):
        return minus(f'{percent(x["value"])} {interval(x, percent)}')

    def at_routes_served(x):
        return minus(share_with_interval(x['on_routes_served']['part_closed']))

    return [
        (
            f'In {IN_WORDS[len(fleets)]} fleets of {IN_WORDS[pooled["by_all_buses_that_day"]["cities"]]} cities the archives '
            'and timetables show which duty each bus was given',
            'duties: fleets',
        ),
        (
            f'The duties given to electric buses account for {share_with_interval(part)} of their shortfall in hours',
            'duties: pooled.by_all_buses_that_day',
        ),
        (
            f'Of duties holding more than nine hours electric buses finished {percent(long["electric"]["value"])}% and other '
            f'buses {percent(long["other"]["value"])}%, in the mean of {IN_WORDS[len(by_length["fleets_in_the_mean"])]} fleets; '
            f'of shorter ones {percent(short["electric"]["value"])}% and {percent(short["other"]["value"])}%',
            'duties: finished_by_length',
        ),
        (
            f'has only {IN_WORDS[few]} such duties; without it the shares are {percent(without["electric"])}% and '
            f'{percent(without["other"])}%',
            'duties: finished_by_length.over_nine_hours',
        ),
        (
            f'their difference is {points(long["difference"])} points, against {points(short["difference"])} for shorter '
            'ones',
            'duties: finished_by_length',
        ),
        (
            'on one day in four, the shortfall in miles on days in service would shrink by '
            f'{share_with_interval(in_four["any_duty"]["part_closed"])}; with duties they manage on one day in twenty, by '
            f'{share_with_interval(in_twenty["any_duty"]["part_closed"])}',
            'duties: if_duties_were_traded, any_duty',
        ),
        (
            f'{at_routes_served(in_four)} and {at_routes_served(in_twenty)} of the shortfall would go instead of '
            f'{percent(in_four["any_duty"]["part_closed"]["share"])}% and {percent(in_twenty["any_duty"]["part_closed"]["share"])}%',
            'duties: if_duties_were_traded, on_routes_served',
        ),
        (
            f'We read {read["chicago"]} days in Chicago, {read["boston"]} in Boston on which an electric bus went out, '
            f'{read["oakland"]} each in Oakland and Seattle, {read["madison"]} in Madison and {read["newyork40"]} in New York',
            'duties: fleets, days_read',
        ),
        (
            f"With the timetable's own times the part of the duties given is {share_with_interval(planned)}, and "
            f'{share_with_interval(each_bus)} if each electric bus counts alike',
            'duties: pooled',
        ),
    ]


def why_buses_are_away():
    r, reasons_ = load('long_absences'), load('recorded_reasons')['agency_notes']
    notes, makers = reasons_['by_edition']['2025'], reasons_['makers_2025']
    oakland, gap = load('oakland_by_technology')['fleets'], load('oakland_by_technology')['against_diesel']
    lost = [x['lost_days'] for x in load('evaluation_logs')['share_of_gap_in_miles'].values()]
    reasons = notes['electric']['by_reason']
    out = notes['electric']['described_as_out_of_service']
    bankrupt = sum(
        makers['parts or support missing'][maker] for maker in ('Proterra', 'not given')
    )  # see Table 18's note
    recalled = [r['autumn_2026'][fleet]['in_long_absences']['electric'] for fleet in ('seattle40newflyer', 'seattle60')]
    articulated = load('bus_positions')['fleets']['newyork60']['days_in_service']['electric']
    return [
        (f'“less than 40% of the time”; their positions give {percent(articulated)}%', 'bus_positions: newyork60'),
        (
            f'Their notes to the federal inventory of 2025 describe {out} electric buses as out of service (Supplementary '
            f'Table 18): {reasons["parts or support missing"]} for missing parts or lost support ({bankrupt} of them from a '
            'vendor that went bankrupt), '
            f'{reasons["fault or major repair"]} for faults, {reasons["recall"]} for recalls, and '
            f'{reasons["waiting for waiver or disposal"]} awaiting leave to dispose of them. At least '
            f"{sum(x.get('Proterra', 0) for x in makers.values())} of the {out} are Proterra's",
            'recorded_reasons: agency_notes',
        ),
        (
            f'Among {thousands(notes["combustion"]["buses"])} combustion buses, notes blame missing parts for '
            f'{IN_WORDS[notes["combustion"]["parts or support missing"]]}',
            'recorded_reasons: agency_notes',
        ),
        (
            f'a year later they still spent {percent_span([x["value"] for x in recalled])}% of days in long absences',
            'long_absences: autumn_2026',
        ),
        (
            f'In evaluations of {IN_WORDS[len(lost)]} fleets by the National Renewable Energy Laboratory, lost days account for '
            f'{percent_span(lost)}% of the gap in miles',
            'evaluation_logs: share_of_gap_in_miles',
        ),
        (
            f'In Oakland battery-electric buses were ready for service {percent(oakland["battery-electric"]["ready"])}% of '
            f'the time in 2025 and diesel buses {percent(oakland["diesel"]["ready"])}%, which explains '
            f'{percent(gap["battery-electric"]["share_of_gap_from_readiness"])}% of the gap',
            'oakland_by_technology',
        ),
        (
            'but they went out on '
            f'{percent(load("bus_positions")["san_franciscos_pilot_buses"]["share_of_days_in_service"])}% of days',
            'bus_positions: san_franciscos_pilot_buses',
        ),
    ]


def spare_buses():
    need, shares, x = load('need_for_electric_buses'), load('share_of_fleet'), load('fleet_replacement')['replacement']
    cover = need['by_cover_of_peak']
    spare, needed = cover['covered_with_20_percent_to_spare'], cover['not_covered']
    valley, local = shares['antelope_valley'], shares['antelope_valley_local_service']
    others, joining = shares['without_antelope_valley']['above 80%'], x['holding_service_constant']
    nearly_all = shares['against_national_average']['above 80%']
    missoula = load('bus_positions')['autumn_2026']['missoula']['days_in_service']['electric']
    return [
        (f'had its electric buses out on {percent(missoula)}% of days', 'bus_positions: autumn_2026'),
        (
            f'in 2022–2025 the ratio was {with_interval(needed["at_the_same_agency"])} there, against '
            f'{with_interval(spare["at_the_same_agency"])} where they cover it with 20% to spare. The latter agencies owned '
            f'{percent(spare["share_of_battery_buses_2025"])}% of electric buses in 2025',
            'need_for_electric_buses: by_cover_of_peak',
        ),
        (
            f"{two(joining['estimate'])} combustion buses {interval(joining)} left an agency's fleet for each "
            'electric bus that joined',
            'fleet_replacement: replacement',
        ),
        (
            f'its battery buses ran {two(valley["against_national_average"])} times the national average for combustion buses, '
            f'but {two(valley["against_own_combustion_buses"])} of what its own combustion buses had run in 2015–2019',
            'share_of_fleet: antelope_valley',
        ),
        (
            f'in 2025 this service had {local["buses_2025"]:.0f} buses for a peak of {local["needed_at_peak_2025"]:.0f}, and each ran '
            f'{thousands(local["miles_per_bus_2025"])} miles',
            'share_of_fleet: antelope_valley_local_service',
        ),
        (
            f'{IN_WORDS[nearly_all["agencies"]].capitalize()} agencies are more than 80% electric. Against the national average '
            f'of combustion buses theirs reach {with_interval(nearly_all)}, but {with_interval(others)} without the largest',
            'share_of_fleet: against_national_average, without_antelope_valley',
        ),
    ]


def fuel_not_burned():
    r = load('fuel_not_burned')
    mid, end, large = r['share_at_mid_year'], r['share_at_the_end_of_the_year'], r['above_5_million_miles']
    return [
        (f'We estimated $k$ for {mid["fuel"]["agencies"]} agencies in 2022–2025', 'fuel_not_burned: share_at_mid_year'),
        (
            f'Fuel gives {with_interval(mid["fuel"])}, or {with_interval(mid["fuel_every_agency_alike"])} with every agency alike, and '
            f'the odometers give {with_interval(mid["odometers"])} and {with_interval(mid["odometers_every_agency_alike"])} in the '
            'same model',
            'fuel_not_burned: share_at_mid_year',
        ),
        (
            f'With the share at the end of the year fuel gives {with_interval(end["fuel"])}, and for the '
            f'{large["fuel"]["agencies"]} agencies above five million miles {with_interval(large["fuel"])}',
            'fuel_not_burned: share_at_the_end_of_the_year, above_5_million_miles',
        ),
    ]


def after_the_maker_fails():
    without_proterra = load('since_purchase')['without_proterra']['ratio']
    p, others, chicago = load('proterra'), load('other_makers'), load('chicago_proterra_buses')
    dutch, editions = load('dutch_makers'), load('recorded_reasons')['agency_notes']['by_edition']
    makers = load('recorded_reasons')['agency_notes']['makers_2025']
    trend, age = p['beyond_the_trend'], p['at_given_age']['each_agency_alike']
    quarter = {name: x['ratio'] for name, x in chicago['by_quarter'].items()}
    held = sum(x['buses_held_at_exit'] for x in others['by_maker'].values())
    together = others['together_each_agency_alike']
    ebusco, van_hool, yearly = dutch['ebusco']['main'], dutch['van_hool'], dutch['by_year']['van_hool']

    def apart(name):
        """The change of Proterra's buses at a given age against that of other makers, in one version of the test."""
        return p['at_given_age'][name]['proterra_against_other_makers']

    own, other = (change_at_each_age(p, kind) for kind in ('proterra', 'other_electric_makers'))

    def naming_parts(edition):
        return IN_WORDS[editions[edition]['electric']['agencies_naming_parts_or_support']]

    return [
        (
            f'without its buses the ratio since purchase is still {two(without_proterra)}',
            'since_purchase: without_proterra',
        ),
        (
            f'It had built {percent(p["share_of_battery_buses"]["2023"])}% of the battery-electric buses in service',
            'proterra: share_of_battery_buses',
        ),
        (
            f"Proterra's buses ran {with_interval(p['each_agency_alike'])} as far in 2024–2025 as in 2021–2023",
            'proterra: each_agency_alike',
        ),
        (
            f'At a given age its buses then ran {with_interval(age["proterra"])} as far as before, and other '
            f"makers' electric buses {with_interval(age['other_electric_makers'])}",
            'proterra: at_given_age',
        ),
        (
            f'Three set Proterra apart: {with_interval(apart("each_agency_alike"))} with each agency weighted alike, '
            f'{with_interval(apart("across_build_years"))} with effects shared across build years, and '
            f'{with_interval(apart("without_los_angeles"))} with each bus weighted alike, without Los Angeles',
            'proterra: at_given_age, proterra_against_other_makers',
        ),
        (
            f'Three do not: {with_interval(apart("each_bus_alike"))} with each bus weighted alike and Los Angeles included, '
            f'and {with_interval(apart("ages_3_to_7"))} and {with_interval(apart("across_build_years_ages_3_to_7"))} for the '
            'first two limited to ages three to seven, which occur both before and after the failure',
            'proterra: at_given_age, proterra_against_other_makers',
        ),
        (
            f"Proterra's lost {percent(-max(own))}–{percent(-min(own))}% at each age from three to six; other makers' changed by "
            f'{minus(percent(min(other)))}% to +{percent(max(other))}%',
            'proterra: ratio_by_age',
        ),
        (
            f'the break is {with_interval(trend["each_agency_alike"]["break"])} beyond that of 2018–2023 and '
            f'{with_interval(trend["each_agency_alike_from_2020"]["break"])} beyond that from 2020; with each bus alike it is '
            f'{with_interval(trend["without_los_angeles"]["break"])} without Los Angeles and '
            f'{with_interval(trend["each_bus_alike"]["break"])} with it',
            'proterra: beyond_the_trend',
        ),
        (
            f'In Chicago its 23 buses worked {with_interval(chicago["hours_after_against_before"])} of their earlier hours, '
            'measured against older diesel buses',
            'chicago_proterra_buses: hours_after_against_before',
        ),
        (
            f'within one quarter their hours fell from {two(quarter["2023Q3"])} of those of the diesel buses to '
            f'{two(quarter["2023Q4"])}',
            'chicago_proterra_buses: by_quarter',
        ),
        (
            f'{naming_parts("2023")} agency blamed missing parts for idle electric buses in 2023 and '
            f'{naming_parts("2025")} did in 2025, naming '
            f'{editions["2025"]["electric"]["by_reason"]["parts or support missing"]} buses, '
            f"at least {makers['parts or support missing']['Proterra']} of them Proterra's",
            'recorded_reasons: agency_notes',
        ),
        (
            f'their {thousands(held)} buses ran {with_interval(together["all_five"])} of their earlier relative '
            'distance',
            'other_makers: together_each_agency_alike',
        ),
        (
            f'whose exits fell in the same years, the figure is {with_interval(together["nova_and_enc"])}',
            'other_makers: together_each_agency_alike',
        ),
        (
            'Its hydrogen buses in the Netherlands have on the whole gone out as often as before '
            f'({with_interval(van_hool["out_by_noon"])})',
            'dutch_makers: van_hool',
        ),
        (
            f"Year by year, with 2023 as 1, Van Hool's buses were at {with_interval(yearly['2024'])} in 2024, "
            f'{with_interval(yearly["2025"])} in 2025 and {with_interval(yearly["2026"])} in 2026',
            'dutch_makers: by_year',
        ),
        (
            f'its buses went out {with_interval(ebusco["groningen_drenthe"]["out_by_noon"])} times as often at one operator '
            f'and {with_interval(ebusco["connexxion"]["out_by_noon"])} times at another',
            'dutch_makers: ebusco',
        ),
    ]


def after_fisker_fails():
    r = load('fisker')
    hail, private, seen = r['ride_hail'], r['private'], r['ride_hail']['seen_again_since_april_2026']
    plain = r['private_without_teslas']
    settled, early = hail['against_other_electric'], hail['by_quarter']
    return [
        (
            f'Since July 2025 these cars have run {with_interval(settled)} times as far as other electric ride-hail cars in the '
            'state',
            'fisker: ride_hail',
        ),
        (
            f"In private hands Fisker's cars ran {with_interval(private)} as far as other electric cars, or "
            f'{with_interval(plain)} without Teslas in the comparison',
            'fisker: private, private_without_teslas',
        ),
        (
            'in the two quarters before, their ratio was '
            f'{two(early["2025Q1"]["against_other_electric"]["ratio"])} and '
            f'{two(early["2025Q2"]["against_other_electric"]["ratio"])}',
            'fisker: ride_hail.by_quarter',
        ),
        (
            f'we compared {private["fisker_cars"]} Fisker cars that have two inspections at least 200 days apart with '
            f'{thousands(private["other_cars"])} other electric sport utility vehicles built in 2023',
            'fisker: private',
        ),
        (
            f'{thousands(private["other_cars"] - plain["other_cars"])} of them are Teslas',
            'fisker: private, private_without_teslas',
        ),
        (
            f'Without Teslas the ratio of the ride-hail cars is {with_interval(hail["against_other_electric_without_teslas"])}',
            'fisker: ride_hail',
        ),
        (
            f'{percent(seen["Fisker"]["share"])}% were inspected again after March 2026, against '
            f'{percent(seen["other electric"]["share"])}% of other electric cars',
            'fisker: ride_hail.seen_again_since_april_2026',
        ),
    ]


def signed(x):
    """+0.2 [−2.0, 2.5] for a share of 0.002"""
    return minus(f'{100 * x["jump"]:+.1f} {between(100 * x["low"], 100 * x["high"], one)}')


def a_minimum_mileage():
    r = load('minimum_mileage_rule')
    meaningless = r['lines_without_meaning']
    at_minimum, at_three_quarters = (r['next_edition'][line] for line in ('at_the_minimum', 'at_three_quarters'))
    later = r['two_years_later']
    alone = r['electric_only']['at_the_minimum']['miles_next']
    before = r['before_the_stricter_text']['at_three_quarters']['miles_next']
    latest = r['by_pair']['2024-2025']['at_three_quarters']['miles_next']
    stricter = r['under_the_stricter_text']
    windows, levels = [x['jump'] for x in stricter['windows'].values()], stricter['share_of_the_minimum']
    log = load('state_fleet_log')
    cut_offs, forms = log['cut_offs_of_the_minimum'], log['minimums_in_earlier_forms']
    in_2017, in_2019 = forms['2017-08-24'], forms['2019-10-02']

    return [
        (
            f'which are otherwise alike ({signed(at_minimum["miles_next"])}%;',
            'minimum_mileage_rule: next_edition',
        ),
        (
            "vehicles just below three-quarters of the minimum, which earns a year's grace, ran "
            f'{percent(-latest["jump"])} {between(-latest["high"], -latest["low"], percent)}% less than those just above',
            'minimum_mileage_rule: by_pair',
        ),
        (
            f'Only {percent(alone["observations"] / at_minimum["miles_next"]["observations"])}% of these vehicles are electric',
            'minimum_mileage_rule: electric_only, next_edition',
        ),
        (
            f'At three-quarters of the minimum the difference in miles is {signed(at_three_quarters["miles_next"])}%',
            'minimum_mileage_rule: next_edition',
        ),
        (
            f'At the minimum vehicles just below the line were kept {signed(at_minimum["kept"])} points more often, at '
            f'three-quarters of it {signed(at_three_quarters["kept"])}',
            'minimum_mileage_rule: next_edition',
        ),
        (
            f'the difference in miles at three-quarters is {signed(before)}%. For the last pair it is {signed(latest)}%, '
            f'between {minus(percent(max(windows)))}% and {minus(percent(min(windows)))}% with windows of 10–40%, and '
            f'{minus(percent(levels["jump"]))} {minus(interval(levels, percent))} points of the minimum in miles themselves',
            'minimum_mileage_rule: before_the_stricter_text, under_the_stricter_text',
        ),
        (
            f'Two years later the differences in miles are {signed(later["at_the_minimum"]["miles_next"])}% at the minimum '
            f'and {signed(later["at_three_quarters"]["miles_next"])}% at three-quarters of it',
            'minimum_mileage_rule: two_years_later',
        ),
        (
            f'At {meaningless["lines"]} lines without meaning, 50% and 130–200% of the minimum, the t values of the same test '
            f'have a standard deviation of {two(meaningless["standard_deviation_of_t"])}',
            'minimum_mileage_rule: lines_without_meaning',
        ),
        (
            f'For electric vehicles alone the test is too weak ({signed(alone)}%): they are '
            f'{alone["observations"]} of the {thousands(at_minimum["miles_next"]["observations"])} vehicles near the minimum',
            'minimum_mileage_rule: electric_only, next_edition',
        ),
        (
            f'{len(cut_offs)} different values occur, from {thousands(min(cut_offs))} to {thousands(max(cut_offs))} miles',
            'state_fleet_log: cut_offs_of_the_minimum',
        ),
        (
            f'hold the same minimums as the present tables ({in_2017["the_same"]} of '
            f'{in_2017["the_same"] + in_2017["missing"]} values, with {IN_WORDS[in_2017["missing"]]} missing, and all '
            f'{in_2019["the_same"]})',
            'state_fleet_log: minimums_in_earlier_forms',
        ),
    ]


def discussion():
    s, p, nine = load('shortfall'), load('since_purchase'), load('bus_positions')['the_nine_agencies']
    miles, carbon = s['miles_not_run'], s['carbon']
    average, marginal = carbon['average_grid'], carbon['non_baseload_plants']
    factor = one(1 / p['all_makers']['ratio'])
    fleet = s['fleet_to_replace_in_2025']
    needed, filed = fleet['electric_buses_needed'], fleet['electric_share_where_miles_are_filed']

    def million(value):
        return thousands(value / 1e6)

    return [
        (
            f'have run about {million(miles["central"])} million miles fewer {interval(miles, million)} since purchase',
            'shortfall: miles_not_run',
        ),
        (f'equal to {million(s["gallons_not_saved"])} million gallons of diesel', 'shortfall: gallons_not_saved'),
        (
            'At their averages since purchase, electric buses would need '
            f'{thousands(s["years_to_500000_miles"]["electric"])} years to run that far, combustion buses '
            f'{thousands(s["years_to_500000_miles"]["combustion"])}',
            'shortfall: years_to_500000_miles',
        ),
        (
            f'In 2025 electric buses were {one(100 * filed["buses"])}% of US full-size buses but ran '
            f'{one(100 * filed["miles"])}% of the miles',
            'shortfall: fleet_to_replace_in_2025',
        ),
        (
            f"At 2025's use, the work of the country's {thousands(fleet['combustion_buses'])} combustion buses would take "
            f'about {nearest(needed["central"], -4)} electric ones {interval(needed, nearest)}: '
            f'{IN_WORDS[round(fleet["electric_buses_per_combustion_bus"]["central"])]} for each, not {factor}, because older '
            'combustion buses run less',
            'shortfall: fleet_to_replace_in_2025',
        ),
        (
            f'times miles per combustion bus of any age ({thousands(fleet["miles_per_bus"]["combustion"])}) over miles per '
            f'electric bus ({thousands(fleet["miles_per_bus"]["electric"])}) in that year',
            'shortfall: fleet_to_replace_in_2025',
        ),
        (
            f'each electric bus avoids about {thousands(average["tonnes_a_year"]["at_own_distance"])} tonnes of carbon dioxide a year '
            f'instead of the {thousands(average["tonnes_a_year"]["at_combustion_distance"])} of equal use; counting only the plants '
            f'that meet extra demand, {thousands(marginal["tonnes_a_year"]["at_own_distance"])} instead of '
            f'{thousands(marginal["tonnes_a_year"]["at_combustion_distance"])}',
            'shortfall: carbon',
        ),
        (
            f'US agencies already file it for {percent(fleet["share_of_full_size_buses_with_miles_on_file"])}% of their full-size '
            'buses',
            'shortfall: fleet_to_replace_in_2025',
        ),
        (
            f"The nine held {percent(nine['share_of_all_electric_buses_2025'])}% of the country's electric buses in 2025, and their "
            f'ratio in 2022–2025, {with_interval(nine["ratio_2022_2025"])}, is close to that of all other agencies, '
            f'{with_interval(nine["ratio_2022_2025_of_all_others"])}',
            'bus_positions: the_nine_agencies',
        ),
        (
            f'repay the carbon of a 400 kWh battery in {one(average["years_to_repay_battery"]["central"])} to '
            f'{one(marginal["years_to_repay_battery"]["central"])} years',
            'shortfall: carbon',
        ),
    ]


def table_1():
    pooled = load('what_holds_the_gap')['pooled']['all_fleets']
    technologies_, age = load('earlier_technologies'), load('age_and_experience')
    experience, funds = age['by_years_since_first_electric_bus'], load('in_2025')['by_source_of_funds']
    cover = load('need_for_electric_buses')['by_cover_of_peak']
    given = percent(load('duties')['pooled']['by_all_buses_that_day']['each_fleet_alike']['duties_given']['share'])
    odometers = load('finland_and_us_odometers')
    danish = load('denmark_odometers')['scheduled_service_by_make']['BYD']['ratio_to_all_other_buses']
    return [
        (
            f'Absences of two weeks or more | {share_with_interval(pooled["long_absences"])} |',
            'what_holds_the_gap: pooled',
        ),
        (
            f'Staying in on other days | {share_with_interval(pooled["kept_in_on_other_days"])} |',
            'what_holds_the_gap: pooled',
        ),
        (
            f'Open | {two(cover["covered_with_20_percent_to_spare"]["at_the_same_agency"]["ratio"])} where they can, '
            f'{two(cover["not_covered"]["at_the_same_agency"]["ratio"])} where they cannot; no such link within agencies',
            'need_for_electric_buses',
        ),
        (
            f'Shorter hours on a day in service | {share_with_interval(pooled["shorter_hours"])} | Less work given ({given}% of '
            f'this link in eight fleets); range, which could explain {percent(pooled["range_if_days_are_cut"]["share"])}–'
            f'{percent(pooled["range_if_duties_cannot_be_split"]["share"])}% of the whole gap',
            'what_holds_the_gap: pooled; duties: pooled',
        ),
        (
            f'Lower speed | {share_with_interval(pooled["lower_speed"])} | Slower routes',
            'what_holds_the_gap: pooled',
        ),
        (
            f'Fits at most in part | {span(ratios_abroad((("scheduled_service_only",), ("against_diesel",))))} in seven other countries, '
            'latest year; '
            f'{nearest(load("national_statistics")["netherlands"]["2025"]["electric_km"])} km a year in the Netherlands, more than a '
            'US diesel bus',
            'national_statistics, finland_and_us_odometers, denmark_odometers, israel_odometers',
        ),
        (
            f'Open | {with_interval(funds["non-federal public funds"])} with other public funds, '
            f'{span([funds[x]["ratio"] for x in ("other federal funds", "federal formula funds")], two)} with federal funds',
            'in_2025: by_source_of_funds',
        ),
        (
            f'Hybrids {two(technologies_["pooled"]["hybrid_or_dual_fuel_2004_2012"]["ratio"])} in 2004–2012; '
            f'battery-electric buses {two(technologies_["battery_against_diesel"]["2025"]["ratio"])} after eight years, '
            f'and {two(load("since_purchase")["built_2022_to_2024"]["ratio"])} if built in 2022–2024',
            'earlier_technologies; since_purchase: built_2022_to_2024',
        ),
        (
            f'{two(load("since_purchase")["without_proterra"]["ratio"])} since purchase without Proterra, a gap smaller by a fifth on the same '
            f'scale; another maker, BYD, '
            f'{two(odometers["finland"]["by_maker"]["BYD"]["ratio"])} in Finland, {two(danish["ratio"])} in Denmark, '
            f'{two(odometers["united_states"]["BYD"]["against_all_transit_buses"]["ratio"])} in the United States, against '
            'all buses of the same age',
            'since_purchase, finland_and_us_odometers, denmark_odometers',
        ),
        (
            f'{two(experience["0-1"]["ratio"])} in the first two years, '
            f'{two(experience["2-3"]["ratio"])}–{two(experience["4-5"]["ratio"])} in the next four, '
            f'{two(experience["6+"]["ratio"])} after that',
            'age_and_experience: by_years_since_first_electric_bus',
        ),
    ]


def methods():
    log, technologies_ = load('fleet_panel_log'), load('earlier_technologies')['pooled']
    purchase, now, need = (
        load('since_purchase')['service_returns'],
        load('in_2025')['checks'],
        load('need_for_electric_buses'),
    )
    fields = log['yearly_miles_against_growth_of_lifetime_miles']
    record, s, x = load('proterra')['los_angeles_record'], load('shortfall'), load('fleet_replacement')['replacement']
    miles = record['miles_per_proterra_bus']
    three_years = [round(miles[year], -2) for year in ('2022', '2023', '2024')]
    within = need['within_agencies_per_tenth_of_peak_uncovered']
    uncovered = 1 - sum(group['share_of_battery_buses_2025'] for group in need['by_cover_of_peak'].values())
    silent, chicago = (
        load('long_absences')['silent_trackers'],
        load('chicago_proterra_buses')['hours_after_against_before'],
    )
    dutch, makers, toronto = (
        load('netherlands_bus_days'),
        load('dutch_makers'),
        load('toronto')['change_relative_to_hybrids']['proterra'],
    )
    days, resampled = (
        dutch['all_operators']['battery']['days_in_service'],
        dutch['battery_days_in_service_with_days_resampled'],
    )
    average, marginal = (
        s['carbon'][grid]['years_to_repay_battery'] for grid in ('average_grid', 'non_baseload_plants')
    )
    west = [silent[fleet] for fleet in ('chicago', 'sanfrancisco', 'boston')]
    new40, new60 = silent['newyork40'], silent['newyork60']
    lines, windows_ = load('long_absences')['share_of_gap_with_other_lines'], load('long_absences')['windows']
    miami = load('recorded_reasons')['miami_dade']
    a_day = load('earlier_technologies')['miles_a_day_per_active_bus']['battery']['2021']
    ise_agencies = load('ise_drives')['model']['each_bus_alike']['agencies']
    windows = [period['both']['out_by_noon']['ratio'] for name, period in makers['ebusco'].items() if name != 'main']

    def multiple(key):
        return span([fleet[key] for fleet in west], one)

    def held_at(line):
        """The part of the gap in days that long absences hold in the five fleets, if they begin at this many days."""
        if line == 14:
            return percent_span([windows_[fleet]['share_of_gap_in_long_absences']['value'] for fleet in FIVE_FLEETS])
        return percent_span([lines[str(line)][fleet] for fleet in FIVE_FLEETS])

    archives = load('bus_positions')['two_archives']
    gap = load('what_holds_the_gap')
    kept_in = gap['pooled']['all_fleets']['kept_in_on_other_days']
    by_differences = gap['pooled_if_days_are_divided_by_differences']['long_absences_by_differences']
    madison = load('bus_positions')['autumn_2026']
    long_ = {fleet: x['in_long_absences'] for fleet, x in load('long_absences')['autumn_2026'].items()}
    ise = load('ise_drives')['model']
    pilots = load('bus_positions')['san_franciscos_pilot_buses']
    israel, owners, fleet = load('israel_odometers'), load('owners_in_new_york'), load('state_fleet_log')
    state, crude = load('state_vehicles'), owners['as_in_massachusetts']
    transportation = state['by_agency']['transportation, department of']['electric_vehicle_years']
    odometer = fleet['filed_miles_against_odometers_at_disposal']
    without, same = owners['without_regions'], owners['same_station']
    danish, others = load('denmark_odometers'), load('finland_and_us_odometers')
    byd = danish['scheduled_service_by_make']['BYD']['ratio_to_all_other_buses']
    rotterdam = dutch['rotterdam_battery_against_hybrid']
    return [
        (
            f'Within clusters of lines the ratio is {with_interval(israel["same_cluster_of_lines"])}, and against diesel and '
            f'gas buses together {with_interval(israel["against_diesel_and_gas"])}',
            'israel_odometers',
        ),
        (
            f'that of 2019 repeats 2018 for {percent(fleet["edition_2019_against_2018"]["share_repeated"])}% of them',
            'state_fleet_log',
        ),
        (
            f'Among vehicles of exactly the same age the ratio is {with_interval(state["exactly_the_same_age"])}, and without '
            f'any adjustment for age {with_interval(state["not_adjusted_for_age"])}',
            'state_vehicles: exactly_the_same_age, not_adjusted_for_age',
        ),
        (
            f'is {two(odometer["combustion"]["median_filed_over_odometer"])} for combustion vehicles and '
            f'{two(odometer["electric"]["median_filed_over_odometer"])} for {odometer["electric"]["vehicles"]} electric ones',
            'state_fleet_log',
        ),
        (
            f'there the same crude comparison gives {with_interval(crude["government"])} for government cars, but '
            f'{with_interval(crude["government_without_police_models_by_body_type"])} without police models and within body '
            f'types. For private cars it gives {with_interval(crude["private"])}, close to the '
            f'{two(owners["electric_over_other"]["private"]["ratio"])} of the full model',
            'owners_in_new_york: as_in_massachusetts, electric_over_other',
        ),
        (
            f'Teslas are {percent(owners["share_of_teslas"]["private"])}% of private and '
            f'{percent(owners["share_of_teslas"]["government"])}% of government electric cars',
            'owners_in_new_york: share_of_teslas',
        ),
        (
            f'Without regions the ratios are {two(without["private"]["ratio"])} for private, '
            f'{two(without["ride-hail"]["ratio"])} for ride-hail and {with_interval(without["government"])} for government '
            f'cars; at the same station they are {two(same["private"]["ratio"])}, {two(same["ride-hail"]["ratio"])} and '
            f'{with_interval(same["government"])}. Without Teslas the ratio of governments is '
            f'{with_interval(owners["government_over_private"]["without_teslas"])} of the private one. With police models left '
            f'in, that of governments would be {with_interval(owners["with_police_models"]["government"])}',
            'owners_in_new_york: without_regions, same_station, government_over_private, with_police_models',
        ),
        (
            f'only {thousands(state["exactly_the_same_age"]["electric_vehicle_years"])} of the '
            f'{thousands(state["all"]["electric_vehicle_years"])} yearly records of electric vehicles have such a match. The '
            f'transportation department, with {percent(transportation / state["all"]["electric_vehicle_years"])}% of these '
            'records, files one and the same use for all its vehicles',
            'state_vehicles: exactly_the_same_age, by_agency',
        ),
        (
            f'long absences hold {share_with_interval(by_differences)} of the gap in distance, not '
            f'{percent(gap["pooled"]["all_fleets"]["long_absences"]["share"])}%',
            'what_holds_the_gap: pooled_if_days_are_divided_by_differences',
        ),
        (
            f'Its electric buses run {two(others["finland"]["by_maker"]["BYD"]["ratio"])} times as far as all buses of the '
            f'same age in Finland, {two(byd["ratio"])} in Denmark '
            f'and {with_interval(others["united_states"]["BYD"]["against_all_transit_buses"])} in the United States',
            'finland_and_us_odometers, denmark_odometers',
        ),
        (
            'They were out nearly as often and as long, but ran more slowly and covered '
            f'{with_interval(rotterdam["km_a_day_per_bus"])} of the distance',
            'netherlands_bus_days: rotterdam_battery_against_hybrid',
        ),
        (
            f'staying in on days outside long absences holds {percent(kept_in["share"])}% of the gap for all reasons together',
            'what_holds_the_gap: pooled',
        ),
        (
            'with them its ratio of distance is '
            f'{two(madison["madisonwithparked"]["miles_a_day_per_bus"]["ratio"])} instead of '
            f'{two(madison["madison"]["miles_a_day_per_bus"]["ratio"])}, and '
            f'{percent(long_["madisonwithparked"]["electric"]["value"])}% of its electric bus-days instead of '
            f'{percent(long_["madison"]["electric"]["value"])}% are in long absences, against '
            f'{percent(long_["madison"]["other"]["value"])}% for others',
            'bus_positions, long_absences: autumn_2026',
        ),
        (f'is from {pilots["days_sampled"]} sampled days between July 2023 and June 2024', 'bus_positions'),
        (
            f'of {thousands(archives["buses_in_service_in_either"])} buses in service in either, '
            f'{thousands(archives["in_both"])} are so in both, and their hours differ by '
            f'{100 * abs(archives["hours_newer_over_older"] - 1):.1f}% in total',
            'bus_positions: two_archives',
        ),
        (
            f'The relative distance of these hybrids then fell to {with_interval(ise["each_agency_alike"])} with each agency weighted alike '
            f'and to {with_interval(ise["each_bus_alike"])} with each bus alike',
            'ise_drives: model',
        ),
        (f'only {IN_WORDS[ise_agencies]} agencies have such buses', 'ise_drives: model'),
        (f'(2007 against 2010: {with_interval(ise["each_agency_alike_2007"])})', 'ise_drives: model'),
        (
            f'{thousands(israel["electric_buses_listed"])} of {thousands(israel["buses_listed"])} of them electric',
            'israel_odometers',
        ),
        (
            f'miles a day over {percent(gap["comparison_buses_days_in_service"])}%, the mean share of days in service of the '
            'comparison buses in the ten fleets',
            'what_holds_the_gap: comparison_buses_days_in_service',
        ),
        (
            f'Our mean of {thousands(a_day)} miles a day per active electric bus in 2021',
            'earlier_technologies: miles_a_day_per_active_bus',
        ),
        (
            f'In those cities long absences hold {held_at(14)}% of the gap in days in service; with lines at 7 and 30 days '
            f'instead of 14 they would hold {held_at(7)}% and {held_at(30)}%',
            'long_absences: windows, share_of_gap_with_other_lines',
        ),
        (
            f'Its text counts {miami["county_report"]["proterra"]["out_of_service"]} such Proterra buses and its list '
            f'{miami["listed"]["Proterra"]}',
            'recorded_reasons: miami_dade',
        ),
        (
            f'New York City Transit lists {log["new_york_2025_articulated_listed_twice"]} articulated buses twice',
            'fleet_panel_log',
        ),
        (
            f'Including that label from 2004 gives {with_interval(technologies_["hybrid_or_dual_fuel_2004_2012"])}; '
            f'without it the ratio over 2007–2012 is {with_interval(technologies_["hybrid_2007_2012"])}',
            'earlier_technologies: pooled',
        ),
        (
            f'agree within 25% in {percent(fields["share_within_25pct"])}% of {thousands(fields["fleet_years"])} '
            'fleet-years that can be compared',
            'fleet_panel_log',
        ),
        (
            'Mileage on a separate energy return agrees within 10% for '
            f'{percent(now["inventory_against_energy_return"]["share_within_10pct"])}% of agencies in 2025',
            'in_2025: checks',
        ),
        (
            f'in {purchase["agency_years_above_limit"]} of {thousands(purchase["agency_years"])} agency-years they do '
            'by more than a quarter',
            'since_purchase: service_returns',
        ),
        (
            f'Los Angeles reports {thousands(miles["2025"])} miles per Proterra bus in 2025 after '
            f'{thousands(min(three_years))} to {thousands(max(three_years))} in each of the three years before',
            'proterra: los_angeles_record',
        ),
        (
            f'That would take about {thousands(record["hours_a_day_needed_in_2025"])} hours of service a day, every '
            "day, at the average speed of the city's local buses. Its electricity return gives "
            f'{two(record["kwh_per_mile_2025"])} kWh a mile',
            'proterra: los_angeles_record',
        ),
        (
            f'Its fleets sum to {two(purchase["los_angeles"]["2025"])} of its service return in that year',
            'since_purchase: service_returns',
        ),
        (
            f'({with_interval(within)} for each further tenth of the peak left uncovered)',
            'need_for_electric_buses',
        ),
        (
            f'do not cover the peak at all, with {percent(uncovered)}% of electric buses',
            'need_for_electric_buses: by_cover_of_peak',
        ),
        (
            'read every tenth day from May 2022 to October 2026 '
            f'({sum(q["days_sampled"] for q in load("chicago_proterra_buses")["by_quarter"].values())} days)',
            'chicago_proterra_buses: by_quarter',
        ),
        (
            f'widens the interval from {interval(chicago)} to {interval(chicago["with_days_resampled"])}',
            'chicago_proterra_buses: hours_after_against_before',
        ),
        (
            f'would show {multiple("expected_if_running")} times the tracked miles of electric buses in Chicago, San '
            f'Francisco and Boston. It shows {multiple("electric")} times, against {multiple("other")} for the other '
            'buses. '
            f'In New York it shows {one(new40["electric"])} times for the 40 ft electric buses, against '
            f'{one(new40["other"])} for the others and {one(new40["expected_if_running"])} if the absent buses had '
            'been running. '
            f'The 15 buses of 60 ft are the exception: for them it shows {one(new60["electric"])} times, against '
            f'{one(new60["other"])} for the others and {one(new60["expected_if_running"])} if they had been running',
            'long_absences: silent_trackers',
        ),
        (f'({with_interval(toronto)}; Supplementary Table 31)', 'toronto'),
        (
            f'For {x["agencies"]} agencies with at least ten full-size buses in 2018 ({x["agencies_before_trimming"]} '
            'before trimming',
            'fleet_replacement: replacement',
        ),
        (f"({dutch['sampled_days']} days; New Year's Day 2025", 'netherlands_bus_days'),
        (
            f'would lower the share of days from {percent(days["value"])}% to '
            f'{percent(dutch["battery_days_in_service_if_gone_blocks_were_idle"])}%. Its interval is '
            f'{percent(days["low"])}–{percent(days["high"])}% when buses are resampled '
            f'and {percent(resampled["low"])}–{percent(resampled["high"])}% when the six days are resampled as well',
            'netherlands_bus_days',
        ),
        (
            "Leaving out the first year of Van Hool's buses gives "
            f'{with_interval(makers["van_hool_without_its_first_year"]["out_by_noon"])}, and other periods for Ebusco '
            f'give {span(windows)}',
            'dutch_makers',
        ),
        (
            f'Fuel uses the 2025 national bus average of {two(s["miles_per_gallon"])} miles per gallon of diesel',
            'shortfall',
        ),
        (f'less electricity per mile ({two(s["kwh_per_mile"])} kWh', 'shortfall'),
        (
            f'repaid in {one(average["central"])} years ({one(average["low"])} to {one(average["high"])}) with the first '
            f'factor and in {one(marginal["central"])} with the second',
            'shortfall: carbon',
        ),
    ]


SECTIONS = {
    'Abstract': abstract,
    'Electric buses have covered two-fifths of the distance': since_purchase,
    'Supplementary Note 1: fuel not burned': fuel_not_burned,
    'Earlier technologies came close to diesel': technologies,
    'Electric buses run further elsewhere': other_countries,
    'Long absences and shorter days make up most of the loss': where_the_distance_is_lost,
    'In Israel new electric buses go out as often as diesel ones': the_same_clock,
    'Electric buses are given less work': duties_given,
    'Missing parts and repair explain only part of the gap': why_buses_are_away,
    'Spare buses, and fleets that depend on electric ones': spare_buses,
    'A failed maker, and others that closed, were sold or left': after_the_maker_fails,
    "California's state vehicles": state_vehicles,
    'Electric cars by owner in two states': owners_in_two_states,
    'Discussion': discussion,
    'Cost per mile': cost,
    'Table 1': table_1,
    'Methods and Supplementary Notes': methods,
    'Supplementary Note 3: Fisker': after_fisker_fails,
    "Supplementary Note 4: California's minimum mileage": a_minimum_mileage,
}


# ---- phrases without a number that state a result: the words, whether the results bear them out, and the source


def claims():
    now, s, p = load('in_2025'), load('shortfall'), load('proterra')
    five = load('other_makers')['together_each_agency_alike']['all_five']
    per_bus = now['checks']['combustion_miles_per_bus']
    finnish = load('finland_and_us_odometers')['finland']
    seats = {maker['municipalities'] for maker in finnish['by_maker'].values()}
    within = load('need_for_electric_buses')['within_agencies_per_tenth_of_peak_uncovered']
    long_beach = load('ise_drives')['mileage']['long_beach_ise_buses']
    fleets, windows = ten_fleets()
    gap = load('what_holds_the_gap')
    pooled, duties = gap['pooled']['all_fleets'], gap['by_length_of_duties']
    cities, missoula = (
        load('bus_positions')['the_nine_agencies']['in_2025'],
        load('bus_positions')['autumn_2026']['missoula'],
    )
    notes = load('recorded_reasons')['agency_notes']['by_edition']['2025']['electric']
    ordinary = per_bus['agencies_with_electric_buses'] / per_bus['agencies_without']
    norway = load('national_statistics')['norway']
    chicago, toronto = load('chicago_proterra_buses')['buses_seen'], load('toronto')
    owners, state, log = load('owners_in_new_york'), load('state_vehicles'), load('state_fleet_log')
    rule, known = load('minimum_mileage_rule'), load('duties')
    blank = log['share_without_mileage']
    transportation = state['by_agency']['transportation, department of']['electric_vehicle_years']
    technologies_ = load('earlier_technologies')['pooled']
    odometers = load('finland_and_us_odometers')['united_states']['all makers']['same_agency']['ratio']
    registered = load('national_statistics')['united_states']['2025']['ratio']
    subgroups = [
        *now['by_maker'].values(),
        *now['by_electric_buses_owned'].values(),
        *now['by_source_of_funds'].values(),
        now['run_by_the_agency'],
        now['run_by_a_contractor'],
    ]
    statistics, israel = load('national_statistics'), load('israel_odometers')
    danish = load('denmark_odometers')
    abroad = [  # the ratio of each country and that of the United States on the same measure
        *(
            (statistics[c][max(statistics[c])]['ratio'], registered)
            for c in ('netherlands', 'sweden', 'norway', 'france')
        ),
        (finnish['same_municipality']['ratio'], odometers),
        (danish['scheduled_service_only']['ratio']['ratio'], odometers),
        (israel['against_diesel']['ratio'], odometers),
    ]
    against_us = [there / here for there, here in abroad]
    gap_abroad = [math.log(there) / math.log(here) for there, here in abroad]
    days = load('israel_bus_days')['built_since_2022']['days_in_service']
    low_use = [x['own_distance_over_equal_distance'] for x in load('cost_per_mile').values()]
    us, since = load('same_clock'), load('since_purchase')
    experience = load('age_and_experience')['by_years_since_first_electric_bus']
    recent_us = us['fleets_built_since_2022']
    peak = {name: x['at_the_same_agency'] for name, x in load('need_for_electric_buses')['by_cover_of_peak'].items()}
    tonnes = s['carbon']['average_grid']['tonnes_a_year']
    battery, built = load('earlier_technologies')['battery_against_diesel'], load('since_purchase')['by_build_year']
    return [
        (
            'none of the subgroups in Fig. 1b comes near parity',
            all(x['ratio'] < 0.6 and x['high'] < 0.8 for x in subgroups if 'high' in x),
            'in_2025: by_maker, by_electric_buses_owned, by_source_of_funds, run_by_the_agency, run_by_a_contractor',
        ),
        (
            'US agencies have taken up new bus technologies before without such a loss',
            all(technologies_[name]['low'] > 0.8 for name in ('hybrid_or_dual_fuel_2004_2012', 'gas_2002_2007')),
            'earlier_technologies: pooled',
        ),
        (
            'The same technology runs further in all seven other countries we could measure',
            min(ratios_abroad()) > max(registered, odometers),
            'national_statistics, finland_and_us_odometers, denmark_odometers, israel_odometers',
        ),
        (
            'Across agencies, electric buses run further where combustion buses are too few for peak service',
            peak['not_covered']['low'] > max(x['high'] for name, x in peak.items() if name != 'not_covered'),
            'need_for_electric_buses: by_cover_of_peak',
        ),
        (
            'Neither age nor a short range explains it',
            all(abs(state[x]['ratio'] - state['all']['ratio']) < 0.05 for x in ('exactly_the_same_age', 'long_range')),
            'state_vehicles: all, exactly_the_same_age, long_range',
        ),
        (
            'shows no sign of raising use near the limit',
            all(x['miles_next']['low'] < 0 for x in rule['next_edition'].values()),
            'minimum_mileage_rule: next_edition',
        ),
        (
            'Without these agencies the ratio since purchase stays at 0.38',
            two(load('since_purchase')['service_returns']['since_purchase_without_them']['ratio']) == '0.38',
            'since_purchase: service_returns',
        ),
        (
            'most private electric cars in New York are Teslas, which run further than other makes',
            owners['share_of_teslas']['private'] > 0.5
            and owners['by_make']['private Teslas']['low'] > owners['by_make']['private cars of other makes']['high'],
            'owners_in_new_york: share_of_teslas, by_make',
        ),
        (
            'the gap is smaller and uncertain',
            state['all']['ratio'] < owners['electric_over_other']['government']['ratio']
            and owners['electric_over_other']['government']['high'] > 1,
            'owners_in_new_york: electric_over_other; state_vehicles: all',
        ),
        (
            'vehicles just below the minimum ran no further in the next edition than those just above it',
            rule['next_edition']['at_the_minimum']['miles_next']['jump'] < 0,
            'minimum_mileage_rule: next_edition',
        ),
        (
            'the transportation department, which owns most of them',
            transportation > state['all']['electric_vehicle_years'] / 2,
            'state_vehicles: by_agency',
        ),
        (
            'Seven more agency-years',
            sum(', 2019' not in name for name in log['agency_years_with_lifetime_readings']) == 7,
            'state_fleet_log: agency_years_with_lifetime_readings',
        ),
        (
            'since 2022 their share has differed by at most four points between electric and combustion vehicles in any year',
            max(abs(blank['electric'][year] - blank['combustion'][year]) for year in ('2022', '2023', '2024', '2025'))
            < 0.04,
            'state_fleet_log: share_without_mileage',
        ),
        (
            'electric buses come no closer to others where daily distances are short',
            abs(duties['short']['ratio'] - duties['long']['ratio']) < 0.05,
            'what_holds_the_gap: by_length_of_duties',
        ),
        (
            'Electric buses are given less work',
            all(x['part_that_lies_in_the_duties_given']['share'] > 0.3 for x in known['fleets'].values()),
            'duties: fleets',
        ),
        (
            'In Chicago and Oakland electric buses were given fewer duties a day, elsewhere mostly shorter ones',
            all(
                (x['duties_begun_a_day']['ratio'] < x['hours_a_duty_holds']['ratio'])
                == (fleet in ('chicago', 'oakland'))
                for fleet, x in known['fleets'].items()
            ),
            'duties: fleets',
        ),
        (
            'on routes that electric buses already serve it would be about half',
            all(
                0.4 < x['on_routes_served']['part_closed']['share'] / x['any_duty']['part_closed']['share'] < 0.6
                for x in known['if_duties_were_traded'].values()
            ),
            'duties: if_duties_were_traded',
        ),
        (
            'Three of six versions of this test set Proterra apart; the other three, among them the two limited to ages seen '
            'before and after the failure, do not',
            {name for name, x in p['at_given_age'].items() if x['proterra_against_other_makers']['high'] >= 1}
            == {'each_bus_alike', 'ages_3_to_7', 'across_build_years_ages_3_to_7'}
            and len(p['at_given_age']) == 6,
            'proterra: at_given_age, proterra_against_other_makers',
        ),
        (
            'Seven agencies in ten were below one half',
            round(now['agency_by_agency']['share_below_half'], 1) == 0.7,
            'in_2025: agency_by_agency',
        ),
        (
            'In eight US cities most of the loss lies in long absences and in shorter days',
            pooled['long_absences']['share'] + pooled['shorter_hours']['share'] > 0.5
            and known['pooled']['by_all_buses_that_day']['each_fleet_alike']['duties_given']['low'] > 0.5,
            'what_holds_the_gap: pooled; duties: pooled',
        ),
        (
            'electric ones run 1.7 to 2.5 times as far as in the United States',
            (one(min(against_us)), one(max(against_us))) == ('1.7', '2.5'),
            'national_statistics, finland_and_us_odometers, denmark_odometers, israel_odometers',
        ),
        (
            'Long absences make up two-fifths of the gap in the fleets we followed',
            0.35 < pooled['long_absences']['share'] < 0.45,
            'what_holds_the_gap: pooled',
        ),
        (
            'Shorter hours make up as much, mostly through lighter duties',
            abs(pooled['long_absences']['share'] - pooled['shorter_hours']['share']) < 0.03
            and known['pooled']['by_all_buses_that_day']['each_fleet_alike']['duties_given']['low'] > 0.5,
            'what_holds_the_gap: pooled; duties: pooled',
        ),
        (
            'overstate the carbon avoided',
            abs(tonnes['at_combustion_distance'] / tonnes['at_own_distance'] - s['electric_buses_per_combustion_bus'])
            < 0.01,
            'shortfall: carbon, electric_buses_per_combustion_bus',
        ),
        (
            'gap has not narrowed since 2020',
            battery['2025']['ratio'] <= battery['2020']['ratio']
            and max(battery[str(year)]['ratio'] for year in range(2021, 2026)) < battery['2020']['ratio'] + 0.02
            and max(built['2021']['ratio'], built['2022']['ratio']) < built['2020']['ratio']
            and statistics['united_states']['2025']['ratio'] <= statistics['united_states']['2020']['ratio'],
            'earlier_technologies: battery_against_diesel; since_purchase: by_build_year; national_statistics: united_states',
        ),
        (
            'hybrid buses nearly matched diesel ones when new',
            technologies_['hybrid_or_dual_fuel_2004_2012']['ratio'] > 0.95
            and technologies_['hybrid_or_dual_fuel_2004_2012']['high'] > 1,
            'earlier_technologies: pooled',
        ),
        (
            'where they go out as often as diesel buses',
            days['low'] < 1 < days['high'] and abs(days['ratio'] - 1) < 0.05,
            'israel_bus_days: built_since_2022',
        ),
        (
            "low use about doubles an electric bus's cost per mile for purchase, upkeep and power",
            1.8 < min(low_use) and max(low_use) < 2.2,
            'cost_per_mile: own_distance_over_equal_distance',
        ),
        (
            'range explains only part',
            0 < pooled['range_if_days_are_cut']['low'] and pooled['range_if_duties_cannot_be_split']['high'] < 1,
            'what_holds_the_gap: pooled',
        ),
        (
            'Most of the gap does not appear inherent in the technology. In each of seven other countries it appears less than half as '
            'wide on the same measure',
            max(gap_abroad) < 0.5
            and max((1 - there) / (1 - here) for there, here in abroad) < 0.5,  # in logs and in shares
            'national_statistics, finland_and_us_odometers, denmark_odometers, israel_odometers',
        ),
        (
            'Each of these intervals includes the value that the odometers give in the same model',
            all(
                version[f'fuel{which}']['low'] < version[f'odometers{which}']['ratio'] < version[f'fuel{which}']['high']
                for version in (x for x in load('fuel_not_burned').values() if isinstance(x, dict))
                for which in ('', '_every_agency_alike')
            ),
            'fuel_not_burned',
        ),
        (
            'Across both, Proterra accounts for about a fifth of the national gap, a slow start and inexperience for little',
            0.15 < part_that_goes_without_proterra(since) < 0.25
            and since['built_2022_to_2024']['ratio'] < since['all_makers']['ratio'] + 0.05
            and max(x['ratio'] for x in experience.values()) < 0.45,
            'since_purchase: without_proterra, built_2022_to_2024; age_and_experience',
        ),
        (
            'In eight US cities long absences and shorter days make up most of it',
            pooled['long_absences']['share'] + pooled['shorter_hours']['share'] > 0.5,
            'what_holds_the_gap: pooled',
        ),
        (
            'US fleets do not match Israel, even with new buses, though Santa Monica and Madison come level in days',
            all(
                recent_us[fleet]['days_in_service'] > 0.95 * us['fleets'][fleet]['combustion']['days_in_service']
                and recent_us[fleet]['hours_on_such_days']
                < 0.9 * us['fleets'][fleet]['combustion']['hours_on_such_days']
                for fleet in ('santamonica', 'madison')
            )
            and all(
                x['days_in_service'] < 0.95 * us['fleets'][fleet]['combustion']['days_in_service']
                for fleet, x in recent_us.items()
                if fleet not in ('santamonica', 'madison')
            ),
            'same_clock: fleets, fleets_built_since_2022',
        ),
        (
            'in the United States at every hour',
            all(
                electric < 0.8 * other
                for clock in ('on_the_road', 'on_the_road_built_since_2022')
                for electric, other in zip(us[clock]['electric'], us[clock]['combustion'])
            ),
            'same_clock: on_the_road',
        ),
        (
            'Two links account for most of the gap',
            pooled['long_absences']['share'] + pooled['shorter_hours']['share'] > 0.7
            and abs(pooled['long_absences']['share'] - pooled['shorter_hours']['share']) < 0.03,
            'what_holds_the_gap: pooled',
        ),
        (
            'beyond the longest days of electric buses in half of the ten fleets',
            sum(longest_day(fleet) < miles_on_a_day_out() for fleet in fleets) == len(fleets) / 2,
            'what_holds_the_gap: range, by_length_of_duties',
        ),
        (
            'they were no more frequent than among other buses',
            all(
                abs(x['in_long_absences']['electric']['value'] - x['in_long_absences']['other']['value']) < 0.03
                for x in (windows[fleet] for fleet in NOT_AWAY)
            ),
            'long_absences: autumn_2026',
        ),
        (
            "a trace we built from incident records shows no fall for Proterra's",
            toronto['change_relative_to_hybrids']['proterra']['high'] > 1,
            'toronto: change_relative_to_hybrids',
        ),
        (
            'whose combustion buses cannot cover its peak',
            cities['missoula']['combustion'] < cities['missoula']['peak_vehicles'],
            'bus_positions: the_nine_agencies',
        ),
        (
            'more than any other US city we followed',
            missoula['days_in_service']['electric'] > max(x['days_in_service']['electric'] for x in fleets.values()),
            'bus_positions',
        ),
        (
            'Within agencies over four years we find no such link',
            within['low'] < 1 < within['high'],
            'need_for_electric_buses',
        ),
        (
            'Five makers of diesel and gas buses closed, were sold or announced their exit without such a break',
            five['low'] > 0.85,
            'other_makers: together_each_agency_alike',
        ),
        (
            'without its buses the ratio since purchase is still 0.46',
            two(load('since_purchase')['without_proterra']['ratio']) == '0.46',
            'since_purchase: without_proterra',
        ),
        (
            'cover half of the idle electric buses',
            0.4 < notes['idle_with_a_note'] / notes['idle'] < 0.55,
            'recorded_reasons',
        ),
        ('run as far at agencies that own no electric bus', abs(ordinary - 1) < 0.02, 'in_2025: checks'),
        (
            'in Long Beach, which ran on',
            min(long_beach[year]['miles_per_bus'] for year in ('2011', '2012', '2014', '2015'))
            > 0.8 * long_beach['2010']['miles_per_bus'],
            'ise_drives: mileage',
        ),
        (
            'The odometer is known for every bus in our sample',
            min(finnish['odometer_known'].values()) == 1,
            'finland_and_us_odometers: finland',
        ),
        (
            'Ten municipalities have both kinds of bus',
            finnish['same_municipality']['municipalities'] == 10,
            'finland_and_us_odometers: finland',
        ),
        (
            'Eleven of the 23 buses first appear after September 2022',
            chicago['buses'] - chicago['by_end_of_september_2022'] == 11,
            'chicago_proterra_buses: buses_seen',
        ),
        (
            'the first bus of each group appears within three weeks of the published start of service',
            all(0 <= days <= 21 for days in toronto['days_from_start_of_service_to_first_incident'].values()),
            'toronto: days_from_start_of_service_to_first_incident',
        ),
        (
            "Norway's for 2017 and 2018 rest on about 30 electric buses",
            all(25 <= norway[year]['electric_vehicles'] <= 35 for year in ('2017', '2018')),
            'national_statistics: norway',
        ),
        (
            "Single makers have between one and six operators' seats",
            (min(seats), max(seats)) == (1, 6),
            'finland_and_us_odometers: finland.by_maker',
        ),
    ]


# ---- output and check


def write_findings(sections, claims_):
    lines = [
        '# Findings: the numbers of the paper and where they come from',
        '',
        'Written by `pipeline/07_tables_and_reported_numbers/reported_numbers.py`, which puts each statement '
        'together from the files in `results/`. '
        'A source is the name of the result file and, after the colon, the key in it. Ratios are distance per '
        'electric vehicle over distance per comparison vehicle; brackets hold 95% intervals. '
        'The supplementary tables, with every comparison made, are in `results/supplementary_tables.md`.',
    ]
    for title, statements in sections.items():
        lines += ['', f'## {title}', '', '| Statement | Source in `results/` |', '|---|---|']
        lines += [f'| {text.strip("| ").replace("|", "–")} | {source} |' for text, source in statements]
    lines += [
        '',
        '## Statements without a number',
        '',
        'The script checks that the results bear them out.',
        '',
        '| Statement | Source in `results/` |',
        '|---|---|',
        *(f'| {phrase} | {source} |' for phrase, _, source in claims_),
    ]
    (DOCS / 'FINDINGS.md').write_text('\n'.join(lines) + '\n', encoding='utf8')
    print('written: docs/FINDINGS.md')


def as_read(latex):
    """A LaTeX file as its reader sees it: without citations and markup, a table row as cells between bars."""
    begin = latex.find(r'\begin{abstract}')
    text = latex[max(begin, latex.index(r'\begin{document}')) : latex.index(r'\end{document}')]
    labels = re.findall(r'\\label\{(\w+):(\w+)\}', text)
    numbers = {}
    for kind, name in labels:
        numbers[f'{kind}:{name}'] = str(1 + sum(key.startswith(kind) for key in numbers))
    text = re.sub(r'\\ref\{([^}]*)\}', lambda found: numbers[found.group(1)], text)
    text = re.sub(r'(?<!\\)%.*', '', text)
    text = re.sub(r'\\(?:cite|label|input|includegraphics(?:\[[^]]*\])?)\{[^}]*\}|\\\w+rule|\\addlinespace', '', text)
    text = re.sub(r'\\(?:textbf|textit|texttt|(?:sub)*section\*?|paragraph|caption)\{', '{', text)
    for written, seen in (('``', '“'), ("''", '”'), ('~', ' '), ('\\\\', '\n'), (' & ', ' | '), ('{', ''), ('}', '')):
        text = text.replace(written, seen)
    text = re.sub(r'\\([%&_#$])', r'\1', text)
    return re.sub(r'[ \t]+', ' ', text)


def numbers_left(text, statements):
    """Numbers in the text that no statement covers: from cited sources, or definitions."""
    for statement in sorted(statements, key=len, reverse=True):
        text = text.replace(statement, ' ')
    not_results = (
        r'(?:Figs?\.|[Tt]ables?|Notes?) [\dA-Z–]+[a-d]?(?:(?:,| and) [\d–a-d]+\b)*|95% (?:confidence )?interval'
        r'|\b(?:19|20)\d\d(?:–\d\d(?:\d\d)?)?\b'
    )
    text = re.sub(not_results, ' ', text, flags=re.M)
    for match in re.finditer(r'\d[\d,.]*\d|\d', text):
        around = text[max(0, match.start() - 45) : match.end() + 35]
        yield match.group(), re.sub(r'\s+', ' ', around)


def main():
    sections = {title: statements() for title, statements in SECTIONS.items()}
    claims_ = claims()
    write_findings(sections, claims_)
    statements = [text for section in sections.values() for text, _ in section]
    wrong = [f'NOT BORNE OUT: {phrase}' for phrase, holds, _ in claims_ if not holds]

    files = [MANUSCRIPT / name for name in ('main.tex', 'supplementary.tex')]
    if files[0].exists():
        text = '\n'.join(as_read(file.read_text(encoding='utf8')) for file in files)
        wrong += [
            f'NOT IN THE PAPER: {s}' for s in [*statements, *(phrase for phrase, _, _ in claims_)] if s not in text
        ]
        left = list(numbers_left(text, statements))
        print(f'numbers in the paper that come from cited sources or definitions: {len(left)}')
        if '--list' in sys.argv:
            for number, around in left:
                print(f'   {number} | {around}')
    print(f'statements rebuilt: {len(statements) + len(claims_)}; not matching: {len(wrong)}')
    print('\n'.join(wrong))
    sys.exit(bool(wrong))


if __name__ == '__main__':
    main()
