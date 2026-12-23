"""Supplementary Fig. 4: California's minimum mileage, miles in the next edition of the register by miles in the first."""

from style import GREY, ORANGE, dashed, load, plt, save
from text import between, minus  # style.py makes lib/ importable

rule = load('minimum_mileage_rule')
binned, tests = rule['figure'], rule['next_edition']
fig, ax = plt.subplots(figsize=(4.2, 3.2))
for x, y in zip(binned['share_of_the_minimum'], binned['miles_next']):
    ax.plot(100 * x, y, 'o', ms=3.5, color=ORANGE if x < 0.75 else GREY, zorder=3)

# the lines fitted on either side of both cut-offs
window, results = binned['window'], []
for name, line in (('at_three_quarters', 0.75), ('at_the_minimum', 1.0)):
    dashed(ax, 100 * line)
    below, above = binned['lines'][name]['miles_next']
    ax.plot([100 * (line - window), 100 * line], below, color='black', lw=1, zorder=4)
    ax.plot([100 * line, 100 * (line + window)], above, color='black', lw=1, zorder=4)
    x = tests[name]['miles_next']
    results.append(
        f'at {line:.0%}: {100 * x["jump"]:+.1f} {between(100 * x["low"], 100 * x["high"], "{:.1f}".format)}%'
    )
ax.set_xlim(22, 178)
ax.set_xticks([25, 50, 75, 100, 125, 150, 175])
ax.set_ylim(0, 1.6)
ax.set_xlabel('miles in the first edition (% of the minimum)')
ax.set_ylabel('miles in the next edition over the minimum')
text = minus('\n'.join(['just below against just above', *results]))
ax.text(
    0.98, 0.05, text, transform=ax.transAxes, ha='right', fontsize=6.2, bbox={'fc': 'white', 'ec': 'none', 'pad': 1}
)
save(fig, 'figS4_minimum_mileage')
