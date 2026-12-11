"""OpenUSD geometry and sublayer builder for the Multi-Rack AI Data Center Twin."""

from __future__ import annotations

from pathlib import Path

from pxr import Gf, Sdf, Usd, UsdGeom

import config
from telemetry_sim import StepTelemetry


def _create_base_stage(path: Path) -> Usd.Stage:
    """Create a new USDA stage with metersPerUnit=1.0, Z-up, and /World/DataCenter."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(max(0, config.SWEEP_STEPS - 1))

    world = UsdGeom.Xform.Define(stage, "/World")
    UsdGeom.Xform.Define(stage, "/World/DataCenter")
    stage.SetDefaultPrim(world.GetPrim())
    return stage


def build_racks_stage(path: Path = config.RACKS_USDA_PATH) -> Usd.Stage:
    """Build racks.usda with Rack_01..Rack_04 enclosures and twin attributes."""
    stage = _create_base_stage(path)
    UsdGeom.Xform.Define(stage, "/World/DataCenter/Racks")

    width_x, depth_y, height_z = config.RACK_DIMS_M
    center_offset = (config.NUM_RACKS - 1) / 2.0

    for idx in range(1, config.NUM_RACKS + 1):
        prim_path = f"/World/DataCenter/Racks/Rack_{idx:02d}"
        rack_cube = UsdGeom.Cube.Define(stage, prim_path)
        rack_cube.CreateSizeAttr(1.0)

        x_pos = (idx - 1 - center_offset) * config.RACK_SPACING_M
        rack_cube.AddTranslateOp().Set(Gf.Vec3d(x_pos, 0.0, height_z / 2.0))
        rack_cube.AddScaleOp().Set(Gf.Vec3d(width_x, depth_y, height_z))

        prim = rack_cube.GetPrim()
        prim.CreateAttribute("twin:rack_index", Sdf.ValueTypeNames.Int, custom=True).Set(idx)
        prim.CreateAttribute("twin:power_kw", Sdf.ValueTypeNames.Double, custom=True).Set(
            config.BASE_RACK_KW
        )
        prim.CreateAttribute("twin:exhaust_c", Sdf.ValueTypeNames.Double, custom=True).Set(
            config.AMBIENT_C
        )

    stage.GetRootLayer().Save()
    return stage


def build_cooling_stage(path: Path = config.COOLING_USDA_PATH) -> Usd.Stage:
    """Build cooling.usda with CDU_SupplyManifold cylinder and twin attributes."""
    stage = _create_base_stage(path)
    UsdGeom.Xform.Define(stage, "/World/DataCenter/Cooling")

    manifold = UsdGeom.Cylinder.Define(
        stage, "/World/DataCenter/Cooling/CDU_SupplyManifold"
    )
    manifold.CreateAxisAttr(UsdGeom.Tokens.x)
    manifold.CreateRadiusAttr(0.08)
    manifold.CreateHeightAttr(config.NUM_RACKS * config.RACK_SPACING_M)
    manifold.AddTranslateOp().Set(Gf.Vec3d(0.0, -0.9, 0.25))

    prim = manifold.GetPrim()
    prim.CreateAttribute("twin:supply_temp_c", Sdf.ValueTypeNames.Double, custom=True).Set(
        config.COOLANT_SUPPLY_C
    )
    prim.CreateAttribute("twin:flow_lpm", Sdf.ValueTypeNames.Double, custom=True).Set(0.0)

    stage.GetRootLayer().Save()
    return stage


def build_main_stage(path: Path = config.MAIN_TWIN_USDA_PATH) -> Usd.Stage:
    """Build main_twin.usda referencing ./racks.usda and ./cooling.usda as sublayers."""
    stage = _create_base_stage(path)
    root_layer = stage.GetRootLayer()
    root_layer.subLayerPaths = ["./racks.usda", "./cooling.usda"]
    root_layer.Save()
    return stage


def update_step_attributes(
    racks_stage: Usd.Stage,
    cooling_stage: Usd.Stage,
    telemetry: StepTelemetry,
) -> None:
    """Author time-sampled rack and cooling attributes for a single sweep step."""
    time_code = Usd.TimeCode(telemetry.step)

    for rack in telemetry.racks:
        rack_prim = racks_stage.GetPrimAtPath(
            f"/World/DataCenter/Racks/{rack.rack_name}"
        )
        if not rack_prim.IsValid():
            raise RuntimeError(f"Missing rack prim: {rack.rack_name}")
        rack_prim.GetAttribute("twin:power_kw").Set(float(rack.power_kw), time_code)
        rack_prim.GetAttribute("twin:exhaust_c").Set(float(rack.exhaust_c), time_code)

    manifold_prim = cooling_stage.GetPrimAtPath(
        "/World/DataCenter/Cooling/CDU_SupplyManifold"
    )
    if not manifold_prim.IsValid():
        raise RuntimeError("Missing cooling prim: CDU_SupplyManifold")
    manifold_prim.GetAttribute("twin:supply_temp_c").Set(
        float(telemetry.supply_temp_c), time_code
    )
    manifold_prim.GetAttribute("twin:flow_lpm").Set(float(telemetry.flow_lpm), time_code)
