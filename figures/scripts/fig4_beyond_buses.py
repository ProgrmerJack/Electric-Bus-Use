"""Fig. 4: California's state vehicles (a), electric cars by owner in two states (b), and California's minimum mileage (c)."""

from style import ALL, BLUE, GREY, ORANGE, PART, dashed, forest, load, plt, save, tag
from text import between, minus  # style.py makes lib/ importable

state, rule = load('state_vehicles'), load('minimum_mileage_rule')
new_york, massachusetts = load('owners_in_new_york'), load('owners_in_massachusetts')
fig = plt.figure(figsize=(7.2, 4.6))
grid = fig.add_gridspec(1, 2, wspace=0.95)
right = grid[1].subgridspec(2, 1, height_ratios=[1, 1.2], hspace=0.62)
a, b, c = fig.add_subplot(grid[0]), fig.add_subplot(right[0]), fig.add_subplot(right[1])

# ---- a: California
by_class = state['by_class']
forest(
    a,
    [
        ('all, 2022–2025', state['all'], BLUE, ALL),
        None,
        ('cars', by_class['car'], BLUE, PART),
        ('pickups', by_class['pickup'], BLUE, PART),
        None,
        ('exactly the same age', state['exactly_the_same_age'], BLUE, PART),
        ('same postcode and use', state['same_postcode_and_use'], BLUE, PART),
        ('rated above 200 miles', state['long_range'], BLUE, PART),
        ('against plug-in hybrids', state['against_plug_in_hybrids'], BLUE, PART),
        None,
        *((year, x, BLUE, PART) for year, x in state['by_year'].items()),
    ],
    'miles per electric vehicle over\nmiles per vehicle with an engine',
    right=1.08,
)
tag(a, 'a')

# ---- b: by owner
ratio, by_make = new_york['electric_over_other'], new_york['by_make']
forest(
    b,
    [
        ('New York: governments', ratio['government'], BLUE, PART),
        ('private', ratio['private'], GREY, PART),
        ('private, Teslas', by_make['private Teslas'], GREY, PART),
        ('private, other makes', by_make['private cars of other makes'], GREY, PART),
        ('ride-hail', ratio['ride-hail'], GREY, PART),
        ('Massachusetts: private', massachusetts['against']['all_others']['private'], GREY, PART),
    ],
    'miles per electric car over miles per other car',
    right=1.27,
)
tag(b, 'b')

# ---- c: miles in the next edition by miles in the first, with the lines fitted on either side of both cut-offs
binned, tests = rule['figure'], rule['next_edition']
for x, y in zip(binned['share_of_the_minimum'], binned['miles_next']):
    c.plot(100 * x, y, 'o', ms=3, color=ORANGE if x < 0.75 else GREY, zorder=3)
window, results = binned['window'], []
for name, line in (('at_three_quarters', 0.75), ('at_the_minimum', 1.0)):
    dashed(c, 100 * line)
    below, above = binned['lines'][name]['miles_next']
    c.plot([100 * (line - window), 100 * line], below, color='black', lw=1, zorder=4)
    c.plot([100 * line, 100 * (line + window)], above, color='black', lw=1, zorder=4)
    x = tests[name]['miles_next']
    results.append(
        f'at {line:.0%}: {100 * x["jump"]:+.1f} {between(100 * x["low"], 100 * x["high"], "{:.1f}".format)}%'
    )
c.set_xlim(22, 178)
c.set_xticks([25, 50, 75, 100, 125, 150, 175])
c.set_ylim(0, 1.6)
c.set_xlabel('miles in the first edition (% of the minimum)')
c.set_ylabel('miles in the next edition\nover the minimum')
text = minus('\n'.join(['just below against just above', *results]))
c.text(0.98, 0.05, text, transform=c.transAxes, ha='right', fontsize=5.8, bbox={'fc': 'white', 'ec': 'none', 'pad': 1})
tag(c, 'c')
save(fig, 'fig4_beyond_buses')
