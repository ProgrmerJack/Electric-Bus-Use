"""Fig. 1: miles per bus bought, by build year (a), and the ratio in every subgroup (b)."""

from style import ALL, BLUE, GREEN, GREY, PALE, PART, SMALL, forest, load, plt, save, tag

purchase, now = load('since_purchase'), load('in_2025')
hydrogen = load('earlier_technologies')['pooled']['hydrogen_2018_2025']
fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 3.7), gridspec_kw={'wspace': 1.2, 'width_ratios': [0.95, 1]})

# ---- a: thousand miles a year per bus bought
years = [str(year) for year in range(2017, 2023)]
for i, year in enumerate(years):
    x = purchase['by_build_year'][year]
    electric, combustion = (x['miles_per_bus_bought_and_year'][kind] / 1000 for kind in ('electric', 'combustion'))
    named = {'label': None} if i else {}
    a.plot([electric, combustion], [i, i], color=PALE, lw=1.6, zorder=2)
    a.plot(electric, i, 'o', color=BLUE, ms=4.5, zorder=4, **(named or {'label': 'battery-electric'}))
    a.plot(combustion, i, 's', color=GREY, ms=4.2, zorder=4, **(named or {'label': 'combustion'}))
    a.text(1.01, i, f'{x["ratio"]:.2f}', transform=a.get_yaxis_transform(), fontsize=SMALL, va='center')
a.text(1.01, -0.62, 'ratio', transform=a.get_yaxis_transform(), fontsize=SMALL, color=GREY, va='center')
a.set_yticks(range(len(years)))
a.set_yticklabels([f'built {year}' for year in years])
a.set_ylim(5.5, -0.9)
a.set_xlim(0, 46)
a.set_xlabel('thousand miles a year per bus bought,\nfirst full year to 2025')
a.legend(loc='lower left', bbox_to_anchor=(-0.02, 1.0), ncol=2, handletextpad=0.2, columnspacing=1.2)
tag(a, 'a')

# ---- b: every way of splitting the fleets
makers, owned, funds = now['by_maker'], now['by_electric_buses_owned'], now['by_source_of_funds']
forest(
    b,
    [
        ('since purchase, built 2017–2022', purchase['all_makers'], BLUE, ALL),
        ('the same, without Proterra', purchase['without_proterra'], BLUE, ALL),
        ('in 2025, built 2016–2022', now['all_makers'], BLUE, ALL),
        None,
        ('built by Gillig', makers['Gillig'], BLUE, PART),
        ('BYD', makers['BYD'], BLUE, PART),
        ('New Flyer', makers['New Flyer'], BLUE, PART),
        ('Proterra (bankrupt 2023)', makers['Proterra'], BLUE, PART),
        None,
        ('agency owns 1–5 electric buses', owned['1-5'], BLUE, PART),
        ('6–15', owned['6-15'], BLUE, PART),
        ('16–40', owned['16-40'], BLUE, PART),
        None,
        ('federal formula grants', funds['federal formula funds'], BLUE, PART),
        ('other federal grants', funds['other federal funds'], BLUE, PART),
        ('other public money', funds['non-federal public funds'], BLUE, PART),
        None,
        ('run by the agency', now['run_by_the_agency'], BLUE, PART),
        ('run by a contractor', now['run_by_a_contractor'], BLUE, PART),
        None,
        ('hydrogen buses, 2018–2025', hydrogen, GREEN, PART),
    ],
    'miles per electric bus over miles per combustion bus,\nsame agency, build year and type',
    right=1.08,
)
tag(b, 'b')
save(fig, 'fig1_distance_since_purchase')
