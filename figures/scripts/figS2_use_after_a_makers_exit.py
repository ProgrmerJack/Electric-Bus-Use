"""Supplementary Fig. 2: use of a maker's buses or cars after its failure, sale or exit."""

from style import ALL, BLUE, GREY, PART, forest, load, plt, save

proterra, others = load('proterra'), load('other_makers')
dutch, fisker, ise = load('dutch_makers'), load('fisker'), load('ise_drives')['model']
together, by_maker = others['together_each_agency_alike'], others['by_maker']
ebusco, at_age = dutch['ebusco']['main'], proterra['at_given_age']

fig, ax = plt.subplots(figsize=(4.4, 4.1))
forest(
    ax,
    [
        'buses: after over before, against other makers',
        ('Proterra, bankrupt 2023', proterra['each_agency_alike'], BLUE, PART),
        ('Proterra, at a given age', at_age['each_agency_alike']['proterra_against_other_makers'], BLUE, PART),
        ('Proterra, ages seen before and after', at_age['ages_3_to_7']['proterra_against_other_makers'], BLUE, PART),
        ('Van Hool, bankrupt 2024 (hydrogen)', dutch['van_hool']['out_by_noon'], GREY, PART),
        ('Ebusco, out of money 2024: operator 1', ebusco['groningen_drenthe']['out_by_noon'], GREY, PART),
        ('Ebusco: operator 2', ebusco['connexxion']['out_by_noon'], GREY, PART),
        *(
            (f'{maker}, {what}', by_maker[maker]['each_agency_alike'], GREY, PART)
            for maker, what in (
                ('Neoplan USA', 'closed 2006'),
                ('Orion', 'closed 2012'),
                ('NABI', 'sold 2013'),
                ('Nova', 'exit announced 2023'),
                ('ENC', 'exit announced 2024'),
            )
        ),
        ('these five together', together['all_five'], GREY, ALL),
        ('Hybrids with drives by ISE, bankrupt 2010', ise['each_agency_alike'], GREY, PART),
        None,
        'cars: over other electric cars, after the failure',
        ('Fisker, bankrupt 2024: ride-hail firm', fisker['ride_hail']['against_other_electric'], GREY, PART),
        ('Fisker, private owners', fisker['private'], GREY, PART),
    ],
    'ratio of use',
    right=1.7,
)
save(fig, 'figS2_use_after_a_makers_exit')
