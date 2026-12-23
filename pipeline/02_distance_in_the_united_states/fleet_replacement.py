"""Do electric buses replace combustion buses, and does range set a ceiling to their use?

Replacement: change in combustion buses from 2018 to 2025 regressed on the change in battery-electric buses,
both over the fleet of 2018, holding total bus miles constant. One agency is one observation; standard errors
allow for unequal variance.

Range: if range caps the distance of electric buses, they do not run further where combustion buses do.

Writes  results/fleet_replacement.json
Paper   Sections 2.1 and 2.5; Supplementary Note 1; Supplementary Table 17
"""

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import paths  # noqa: F401  (makes lib/ importable)
from fleets import load_panel
from storage import save


def least_squares(y, regressors, weights=None):
    """Coefficients (constant first) and standard errors robust to unequal variance (HC1)."""
    x = np.column_stack([np.ones(len(y)), regressors])
    w = np.ones(len(y)) if weights is None else np.asarray(weights, float)
    bread = np.linalg.inv((x * w[:, None]).T @ x)
    b = bread @ (x * w[:, None]).T @ y
    scores = x * ((y - x @ b) * w)[:, None]
    variance = bread @ (scores.T @ scores) @ bread * len(y) / (len(y) - x.shape[1])
    return b, np.sqrt(np.diag(variance))


def interval(estimate, se):
    return {'estimate': estimate, 'low': estimate - 1.96 * se, 'high': estimate + 1.96 * se}


def changes_by_agency(panel):
    """Changes from 2018 to 2025 at agencies with at least ten full-size buses in 2018."""
    kept = panel[panel.electric | panel.combustion]
    buses = kept.pivot_table(index='agency', columns=['electric', 'year'], values='buses', aggfunc='sum').fillna(0)
    miles = kept[~kept.missing].groupby(['agency', 'year']).miles.sum().unstack()
    combustion, electric = buses[False], buses[True]
    fleet = combustion[2018] + electric[2018]
    in_both_years = (combustion[2025] + electric[2025] > 0) & (miles[2018] > 0) & (miles[2025] > 0)
    agencies = fleet.index[(fleet >= 10) & in_both_years]
    combustion, electric, miles, fleet = (x.loc[agencies] for x in (combustion, electric, miles, fleet))
    return pd.DataFrame(
        {
            'combustion': (combustion[2025] - combustion[2018]) / fleet,
            'electric': (electric[2025] - electric[2018]) / fleet,
            'log_miles': np.log(miles[2025] / miles[2018]),
            'log_fleet': np.log(fleet),
            'fleet': fleet,
        }
    )


def replacement(panel):
    changes = changes_by_agency(panel)
    within = [changes[c].between(*changes[c].quantile([0.01, 0.99])) for c in ('combustion', 'log_miles')]
    d = changes[within[0] & within[1]]

    def leaving(d, regressors, weights=None):
        """Combustion buses that leave for each battery bus that joins."""
        b, se = least_squares(d.combustion.to_numpy(), d[regressors].to_numpy(), weights)
        return interval(-b[1], se[1])

    controls = ['electric', 'log_miles', 'log_fleet']
    return {
        'agencies_before_trimming': len(changes),
        'agencies': len(d),
        'agencies_with_battery_buses': int((d.electric > 0).sum()),
        'holding_service_constant': leaving(d, controls),
        'not_holding_service_constant': leaving(d, ['electric', 'log_fleet']),
        'weighted_by_root_of_fleet': leaving(d, controls, d.fleet**0.5),
        'only_agencies_with_battery_buses': leaving(d[d.electric > 0], controls),
    }


def elasticity(panel):
    """Of battery-bus miles to combustion-bus miles across agencies: 0 is a fixed ceiling, 1 is proportional use."""
    age = panel.year - panel.built
    d = panel[~panel.missing & (panel.electric | panel.combustion) & panel.year.between(2022, 2025) & age.between(1, 8)]
    sums = d.groupby(['agency', 'electric'])[['miles', 'buses']].sum()
    per_bus = (sums.miles / sums.buses).unstack().rename(columns={False: 'combustion', True: 'electric'})
    logs = np.log(per_bus[(per_bus > 0).all(axis=1)])
    b, se = least_squares(logs.electric.to_numpy(), logs[['combustion']].to_numpy())
    return {'agencies': len(logs), **interval(b[1], se[1])}


def main():
    panel = load_panel()
    save('fleet_replacement', {'replacement': replacement(panel), 'elasticity_to_combustion_miles': elasticity(panel)})


if __name__ == '__main__':
    main()
