"""Do electric buses run less where an agency could do without them?

It could if its combustion buses alone cover the vehicles it operates at peak, with 20% to spare.

Writes  results/need_for_electric_buses.json
Paper   Section 2.5; Table 1; Supplementary Note 1; Supplementary Tables 15 and 16
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from estimation import fit_ratio, fit_ratios, group_id
from fleets import fleet_sizes, load_panel, look_up, same_agency_ratio, with_expected_miles
from inventory import COMBUSTION
from storage import save
from transit_returns import peak_vehicles, service_returns

MARGIN = 1.2
GROUPS = {  # combustion buses owned over vehicles needed at peak
    'covered_with_20_percent_to_spare': (MARGIN, 99),
    'covered_with_less_to_spare': (1.0, MARGIN),
    'not_covered': (-1, 1.0),
}


def cover_of_peak(sizes):
    """Agencies with electric buses whose full-size buses can cover the peak, and how far combustion buses alone do."""
    sizes = sizes.join(service_returns().peak_vehicles, how='left')
    enough = sizes.electric + sizes.combustion >= sizes.peak_vehicles
    sizes = sizes[(sizes.peak_vehicles > 0) & (sizes.electric > 0) & enough]
    return sizes.assign(cover=sizes.combustion / sizes.peak_vehicles)


def compare_groups(buses, cover, average_of, all_electric_2025):
    result = {}
    for name, (low, high) in GROUPS.items():
        x = buses[(buses.cover >= low) & (buses.cover < high)]
        electric = with_expected_miles(x[x.electric], average_of)
        agencies = cover[(cover.cover >= low) & (cover.cover < high)]
        in_2025 = agencies[agencies.index.get_level_values('year') == 2025]
        result[name] = {
            'at_the_same_agency': same_agency_ratio(x, ['battery'], COMBUSTION),
            'against_national_average': electric.miles.sum() / electric.expected.sum(),
            'share_of_battery_buses_2025': in_2025.electric.sum() / all_electric_2025,
        }
    return result


def models(buses):
    """Need in one model across agencies, and within agencies over time."""
    d = buses[buses.groupby(['agency', 'year']).electric.transform('nunique') > 1].copy()
    d['agency_year'] = group_id(d.agency, d.year)
    d['built_year'] = group_id(d.built, d.year)
    d['type_year'] = group_id(d.type, d.year)
    d['agency_technology'] = group_id(d.agency, d.electric)
    d['less_to_spare'] = d.electric & (d.cover >= 1) & (d.cover < MARGIN)
    d['needed'] = d.electric & (d.cover < 1)
    d['tenth_uncovered'] = d.electric * -d.cover.clip(upper=2) * 10

    effects = ['agency_year', 'built_year', 'type_year']
    across, _ = fit_ratios(d, ['electric', 'less_to_spare', 'needed'], effects)
    return {
        'needed_over_spare': across['needed'],
        'within_agencies_per_tenth_of_peak_uncovered': fit_ratio(d, 'tenth_uncovered', [*effects, 'agency_technology']),
    }


def since_2017(panel, sizes):
    """The same shares by year, and with the peak of 2019, before service shrank."""
    peak = peak_vehicles()
    owners = sizes[sizes.electric > 0].reset_index()
    owners['peak'] = look_up(peak, owners.agency, owners.year)
    owners['peak_2019'] = owners.agency.map(peak.xs(2019, level='year'))

    by_year = {}
    for year in range(2017, 2026):
        now = owners[owners.year == year]
        by_year[year] = {
            'battery_buses': int(now.electric.sum()),
            'covered': now.electric[now.combustion >= MARGIN * now.peak].sum() / now.electric.sum(),
            'covered_at_2019_peak': now.electric[now.combustion >= MARGIN * now.peak_2019].sum() / now.electric.sum(),
        }

    now = owners[(owners.year == 2025) & (owners.peak > 0) & (owners.peak_2019 > 0)]
    combustion_2019 = sizes.combustion.xs(2019, level='year')
    return {
        'peak_vehicles_all_agencies': peak.groupby('year').sum().to_dict(),
        'by_year': by_year,
        'agencies_with_battery_buses_2025': {
            'peak_2025_over_2019': now.peak.sum() / now.peak_2019.sum(),
            'combustion_buses_2025_over_2019': now.combustion.sum() / combustion_2019.reindex(now.agency).sum(),
        },
    }


def main():
    panel = load_panel()
    sizes = fleet_sizes(panel)
    cover = cover_of_peak(sizes)
    age = panel.year - panel.built
    recent = panel[~panel.missing & panel.year.between(2022, 2025) & age.between(1, 6)]
    combustion = recent[recent.combustion]
    buses = recent[recent.electric | recent.combustion]
    buses = buses.assign(cover=look_up(cover.cover, buses.agency, buses.year)).dropna(subset=['cover'])
    all_electric_2025 = panel[panel.electric & (panel.year == 2025)].buses.sum()
    save(
        'need_for_electric_buses',
        {
            'by_cover_of_peak': compare_groups(buses, cover, combustion, all_electric_2025),
            **models(buses),
            'since_2017': since_2017(panel, sizes),
        },
    )


if __name__ == '__main__':
    main()
