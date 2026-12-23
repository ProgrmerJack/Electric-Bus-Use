"""Every path in one place. Set BUS_USE_ROOT to keep data and results somewhere else."""

import os
import pathlib
import sys

CODE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(os.environ.get('BUS_USE_ROOT', CODE))

DATA = ROOT / 'data'
RAW = DATA / 'raw'  # files as their publishers issue them; never changed
EXTRACTS = DATA / 'extracts'  # what was kept of sources too large to ship (stage 00)
CODED = DATA / 'coded'  # tables entered by hand from documents
DERIVED = DATA / 'derived'  # built from raw/ by stage 01
FRESH = DATA / 'fresh'  # new downloads by stage 00, kept apart from the files behind the paper

INVENTORIES = RAW / 'us_vehicle_inventory'
RETURNS = RAW / 'us_transit_returns'
STATISTICS = RAW / 'national_statistics'
CALIFORNIA = RAW / 'california'
POSITIONS = EXTRACTS / 'us_bus_positions'
DUTIES = EXTRACTS / 'us_bus_duties'
DUTCH_DAYS = EXTRACTS / 'dutch_bus_days'

RESULTS = ROOT / 'results'  # numbers behind the paper (JSON) and the supplementary tables
FIGURES = ROOT / 'figures' / 'output'
DOCS = ROOT / 'docs'
MANUSCRIPT = ROOT / 'manuscript'  # LaTeX files of the paper; not part of the public repository

for folder in (DERIVED, RESULTS, FIGURES, DOCS):
    folder.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(CODE / 'lib'))
