"""Configuration constants and output paths for the Multi-Rack AI Data Center Twin."""

import os
from pathlib import Path

# Base directories inside the Isaac Sim container (/workspace/twin)
BASE_DIR = Path(os.environ.get("TWIN_BASE_DIR", "/workspace/twin"))
OUTPUT_DIR = Path(os.environ.get("TWIN_OUTPUT_DIR", str(BASE_DIR / "outputs")))

# USD stage and layer paths (co-located in OUTPUT_DIR so ./racks.usda & ./cooling.usda resolve cleanly)
RACKS_USDA_PATH = OUTPUT_DIR / "racks.usda"
COOLING_USDA_PATH = OUTPUT_DIR / "cooling.usda"
MAIN_TWIN_USDA_PATH = OUTPUT_DIR / "main_twin.usda"

# Telemetry export paths
THERMAL_SWEEP_CSV_PATH = OUTPUT_DIR / "thermal_sweep.csv"
THERMAL_SWEEP_JSON_PATH = OUTPUT_DIR / "thermal_sweep.json"

# Physical layout and rack parameters
NUM_RACKS = 4
RACK_SPACING_M = 1.2
RACK_DIMS_M = (0.8, 1.2, 2.1)  # (width_x, depth_y, height_z) in meters

# Power and thermal baseline parameters
BASE_RACK_KW = 80.0
AMBIENT_C = 22.0
COOLANT_SUPPLY_C = 18.0
SWEEP_STEPS = 24
