"""How far have electric buses run since they were bought, compared with combustion buses?

All full-size buses built in 2017-2022, from the first full year to 2025, at agencies that bought both kinds. A
bus that left the inventory counts as one that runs nothing.

Writes  results/since_purchase.json
Paper   Abstract; sections 2.1 and 3; Table 1; Fig. 1a; Supplementary Table 28
"""

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from estimation import drop_groups_without_miles, fit_ratios
from fleets import (
    LOS_ANGELES, follow_fleets, load_panel, ratio_since_purchase, same_agency_ratio, since_purchase, sum_since_purchase,
)  # fmt: skip
from inventory import COMBUSTION
from storage import save
from transit_returns import service_returns

BUILD_YEARS = range(2017, 2023)
LIMIT = 1.25  # full-size fleets above this multiple of all bus miles of the agency's service return are doubtful


def change_per_build_year(bought):
    """Do later build years do better? The ratio multiplies by this factor with each later build year."""
    effects = ['agency', 'built', 'type']
    fleets = drop_groups_without_miles(sum_since_purchase(bought), effects)
    fleets = fleets.assign(electric_trend=fleets.electric * (fleets.built - 2020))
    ratios, _ = fit_ratios(fleets, ['electric', 'electric_trend'], effects)
    return ratios['electric_trend']


def share_gone(bought, built=(2017, 2019)):
    """Share of the buses bought that had left the inventory by 2025, at agencies that bought electric buses."""
    now = bought[
        (bought.year == 2025) & bought.agency.isin(bought[bought.electric].agency) & bought.built.between(*built)
    ]
    proterra = now.maker.eq('Proterra') & now.electric
    kind = np.select([proterra, now.electric], ['Proterra', 'other electric'], 'combustion')
    return {
        k: {'bought': int(x.buses.sum()), 'share_gone': 1 - x.owned.sum() / x.buses.sum()} for k, x in now.groupby(kind)
    }


def against_service_returns(panel):
    """The miles of an agency's full-size fleets cannot exceed all bus miles it reports on its service return."""
    fleets = panel[~panel.missing].groupby(['agency', 'year']).miles.sum()
    both = service_returns()[['miles']].join(fleets.rename('fleets'), how='inner')
    both = both[(both.fleets > 0) & (both.miles > 0)]
    ratio = both.fleets / both.miles
    doubtful = set(ratio.index[ratio > LIMIT])

    kept = panel[[pair not in doubtful for pair in zip(panel.agency, panel.year)]]
    in_2025 = kept[~kept.missing & (kept.year == 2025) & kept.built.between(2016, 2022)]
    return {
        'agency_years': len(ratio),
        'median_ratio_of_fleet_miles_to_service_miles': ratio.median(),
        'agency_years_above_limit': len(doubtful),
        'los_angeles': ratio.loc[LOS_ANGELES].to_dict(),
        'since_purchase_without_them': ratio_since_purchase(since_purchase(follow_fleets(kept))),
        'in_2025_without_them': same_agency_ratio(in_2025, ['battery'], COMBUSTION),
    }


def main():
    panel = load_panel()
    bought = since_purchase(follow_fleets(panel))
    public = since_purchase(follow_fleets(panel[panel.owner == 'public']))
    recent = since_purchase(follow_fleets(panel), built=(2022, 2024))
    save(
        'since_purchase',
        {
            'all_makers': ratio_since_purchase(bought),
            'without_proterra': ratio_since_purchase(bought[bought.maker != 'Proterra']),
            'built_2022_to_2024': ratio_since_purchase(recent),
            'by_build_year': {year: ratio_since_purchase(bought[bought.built == year]) for year in BUILD_YEARS},
            'change_in_ratio_per_later_build_year': change_per_build_year(bought),
            'share_gone_by_2025_built_2017_2019': share_gone(bought),
            'owned_by_a_public_agency': ratio_since_purchase(public),
            'service_returns': against_service_returns(panel),
        },
    )


if __name__ == '__main__':
    main()
