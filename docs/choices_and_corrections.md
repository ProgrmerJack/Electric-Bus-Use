# Choices and corrections that affect results

Scripts are given with the number of their folder in `pipeline/`; after the comma, the function.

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
| State vehicles for patrol, emergencies and fire are left out; plug-in hybrids count as vehicles with an engine | `lib/state_fleet.py`, `06/state_vehicles.py` |
| Israel's six days: only buses built in 2022–2025 are compared one by one, and the electric buses built before are shown apart; beside them stand all US electric buses followed and, alone, those built since 2022. Without this the US figures would hold pilots of 2019–2021 that Israel's leave out | `03/israel_bus_days.py`, `04/same_clock.py` |
| New York: the region follows from the county of the station, because the field in the source is wrong for electric cars; police models are left out | `00/new_york_inspections.py`, `06/owners_in_new_york.py` |
| New York: the state and local governments are one group, because the marks that tell them apart are not reliable; Teslas are shown apart, because seven in ten private electric cars but hardly any public ones are Teslas | `06/owners_in_new_york.py` |
| Massachusetts: the census gives neither make nor body type, and patrol cars are among the others, so only the ratio of private cars is used. What the same comparison does to New York's government cars, where both are known, is shown beside it. The edition of 2026 mostly repeats that of 2025 and is not used | `06/owners_in_massachusetts.py`; `06/owners_in_new_york.py`, `as_in_massachusetts` |
| The rule on minimum mileage is tested at two lines, the minimum and three-quarters of it, with every pair of consecutive usable editions; a vehicle also passes with 125 days of use, which the register does not hold. The rule became stricter by January 2025, so the last pair is also reported alone | `06/minimum_mileage_rule.py` |
