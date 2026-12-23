"""Could slower routes alone explain the shortfall? The speed electric buses would need to have had in 2025.

If electric buses had been out as many hours as combustion buses, their distance ratio would be their speed
ratio. That speed is compared with the slowest large bus system in the country.

Reads   the federal service returns, the panel and results/since_purchase.json
Writes  results/speed_needed.json
Paper   Supplementary Note 2; note to Supplementary Table 7
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from fleets import fleet_sizes, load_panel
from storage import load, save
from transit_returns import service_returns

LARGE = 200_000  # vehicle hours a year


def main():
    service = service_returns().xs(2025, level='year')
    service = service[(service.miles > 0) & (service.hours > 0)]
    sizes = fleet_sizes(load_panel()).xs(2025, level='year')
    with_both = service[service.index.isin(sizes.index[(sizes.electric > 0) & (sizes.combustion > 0)])]
    speed = with_both.miles.sum() / with_both.hours.sum()
    ratio = load('since_purchase')['service_returns']['in_2025_without_them']['ratio']

    large = service[service.hours >= LARGE]
    speeds = large.miles / large.hours
    save(
        'speed_needed',
        {
            'miles_an_hour_at_agencies_with_both': speed,
            'distance_ratio_2025': ratio,
            'miles_an_hour_needed': speed * ratio,
            'large_systems': len(large),
            'slowest_large_system': {'agency': speeds.idxmin(), 'miles_an_hour': speeds.min()},
        },
    )


if __name__ == '__main__':
    main()
