"""Supplementary Fig. 1: lifetime odometer per year of service in Finland, Denmark and the US, and one maker present in all three."""

from style import ALL, BLUE, GREY, ORANGE, PART, SMALL, dashed, estimate, load, plt, save

odometers, denmark = load('finland_and_us_odometers'), load('denmark_odometers')
finland, us = odometers['finland'], odometers['united_states']
scheduled, danish_makers = denmark['scheduled_service_only'], denmark['scheduled_service_by_make']


def finnish(make, name, color=GREY):
    x = finland['by_maker'][make]
    return name, {'ratio': x['ratio']}, x['km_a_year'], color, PART


def danish(make, name, color=GREY):
    x = danish_makers[make]
    return name, x['ratio_to_all_other_buses'], x['km_a_year'], color, PART


def american(maker, name, color=GREY):
    x = us[maker]
    return name, x['against_all_transit_buses'], x['km_a_year'], color, PART


in_finland, in_us = finland['electric']['km_a_year'], us['all makers']['km_a_year']
rows = [
    ('Finland, same municipality', finland['same_municipality'], in_finland, BLUE, ALL),
    ('Finland, all city buses', finland['against_all_city_buses_in_the_country'], in_finland, BLUE, ALL),
    finnish('VOLVO', 'Volvo'),
    finnish('YUTONG', 'Yutong'),
    finnish('BYD', 'BYD', ORANGE),
    finnish('VDL', 'VDL'),
    None,
    ('Denmark, scheduled service', scheduled['ratio'], scheduled['electric']['km_a_year'], BLUE, ALL),
    danish('YUTONG', 'Yutong'),
    danish('BYD', 'BYD', ORANGE),
    danish('VOLVO', 'Volvo'),
    None,
    ('United States, same agency', us['all makers']['same_agency'], in_us, BLUE, ALL),
    ('United States, all transit buses', us['all makers']['against_all_transit_buses'], in_us, BLUE, ALL),
    american('New Flyer', 'New Flyer'),
    american('Gillig', 'Gillig'),
    american('BYD', 'BYD', ORANGE),
    american('Proterra', 'Proterra'),
]

fig, ax = plt.subplots(figsize=(4.6, 3.9))
RATIO_X, KM_X = 1.03, 1.22  # of the width of the panel
across = ax.get_yaxis_transform()
y, places, labels = 0, [], []
for row in rows:
    if row is None:
        y += 0.55
        continue
    label, x, km, color, marker = row
    estimate(ax, x, y, color, marker)
    ax.text(RATIO_X, y, f'{x["ratio"]:.2f}', transform=across, fontsize=SMALL, va='center')
    ax.text(KM_X, y, f'{km / 1000:.0f}', transform=across, fontsize=SMALL, va='center')
    places.append(y)
    labels.append(label)
    y += 1
dashed(ax)
ax.text(RATIO_X, -1.0, 'ratio', transform=across, fontsize=SMALL, color=GREY, va='center')
ax.text(KM_X, -1.0, 'thousand km\na year', transform=across, fontsize=SMALL, color=GREY, va='center')
ax.set_yticks(places)
ax.set_yticklabels(labels)
ax.set_ylim(y - 0.4, -0.7)
ax.set_xlim(0, 1.35)
ax.set_xticks([0, 0.25, 0.5, 0.75, 1, 1.25])
ax.set_xlabel('lifetime distance per year of service, electric buses\nover other buses of the same age')
save(fig, 'figS1_one_yardstick_three_countries')
