"""How numbers are written in the tables, the figures and the paper. Square brackets hold 95% intervals: 0.38 [0.32, 0.44]"""


def thousands(value):
    return f'{value:,.0f}'


def percent(share):
    return f'{round(100 * share)}'  # a whole number, so never -0


def one(value):
    return f'{value:.1f}'


def two(value):
    return f'{value:.2f}'


def minus(text):
    """A minus sign instead of the hyphen."""
    return text.replace('-', '−')


def between(low, high, write=two):
    """[0.32, 0.44]"""
    return f'[{write(low)}, {write(high)}]'


def interval(estimate, write=two):
    return between(estimate['low'], estimate['high'], write)


def with_interval(estimate):
    """0.38 [0.32, 0.44]"""
    if not estimate or 'ratio' not in estimate:
        return 'too few'
    return f'{two(estimate["ratio"])} {interval(estimate)}'


def percent_with_interval(estimate, key='value'):
    """76 [75, 77]%"""
    return f'{percent(estimate[key])} {interval(estimate, percent)}%'


def span(values, write=two):
    """The range of several values: 0.25–0.49"""
    values = list(values)
    return f'{write(min(values))}–{write(max(values))}'
