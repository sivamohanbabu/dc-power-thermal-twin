"""Headless Isaac Sim runner for the Multi-Rack AI Data Center Power & Thermal Twin."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path
from typing import Sequence

# Must be set before importing SimulationApp
os.environ.setdefault("ACCEPT_EULA", "Y")
os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "Y")

try:
    from isaacsim import SimulationApp
except ImportError:
    from omni.isaac.kit import SimulationApp

import config
from telemetry_sim import StepTelemetry, run_thermal_sweep


def write_csv(records: Sequence[StepTelemetry], csv_path: Path) -> None:
    """Write flattened sweep telemetry rows to CSV."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    rows = [record.to_flat_dict() for record in records]
    if not rows:
        return
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_json(records: Sequence[StepTelemetry], json_path: Path) -> None:
    """Write structured sweep metadata and per-step telemetry to JSON."""
    json_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "config": {
            "num_racks": config.NUM_RACKS,
            "rack_spacing_m": config.RACK_SPACING_M,
            "rack_dims_m": list(config.RACK_DIMS_M),
            "base_rack_kw": config.BASE_RACK_KW,
            "ambient_c": config.AMBIENT_C,
            "coolant_supply_c": config.COOLANT_SUPPLY_C,
            "sweep_steps": config.SWEEP_STEPS,
        },
        "steps": [record.to_dict() for record in records],
    }
    with json_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)


def main() -> None:
    """Initialize headless Isaac Sim, build USD stages, run sweep, and export data."""
    app = SimulationApp({"headless": True})
    try:
        # Import pxr-backed geometry_builder after SimulationApp initializes Kit/USD
        import geometry_builder

        config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        racks_stage = geometry_builder.build_racks_stage(config.RACKS_USDA_PATH)
        cooling_stage = geometry_builder.build_cooling_stage(config.COOLING_USDA_PATH)
        main_stage = geometry_builder.build_main_stage(config.MAIN_TWIN_USDA_PATH)

        records = run_thermal_sweep(config.SWEEP_STEPS)
        for record in records:
            geometry_builder.update_step_attributes(racks_stage, cooling_stage, record)
            app.update()

        racks_stage.GetRootLayer().Save()
        cooling_stage.GetRootLayer().Save()
        main_stage.GetRootLayer().Save()

        write_csv(records, config.THERMAL_SWEEP_CSV_PATH)
        write_json(records, config.THERMAL_SWEEP_JSON_PATH)

        print(f"Saved USD layers to {config.OUTPUT_DIR}")
        print(f"Saved CSV telemetry to {config.THERMAL_SWEEP_CSV_PATH}")
        print(f"Saved JSON telemetry to {config.THERMAL_SWEEP_JSON_PATH}")
    finally:
        app.close()


if __name__ == "__main__":
    main()
