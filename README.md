# Counting US electric buses hides how little they run

Code and data for the paper by **Abduxoliq Ashuraliyev** (Independent Researcher, Open Data Initiative, Tashkent, Uzbekistan; ORCID [0009-0003-5482-5526](https://orcid.org/0009-0003-5482-5526)).

**Archive:** Zenodo, doi:[10.5281/zenodo.25578072](https://doi.org/10.5281/zenodo.25578072) · **Code:** [github.com/ProgrmerJack/Electric-Bus-Use](https://github.com/ProgrmerJack/Electric-Bus-Use) · **Version:** 1.2.0

Governments count the clean vehicles they buy. This paper measures how far they run. It follows the full-size buses that US transit agencies reported in 21 yearly inventories from 2002 to 2025 and compares electric with combustion buses of the same agency and age. The main findings, with 95% intervals in brackets:

| Finding | Number |
|---|---|
| Distance of electric buses bought in 2017–2022, relative to combustion buses bought beside them | 0.38 [0.32, 0.44] |
| The same for buses built in 2022–2024 | 0.40 [0.33, 0.48] |
| The same for buses built in 2022–2024, by odometer | 0.45 [0.32, 0.63] |
| The same for city buses built in 2022–2025 in Israel, by odometer | 0.83 [0.80, 0.87] |
| The same in the United States on measures that other countries' records allow | 0.43–0.51 |
| The lowest figure on these measures in seven other countries, latest year | 0.71 |
| Electric buses in service on a weekday in ten US fleets, against other buses; of those built since 2022 | 55% and 80%; 63% |
| Days in service of electric city buses built since 2022 in Israel, relative to diesel buses of the same operator and build year | 0.99 [0.93, 1.05] |
| Cost per mile of an electric bus over a diesel bus, at the distances they run and at equal distance | 1.8–2.5 and 0.9–1.2 |
| Share of the lost distance that lies in absences of two weeks or more, in eight US cities | 39 [26, 52]% |
| Share that lies in shorter hours on days in service | 39 [25, 53]% |
| Part of these shorter hours that lies in the duties the buses were given, in six cities | 84 [62, 107]% |
| Electric cars, SUVs and pickups of California's state agencies, relative to comparable vehicles | 0.54 [0.48, 0.60] |
| Electric cars of governments in New York, relative to comparable cars | 0.86 [0.73, 1.01] |

The paper also asks what became of buses after their maker failed, was sold or left the market. Its supplement adds the cars of one failed maker, Fisker, and a test of California's minimum mileage for state vehicles.

Version 1.2.0 adds six days of positions of every city bus in Israel, the same measures for the US fleets, the cost per mile, buses built in 2022–2024 and a check by fuel; all earlier results are unchanged. Fig. 4 is new and the former Fig. 4 is now Fig. 5; Supplementary Table 13 is new and later tables move up by one; Fig. 3 has lost its fourth panel and Fig. 1b its row on hydrogen buses. In version 1.1.0 the two topics had moved from the paper to its supplement. Versions 1.0.0 and 1.1.0 carried the earlier title of the paper, “Publicly bought electric buses are underused in the United States”.

---

## Quick start

All data are in this repository and in the archive (110 MB); nothing else has to be downloaded.

```bash
python -m venv .venv && source .venv/bin/activate      # Python 3.12 or later
pip install -r requirements.txt
./run_pipeline.sh                                      # about a minute
```

The run rebuilds every result, table and figure from the files in `data/` and writes them over the stored ones. With Python 3.14 and the versions in `requirements.txt`, `git status` shows no change afterwards: every output is the same, byte for byte. (In the archive from Zenodo, compare with a second unpacked copy: `diff -r`.)

| To check | Look at |
|---|---|
| a result in the text | `docs/FINDINGS.md`: the reported results, each with the file it comes from |
| a supplementary table | `results/supplementary_tables.md` |
| a figure | `figures/output/` |

Every script also runs on its own, for example `OMP_NUM_THREADS=4 python pipeline/05_after_a_maker_fails/proterra.py`; another number of threads can change the tenth digit of a few results.

## Terms

| Term | Meaning |
|---|---|
| edition | the inventory of vehicles that agencies file for one report year |
| fleet | one row of it: like vehicles of one agency, with their build year, maker, fuel, number and miles |
| ratio | distance per electric vehicle over distance per comparison vehicle, buses owned or bought, idle ones included |
| day in service | a day on which a bus reports positions on a trip for 30 minutes or more |
| long absence | 14 days or more in a row without service |
| duty | what one vehicle is meant to do between leaving the depot and coming back; the "block" of a timetable |

## Where to start reading

1. `lib/estimation.py`: the one model behind nearly all US ratios. It explains the miles of a fleet with its number of buses as exposure, so that idle buses count, and compares fleets that share the same agency, build year and bus type.
2. `pipeline/01_build_data/build_fleet_panel.py`: how 21 yearly workbooks become one panel, with every row dropped or corrected.
3. `pipeline/02_distance_in_the_united_states/since_purchase.py`: the main result, with `since_purchase()` in `lib/fleets.py`, which counts the buses bought.
4. `pipeline/04_why_buses_stand_still/duties.py`: how much of the shorter days of electric buses lies in the duties they are given.
5. `pipeline/03_other_countries/israel_bus_days.py`: every city bus of a country, electric against diesel at the same operator.
6. `pipeline/01_build_data/clean_state_fleet.py` with `lib/state_fleet.py`: California's register, and the faults in it that had to be handled.
7. `pipeline/06_other_owners_and_a_rule/owners_in_new_york.py`: the cars of governments, private owners and ride-hail drivers.

Each script starts with the question it answers, the files it reads and writes, and the place in the paper where the result appears.

## Repository layout

```
├── run_pipeline.sh              runs stages 01 to 07 and the figures, in order
├── paths.py                     every path in one place
├── lib/                         shared modules
│   ├── estimation.py            Poisson models with absorbed effects and clustered errors
│   ├── inventory.py             reading the yearly inventories: columns, bus types, makers, fuels
│   ├── fleets.py                following fleets over time; samples and comparisons used by several scripts
│   ├── transit_returns.py       service, energy and peak-vehicle returns of US agencies
│   ├── state_fleet.py           California's register of state vehicles, and its minimum mileages
│   ├── positions.py             US buses followed by number: days, hours, speed, absences
│   ├── position_records.py      from single position reports to minutes and miles (stage 00)
│   ├── dutch_buses.py           Dutch buses followed by number
│   ├── storage.py, text.py      result files; how numbers are written
│   └── download.py              used by stage 00 only
├── pipeline/
│   ├── 00_fetch_inputs/         downloads (not needed for a rerun; new files go to data/fresh/)
│   ├── 01_build_data/           21 yearly inventories → one panel; the agencies' notes; state vehicles
│   ├── 02_distance_in_the_united_states/
│   ├── 03_other_countries/
│   ├── 04_why_buses_stand_still/
│   ├── 05_after_a_maker_fails/
│   ├── 06_other_owners_and_a_rule/
│   └── 07_tables_and_reported_numbers/
├── figures/scripts/             one script per figure; figures/output/ holds each as PDF and PNG
├── results/                     one JSON file per script, and the supplementary tables
├── data/                        see data/README.md
│   ├── raw/                     files as published
│   ├── extracts/                what was kept of sources too large to ship
│   ├── coded/                   tables entered by hand from documents
│   └── derived/                 built by stage 01
└── docs/FINDINGS.md             reported numbers with their sources (written by stage 07)
```

## From the code to the paper

Folders are given by their number. Each script writes the result file of the same name.

| Paper | Script |
|---|---|
| Abstract, Fig. 1a, Supplementary Table 28 (buses since purchase) | `02/since_purchase.py` |
| Fig. 1b, Supplementary Table 1 (subgroups in 2025) | `02/in_2025.py` |
| Supplementary Table 29 (age, experience) | `02/age_and_experience.py` |
| Abstract, Fig. 2a, Supplementary Table 2 (gas, hybrid, hydrogen) | `02/earlier_technologies.py` |
| Abstract, Fig. 2b, Supplementary Table 3 (national statistics) | `03/national_statistics.py` |
| Abstract, Fig. 2b, Supplementary Fig. 1, Supplementary Tables 4–6 (odometers of single buses) | `03/finland_and_us_odometers.py`, `03/denmark_odometers.py`, `03/israel_odometers.py` |
| Abstract, Fig. 4, Supplementary Table 13 (six days in Israel and the same measures in US cities) | `03/israel_bus_days.py`, `04/same_clock.py` |
| Fig. 3a, Supplementary Tables 7, 8, 10 and 12 (days, hours, speed) | `04/bus_positions.py`, `04/speed_needed.py`, `03/netherlands_bus_days.py` |
| Fig. 3b, Supplementary Tables 9 and 10 (absences) | `04/long_absences.py` |
| Abstract, Fig. 3c, Table 1, Supplementary Table 11 (where the distance is lost; range) | `04/what_holds_the_gap.py` |
| Table 1, Supplementary Table 14 (duties given and finished, short and long, time of day, trading) | `04/duties.py` |
| Supplementary Fig. 3i, Supplementary Tables 18 and 32 (recorded reasons) | `04/recorded_reasons.py` |
| Supplementary Table 19 (evaluated fleets; Oakland) | `04/evaluation_logs.py`, `04/oakland_by_technology.py` |
| Supplementary Tables 15–17 (need, share of the fleet, replacement) | `02/need_for_electric_buses.py`, `02/share_of_fleet.py`, `02/fleet_replacement.py` |
| Supplementary Figs. 2 and 3, Supplementary Table 20 (Proterra) | `05/proterra.py` |
| Supplementary Fig. 3 (Chicago) | `05/chicago_proterra_buses.py` |
| Supplementary Figs. 2 and 3, Supplementary Tables 21, 22 and 33 (other makers, who supplied parts, ISE) | `05/other_makers.py`, `05/ise_drives.py` |
| Supplementary Figs. 2 and 3, Supplementary Table 23 (Ebusco, Van Hool) | `05/dutch_makers.py` |
| Supplementary Fig. 2, Supplementary Table 34 (Fisker) | `05/fisker.py` |
| Abstract, Fig. 5a and b, Supplementary Table 24 (state vehicles in California) | `02/state_vehicles.py` |
| Abstract, Fig. 5c, Supplementary Tables 25 and 26 (electric cars in New York by owner) | `06/owners_in_new_york.py` |
| Fig. 5c, Supplementary Table 26 (electric cars in Massachusetts) | `06/owners_in_massachusetts.py` |
| Supplementary Fig. 4, Supplementary Table 35 (the minimum mileage) | `06/minimum_mileage_rule.py` |
| Supplementary Table 31 (Toronto) | `05/toronto.py` |
| Abstract, Discussion, Methods (cost per mile) | `02/cost_per_mile.py` |
| Supplementary Note 1 (fuel not burned) | `02/fuel_not_burned.py` |
| Abstract, Discussion (miles, diesel, carbon, buses needed), Supplementary Table 30 | `02/shortfall.py`, `03/finland_and_us_odometers.py` |
| Supplementary Table 27 (editions of the inventory) | `01/build_fleet_panel.py` |

## Choices and corrections that affect results

| Choice | Where |
|---|---|
| A retired bus counts as one that runs nothing; buses bought are counted over all build years of an agency, maker and technology, because build years are relabelled between editions | `lib/fleets.py`, `since_purchase` |
| Active buses without mileage are a missing report; no active bus and no mileage is a true zero | `01/build_fleet_panel.py`, `main` |
| Buses on renewable diesel filed as "Other", and hybrids filed as diesel, are put in their class | `01/build_fleet_panel.py`, `classify` |
| New York City, 2025: articulated buses listed twice, and miles since delivery filed as miles of the year | `01/build_fleet_panel.py`, `correct_new_york_2025` |
| Los Angeles, 2025: an implausible record for Proterra buses; results are given with and without it | `05/proterra.py`, `los_angeles_record` |
| A day of bus positions begins at three in the morning, cut by time stamps (in Chicago it is the calendar day) | `00/us_bus_positions.py`, `00/us_bus_positions_2026.py` |
| A bus is in service on a day with at least 30 minutes of positions; an absence is long from 14 days (also tried: 7 and 30) | `lib/positions.py`, `04/long_absences.py` |
| Days in service are the days outside long absences times the share of these on which the bus goes out, so that all links of the chain multiply. Dividing the days by differences instead would give long absences 56% of the gap in distance, not 39% | `04/long_absences.py`, `held_by_long_absences`; `04/what_holds_the_gap.py`, `long_absences_by_differences` |
| A duty is the "block" of the timetable: what one vehicle does between leaving the depot and coming back. The first bus seen on it has begun it. What it holds is what all buses together ran on it that day; the timetable's own times give the same picture | `00/us_bus_duties.py`; `04/duties.py` |
| To test range, agencies are sorted by their combustion buses' mileage in 2017–2020, not in the years of the ratio | `04/what_holds_the_gap.py`, `by_length_of_duties` |
| Proterra's earlier trend is fitted to the years before the failure only | `05/proterra.py`, `beyond_the_trend` |
| The electric buses needed in place of all combustion buses follow from miles per bus of any age in 2025, not from the ratio since purchase, which compares buses of equal age | `02/shortfall.py`, `fleet_to_replace` |
| Single makers in Finland have one to six operators, so no interval is given | `03/finland_and_us_odometers.py`, `by_maker` |
| California's register: the edition of 2021 repeats the mileage of 2020, that of 2019 mostly repeats 2018, and seven more agency-years hold lifetime readings; none of these is used | `lib/state_fleet.py`, `01/clean_state_fleet.py` |
| State vehicles for patrol, emergencies and fire are left out; plug-in hybrids count as vehicles with an engine | `lib/state_fleet.py`, `02/state_vehicles.py` |
| Israel's six days: only buses built in 2022–2025 are compared one by one, and the electric buses built before are shown apart; beside them stand all US electric buses followed and, alone, those built since 2022. Without this the US figures would hold pilots of 2019–2021 that Israel's leave out | `03/israel_bus_days.py`, `04/same_clock.py` |
| New York: the region follows from the county of the station, because the field in the source is wrong for electric cars; police models are left out | `00/new_york_inspections.py`, `06/owners_in_new_york.py` |
| New York: the state and local governments are one group, because the marks that tell them apart are not reliable; Teslas are shown apart, because seven in ten private electric cars but hardly any public ones are Teslas | `06/owners_in_new_york.py` |
| Massachusetts: the census gives neither make nor body type, and patrol cars are among the others, so only the ratio of private cars is used. What the same comparison does to New York's government cars, where both are known, is shown beside it. The edition of 2026 mostly repeats that of 2025 and is not used | `06/owners_in_massachusetts.py`; `06/owners_in_new_york.py`, `as_in_massachusetts` |
| The rule on minimum mileage is tested at two lines, the minimum and three-quarters of it, with every pair of consecutive usable editions; a vehicle also passes with 125 days of use, which the register does not hold. The rule became stricter by January 2025, so the last pair is also reported alone | `06/minimum_mileage_rule.py` |

## Reproduction

On 24 December 2026 the repository was cloned, all 62 output files were deleted (38 result files, the supplementary tables, the list of findings, the derived data and the figures) and the pipeline rebuilt them from `data/raw`, `data/extracts` and `data/coded`. With Python 3.14 `git status` found no difference to the stored files. With Python 3.13 the content was the same, and only twelve compressed files (three data tables and the nine PDF figures) were packed differently. With another number of threads, four of 8,595 numbers changed in the tenth digit.

The download scripts were tried on 22 and 23 December. The federal returns, the national statistics, the Finnish extract and Toronto's incidents came back with the same values in full; the Danish register, the Dutch messages and Chicago's positions were repeated for samples, also with the same values. For the archive of 2026, three days in three cities were counted again by a separate program: of 653 buses one differed in being in service, hours differed by up to 0.6% and miles by 0.1%. The duties of Madison and Oakland were counted again from the raw files by a separate program, with the same results to four digits, and so was the week in Israel, with the same ratios.

These runs were not an independent check; `codecheck.yml` lists the outputs for one.

Random draws (resampling, shuffling) use fixed seeds.

## Citation

> Ashuraliyev, A. Counting US electric buses hides how little they run (2026).
>
> Data, results and code: Ashuraliyev, A. Counting US electric buses hides how little they run: data, results and code, version 1.2.0. Zenodo (2026). https://doi.org/10.5281/zenodo.25578072

## Licence

Code: MIT (see `LICENSE`). Results, coded tables and other data made for this study: CC BY 4.0. Files of third parties keep the terms of their publishers, listed file by file in `data/README.md`; note that the extracts from the Bus Observatory are for non-commercial use only (CC BY-NC 4.0), that those from Chicago's bus tracker may be used to promote public transport but not for other purposes without the agency's permission, and that the table of Dutch fleets, taken from Wikipedia, and the extract from Israel's bus positions are under CC BY-SA 4.0.
