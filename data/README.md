# Data

Everything the pipeline needs is here. Files were downloaded on 22 and 23 December 2026 unless a date is given. The scripts named are in `pipeline/00_fetch_inputs/`; they write new downloads to `data/fresh/`, so that the files behind the paper stay as they are. `data/fresh/` is not part of the deposit and must not be published: the raw parts from New York hold vehicle numbers of private cars.

## raw/: files as published

The notes that US agencies add to the federal inventory are kept as the government publishes them; some name staff or list identification numbers of vehicles that the agencies own.

| File | Content and source | Terms |
|---|---|---|
| `us_vehicle_inventory/*.xlsx` | Revenue Vehicle Inventory, 21 yearly editions, 2002–2025 without 2008, 2013 and 2016. Federal Transit Administration, National Transit Database, transit.dot.gov/ntd (saved by hand) | US federal data |
| `us_transit_returns/vehicle_inventory_2025.csv.gz` | The edition of 2025 with more fields: data.transportation.gov, `ifzt-j53d` (`us_transit_returns.py`) | US federal data |
| `us_transit_returns/service_bus_modes_2022_2025.csv.gz` | Miles, hours and peak vehicles of bus modes, annual totals: `wwdp-t4re` | US federal data |
| `us_transit_returns/fuel_and_energy_2022_2025.csv.gz` | Miles and energy by fuel: `8ehq-7his` | US federal data |
| `us_transit_returns/peak_vehicles_bus_modes_2015_2025.csv.gz` | Vehicles operated in maximum service, time series: `npsm-38gk` | US federal data |
| `california/minimum_mileage_*.xlsx` | Minimum annual utilization thresholds, for the eight largest departments and for all others, last changed on 3 November 2020: dgs.ca.gov, Office of Fleet and Asset Management (`california_state_fleet.py`) | public document |
| `california/utilization_form_*.xlsx` | The state's forms for reviewing the use of vehicles, of August 2017 and October 2019: the same office, from the Internet Archive (`california_state_fleet.py`) | public document |
| `national_statistics/netherlands_cbs_86405NED_buses.json` | Statistics Netherlands, table 86405NED (`national_statistics.py`, also for the files below) | CC BY 4.0 |
| `national_statistics/norway_ssb_12577.json`, `…12578.json` | Statistics Norway, tables 12577 and 12578 | CC BY 4.0 |
| `national_statistics/sweden_korstrackor_*.xlsx` | Trafikanalys, *Körsträckor* 2023–2025 | official statistics; no licence stated on the page |
| `national_statistics/france_sdes_buses_*.xlsx` | SDES, buses in circulation on 1 January 2024 and 2025 | Licence Ouverte |
| `national_statistics/eurostat_bus_km_by_energy.json` | Eurostat, table road_tf_vehage: buses, all ages | free re-use with source |
| `national_statistics/korea_bus_km_by_fuel.json` | Korea Transportation Safety Authority, tmacs.kotsa.or.kr; the 2025 figure for electric buses from its press release of July 2026, as printed by Hankil News on 9 July 2026 | official figures, typed from the pages named in the file |
| `national_statistics/finland_bus_registrations.json` | Finnish Transport and Communications Agency, statistics database, tables 030_ensirek_tau_103 and 040_kanta_tau_104 | CC BY 4.0 |

## extracts/: what was kept of sources too large to ship

| File | Content | Source | Terms |
|---|---|---|---|
| `us_bus_positions/sampled_days_CITY.csv.gz` | one row per bus, day and route: `minutes` with positions on a trip, `miles`, and `minutes_moving`, the time over which distance could be measured. Every 10th day in Chicago, 22nd in New York, 15th in San Francisco and Boston. A day begins at three in the morning; in Chicago it is the calendar day | Chicago: archive of the transit agency's bus tracker by Chi Hack Night and the Mansueto Institute. Other cities: Bus Observatory, Jacobs Urban Tech Hub, Cornell Tech (`us_bus_positions.py`) | Chicago: the agency's Developer License Agreement (transitchicago.com/developers/terms) allows derivative works "for the sole purpose of assisting mass transportation (i.e., bus or rail) riders or in furtherance of promoting public transportation"; any other use needs its permission. Others: CC BY-NC 4.0, source Jacobs Urban Tech Hub at Cornell Tech |
| `us_bus_positions/autumn_2026_CITY.csv.gz` | the same columns, every day from 1 September to 20 December 2026 (Seattle from 9 September), for Oakland, Santa Monica, Seattle, Madison and Missoula; for New York only 8 December 2026, to compare the two archives | "Open GTFS-Realtime Data Archive", Jarvus Innovations, gtfsrt.io: the position feeds of the agencies (`us_bus_positions_2026.py`) | "freely accessible for researchers and developers" (gtfsrt.io); only totals per bus and day are kept |
| `us_bus_positions/every_day_CITY_YEAR.csv.gz` | one row per bus and day, 1 February to 31 May: `minutes` | the same | the same |
| `us_bus_duties/duties_CITY.csv.gz` | one row per day, duty and bus, for the electric and comparison buses of six cities: the main `route` of the duty, whether the bus `began` and `finished` the duty, its `minutes`, `miles` and `trips` on it, what all buses together ran on it (`duty_minutes`, `duty_miles`), the trips it holds (`duty_trips`) and `planned_minutes`, by the timetable or, in Chicago and Boston, the median of like days | positions as above; duties: Chicago's archive, and the public timetables (GTFS) of King County Metro, Madison Metro, New York's transit authority, AC Transit (Mobility Database) and Boston's transit authority (`us_bus_duties.py`) | as for the positions; the timetables are open data of the agencies and are not copied here |
| `us_bus_duties/hours_CITY.csv.gz` | one row per bus: weekdays in service (`days`) and minutes on the road from each hour of the clock to the next | the same | the same |
| `dutch_bus_days/DATE.csv.gz` | one row per operator and bus: `minutes`, `km`, `minutes_before_noon`, and `read_until_minute`, the minute of the day up to which the file was read | "Onofficieel archief reisinformatie Nederlands Openbaar Vervoer", A. van Natijne, trein.fwrite.org (`dutch_bus_messages.py`) | CC BY 4.0 |
| `finland_buses_2026-09-30.csv.gz` | heavy buses in traffic use on 30 September 2026; column names of the register, explained in `finnish_register.py` | Finnish Transport and Communications Agency, open data for vehicles | CC BY 4.0 |
| `california_state_fleet.csv.gz` | California State Fleet, one row per vehicle and year, 2015–2025, edition of 1 October 2026: the 16 columns that are used, as filed. The published file also names the buyers of vehicles that were sold; they are left out, and `Equipment_Number` is a running number of ours | Department of General Services, data.ca.gov (`california_state_fleet.py`) | open data of the state |
| `denmark_buses.csv.gz` | the buses in the extract of 20 December 2026 that are licensed for scheduled service, alone (`Kun godkendt til rutekørsel`) or beside other use (`Rutekørsel`), without their numbers in the register; other buses, many of them of private persons, are left out; `odometer` in thousand km at the inspection of the date `inspected` | Danish Motor Vehicle Agency, *Statistikudtræk*, motorst.dk (`danish_register.py`) | free to use |
| `israel_buses_2026-12-22.csv.gz` | every bus in public transport with `operator` and `cluster` of lines (as numbers), `size`, `service`, year `built`, `drive` and odometer in `km`; plates left out | Ministry of Transport and Road Safety of Israel, data.gov.il, `bus_fleet` (`israel_buses.py`) | open data of the government |
| `israel_week.csv.gz` | one row per city bus and day, 17 to 22 December 2026, three in the morning to three the next: the ten-minute `slots` with a fresh message on a trip, as 36 hexadecimal figures (144 bits, the first slot first), and `km`, the speeds in the messages times ten minutes | the messages in which every bus in Israel reports its position (Ministry of Transport and Road Safety), as kept by the Open Bus Stride project of the Public Knowledge Workshop, open-bus-siri-requester.hasadna.org.il (`israel_bus_week.py`) | the feed is public, no licence stated; the site of the Public Knowledge Workshop is under CC BY-SA 4.0, and so is this extract |
| `israel_week_buses.csv.gz` | the city buses of the ministry's list on 23 December 2026: `bus` (a running number of ours), `operator`, `cluster`, `size`, year `built`, `drive` | data.gov.il, `bus_fleet` | open data |
| `massachusetts_cars.csv.gz` | vehicles of the type "passenger" (cars, SUVs and pickups) registered on 1 October of 2020–2026, added up by `municipality`, `use` (private, commercial, municipal, state), `drive` and `age` in years: number of `vehicles` and their `miles_a_day` together. Vehicles without two inspections carry averages of the same use, drive and type, filled in by the source | Massachusetts Department of Transportation, Vehicle Census, geodot.mass.gov (`massachusetts_cars.py`) | public domain |
| `new_york_vehicles.csv.gz` | one row per car or SUV with two inspections at least 200 days apart: `days` and `miles` between the first and the last, `owner`, `drive`, `body`, year `built`, `since`, the year of the first inspection, `region`, `station` and `vehicle` (running numbers of ours), `police` for police models; `make` and `model` for electric cars. `sample`: every vehicle with a mark of government, vehicles at randomly drawn stations, or electric cars drawn from the whole state. `owner` tells local from state government by the first mark, which is not reliable | New York State Department of Motor Vehicles, data.ny.gov, `vezn-fmmk` and `nhjr-rpi2`; body types from vpic.nhtsa.dot.gov (`new_york_inspections.py`) | open data of the state |
| `new_york_electric_cars.csv.gz` | ride-hail cars from one inspection to the next, and private electric SUVs: `group` (Fisker, Tesla, other electric, with an engine), `quarter`, `vehicle` (a running number of ours), `days`, `miles`. No identification numbers and no dates | the same | the same |
| `toronto_bus_incidents_2019_2026.csv.gz` | incidents of the bus groups compared: `date`, `bus`, `group`, `reason` | City of Toronto Open Data, TTC bus delay data (`toronto_incidents.py`) | Open Government Licence – Toronto |

## coded/: entered by hand from documents

| File | Content |
|---|---|
| `agency_notes_on_electric_buses.csv` | every note on idle or less used battery-electric buses in the inventories of 2021–2025, with its full text; `idle_buses`, the number it describes as out of service, and `reason`. Where a note names several reasons, the first in this order counts: parts or support missing; fault or major repair; recall; waiting for leave to dispose of the bus |
| `evaluation_logs.csv`, `evaluated_fleets.csv` | bus-days planned and lost by cause, monthly miles and average speed of fleets evaluated by the US national laboratory; typed from NREL/TP-5400-80022, -83038, -75582 and -72864 and from FTA Report 0118 |
| `oakland_by_technology_2025.csv` | 40 ft buses of AC Transit by series and technology in 2025: number, miles, share of buses ready for service, road calls; typed from its *Zero Emission Program Annual Progress Report* of 24 June 2026, Figs 13, 18 and 22 |
| `miami_dade_electric_buses_out_2026-03-01.csv` | electric buses out of service for 30 days or more on 1 March 2026: Miami-Dade County, report of 16 April 2026, Attachment 2 |
| `dutch_fleets.csv` | bus numbers by operator, maker, model and drive, taken from the fleet tables of four articles of the Dutch Wikipedia on 22 December 2026 and recoded: [VDL Citea](https://nl.wikipedia.org/wiki/VDL_Citea), [Ebusco 2.2](https://nl.wikipedia.org/wiki/Ebusco_2.2), [Ebusco 3.0](https://nl.wikipedia.org/wiki/Ebusco_3.0) and [Van Hool A330](https://nl.wikipedia.org/wiki/Van_Hool_A330), by their authors, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); this table is under the same licence |

## derived/: built by stage 01

| File | Content |
|---|---|
| `bus_panel_2002_2025.csv.gz` | one row per `agency`, `maker`, `fuel`, year `built`, bus `type`, `owner` (public or other), `drive` (ISE or usual) and report `year`: `buses` owned, `active` buses, `miles` run in the year; `missing` marks active buses without a mileage report |
| `state_vehicles_2016_2025.csv.gz` | California's road vehicles, one row per `agency`, `vehicle` (a running number of ours) and usable `year`: `class`, `drive`, `use`, year `delivered`, `miles` run in the year, `minimum` set by the state for its department and class; `disposed` marks vehicles that have left |
| `inventory_notes_2021_2025.csv.gz` | full-size fleets with a note, or with more buses owned than active; labels as filed |
| `inventory_totals_2021_2025.csv` | buses owned and active in all full-size fleets, by technology |
