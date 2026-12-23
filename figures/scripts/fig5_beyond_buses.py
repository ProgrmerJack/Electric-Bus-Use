"""Fig. 5: California's state vehicles in 2022-2025 (a) and by year (b), and electric cars by owner in two states (c)."""

from style import ALL, BLUE, GREY, PART, dashed, forest, load, plt, save, tag

state, new_york, massachusetts = load('state_vehicles'), load('owners_in_new_york'), load('owners_in_massachusetts')
fig = plt.figure(figsize=(7.2, 3.8))
grid = fig.add_gridspec(1, 2, wspace=0.95)
right = grid[1].subgridspec(2, 1, height_ratios=[1, 1.25], hspace=0.6)
a, b, c = fig.add_subplot(grid[0]), fig.add_subplot(right[0]), fig.add_subplot(right[1])

# ---- a: California, all agencies and usable years together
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
        ('without the transportation dept.', state['without_the_department_of_transportation'], BLUE, PART),
    ],
    'miles per electric vehicle over\nmiles per vehicle with an engine',
    right=1.08,
)
tag(a, 'a')

# ---- b: the same by year
years = [int(year) for year in state['by_year']]
ratios, low, high = ([x[key] for x in state['by_year'].values()] for key in ('ratio', 'low', 'high'))
b.fill_between(years, low, high, color=BLUE, alpha=0.15, lw=0)
b.plot(years, ratios, 'o-', color=BLUE, ms=3.5, lw=1.4)
dashed(b, vertical=False)
b.set_ylim(0, 1.08)
b.set_yticks([0, 0.25, 0.5, 0.75, 1])
b.set_xticks(range(2016, 2026, 3))
b.set_xlabel('year of the register')
b.set_ylabel('ratio, as in a')
tag(b, 'b')

# ---- c: by owner
ratio, by_make = new_york['electric_over_other'], new_york['by_make']
forest(
    c,
    [
        'New York',
        ('governments', ratio['government'], BLUE, PART),
        ('private', ratio['private'], GREY, PART),
        ('private, Teslas', by_make['private Teslas'], GREY, PART),
        ('private, other makes', by_make['private cars of other makes'], GREY, PART),
        ('ride-hail', ratio['ride-hail'], GREY, PART),
        'Massachusetts',
        ('private', massachusetts['against']['all_others']['private'], GREY, PART),
    ],
    'miles per electric car over miles per other car',
    right=1.27,
)
tag(c, 'c')
save(fig, 'fig5_beyond_buses')
