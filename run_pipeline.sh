#!/usr/bin/env bash
# Rebuilds every result, table and figure of the paper from the files in data/. Takes about a minute on a laptop.
# Stage 00 (downloads) is not run: its outputs are in data/raw and data/extracts, and new downloads go to data/fresh.
# Scripts that do not depend on each other run side by side; set JOBS=1 to run them one by one.
set -euo pipefail
cd "$(dirname "$0")"
PYTHON=${PYTHON:-python}
JOBS=${JOBS:-3}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-4}

# stop here rather than halfway, with some of the stored results already replaced
[ $# -eq 0 ] || { echo "usage: [PYTHON=path] [JOBS=n] ./run_pipeline.sh"; exit 2; }
"$PYTHON" -c '
import importlib.util, sys
needed = ("matplotlib", "numpy", "openpyxl", "pandas", "pyfixest", "scipy")
missing = [name for name in needed if importlib.util.find_spec(name) is None]
sys.exit("install requirements.txt first; missing: " + ", ".join(missing) if missing else 0)'

run() {      # run STAGE SCRIPT...: waits for all, and stops if one of them fails
  local folder=$1; shift
  echo "== $folder: $*"
  printf "$folder/%s.py\n" "$@" | xargs -P "$JOBS" -I{} "$PYTHON" {}
}

run pipeline/01_build_data build_fleet_panel clean_state_fleet
run pipeline/01_build_data read_agency_notes                                             # needs build_fleet_panel

US=pipeline/02_distance_in_the_united_states
run $US since_purchase in_2025 earlier_technologies age_and_experience fleet_replacement share_of_fleet need_for_electric_buses \
        state_vehicles
run $US shortfall                                                                        # needs since_purchase
run $US cost_per_mile spread_across_agencies                                             # the first needs both

run pipeline/03_other_countries national_statistics finland_and_us_odometers denmark_odometers netherlands_bus_days \
                                israel_odometers israel_bus_days

WHY=pipeline/04_why_buses_stand_still
run $WHY bus_positions duties recorded_reasons evaluation_logs oakland_by_technology speed_needed same_clock   # speed_needed needs since_purchase
run $WHY long_absences                                                                   # needs bus_positions
run $WHY what_holds_the_gap                                                              # needs both

run pipeline/05_after_a_maker_fails proterra other_makers ise_drives chicago_proterra_buses dutch_makers toronto fisker

run pipeline/06_other_owners_and_a_rule owners_in_new_york owners_in_massachusetts minimum_mileage_rule

run pipeline/07_tables_and_reported_numbers supplementary_tables reported_numbers
run figures/scripts fig1_distance_since_purchase fig2_technologies_and_countries fig3_where_the_distance_is_lost \
                    fig4_same_clock fig5_beyond_buses figS1_one_yardstick_three_countries \
                    figS2_use_after_a_makers_exit figS3_makers_before_and_after figS4_minimum_mileage
echo "done: results/, docs/FINDINGS.md and figures/output/"
