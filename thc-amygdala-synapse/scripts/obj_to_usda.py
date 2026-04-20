#!/usr/bin/env python3
"""
Convert Wavefront OBJ to USDA (UsdGeomMesh) using only the Python stdlib.
Preserves vertex positions; faces are triangulated (fan) if quads/ngons.
Uses vertex index only from f lines (v/vt/vn → v part). Negative OBJ indices supported.
"""
from __future__ import annotations

import argparse
import os
import sys


def parse_vertex_index(tok: str, nv: int) -> int:
    s = tok.strip().split("/")[0]
    if not s:
        return 0
    i = int(s)
    if i < 0:
        i = nv + i + 1
    return i - 1  # 0-based


def triangulate(indices: list[int]) -> list[tuple[int, int, int]]:
    if len(indices) < 3:
        return []
    if len(indices) == 3:
        return [(indices[0], indices[1], indices[2])]
    out = []
    v0 = indices[0]
    for k in range(1, len(indices) - 1):
        out.append((v0, indices[k], indices[k + 1]))
    return out


def fmt_float(x: float) -> str:
    s = f"{x:.6f}"
    s = s.rstrip("0").rstrip(".")
    return s if s else "0"


def write_usda(
    out_path: str,
    prim_name: str,
    vertices: list[tuple[float, float, float]],
    triangles: list[tuple[int, int, int]],
    meters_per_unit: float,
) -> None:
    npt = len(vertices)
    counts = [3] * len(triangles)
    indices: list[int] = []
    for a, b, c in triangles:
        indices.extend([a, b, c])

    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as w:
        w.write("#usda 1.0\n")
        w.write("(\n")
        w.write(f'    defaultPrim = "{prim_name}"\n')
        w.write(f"    metersPerUnit = {meters_per_unit}\n")
        w.write('    upAxis = "Y"\n')
        w.write("    doc = \"\"\"Imported from OBJ; faces triangulated.\"\"\"\n")
        w.write(")\n\n")
        w.write(f'def Xform "{prim_name}" (\n')
        w.write(f'    doc = "Mesh converted from OBJ."\n')
        w.write(")\n")
        w.write("{\n")
        w.write(f'    def Mesh "geometry"\n')
        w.write("    {\n")
        w.write('        uniform token subdivisionScheme = "none"\n')
        w.write("        point3f[] points = [\n")
        for i, (x, y, z) in enumerate(vertices):
            sep = "," if i + 1 < npt else ""
            w.write(f"            ({fmt_float(x)}, {fmt_float(y)}, {fmt_float(z)}){sep}\n")
        w.write("        ]\n")
        w.write("        int[] faceVertexCounts = [\n")
        for i, c in enumerate(counts):
            sep = "," if i + 1 < len(counts) else ""
            w.write(f"            {c}{sep}\n")
        w.write("        ]\n")
        w.write("        int[] faceVertexIndices = [\n")
        for i, ix in enumerate(indices):
            sep = "," if i + 1 < len(indices) else ""
            w.write(f"            {ix}{sep}\n")
        w.write("        ]\n")
        w.write("    }\n")
        w.write("}\n")


def convert_obj_path(obj_path: str, out_path: str | None, meters_per_unit: float) -> None:
    vertices: list[tuple[float, float, float]] = []
    triangles: list[tuple[int, int, int]] = []

    with open(obj_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            tag = parts[0].lower()
            if tag == "v" and len(parts) >= 4:
                vertices.append((float(parts[1]), float(parts[2]), float(parts[3])))
            elif tag == "f":
                corner_toks = parts[1:]
                if not corner_toks:
                    continue
                idxs = [parse_vertex_index(t, len(vertices)) for t in corner_toks]
                for i in idxs:
                    if i < 0 or i >= len(vertices):
                        print(f"Warning: face index out of range, skipping line: {line[:80]}...", file=sys.stderr)
                        idxs = []
                        break
                if not idxs:
                    continue
                triangles.extend(triangulate(idxs))

    base = os.path.splitext(os.path.basename(obj_path))[0]
    if out_path is None:
        out_path = os.path.join(os.path.dirname(obj_path), base + ".usda")
    prim_name = base.replace("-", "_").replace(".", "_")
    if prim_name[0].isdigit():
        prim_name = "m_" + prim_name

    print(f"Vertices: {len(vertices)}, triangles: {len(triangles)}", file=sys.stderr)
    write_usda(out_path, prim_name, vertices, triangles, meters_per_unit)
    print(out_path, file=sys.stderr)


def main() -> None:
    ap = argparse.ArgumentParser(description="OBJ → USDA (UsdGeomMesh)")
    ap.add_argument("obj", help="Input .obj path")
    ap.add_argument("-o", "--output", help="Output .usda path (default: next to .obj)")
    ap.add_argument(
        "--meters-per-unit",
        type=float,
        default=0.01,
        help="OBJ authored in cm → use 0.01 (1 unit = 1 cm); use 1.0 if OBJ is in meters",
    )
    args = ap.parse_args()
    convert_obj_path(args.obj, args.output, args.meters_per_unit)


if __name__ == "__main__":
    main()
