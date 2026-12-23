"""Ratios of miles per bus, from Poisson models with absorbed effects and errors clustered by agency.

The model explains the miles of a fleet, with its number of buses as exposure:

    E[miles] = buses * exp(b * x + effect_1 + effect_2 + ...)

exp(b) is then the miles per bus of fleets with x = 1 over those of fleets with x = 0 that share the same effects,
for example the same agency, build year and bus type. Fleets that stand idle enter with zero miles.
"""

import warnings

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve
from scipy.stats import t as student_t

RIDGE = 1e-9  # keeps the normal equations solvable where effects overlap


def group_id(*columns):
    """One integer for each distinct combination of the columns."""
    return pd.factorize(pd.MultiIndex.from_arrays(columns))[0]


def drop_groups_without_miles(data, effects):
    """Drop groups in which no bus ran a mile: a Poisson effect has no finite estimate there."""
    while True:
        keep = np.ones(len(data), bool)
        for effect in effects:
            keep &= data.groupby(effect).miles.transform('sum').to_numpy() > 0
        if keep.all():
            return data
        data = data[keep]


def as_ratio(b, se, clusters=None):
    """exp(b) with its 95% interval, from Student's t (clusters - 1 degrees of freedom) or else the normal distribution."""
    width = student_t.ppf(0.975, clusters - 1) if clusters and clusters > 1 else 1.96
    return {'ratio': np.exp(b), 'low': np.exp(b - width * se), 'high': np.exp(b + width * se), 'log': b, 'se': se}


def ratio_leaving_one_out(whole, left_out):
    """A ratio with its interval from leaving out one city or agency at a time (jackknife of its log, t distribution)."""
    logs = np.log(np.asarray(left_out, float))
    n = len(logs)
    width = student_t.ppf(0.975, n - 1) * np.sqrt((n - 1) / n * ((logs - logs.mean()) ** 2).sum())
    return {'ratio': whole, 'low': whole * np.exp(-width), 'high': whole * np.exp(width)}


def _dummies(codes):
    n = len(codes)
    return sparse.csr_matrix((np.ones(n), (np.arange(n), codes)), shape=(n, codes.max() + 1))


def poisson(miles, buses, regressors, effects, clusters, max_steps=60, tolerance=1e-9):
    """Poisson pseudo-maximum likelihood by iteratively reweighted least squares.

    The largest set of effects is eliminated from the normal equations, where it only adds a diagonal block; the
    others are estimated beside the regressors. This stays fast when effects are nested, as they are here,
    whereas demeaning by one effect after another needs thousands of passes.

    Returns the coefficients of the regressors, their standard errors and the number of clusters.
    """
    y = np.asarray(miles, float)
    x = np.asarray(regressors, float).reshape(len(y), -1)
    offset = np.log(np.asarray(buses, float))
    k = x.shape[1]

    codes = sorted((pd.factorize(effect)[0] for effect in effects), key=lambda c: -c.max())
    largest = codes[0]
    n_largest = largest.max() + 1
    others = sparse.hstack([_dummies(c) for c in codes[1:]]).tocsr()
    z = sparse.hstack([sparse.csr_matrix(x), others]).tocsr()
    n_columns = z.shape[1]
    largest_dummies = _dummies(largest)

    def normal_equations(mu):
        """Weighted cross products of z, before and after the largest effect is eliminated."""
        weighted = z.multiply(mu[:, None]).tocsr()
        block = np.bincount(largest, mu, n_largest)
        cross = (largest_dummies.T @ weighted).toarray()
        reduced = (z.T @ weighted).toarray() - cross.T @ (cross / block[:, None])
        return weighted, block, cross, reduced

    exposure = np.exp(offset)
    mu = np.maximum(y, 0.5 * exposure * max(y.sum() / exposure.sum(), 1e-9))
    eta = np.log(mu)
    b = np.zeros(k)
    for _ in range(max_steps):
        weighted, block, cross, reduced = normal_equations(mu)
        working = (eta - offset) + (y - mu) / mu
        working_sums = np.bincount(largest, mu * working, n_largest)
        right = weighted.T @ working - cross.T @ (working_sums / block)
        diagonal = np.arange(k, n_columns)
        reduced[diagonal, diagonal] += RIDGE * np.trace(reduced) / n_columns
        solution = cho_solve(cho_factor(reduced), right)
        absorbed = (working_sums - cross @ solution) / block
        eta = np.clip(offset + z @ solution + absorbed[largest], -30, 30)
        mu = np.exp(eta)
        converged = np.abs(solution[:k] - b).max() < tolerance
        b = solution[:k]
        if converged:
            break

    # regressors net of all effects, then the sandwich estimate with scores summed within clusters
    _, block, cross, reduced = normal_equations(mu)
    n_others = n_columns - k
    others_block = reduced[k:, k:] + RIDGE * np.trace(reduced) / n_columns * np.eye(n_others)
    on_others = cho_solve(cho_factor(others_block), reduced[k:, :k])
    on_largest = (cross[:, :k] - cross[:, k:] @ on_others) / block[:, None]
    net = x - others @ on_others - on_largest[largest]
    bread = np.linalg.inv((net * mu[:, None]).T @ net)
    cluster = pd.factorize(clusters)[0]
    n_clusters = cluster.max() + 1
    scores = np.column_stack([np.bincount(cluster, net[:, j] * (y - mu)) for j in range(k)])
    variance = bread @ (scores.T @ scores) @ bread * n_clusters / (n_clusters - 1)
    return b, np.sqrt(np.diag(variance)), n_clusters


def fit_ratios(data, regressors, effects, cluster='agency'):
    """Ratios of miles per bus for the columns `regressors` of `data`, with effects for the columns `effects`.

    `data` needs the columns miles and buses. Returns one ratio per regressor and the number of clusters.
    """
    data = drop_groups_without_miles(data, effects)
    b, se, clusters = poisson(
        data.miles, data.buses, data[regressors].astype(float), [data[e] for e in effects], data[cluster]
    )
    return {name: as_ratio(b[i], se[i], clusters) for i, name in enumerate(regressors)}, clusters


def fit_ratio(data, regressor, effects, cluster='agency'):
    """The same for a single regressor: its ratio, with the number of clusters under 'agencies'."""
    ratios, clusters = fit_ratios(data, [regressor], effects, cluster)
    return {**ratios[regressor], 'agencies': clusters}


def fit_single_buses(data, formula, cluster, log_exposure=None):
    """Poisson models of single buses (Denmark, the Netherlands), fitted with pyfixest.

    `formula` as in pyfixest: outcome ~ regressors | effects. Intervals use the normal distribution.
    """
    import pyfixest

    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', message='Dropped')  # groups of a single bus carry no information
        model = pyfixest.fepois(formula, data=data, offset=log_exposure, vcov={'CRV1': cluster})
    b, se = model.coef(), model.se()
    return {name: as_ratio(b[name], se[name]) for name in b.index}


def jump_at_cut_off(outcome, distance, bandwidth, clusters):
    """The outcome just below a cut-off minus just above it, from a straight line on either side (triangular weights).

    `distance` is the distance to the cut-off, negative below it. Standard errors are clustered.
    """
    near = np.abs(np.asarray(distance, float)) < bandwidth
    y, x = np.asarray(outcome, float)[near], np.asarray(distance, float)[near]
    cluster = pd.factorize(np.asarray(clusters)[near])[0]
    below, weight = (x < 0).astype(float), 1 - np.abs(x) / bandwidth
    columns = np.column_stack([below, np.ones_like(x), x, below * x])
    weighted = columns * weight[:, None]
    bread = np.linalg.inv(weighted.T @ columns)
    b = bread @ (weighted.T @ y)
    residual = y - columns @ b
    scores = np.column_stack([np.bincount(cluster, weighted[:, j] * residual) for j in range(4)])
    n = cluster.max() + 1
    se = np.sqrt((bread @ (scores.T @ scores) @ bread * n / (n - 1))[0, 0])
    return {
        'jump': b[0],
        'low': b[0] - 1.96 * se,
        'high': b[0] + 1.96 * se,
        'se': se,
        'just_above': b[1],
        'slope_below': b[2] + b[3],
        'slope_above': b[2],
        'observations': len(y),
        'clusters': n,
    }


def pooled_shares(table, columns, weight=None):
    """Sum of each column over the sum of the gaps, with a jackknife interval over cities.

    `table` has one row per fleet: the city, the gap (log of the distance ratio) and the columns, all in logs. Fleets count
    alike, or by the column `weight`.
    """
    cities = table.city.unique()
    n = len(cities)

    def shares(rows):
        weights = rows[weight] if weight else 1.0
        return rows[columns].mul(weights, axis=0).sum() / (rows.gap * weights).sum()

    all_fleets = shares(table)
    left_out = pd.DataFrame([shares(table[table.city != city]) for city in cities])
    se = np.sqrt((n - 1) / n * ((left_out - left_out.mean()) ** 2).sum())
    width = student_t.ppf(0.975, n - 1) * se
    return {
        column: {
            'share': all_fleets[column],
            'low': all_fleets[column] - width[column],
            'high': all_fleets[column] + width[column],
        }
        for column in columns
    }
