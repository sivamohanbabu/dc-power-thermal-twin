# Multi-Rack AI Data Center Power & Thermal Twin

![Multi-Rack AI Data Center Power & Thermal Twin](assets/sample_twin.jpg)

*Concept visualization of the 4-rack liquid-cooled AI Data Center digital twin (`Rack_01`–`Rack_04` + `CDU_SupplyManifold`) targeting NVIDIA DGX Spark (`linux-aarch64`, GB10) with Isaac Sim 6.1.0 / OpenUSD.*

## Project Modules
- `config.py` — Stage/output paths (`/workspace/twin`, `/workspace/twin/outputs`) and physical/thermal constants (`NUM_RACKS = 4`, `RACK_SPACING_M = 1.2`, `RACK_DIMS_M = (0.8, 1.2, 2.1)`, `BASE_RACK_KW = 80.0`, `AMBIENT_C = 22.0`, `COOLANT_SUPPLY_C = 18.0`, `SWEEP_STEPS = 24`).
- `geometry_builder.py` — OpenUSD (`pxr`) builder for `racks.usda`, `cooling.usda`, and `main_twin.usda` (meters-per-unit `1.0`, Z-up).
- `telemetry_sim.py` — 24-step power & thermal sweep computing per-rack power (`kW`), exhaust temperature (`°C`), coolant flow (`LPM`), total IT load, cooling overhead, total facility power, and `PUE`.
- `run_twin.py` — Headless Isaac Sim runner (`SimulationApp({"headless": True})`) updating USD attributes and exporting `thermal_sweep.csv` and `thermal_sweep.json`.

## Run on DGX Spark (`spark-231d`)
```bash
git clone https://github.com/sivamohanbabu/dc-power-thermal-twin.git ~/twin
docker run --rm --gpus all \
  -v ~/twin:/workspace/twin \
  nvcr.io/nvidia/isaac-sim:6.1.0 \
  /isaac-sim/python.sh /workspace/twin/run_twin.py
```
