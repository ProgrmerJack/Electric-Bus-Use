"""Fig. 4: share of all buses owned that are on the road on a working day, by the hour, in US cities (a) and in Israel (b)."""

from style import BLUE, GREY, SMALL, load, plt, save, tag

us, israel = load('same_clock')['on_the_road'], load('israel_bus_days')['levels_built_since_2022']
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7), sharey=True, gridspec_kw={'wspace': 0.12})
panels = (
    (us['from_hour'], us['electric'], us['combustion'], 'United States, eight fleets in six cities', 'other buses'),
    (
        israel['from_hour'],
        israel['electric']['on_the_road'],
        israel['diesel']['on_the_road'],
        'Israel, all city buses built since 2022',
        'diesel buses, same operator and age',
    ),
)
for ax, letter, (hours, electric, others, place, name) in zip(axes, 'ab', panels):
    middle = [hour + 0.5 for hour in hours]
    ax.fill_between(middle, [100 * x for x in electric], [100 * x for x in others], color=GREY, alpha=0.15, lw=0)
    ax.plot(middle, [100 * x for x in others], 's-', color=GREY, ms=3, lw=1.4, label=name)
    ax.plot(middle, [100 * x for x in electric], 'o-', color=BLUE, ms=3, lw=1.4, label='electric buses')
    ax.set_title(place, fontsize=7, pad=14)
    ax.set_xticks(range(6, 25, 3))
    ax.set_xlabel('hour of a working day')
    ax.legend(
        loc='lower center', bbox_to_anchor=(0.5, 0.98), ncols=2, fontsize=SMALL, handlelength=1.6, columnspacing=1.2
    )
    tag(ax, letter)
axes[0].set_ylim(0, 70)
axes[0].set_ylabel('on the road\n(% of all buses owned)')
save(fig, 'fig4_same_clock')
