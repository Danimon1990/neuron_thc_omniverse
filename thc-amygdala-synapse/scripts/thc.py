#!/usr/bin/env python3
"""Build thc_molecule.usda — THC ball-and-stick using OpenUSD (pxr)."""

from __future__ import annotations

import math
import sys
from pathlib import Path

try:
    from pxr import Gf, Usd, UsdGeom, UsdLux
except ImportError as e:
    raise SystemExit(
        "pxr (OpenUSD Python) is not importable. Use a USD-enabled Python, e.g.\n"
        "  source ~/usd_root/python-usd-venv/bin/activate\n"
        f"ImportError: {e}"
    ) from e


def _quat_rotate_y_to(direction: Gf.Vec3d) -> Gf.Quatf:
    """Rotate +Y onto `direction` (cylinder default axis)."""
    y = Gf.Vec3d(0, 1, 0)
    d = Gf.Vec3d(direction)
    ln = d.GetLength()
    if ln < 1e-12:
        return Gf.Quatf(1.0, 0.0, 0.0, 0.0)
    d /= ln
    c = Gf.Dot(y, d)
    if c > 1.0 - 1e-10:
        return Gf.Quatf(1.0, 0.0, 0.0, 0.0)
    if c < -1.0 + 1e-10:
        return Gf.Quatf(Gf.Rotation(Gf.Vec3d(1, 0, 0), 180.0).GetQuat())
    ax = Gf.Cross(y, d)
    ax.Normalize()
    ang = math.acos(max(-1.0, min(1.0, c)))
    return Gf.Quatf(Gf.Rotation(ax, math.degrees(ang)).GetQuat())


def main() -> None:
    out = Path(__file__).resolve().parent.parent / "thc_molecule.usda"
    if out.exists():
        out.unlink()

    stage = Usd.Stage.CreateNew(str(out))

    root_prim = stage.DefinePrim("/World", "Xform")
    stage.SetDefaultPrim(root_prim)

    atoms = [
        ("C", 0.0, 0.0, 0.0),
        ("C", 1.4, 0.0, 0.0),
        ("C", 2.1, 1.21, 0.0),
        ("C", 1.4, 2.42, 0.0),
        ("C", 0.0, 2.42, 0.0),
        ("C", -0.7, 1.21, 0.0),
        ("O", -2.1, 1.21, 0.0),
        ("C", -2.8, 0.0, 0.0),
        ("C", -4.2, 0.0, 0.0),
        ("C", -4.9, 1.21, 0.0),
        ("C", -4.2, 2.42, 0.0),
        ("C", -2.8, 2.42, 0.0),
        ("C", -4.9, -1.21, 0.0),
        ("O", 2.1, 3.63, 0.0),
        ("C", 3.5, 2.42, 0.0),
        ("C", 4.2, 1.21, 0.0),
        ("C", 5.6, 1.21, 0.0),
        ("C", 6.3, 0.0, 0.0),
        ("C", 7.7, 0.0, 0.0),
        ("C", -4.9, 2.42, 1.5),
        ("C", -4.9, 2.42, -1.5),
        ("C", -6.3, -1.21, 0.0),
        ("C", -4.9, -2.63, 0.0),
    ]

    bonds = [
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (4, 5),
        (5, 0),
        (5, 6),
        (6, 7),
        (7, 8),
        (8, 9),
        (9, 10),
        (10, 11),
        (11, 5),
        (8, 12),
        (3, 13),
        (13, 14),
        (14, 15),
        (15, 16),
        (16, 17),
        (3, 19),
        (9, 18),
        (9, 19),
        (12, 20),
        (12, 21),
    ]

    atom_radius = {"C": 0.35, "O": 0.32}
    atom_color = {
        "C": Gf.Vec3f(0.4, 0.4, 0.4),
        "O": Gf.Vec3f(1.0, 0.1, 0.1),
    }

    for i, (element, x, y, z) in enumerate(atoms):
        atom_prim = UsdGeom.Sphere.Define(stage, f"/World/Atom_{element}_{i}")
        atom_prim.GetRadiusAttr().Set(atom_radius.get(element, 0.20))
        xf = UsdGeom.Xformable(atom_prim.GetPrim())
        xf.AddTranslateOp().Set(Gf.Vec3d(x, y, z))
        gprim = UsdGeom.Gprim(atom_prim.GetPrim())
        gprim.GetDisplayColorAttr().Set([atom_color[element]])

    for i, (i1, i2) in enumerate(bonds):
        ax1, ay, az = atoms[i1][1], atoms[i1][2], atoms[i1][3]
        bx, by, bz = atoms[i2][1], atoms[i2][2], atoms[i2][3]
        bond_vec = Gf.Vec3d(bx - ax1, by - ay, bz - az)
        length = bond_vec.GetLength()
        midpoint = (
            (ax1 + bx) / 2.0,
            (ay + by) / 2.0,
            (az + bz) / 2.0,
        )

        bond_prim = UsdGeom.Cylinder.Define(stage, f"/World/Bond_{i}_{i1}_{i2}")
        bond_prim.GetHeightAttr().Set(length)
        bond_prim.GetRadiusAttr().Set(0.08)

        bxf = UsdGeom.Xformable(bond_prim.GetPrim())
        bxf.AddOrientOp().Set(_quat_rotate_y_to(bond_vec))
        bxf.AddTranslateOp().Set(Gf.Vec3d(midpoint[0], midpoint[1], midpoint[2]))

        bg = UsdGeom.Gprim(bond_prim.GetPrim())
        bg.GetDisplayColorAttr().Set([Gf.Vec3f(0.7, 0.7, 0.7)])

    camera = UsdGeom.Camera.Define(stage, "/World/Camera")
    cxf = UsdGeom.Xformable(camera.GetPrim())
    cxf.AddTranslateOp().Set(Gf.Vec3d(0, 5, 30))
    cxf.AddOrientOp().Set(Gf.Quatf(Gf.Rotation(Gf.Vec3d(0, 1, 0), -90.0).GetQuat()))

    light = UsdLux.DistantLight.Define(stage, "/World/Light")
    lxf = UsdGeom.Xformable(light.GetPrim())
    lxf.AddTranslateOp().Set(Gf.Vec3d(0, 5, -100))

    stage.GetRootLayer().Save()
    print(f"THC molecule saved to {out}")


if __name__ == "__main__":
    main()
    sys.exit(0)
