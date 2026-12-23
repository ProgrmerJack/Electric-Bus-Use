"""Supplementary Fig. 3: buses before and after their maker fails, is sold or announces its exit."""

from style import BLUE, GREY, ORANGE, SMALL, dashed, load, plt, save, tag
from text import with_interval  # style.py makes lib/ importable

others, proterra = load('other_makers')['by_maker'], load('proterra')
chicago, dutch, reasons = load('chicago_proterra_buses'), load('dutch_makers'), load('recorded_reasons')
BANKRUPTCY, VAN_HOOL_BANKRUPT = 2023.6, 2024.28  # Proterra in August 2023, Van Hool in April 2024
BOX = {'fc': 'white', 'ec': 'none', 'pad': 0.8}

fig = plt.figure(figsize=(7.2, 6.4))
grid = fig.add_gridspec(2, 1, height_ratios=[2.2, 1], hspace=0.32)
upper = grid[0].subgridspec(2, 3, wspace=0.12, hspace=0.42)
lower = grid[1].subgridspec(1, 3, wspace=0.42)


def event(ax, year):
    ax.axvline(year, color='black', lw=0.6, zorder=1)


def change(ax, estimate, x, y, ha='left'):
    text = f'after over before\n{with_interval(estimate)}'
    ax.text(x, y, text, transform=ax.transAxes, fontsize=SMALL, ha=ha, va='bottom', bbox=BOX, zorder=6)


def by_year(ax, series, color, reference, low=0, high=9, **line):
    """Ratio by year with its interval; the year of reference is hollow."""
    ax.plot(list(series), [x['ratio'] for x in series.values()], color=color, lw=1.3, zorder=4, **line)
    for year, x in series.items():
        ax.plot([year, year], [max(x['low'], low), min(x['high'], high)], color=color, lw=0.9, zorder=3)
        fill = 'white' if year == reference else color
        ax.plot(year, x['ratio'], 'o', ms=3.5, color=fill, mec=color, mew=0.9, zorder=5)


# ---- a-f: one panel per maker: what happened, last report year before the event, date of the event
MAKERS = [
    ('Neoplan USA, plant closed 2006', 2005, 2006.04, others['Neoplan USA'], GREY),
    ('Orion, wound down 2012', 2012, 2012.3, others['Orion'], GREY),
    ('NABI, taken over 2013', 2012, 2013.47, others['NABI'], GREY),
    ('Nova, exit announced 2023', 2023, 2023.47, others['Nova'], GREY),
    ('ENC, exit announced 2024', 2023, 2024.08, others['ENC'], GREY),
    ('Proterra, bankrupt 2023', 2023, BANKRUPTCY, proterra, BLUE),
]
LOWEST, HIGHEST = 0.12, 3.2
first = None
for i, (title, base, date, result, color) in enumerate(MAKERS):
    ax = fig.add_subplot(upper[i // 3, i % 3], sharey=first)
    first = first or ax
    dashed(ax, vertical=False)
    event(ax, date)
    series = {int(year): x for year, x in result['each_agency_alike_by_year'].items()}
    series[base] = {'ratio': 1, 'low': 1, 'high': 1}
    series = dict(sorted(series.items()))
    by_year(ax, series, color, base, LOWEST, HIGHEST)
    years = list(series)
    ax.set_yscale('log')
    ax.set_ylim(LOWEST, HIGHEST)
    ax.set_yticks([0.25, 0.5, 1, 2], ['0.25', '0.5', '1', '2'])
    ax.minorticks_off()
    ax.set_xlim(years[0] - 0.7, years[-1] + 0.9)
    ax.set_xticks([years[0], base, years[-1]])
    ax.tick_params(labelleft=i % 3 == 0)
    ax.set_title(title, fontsize=7)
    tag(ax, 'abcdef'[i])
    change(ax, result['each_agency_alike'], 0.03, 0.03)

label = 'miles per bus against other makers’ (last year before the event = 1)'
fig.text(0.065, 0.66, label, rotation=90, ha='center', va='center')

ax_chicago, ax_dutch, ax_notes = (fig.add_subplot(lower[k]) for k in range(3))

# ---- g: Chicago by quarter; quarters with fewer than four sampled days are left out
quarters = {q: x['ratio'] for q, x in chicago['by_quarter'].items() if x['days_sampled'] >= 4}
middle = [int(q[:4]) + (int(q[-1]) - 0.5) / 4 for q in quarters]
event(ax_chicago, BANKRUPTCY)
ax_chicago.plot(middle, list(quarters.values()), 'o-', color=BLUE, ms=3, lw=1.3, zorder=4)
ax_chicago.set_ylim(0, 0.5)
ax_chicago.set_yticks([0, 0.25, 0.5])
ax_chicago.set_xlim(2022.2, 2027.0)
ax_chicago.set_xticks([2023, 2024, 2025, 2026])
ax_chicago.set_ylabel('hours in service per bus\nagainst older diesel buses')
ax_chicago.set_title('Proterra buses in Chicago', fontsize=7)
change(ax_chicago, chicago['hours_after_against_before'], 0.99, 0.74, ha='right')
tag(ax_chicago, 'g')

# ---- h: two European makers by year; the reference year is 2023
dashed(ax_dutch, vertical=False)
event(ax_dutch, VAN_HOOL_BANKRUPT)
for maker, name, color, shift, dashes in (
    ('ebusco', 'Ebusco', BLUE, -0.07, (None, None)),
    ('van_hool', 'Van Hool', GREY, 0.07, (3, 1.6)),
):
    series = {int(year) + 0.5 + shift: x for year, x in dutch['by_year'][maker].items()}
    by_year(ax_dutch, series, color, 2023.5 + shift, dashes=dashes, label=name)
ax_dutch.set_ylim(0, 1.6)
ax_dutch.set_yticks([0, 0.5, 1, 1.5])
ax_dutch.set_xlim(2020.9, 2027.1)
ax_dutch.set_xticks([2021.5, 2023.5, 2025.5], ['2021', '2023', '2025'])
ax_dutch.set_ylabel('in service by noon against\nVDL buses (2023 = 1)')
ax_dutch.set_title('Ebusco and Van Hool', fontsize=7)
ax_dutch.legend(loc='lower left', handlelength=2.2)
tag(ax_dutch, 'h')

# ---- i: electric buses idle for want of parts, by edition of the inventory
editions = reasons['agency_notes']['by_edition']
idle = {int(year): x['electric']['by_reason'].get('parts or support missing', 0) for year, x in editions.items()}
event(ax_notes, BANKRUPTCY)
ax_notes.bar(list(idle), list(idle.values()), width=0.55, color=ORANGE, zorder=3)
for year, buses in idle.items():
    ax_notes.text(year, buses + 1.5, str(buses), ha='center', fontsize=SMALL)
ax_notes.set_ylim(0, 60)
ax_notes.set_yticks([0, 20, 40, 60])
ax_notes.set_xlim(2020.4, 2025.6)
ax_notes.set_xticks([2021, 2023, 2025])
ax_notes.set_ylabel('electric buses idle\nfor want of parts')
ax_notes.set_title('All US agencies', fontsize=7)
tag(ax_notes, 'i')
save(fig, 'figS3_makers_before_and_after')
