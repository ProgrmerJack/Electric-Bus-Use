"""Fig. 2: earlier bus technologies in the United States (a) and electric buses in eight countries (b)."""

from style import BLUE, GREEN, GREY, ORANGE, PART, REGISTERED, dashed, forest, load, plt, save, tag

technologies, countries = load('earlier_technologies'), load('national_statistics')
odometers, denmark, israel = load('finland_and_us_odometers'), load('denmark_odometers'), load('israel_odometers')
fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={'wspace': 0.52, 'width_ratios': [1.25, 1]})

# ---- a: ratio by year
for by_year, color, marker, name in (
    (technologies['gas'], GREEN, 's', 'natural gas'),
    (technologies['hybrid'], ORANGE, '^', 'hybrid'),
    (technologies['battery_against_diesel'], BLUE, 'o', 'battery-electric'),
):
    years = sorted(int(year) for year in by_year)
    estimates = [by_year[str(year)] for year in years]
    a.fill_between(years, [x['low'] for x in estimates], [x['high'] for x in estimates], color=color, alpha=0.15, lw=0)
    a.plot(years, [x['ratio'] for x in estimates], marker=marker, color=color, ms=3, lw=1.3, label=name, zorder=3)
dashed(a, vertical=False)
a.set_xlim(2001.4, 2025.6)
a.set_xticks(range(2002, 2026, 4))
a.set_ylim(0, 1.6)
a.set_yticks([0, 0.25, 0.5, 0.75, 1, 1.25, 1.5])
a.set_xlabel('report year')
a.set_ylabel('miles per bus over miles per diesel bus,\nsame agency, build year and type')
a.legend(loc='lower left', bbox_to_anchor=(-0.02, 1.0), ncol=3, handletextpad=0.4, columnspacing=1.2)
tag(a, 'a')

# ---- b: electric buses in eight countries, on the measure their records allow
latest = {name: countries[name]['2025'] for name in ('norway', 'sweden', 'netherlands', 'united_states')}
forest(
    b,
    [
        'all registered buses, 2025',
        ('Norway', latest['norway'], GREY, REGISTERED),
        ('Sweden', latest['sweden'], GREY, REGISTERED),
        ('Netherlands', latest['netherlands'], GREY, REGISTERED),
        ('France (2024)', countries['france']['2024'], GREY, REGISTERED),
        ('United States', latest['united_states'], BLUE, REGISTERED),
        None,
        'odometers at equal age',
        ('Finland', odometers['finland']['same_municipality'], GREY, PART),
        ('Denmark', denmark['scheduled_service_only']['ratio'], GREY, PART),
        ('Israel', israel['against_diesel'], GREY, PART),
        ('United States', odometers['united_states']['all makers']['same_agency'], BLUE, PART),
    ],
    'distance per electric bus over\ndistance per other bus',
    right=1.35,
)
tag(b, 'b')
save(fig, 'fig2_technologies_and_countries')
