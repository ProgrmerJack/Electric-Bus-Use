# Findings: the numbers of the paper and where they come from

Written by `pipeline/07_tables_and_reported_numbers/reported_numbers.py`, which puts each statement together from the files in `results/`. A source is the name of the result file and, after the colon, the key in it. Ratios are distance per electric vehicle over distance per comparison vehicle; brackets hold 95% intervals. The supplementary tables, with every comparison made, are in `results/supplementary_tables.md`.

## Abstract

| Statement | Source in `results/` |
|---|---|
| have covered 38% (95% interval 32–44%) of the distance of combustion buses bought beside them | since_purchase: all_makers |
| Estimates that assume equal distance overstate the carbon avoided 2.7-fold | since_purchase: all_makers; shortfall: carbon |
| By odometer, electric buses built since 2022 have run 45% as far as others in the United States and 83% in Israel | finland_and_us_odometers: united_states_built_2022_to_2024; israel_odometers: built_since_2022_against_diesel |
| California's electric state vehicles lag too (54%), New York's electric government cars less clearly | state_vehicles: all; owners_in_new_york: electric_over_other |

## Electric buses have covered two-fifths of the distance

| Statement | Source in `results/` |
|---|---|
| The 158 agencies that bought both kinds of bus in 2017–2022 acquired 1,647 battery-electric and 15,088 combustion buses | since_purchase: all_makers |
| each electric bus covered 15,018 miles a year and each combustion bus 37,908 | since_purchase: all_makers |
| electric buses ran 0.38 [0.32, 0.44] of the distance (brackets give 95% intervals throughout) | since_purchase: all_makers |
| Without buses by Proterra the ratio is 0.46 [0.39, 0.54] | since_purchase: without_proterra |
| One combustion bus did the work of 2.7 electric ones | shortfall: electric_buses_per_combustion_bus |
| The ratio is 0.25–0.49 by build year, with later years somewhat better (+9 [1, 17]% a year) but no gain after 2020; buses built in 2022–2024 stand at 0.40 [0.33, 0.48] | since_purchase: by_build_year, change_in_ratio_per_later_build_year, built_2022_to_2024 |
| electric buses built in 2016–2022 ran 0.39 [0.32, 0.48] of the distance of their combustion counterparts | in_2025: all_makers |
| and 3% reached parity | in_2025: agency_by_agency |
| The ratio was 0.51 for Gillig, 0.47 for BYD, 0.46 for New Flyer and 0.21 for Proterra | in_2025: by_maker |
| The ratio is 0.38 [0.33, 0.44] both for buses owned by a public agency and without agencies whose fleets report more miles than their service returns allow | since_purchase: owned_by_a_public_agency, service_returns |
| the logarithm of the ratio is 20% smaller since purchase and 25% smaller in 2025 | since_purchase, in_2025: all_makers, without_proterra |

## Supplementary Note 1: fuel not burned

| Statement | Source in `results/` |
|---|---|
| We estimated $k$ for 220 agencies in 2022–2025 | fuel_not_burned: share_at_mid_year |
| Fuel gives 0.90 [0.48, 1.32], or 0.53 [0.25, 0.81] with every agency alike, and the odometers give 0.68 [0.45, 0.91] and 0.64 [0.44, 0.83] in the same model | fuel_not_burned: share_at_mid_year |
| With the share at the end of the year fuel gives 0.61 [0.28, 0.95], and for the 74 agencies above five million miles 1.08 [0.45, 1.71] | fuel_not_burned: share_at_the_end_of_the_year, above_5_million_miles |

## Earlier technologies came close to diesel

| Statement | Source in `results/` |
|---|---|
| Hybrid buses up to six years old ran 0.98 [0.91, 1.06] of the distance of comparable diesel buses in 2004–2012 | earlier_technologies: pooled |
| natural-gas buses, already common in 2002, 0.89 [0.82, 0.97] in 2002–2007 | earlier_technologies: pooled |
| their ratio to diesel was 0.28 in 2018, 0.41 in 2020 and 0.40 in 2025, and never above 0.42 | earlier_technologies: battery_against_diesel |
| Without Proterra the ratio to all combustion buses may be rising slowly, by 5 [0, 11]% a year since 2018, against 2 [−2, 6]% for all makers | age_and_experience: yearly_change_in_ratio_ages_1_to_6 |

## Electric buses run further elsewhere

| Statement | Source in `results/` |
|---|---|
| US electric buses ran 0.51 of the distance of diesel buses in 2025, against 0.86 in the Netherlands, 1.07 in Sweden and 1.27 in Norway | national_statistics |
| French city buses reached 0.85 in 2024 | national_statistics: france |
| In 2025 the average electric bus ran 63,000 km in the Netherlands and 53,000 in Sweden, as far as the average US diesel bus (53,000) or further, against 27,000 in the United States | national_statistics: netherlands, sweden, united_states |
| The Dutch ratio was 0.59–0.68 until 2020 and 0.86–0.96 since, the US one 0.35–0.40 before 2020 and 0.49–0.54 since | national_statistics: netherlands, united_states |
| at equal age the ratio is 0.93 in Finland, 0.84 in Denmark and 0.73 in Israel, against 0.43 in the United States | finland_and_us_odometers; denmark_odometers; israel_odometers |
| Electric city buses ran 0.93 [0.80, 1.07] of the yearly distance of others with the same years of service in the same municipality | finland_and_us_odometers: finland |
| there electric buses ran 0.43 [0.37, 0.50] of the distance of others at the same agency | finland_and_us_odometers: united_states |
| Electric buses ran 0.84 [0.75, 0.94] of the distance of others at the same age, or 0.74 when buses also licensed for other use are included | denmark_odometers |
| They ran 0.73 [0.59, 0.92] of the distance of diesel buses of the same operator and build year, and 0.83 [0.80, 0.87] of it if built since 2022 | israel_odometers |

## Long absences and shorter days make up most of the loss

| Statement | Source in `results/` |
|---|---|
| We followed 372 electric buses in nine US cities | bus_positions |
| The electric fleets covered 0.10–0.75 of the distance of the others | bus_positions: fleets, autumn_2026 |
| Absences of two weeks or more make up 39 [26, 52]% of it, and shorter hours on days in service 39 [25, 53]%. Staying in on other days makes up 15 [4, 25]% and lower speed 7 [−6, 20]% | what_holds_the_gap: pooled |
| In eight fleets long absences took up 30–72% of electric bus-days, against 4–21% for others, and the ratio of distance was 0.10–0.48. Such absences are not inevitable: in Santa Monica, and in Madison apart from three buses parked under a recall, they were no more frequent than among other buses, and the ratio was 0.59 and 0.75 | bus_positions, long_absences: autumn_2026, windows |
| in thirds of agencies whose combustion buses averaged 82, 104 and 129 miles a day, the ratio is 0.41, 0.40 and 0.38 | what_holds_the_gap: by_length_of_duties |
| would produce 20 [11, 30]% of the gap, or 39 [24, 54]% if duties cannot be split, and up to 55% in the five better-used fleets | what_holds_the_gap: pooled |
| Even 82 miles, though, mean about 116 on a day in service | what_holds_the_gap: by_length_of_duties, comparison_buses_days_in_service |
| range could explain 20–39% of the whole gap | what_holds_the_gap: pooled |

## In Israel new electric buses go out as often as diesel ones

| Statement | Source in `results/` |
|---|---|
| In Rotterdam they were in service on 76% of days and hybrids by the same maker on 81%, though, running more slowly, the electric ones covered 0.68 [0.62, 0.75] of the distance | netherlands_bus_days: rotterdam |
| electric buses built since 2022 went out as often as diesel buses of the same operator and age, for 0.89 of the hours | israel_bus_days: built_since_2022 |
| the 63 buses that came later count as new | same_clock: newer_than_the_inventory_of_2025 |
| found for 1,430 of the 2,434 | israel_bus_days: built_since_2022, electric_buses_built_2022_to_2025 |
| On working days they were in service (30 minutes or more on trips) 0.99 [0.93, 1.05] times as often, for 0.89 [0.83, 0.95] of the hours and at 0.97 [0.93, 1.01] of the speed | israel_bus_days: built_since_2022 |
| until 19:00 they were on the road for 0.94 [0.87, 1.01] of the time of diesel buses, after that for 0.64 [0.51, 0.80] | israel_bus_days: built_since_2022 |
| They ran 0.85 [0.82, 0.89] of the distance, by odometer 0.83 [0.80, 0.87] (United States: 0.45 [0.32, 0.63]) | israel_bus_days: built_since_2022; israel_odometers; finland_and_us_odometers: united_states_built_2022_to_2024 |
| US electric buses built in 2022–2024 ran 0.45 [0.32, 0.63] of the distance of others at the same agency | finland_and_us_odometers: united_states_built_2022_to_2024 |
| The 117 electric buses built in 2017–2021 did worse, in service on 48% of working days against 73% for diesel buses of those years | israel_bus_days: built_2017_to_2021 |
| 55% of the 346 electric buses in ten fleets went out on a weekday, against 80% of the other buses | same_clock: all_electric_buses |
| Of the 231 electric buses built since 2022 it was 63%; per bus owned they were on the road for 0.62 [0.45, 0.87] of the hours of the others, against 0.88 [0.81, 0.94] in Israel | same_clock: built_since_2022 |
| Over six days 22% of them never went out, in Israel 6% | same_clock: built_since_2022; israel_bus_days: levels_built_since_2022 |
| at nine of the ten agencies above 80% electric they reach 0.54 of the distance of like combustion buses nationally; at the tenth, Antelope Valley in California, 1.03, but 0.69 against its own former combustion buses | share_of_fleet: antelope_valley |
| Within clusters of lines the ratio of days is 0.99 [0.94, 1.05], and for buses built since 2018 0.91 [0.78, 1.07] | israel_bus_days |
| Israel, 824 electric and 839 diesel city buses built in 2022–2025 | israel_bus_days: levels_built_since_2022 |

## Electric buses are given less work

| Statement | Source in `results/` |
|---|---|
| In eight fleets of six cities the archives and timetables show which duty each bus was given | duties: fleets |
| The duties given to electric buses account for 84 [62, 107]% of their shortfall in hours | duties: pooled.by_all_buses_that_day |
| Of duties holding more than nine hours electric buses finished 59% and other buses 81%, in the mean of six fleets; of shorter ones 85% and 91% | duties: finished_by_length |
| has only eight such duties; without it the shares are 68% and 85% | duties: finished_by_length.over_nine_hours |
| their difference is −22 [−27, −16] points, against −6 [−9, −1] for shorter ones | duties: finished_by_length |
| on one day in four, the shortfall in miles on days in service would shrink by 12 [3, 21]%; with duties they manage on one day in twenty, by 30 [15, 45]% | duties: if_duties_were_traded, any_duty |
| 6 [1, 12]% and 16 [10, 23]% of the shortfall would go instead of 12% and 30% | duties: if_duties_were_traded, on_routes_served |
| We read 136 days in Chicago, 30 in Boston on which an electric bus went out, 13 each in Oakland and Seattle, 15 in Madison and 9 in New York | duties: fleets, days_read |
| With the timetable's own times the part of the duties given is 86 [64, 108]%, and 89 [76, 102]% if each electric bus counts alike | duties: pooled |

## Missing parts and repair explain only part of the gap

| Statement | Source in `results/` |
|---|---|
| “less than 40% of the time”; their positions give 37% | bus_positions: newyork60 |
| Their notes to the federal inventory of 2025 describe 99 electric buses as out of service (Supplementary Table 18): 52 for missing parts or lost support (49 of them from a vendor that went bankrupt), 22 for faults, 6 for recalls, and 19 awaiting leave to dispose of them. At least 77 of the 99 are Proterra's | recorded_reasons: agency_notes |
| Among 64,583 combustion buses, notes blame missing parts for two | recorded_reasons: agency_notes |
| a year later they still spent 56–72% of days in long absences | long_absences: autumn_2026 |
| In evaluations of seven fleets by the National Renewable Energy Laboratory, lost days account for 17–41% of the gap in miles | evaluation_logs: share_of_gap_in_miles |
| In Oakland battery-electric buses were ready for service 65% of the time in 2025 and diesel buses 89%, which explains 26% of the gap | oakland_by_technology |
| but they went out on 22% of days | bus_positions: san_franciscos_pilot_buses |

## Spare buses, and fleets that depend on electric ones

| Statement | Source in `results/` |
|---|---|
| had its electric buses out on 74% of days | bus_positions: autumn_2026 |
| in 2022–2025 the ratio was 0.64 [0.49, 0.84] there, against 0.37 [0.30, 0.45] where they cover it with 20% to spare. The latter agencies owned 54% of electric buses in 2025 | need_for_electric_buses: by_cover_of_peak |
| 0.47 combustion buses [0.30, 0.65] left an agency's fleet for each electric bus that joined | fleet_replacement: replacement |
| its battery buses ran 1.03 times the national average for combustion buses, but 0.69 of what its own combustion buses had run in 2015–2019 | share_of_fleet: antelope_valley |
| in 2025 this service had 78 buses for a peak of 48, and each ran 34,929 miles | share_of_fleet: antelope_valley_local_service |
| Ten agencies are more than 80% electric. Against the national average of combustion buses theirs reach 0.78 [0.51, 1.20], but 0.54 [0.44, 0.67] without the largest | share_of_fleet: against_national_average, without_antelope_valley |

## A failed maker, and others that closed, were sold or left

| Statement | Source in `results/` |
|---|---|
| without its buses the ratio since purchase is still 0.46 | since_purchase: without_proterra |
| It had built 38% of the battery-electric buses in service | proterra: share_of_battery_buses |
| Proterra's buses ran 0.55 [0.42, 0.73] as far in 2024–2025 as in 2021–2023 | proterra: each_agency_alike |
| At a given age its buses then ran 0.68 [0.53, 0.89] as far as before, and other makers' electric buses 0.96 [0.83, 1.11] | proterra: at_given_age |
| Three set Proterra apart: 0.71 [0.53, 0.96] with each agency weighted alike, 0.67 [0.51, 0.89] with effects shared across build years, and 0.69 [0.55, 0.86] with each bus weighted alike, without Los Angeles | proterra: at_given_age, proterra_against_other_makers |
| Three do not: 0.86 [0.59, 1.26] with each bus weighted alike and Los Angeles included, and 1.08 [0.71, 1.65] and 0.80 [0.57, 1.14] for the first two limited to ages three to seven, which occur both before and after the failure | proterra: at_given_age, proterra_against_other_makers |
| Proterra's lost 34–63% at each age from three to six; other makers' changed by −9% to +24% | proterra: ratio_by_age |
| the break is 0.59 [0.41, 0.85] beyond that of 2018–2023 and 0.54 [0.38, 0.77] beyond that from 2020; with each bus alike it is 0.63 [0.47, 0.83] without Los Angeles and 0.82 [0.53, 1.28] with it | proterra: beyond_the_trend |
| In Chicago its 23 buses worked 0.46 [0.31, 0.62] of their earlier hours, measured against older diesel buses | chicago_proterra_buses: hours_after_against_before |
| within one quarter their hours fell from 0.38 of those of the diesel buses to 0.09 | chicago_proterra_buses: by_quarter |
| one agency blamed missing parts for idle electric buses in 2023 and ten did in 2025, naming 52 buses, at least 36 of them Proterra's | recorded_reasons: agency_notes |
| their 17,305 buses ran 0.98 [0.90, 1.08] of their earlier relative distance | other_makers: together_each_agency_alike |
| whose exits fell in the same years, the figure is 0.94 [0.84, 1.06] | other_makers: together_each_agency_alike |
| Its hydrogen buses in the Netherlands have on the whole gone out as often as before (1.11 [0.97, 1.26]) | dutch_makers: van_hool |
| Year by year, with 2023 as 1, Van Hool's buses were at 1.15 [0.93, 1.42] in 2024, 0.75 [0.58, 0.98] in 2025 and 1.14 [0.91, 1.42] in 2026 | dutch_makers: by_year |
| its buses went out 1.14 [1.04, 1.26] times as often at one operator and 0.91 [0.86, 0.97] times at another | dutch_makers: ebusco |

## California's state vehicles

| Statement | Source in `results/` |
|---|---|
| its 1,560 electric cars, sport utility vehicles and pickups, at 23 agencies, ran 0.54 [0.48, 0.60] of the distance of vehicles with an engine of the same class and use at the same agency, adjusted for age | state_vehicles: all |
| the ratio is 0.53 among vehicles of exactly the same age, and 0.55 [0.48, 0.63] for models rated above 200 miles a charge | state_vehicles: exactly_the_same_age, long_range |
| The ratio rose from 0.23 in 2016 to 0.56 in 2022 and has not risen since | state_vehicles: by_year |

## Electric cars by owner in two states

| Statement | Source in `results/` |
|---|---|
| the electric ones ran 0.86 [0.73, 1.01] of the distance of others | owners_in_new_york: electric_over_other |
| Private electric cars there ran 1.06 [1.01, 1.11] times as far as others, and in the census of Massachusetts 1.05 [1.02, 1.08] times | owners_in_new_york: electric_over_other; owners_in_massachusetts: against |
| ride-hail cars, also private, ran 0.86 [0.81, 0.91] of the distance of others | owners_in_new_york: electric_over_other |

## Discussion

| Statement | Source in `results/` |
|---|---|
| have run about 177 million miles fewer [137, 224] since purchase | shortfall: miles_not_run |
| equal to 38 million gallons of diesel | shortfall: gallons_not_saved |
| At their averages since purchase, electric buses would need 33 years to run that far, combustion buses 13 | shortfall: years_to_500000_miles |
| In 2025 electric buses were 4.5% of US full-size buses but ran 2.3% of the miles | shortfall: fleet_to_replace_in_2025 |
| At 2025's use, the work of the country's 64,583 combustion buses would take about 130,000 electric ones [111,000, 155,000]: two for each, not 2.7, because older combustion buses run less | shortfall: fleet_to_replace_in_2025 |
| times miles per combustion bus of any age (33,748) over miles per electric bus (16,758) in that year | shortfall: fleet_to_replace_in_2025 |
| each electric bus avoids about 20 tonnes of carbon dioxide a year instead of the 52 of equal use; counting only the plants that meet extra demand, 9 instead of 24 | shortfall: carbon |
| US agencies already file it for 94% of their full-size buses | shortfall: fleet_to_replace_in_2025 |
| The nine held 11% of the country's electric buses in 2025, and their ratio in 2022–2025, 0.42 [0.31, 0.57], is close to that of all other agencies, 0.39 [0.34, 0.44] | bus_positions: the_nine_agencies |
| repay the carbon of a 400 kWh battery in 1.5 to 3.3 years | shortfall: carbon |

## Cost per mile

| Statement | Source in `results/` |
|---|---|
| about doubles the cost per mile of an electric bus (1.9 and 2.1 times). It then costs 1.8 and 2.5 times as much per mile as a diesel bus, instead of 0.9 and 1.2 times at equal distance | cost_per_mile |
| 15,018 miles a year for the electric and 37,908 for the diesel bus | since_purchase: all_makers |
| An electric bus then costs 1.75 and 2.54 times as much per mile as a diesel bus, and 0.94 and 1.20 times at equal distance | cost_per_mile |

## Table 1

| Statement | Source in `results/` |
|---|---|
| Absences of two weeks or more – 39 [26, 52]% | what_holds_the_gap: pooled |
| Staying in on other days – 15 [4, 25]% | what_holds_the_gap: pooled |
| Open – 0.37 where they can, 0.64 where they cannot; no such link within agencies | need_for_electric_buses |
| Shorter hours on a day in service – 39 [25, 53]% – Less work given (84% of this link in eight fleets); range, which could explain 20–39% of the whole gap | what_holds_the_gap: pooled; duties: pooled |
| Lower speed – 7 [−6, 20]% – Slower routes | what_holds_the_gap: pooled |
| Fits at most in part – 0.73–1.27 in seven other countries, latest year; 63,000 km a year in the Netherlands, more than a US diesel bus | national_statistics, finland_and_us_odometers, denmark_odometers, israel_odometers |
| Open – 0.44 [0.26, 0.73] with other public funds, 0.36–0.39 with federal funds | in_2025: by_source_of_funds |
| Hybrids 0.98 in 2004–2012; battery-electric buses 0.40 after eight years, and 0.40 if built in 2022–2024 | earlier_technologies; since_purchase: built_2022_to_2024 |
| 0.46 since purchase without Proterra, a gap smaller by a fifth on the same scale; another maker, BYD, 1.01 in Finland, 0.88 in Denmark, 0.59 in the United States, against all buses of the same age | since_purchase, finland_and_us_odometers, denmark_odometers |
| 0.33 in the first two years, 0.41–0.43 in the next four, 0.37 after that | age_and_experience: by_years_since_first_electric_bus |

## Methods and Supplementary Notes

| Statement | Source in `results/` |
|---|---|
| Within clusters of lines the ratio is 0.71 [0.55, 0.91], and against diesel and gas buses together 0.76 [0.62, 0.93] | israel_odometers |
| that of 2019 repeats 2018 for 60% of them | state_fleet_log |
| Among vehicles of exactly the same age the ratio is 0.53 [0.47, 0.60], and without any adjustment for age 0.58 [0.53, 0.63] | state_vehicles: exactly_the_same_age, not_adjusted_for_age |
| is 0.94 for combustion vehicles and 1.20 for 40 electric ones | state_fleet_log |
| there the same crude comparison gives 0.53 [0.44, 0.63] for government cars, but 0.88 [0.75, 1.03] without police models and within body types. For private cars it gives 1.05 [1.00, 1.10], close to the 1.06 of the full model | owners_in_new_york: as_in_massachusetts, electric_over_other |
| Teslas are 71% of private and 2% of government electric cars | owners_in_new_york: share_of_teslas |
| Without regions the ratios are 1.02 for private, 0.86 for ride-hail and 0.72 [0.63, 0.83] for government cars; at the same station they are 1.05, 0.87 and 0.76 [0.58, 1.01]. Without Teslas the ratio of governments is 0.94 [0.78, 1.13] of the private one. With police models left in, that of governments would be 0.65 [0.53, 0.80] | owners_in_new_york: without_regions, same_station, government_over_private, with_police_models |
| only 1,462 of the 3,120 yearly records of electric vehicles have such a match. The transportation department, with 60% of these records, files one and the same use for all its vehicles | state_vehicles: exactly_the_same_age, by_agency |
| long absences hold 56 [36, 75]% of the gap in distance, not 39% | what_holds_the_gap: pooled_if_days_are_divided_by_differences |
| Its electric buses run 1.01 times as far as all buses of the same age in Finland, 0.88 in Denmark and 0.59 [0.41, 0.85] in the United States | finland_and_us_odometers, denmark_odometers |
| They were out nearly as often and as long, but ran more slowly and covered 0.68 [0.62, 0.75] of the distance | netherlands_bus_days: rotterdam_battery_against_hybrid |
| staying in on days outside long absences holds 15% of the gap for all reasons together | what_holds_the_gap: pooled |
| with them its ratio of distance is 0.71 instead of 0.75, and 20% of its electric bus-days instead of 16% are in long absences, against 15% for others | bus_positions, long_absences: autumn_2026 |
| is from 25 sampled days between July 2023 and June 2024 | bus_positions |
| of 5,031 buses in service in either, 5,030 are so in both, and their hours differ by 0.4% in total | bus_positions: two_archives |
| The relative distance of these hybrids then fell to 0.38 [0.21, 0.71] with each agency weighted alike and to 0.50 [0.28, 0.91] with each bus alike | ise_drives: model |
| only nine agencies have such buses | ise_drives: model |
| (2007 against 2010: 1.84 [0.65, 5.24]) | ise_drives: model |
| 3,598 of 15,592 of them electric | israel_odometers |
| miles a day over 71%, the mean share of days in service of the comparison buses in the ten fleets | what_holds_the_gap: comparison_buses_days_in_service |
| Our mean of 40 miles a day per active electric bus in 2021 | earlier_technologies: miles_a_day_per_active_bus |
| In those cities long absences hold 49–88% of the gap in days in service; with lines at 7 and 30 days instead of 14 they would hold 59–86% and 34–76% | long_absences: windows, share_of_gap_with_other_lines |
| Its text counts 66 such Proterra buses and its list 62 | recorded_reasons: miami_dade |
| New York City Transit lists 167 articulated buses twice | fleet_panel_log |
| Including that label from 2004 gives 0.98 [0.91, 1.06]; without it the ratio over 2007–2012 is 1.00 [0.91, 1.10] | earlier_technologies: pooled |
| agree within 25% in 93% of 34,013 fleet-years that can be compared | fleet_panel_log |
| Mileage on a separate energy return agrees within 10% for 96% of agencies in 2025 | in_2025: checks |
| in 36 of 1,651 agency-years they do by more than a quarter | since_purchase: service_returns |
| Los Angeles reports 72,618 miles per Proterra bus in 2025 after 19,600 to 23,600 in each of the three years before | proterra: los_angeles_record |
| That would take about 19 hours of service a day, every day, at the average speed of the city's local buses. Its electricity return gives 0.76 kWh a mile | proterra: los_angeles_record |
| Its fleets sum to 0.99 of its service return in that year | since_purchase: service_returns |
| (1.00 [0.95, 1.05] for each further tenth of the peak left uncovered) | need_for_electric_buses |
| do not cover the peak at all, with 1% of electric buses | need_for_electric_buses: by_cover_of_peak |
| read every tenth day from May 2022 to October 2026 (159 days) | chicago_proterra_buses: by_quarter |
| widens the interval from [0.31, 0.62] to [0.29, 0.69] | chicago_proterra_buses: hours_after_against_before |
| would show 1.8–3.3 times the tracked miles of electric buses in Chicago, San Francisco and Boston. It shows 0.8–1.5 times, against 0.9–1.2 for the other buses. In New York it shows 1.1 times for the 40 ft electric buses, against 1.3 for the others and 1.4 if the absent buses had been running. The 15 buses of 60 ft are the exception: for them it shows 1.4 times, against 1.0 for the others and 1.7 if they had been running | long_absences: silent_trackers |
| (1.40 [0.93, 1.95]; Supplementary Table 31) | toronto |
| For 435 agencies with at least ten full-size buses in 2018 (454 before trimming | fleet_replacement: replacement |
| (33 days; New Year's Day 2025 | netherlands_bus_days |
| would lower the share of days from 76% to 74%. Its interval is 75–77% when buses are resampled and 69–82% when the six days are resampled as well | netherlands_bus_days |
| Leaving out the first year of Van Hool's buses gives 1.05 [0.92, 1.20], and other periods for Ebusco give 0.94–0.99 | dutch_makers |
| Fuel uses the 2025 national bus average of 4.65 miles per gallon of diesel | shortfall |
| less electricity per mile (2.42 kWh | shortfall |
| repaid in 1.5 years (1.2 to 2.3) with the first factor and in 3.3 with the second | shortfall: carbon |

## Supplementary Note 3: Fisker

| Statement | Source in `results/` |
|---|---|
| Since July 2025 these cars have run 1.01 [1.00, 1.03] times as far as other electric ride-hail cars in the state | fisker: ride_hail |
| In private hands Fisker's cars ran 0.77 [0.65, 0.91] as far as other electric cars, or 0.86 [0.71, 1.02] without Teslas in the comparison | fisker: private, private_without_teslas |
| in the two quarters before, their ratio was 0.17 and 0.70 | fisker: ride_hail.by_quarter |
| we compared 99 Fisker cars that have two inspections at least 200 days apart with 1,857 other electric sport utility vehicles built in 2023 | fisker: private |
| 1,232 of them are Teslas | fisker: private, private_without_teslas |
| Without Teslas the ratio of the ride-hail cars is 1.04 [1.03, 1.06] | fisker: ride_hail |
| 93% were inspected again after March 2026, against 74% of other electric cars | fisker: ride_hail.seen_again_since_april_2026 |

## Supplementary Note 4: California's minimum mileage

| Statement | Source in `results/` |
|---|---|
| which are otherwise alike (−2.5 [−7.4, 2.8]%; | minimum_mileage_rule: next_edition |
| vehicles just below three-quarters of the minimum, which earns a year's grace, ran 19 [5, 31]% less than those just above | minimum_mileage_rule: by_pair |
| Only 3% of these vehicles are electric | minimum_mileage_rule: electric_only, next_edition |
| At three-quarters of the minimum the difference in miles is −2.7 [−8.1, 3.1]% | minimum_mileage_rule: next_edition |
| At the minimum vehicles just below the line were kept +1.0 [−1.0, 3.0] points more often, at three-quarters of it +0.2 [−2.0, 2.5] | minimum_mileage_rule: next_edition |
| the difference in miles at three-quarters is −0.1 [−6.1, 6.2]%. For the last pair it is −19.1 [−30.9, −5.4]%, between −15% and −35% with windows of 10–40%, and −9 [−21, 3] points of the minimum in miles themselves | minimum_mileage_rule: before_the_stricter_text, under_the_stricter_text |
| Two years later the differences in miles are −1.6 [−7.9, 5.1]% at the minimum and +0.3 [−6.5, 7.7]% at three-quarters of it | minimum_mileage_rule: two_years_later |
| At 16 lines without meaning, 50% and 130–200% of the minimum, the t values of the same test have a standard deviation of 0.81 | minimum_mileage_rule: lines_without_meaning |
| For electric vehicles alone the test is too weak (−5.8 [−28.4, 23.9]%): they are 485 of the 18,561 vehicles near the minimum | minimum_mileage_rule: electric_only, next_edition |
| 23 different values occur, from 1,890 to 9,000 miles | state_fleet_log: cut_offs_of_the_minimum |
| hold the same minimums as the present tables (78 of 79 values, with one missing, and all 79) | state_fleet_log: minimums_in_earlier_forms |

## Statements without a number

The script checks that the results bear them out.

| Statement | Source in `results/` |
|---|---|
| none of the subgroups in Fig. 1b comes near parity | in_2025: by_maker, by_electric_buses_owned, by_source_of_funds, run_by_the_agency, run_by_a_contractor |
| US agencies have taken up new bus technologies before without such a loss | earlier_technologies: pooled |
| The same technology runs further in all seven other countries we could measure | national_statistics, finland_and_us_odometers, denmark_odometers, israel_odometers |
| Across agencies, electric buses run further where combustion buses are too few for peak service | need_for_electric_buses: by_cover_of_peak |
| Neither age nor a short range explains it | state_vehicles: all, exactly_the_same_age, long_range |
| shows no sign of raising use near the limit | minimum_mileage_rule: next_edition |
| Without these agencies the ratio since purchase stays at 0.38 | since_purchase: service_returns |
| most private electric cars in New York are Teslas, which run further than other makes | owners_in_new_york: share_of_teslas, by_make |
| the gap is smaller and uncertain | owners_in_new_york: electric_over_other; state_vehicles: all |
| vehicles just below the minimum ran no further in the next edition than those just above it | minimum_mileage_rule: next_edition |
| the transportation department, which owns most of them | state_vehicles: by_agency |
| Seven more agency-years | state_fleet_log: agency_years_with_lifetime_readings |
| since 2022 their share has differed by at most four points between electric and combustion vehicles in any year | state_fleet_log: share_without_mileage |
| electric buses come no closer to others where daily distances are short | what_holds_the_gap: by_length_of_duties |
| Electric buses are given less work | duties: fleets |
| In Chicago and Oakland electric buses were given fewer duties a day, elsewhere mostly shorter ones | duties: fleets |
| on routes that electric buses already serve it would be about half | duties: if_duties_were_traded |
| Three of six versions of this test set Proterra apart; the other three, among them the two limited to ages seen before and after the failure, do not | proterra: at_given_age, proterra_against_other_makers |
| Seven agencies in ten were below one half | in_2025: agency_by_agency |
| In eight US cities most of the loss lies in long absences and in shorter days | what_holds_the_gap: pooled; duties: pooled |
| electric ones run 1.7 to 2.5 times as far as in the United States | national_statistics, finland_and_us_odometers, denmark_odometers, israel_odometers |
| Long absences make up two-fifths of the gap in the fleets we followed | what_holds_the_gap: pooled |
| Shorter hours make up as much, mostly through lighter duties | what_holds_the_gap: pooled; duties: pooled |
| overstate the carbon avoided | shortfall: carbon, electric_buses_per_combustion_bus |
| gap has not narrowed since 2020 | earlier_technologies: battery_against_diesel; since_purchase: by_build_year; national_statistics: united_states |
| hybrid buses nearly matched diesel ones when new | earlier_technologies: pooled |
| where they go out as often as diesel buses | israel_bus_days: built_since_2022 |
| low use about doubles an electric bus's cost per mile for purchase, upkeep and power | cost_per_mile: own_distance_over_equal_distance |
| range explains only part | what_holds_the_gap: pooled |
| Most of the gap does not appear inherent in the technology. In each of seven other countries it appears less than half as wide on the same measure | national_statistics, finland_and_us_odometers, denmark_odometers, israel_odometers |
| Each of these intervals includes the value that the odometers give in the same model | fuel_not_burned |
| Across both, Proterra accounts for about a fifth of the national gap, a slow start and inexperience for little | since_purchase: without_proterra, built_2022_to_2024; age_and_experience |
| In eight US cities long absences and shorter days make up most of it | what_holds_the_gap: pooled |
| US fleets do not match Israel, even with new buses, though Santa Monica and Madison come level in days | same_clock: fleets, fleets_built_since_2022 |
| in the United States at every hour | same_clock: on_the_road |
| Two links account for most of the gap | what_holds_the_gap: pooled |
| beyond the longest days of electric buses in half of the ten fleets | what_holds_the_gap: range, by_length_of_duties |
| they were no more frequent than among other buses | long_absences: autumn_2026 |
| a trace we built from incident records shows no fall for Proterra's | toronto: change_relative_to_hybrids |
| whose combustion buses cannot cover its peak | bus_positions: the_nine_agencies |
| more than any other US city we followed | bus_positions |
| Within agencies over four years we find no such link | need_for_electric_buses |
| Five makers of diesel and gas buses closed, were sold or announced their exit without such a break | other_makers: together_each_agency_alike |
| without its buses the ratio since purchase is still 0.46 | since_purchase: without_proterra |
| cover half of the idle electric buses | recorded_reasons |
| run as far at agencies that own no electric bus | in_2025: checks |
| in Long Beach, which ran on | ise_drives: mileage |
| The odometer is known for every bus in our sample | finland_and_us_odometers: finland |
| Ten municipalities have both kinds of bus | finland_and_us_odometers: finland |
| Eleven of the 23 buses first appear after September 2022 | chicago_proterra_buses: buses_seen |
| the first bus of each group appears within three weeks of the published start of service | toronto: days_from_start_of_service_to_first_incident |
| Norway's for 2017 and 2018 rest on about 30 electric buses | national_statistics: norway |
| Single makers have between one and six operators' seats | finland_and_us_odometers: finland.by_maker |
