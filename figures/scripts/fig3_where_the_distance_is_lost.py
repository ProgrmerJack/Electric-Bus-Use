"""Fig. 3: distance by its factors (a), how long buses are away (b), where the distance is lost (c), time of day (d)."""

from style import BLUE, GREY, ORANGE, PALE, SMALL, dashed, load, plt, save, tag
from text import minus  # style.py makes lib/ importable

positions, absences, gap = load('bus_positions'), load('long_absences'), load('what_holds_the_gap')
positions = {**positions['fleets'], **positions['autumn_2026']}
absences = {**absences['windows'], **absences['autumn_2026']}
rotterdam, clock = load('netherlands_bus_days')['rotterdam_battery_against_hybrid'], load('duties')['on_the_road']
FLEETS = {
    'chicago': 'Chicago',
    'newyork40': 'New York, 40 ft',
    'newyork60': 'New York, 60 ft',
    'sanfrancisco': 'San Francisco',
    'boston': 'Boston, 60 ft',
    'oakland': 'Oakland',
    'santamonica': 'Santa Monica',
    'seattle40': 'Seattle, 40 ft',
    'seattle60': 'Seattle, 60 ft',
    'madison': 'Madison, 60 ft',
}
MILES_PER_KM = 0.621371
N = len(FLEETS)

fig = plt.figure(figsize=(7.2, 8.4))
grid = fig.add_gridspec(2, 1, height_ratios=[1, 1.08], hspace=0.27)
top = grid[0].subgridspec(1, 4, wspace=0.14)
bottom = grid[1].subgridspec(1, 2, wspace=0.95, width_ratios=[1.2, 1])
right = bottom[1].subgridspec(2, 1, hspace=0.56)
b, c, d = fig.add_subplot(bottom[0]), fig.add_subplot(right[0]), fig.add_subplot(right[1])


# ---- a: electric over combustion buses in each factor of distance
def in_miles(x):
    return {**x, 'electric': x['electric'] * MILES_PER_KM, 'other': x['other'] * MILES_PER_KM}


rotterdam_in_miles = {
    'days_in_service': rotterdam['days_in_service'],
    'hours_on_such_days': rotterdam['hours_on_such_days'],
    'miles_an_hour': in_miles(rotterdam['km_an_hour']),
    'miles_a_day_per_bus': in_miles(rotterdam['km_a_day_per_bus']),
}
FACTORS = [
    ('days_in_service', 'share of days\nin service', lambda x: f'{100 * x["electric"]:.0f}% v {100 * x["other"]:.0f}%'),
    ('hours_on_such_days', 'hours on\nthose days', lambda x: f'{x["electric"]:.1f} v {x["other"]:.1f}'),
    ('miles_an_hour', 'speed\n(miles an hour)', lambda x: f'{x["electric"]:.1f} v {x["other"]:.1f}'),
    ('miles_a_day_per_bus', 'miles a day\nper bus owned', lambda x: f'{x["electric"]:.0f} v {x["other"]:.0f}'),
]
ROTTERDAM_Y = N + 0.35
names = [f'{name} ({positions[fleet]["electric_buses"]})' for fleet, name in FLEETS.items()]
for i, (factor, title, write) in enumerate(FACTORS):
    ax = fig.add_subplot(top[i])
    rows = [(y, positions[fleet][factor]) for y, fleet in enumerate(FLEETS)]
    for y, x in [*rows, (ROTTERDAM_Y, rotterdam_in_miles[factor])]:
        ax.plot([x['low'], x['high']], [y, y], color=BLUE, lw=1.2, zorder=3)
        ax.plot(x['ratio'], y, 'o', color=BLUE, ms=3.5, zorder=4)
        ax.text(0.04, y + 0.38, write(x), fontsize=5.6, color=GREY, va='center')
    dashed(ax)
    ax.axhline(N - 0.12, color=PALE, lw=0.6, zorder=1)
    ax.set_ylim(N + 0.95, -0.55)
    ax.set_xlim(0, 1.85 if factor == 'miles_an_hour' else 1.2)
    ax.set_xticks([0, 0.5, 1], ['0', '0.5', '1'])
    ax.set_yticks([*range(N), ROTTERDAM_Y], [*names, f'Rotterdam ({rotterdam["electric_buses"]})'])
    ax.tick_params(labelleft=i == 0)
    ax.set_title(title, fontsize=7)
    if i == 0:
        tag(ax, 'a', y=1.05)
fig.text(0.5, 0.519, 'electric buses over combustion buses', ha='center', va='center')

# ---- b: days in service, in short and in long absences
KINDS = (
    ('in_service', None, 'in service'),
    ('in_short_absences', PALE, 'absent for less than 14 days'),
    ('in_long_absences', ORANGE, 'for longer'),
)
for i, fleet in enumerate(FLEETS):
    for shift, group, own in ((-0.2, 'electric', BLUE), (0.2, 'other', GREY)):
        left = 0
        for kind, color, _ in KINDS:
            share = absences[fleet][kind][group]['value']
            b.barh(i + shift, share, 0.36, left=left, color=color or own, edgecolor='white', linewidth=0.5)
            if share >= 0.06:
                ink = 'black' if color == PALE else 'white'
                b.text(
                    left + share / 2, i + shift, f'{100 * share:.0f}', ha='center', va='center', fontsize=5.6, color=ink
                )
            left += share
b.set_yticks(range(N), FLEETS.values())
b.set_ylim(N - 0.45, -0.6)
b.set_xlim(0, 1)
b.set_xticks([0, 0.25, 0.5, 0.75, 1], ['0', '25', '50', '75', '100'])
b.set_xlabel('share of bus-days (%); upper bar electric buses,\nlower bar comparison buses')
patches = [plt.Rectangle((0, 0), 1, 1, color=color) for color in (BLUE, GREY, PALE, ORANGE)]
labels = ['in service, electric', 'in service, others', 'absent for less than 14 days', 'absent for longer']
b.legend(patches, labels, loc='lower left', bbox_to_anchor=(-0.02, 1.0), ncol=2, handlelength=0.8, columnspacing=1)
tag(b, 'b')

# ---- c: the four links of the chain, all fleets together, and an upper estimate for range
pooled = gap['pooled']['all_fleets']
PARTS = [
    ('long_absences', 'absent for 14 days or more', 0, ORANGE),
    ('kept_in_on_other_days', 'kept in on other days', 1, GREY),
    ('shorter_hours', 'shorter hours on days in service', 2, BLUE),
    ('lower_speed', 'lower speed', 3, GREY),
    ('range_if_days_are_cut', 'range, if longer days are cut', 4.6, GREY),
    ('range_if_duties_cannot_be_split', 'range, if duties cannot be split', 5.6, GREY),
]
for key, _, y, color in PARTS:
    x = pooled[key]
    c.plot([100 * x['low'], 100 * x['high']], [y, y], color=color, lw=1.2, zorder=3)
    c.plot(100 * x['share'], y, 'o', color=color, ms=3.5, zorder=4)
    c.text(1.01, y, minus(f'{100 * x["share"]:.0f}'), transform=c.get_yaxis_transform(), fontsize=SMALL, va='center')
dashed(c, 0)
c.axhline(3.8, color=PALE, lw=0.6, zorder=1)
c.set_yticks([y for *_, y, _ in PARTS], [label for _, label, *_ in PARTS])
c.set_ylim(6.1, -0.6)
c.set_xlim(-12, 62)
c.set_xlabel('share of the gap in distance (%)')
tag(c, 'c')

# ---- d: buses on the road by hour of the clock, of those in service on that day
middle_of_hour = [hour + 0.5 for hour in clock['from_hour']]
for group, name, color, marker in (('electric', 'electric', BLUE, 'o'), ('combustion', 'comparison buses', GREY, 's')):
    shares = [100 * share for share in clock['all_fleets'][group]]
    d.plot(middle_of_hour, shares, marker=marker, color=color, ms=3, lw=1.3, label=name)
d.set_xlim(4, 25)
d.set_xticks([6, 9, 12, 15, 18, 21, 24])
d.set_ylim(0, 85)
d.set_xlabel('hour of the day (weekdays)')
d.set_ylabel('on the road (% of buses\nin service that day)')
d.legend(loc='lower left', bbox_to_anchor=(-0.02, 1.0), ncol=2, handletextpad=0.4, columnspacing=1.2)
tag(d, 'd')
save(fig, 'fig3_where_the_distance_is_lost')
