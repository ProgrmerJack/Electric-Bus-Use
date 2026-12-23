"""Fig. 4: share of all buses owned that are on the road on a working day, by the hour: US fleets, all electric buses (a) and
those built since 2022 (b), and Israel (c)."""

from style import BLUE, GREY, SMALL, load, plt, save, tag

us, israel = load('same_clock'), load('israel_bus_days')['levels_built_since_2022']
every, recent = us['on_the_road'], us['on_the_road_built_since_2022']
panels = (
    (every['electric'], every['combustion'], 'United States', 'all electric buses, eight fleets', 'other buses'),
    (recent['electric'], recent['combustion'], 'United States', 'built since 2022, four fleets', 'other buses'),
    (israel['electric']['on_the_road'], israel['diesel']['on_the_road'], 'Israel', 'built since 2022', 'diesel buses'),
)
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.6), sharey=True, gridspec_kw={'wspace': 0.1})
middle = [hour + 0.5 for hour in israel['from_hour']]
for ax, letter, (electric, others, country, which, name) in zip(axes, 'abc', panels):
    electric, others = ([100 * x for x in group] for group in (electric, others))
    ax.fill_between(middle, electric, others, color=GREY, alpha=0.15, lw=0)
    ax.plot(middle, others, 's-', color=GREY, ms=2.6, lw=1.3, label=name)
    ax.plot(middle, electric, 'o-', color=BLUE, ms=2.6, lw=1.3, label='electric buses')
    ax.set_title(f'{country}\n{which}', fontsize=7, pad=14)
    ax.set_xticks(range(6, 25, 3))
    ax.set_xlabel('hour of a working day')
    ax.legend(
        loc='lower center', bbox_to_anchor=(0.5, 0.98), ncols=2, fontsize=SMALL, handlelength=1.5, columnspacing=1.0
    )
    tag(ax, letter)
axes[0].set_ylim(0, 70)
axes[0].set_ylabel('on the road\n(% of all buses owned)')
save(fig, 'fig4_same_clock')
