"""Power and thermal telemetry simulation for the Multi-Rack AI Data Center Twin."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import List

import config


@dataclass(frozen=True)
class RackTelemetry:
    """Telemetry snapshot for a single rack at a single sweep step."""

    rack_index: int
    rack_name: str
    power_kw: float
    exhaust_c: float


@dataclass(frozen=True)
class StepTelemetry:
    """Facility-wide and per-rack telemetry snapshot for a single sweep step."""

    step: int
    utilization: float
    supply_temp_c: float
    flow_lpm: float
    total_it_kw: float
    cooling_overhead_kw: float
    total_facility_kw: float
    pue: float
    racks: List[RackTelemetry]

    def to_flat_dict(self) -> dict:
        """Flatten step telemetry for tabular CSV export."""
        row = {
            "step": self.step,
            "utilization": round(self.utilization, 4),
            "supply_temp_c": round(self.supply_temp_c, 3),
            "flow_lpm": round(self.flow_lpm, 3),
            "total_it_kw": round(self.total_it_kw, 3),
            "cooling_overhead_kw": round(self.cooling_overhead_kw, 3),
            "total_facility_kw": round(self.total_facility_kw, 3),
            "pue": round(self.pue, 4),
        }
        for rack in self.racks:
            prefix = f"rack_{rack.rack_index:02d}"
            row[f"{prefix}_power_kw"] = round(rack.power_kw, 3)
            row[f"{prefix}_exhaust_c"] = round(rack.exhaust_c, 3)
        return row

    def to_dict(self) -> dict:
        """Convert step telemetry to nested dictionary for JSON export."""
        return asdict(self)


def _utilization_for_step(step: int, total_steps: int) -> float:
    """Smooth AI training workload curve ranging from 0.45 to 1.00 across the sweep."""
    if total_steps <= 1:
        return 1.0
    phase = 2.0 * math.pi * step / (total_steps - 1)
    return 0.45 + 0.55 * 0.5 * (1.0 - math.cos(phase))


def _rack_weight(rack_index: int) -> float:
    """Deterministic per-rack load imbalance factor around 1.0."""
    offsets = (-0.06, 0.00, 0.04, -0.02)
    return 1.0 + offsets[(rack_index - 1) % len(offsets)]


def simulate_step(step: int, total_steps: int = config.SWEEP_STEPS) -> StepTelemetry:
    """Compute power, coolant flow, exhaust temperatures, and PUE for one sweep step."""
    utilization = _utilization_for_step(step, total_steps)

    # Supply temperature drifts modestly (+0.0 to +1.8 C) with facility utilization
    supply_temp_c = config.COOLANT_SUPPLY_C + 1.8 * (utilization - 0.45) / 0.55

    racks: List[RackTelemetry] = []
    total_it_kw = 0.0
    for idx in range(1, config.NUM_RACKS + 1):
        power_kw = config.BASE_RACK_KW * utilization * _rack_weight(idx)
        total_it_kw += power_kw

        # Residual air-side heat rejection (~25%) warms rack intake air above AMBIENT_C
        load_ratio = power_kw / config.BASE_RACK_KW
        coolant_drift = supply_temp_c - config.COOLANT_SUPPLY_C
        exhaust_c = config.AMBIENT_C + 14.5 * load_ratio + 0.35 * coolant_drift

        racks.append(
            RackTelemetry(
                rack_index=idx,
                rack_name=f"Rack_{idx:02d}",
                power_kw=round(power_kw, 3),
                exhaust_c=round(exhaust_c, 3),
            )
        )

    # Direct-to-chip liquid cooling captures ~75% of IT heat with ~10 C coolant delta-T
    # Water-glycol specific heat ~= 4.0 kJ/(kg*C) -> ~1.125 LPM per kW of liquid load
    liquid_heat_kw = 0.75 * total_it_kw
    flow_lpm = max(80.0, liquid_heat_kw * 1.50)

    # Cooling overhead: base CDU/pump draw + variable fan/chiller rejection power
    pump_kw = 4.5 + 0.012 * flow_lpm
    chiller_fan_kw = 0.095 * total_it_kw + 0.025 * (total_it_kw ** 1.08)
    cooling_overhead_kw = pump_kw + chiller_fan_kw

    total_facility_kw = total_it_kw + cooling_overhead_kw
    pue = total_facility_kw / total_it_kw if total_it_kw > 0 else 1.0

    return StepTelemetry(
        step=step,
        utilization=round(utilization, 4),
        supply_temp_c=round(supply_temp_c, 3),
        flow_lpm=round(flow_lpm, 3),
        total_it_kw=round(total_it_kw, 3),
        cooling_overhead_kw=round(cooling_overhead_kw, 3),
        total_facility_kw=round(total_facility_kw, 3),
        pue=round(pue, 4),
        racks=racks,
    )


def run_thermal_sweep(total_steps: int = config.SWEEP_STEPS) -> List[StepTelemetry]:
    """Run the full thermal and power sweep across all configured steps."""
    return [simulate_step(step, total_steps) for step in range(total_steps)]
