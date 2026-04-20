#!/usr/bin/env python3
import re
from pathlib import Path


ROOT = Path("/home/daniel/Documents/420-neuro/thc-amygdala-synapse")
MOLECULES = ROOT / "molecules" / "molecules.usda"
OUT = ROOT / "animation" / "anim_states.usda"


def parse_positions(text: str, instancer_name: str):
    pat = (
        rf'def PointInstancer "{instancer_name}".*?'
        r"point3f\[\] positions = \[(.*?)\]\s*"
    )
    m = re.search(pat, text, flags=re.DOTALL)
    if not m:
        raise RuntimeError(f"Could not find positions for {instancer_name}")
    body = m.group(1)
    vecs = re.findall(r"\(([^)]+)\)", body)
    out = []
    for v in vecs:
        x, y, z = [float(p.strip()) for p in v.split(",")]
        out.append((x, y, z))
    return out


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


RECEPTORS = [
    (0.73, -1.58, 0.97),
    (-0.77, -1.47, 0.36),
    (0.61, -1.77, -0.93),
]


def receptor_for_index(i: int):
    return RECEPTORS[(i // 4) % 3]


FPS = 24
RELEASE_EVERY_FRAMES = 3 * FPS  # every 3 seconds
TRAVEL_FRAMES = 36              # 1.5s to reach receptor
DOCK_HOLD_FRAMES = 18           # 0.75s pause at receptor
ENTER_FRAMES = 18               # 0.75s move inward


def launch_frame_for_index(i: int) -> int:
    return i * RELEASE_EVERY_FRAMES


def visible_count_at_frame(total_count: int, frame: int) -> int:
    started = frame // RELEASE_EVERY_FRAMES + 1  # first release at frame 0
    return max(0, min(total_count, started))


def build_hero_positions(base, frame: int):
    out = []
    for i, p0 in enumerate(base):
        launch = launch_frame_for_index(i)
        r = receptor_for_index(i)
        dock = add(r, (0.0, 0.0, 0.0))
        inside = add(dock, (0.0, -0.28, 0.0))

        if frame < launch:
            p = p0
        elif frame < launch + TRAVEL_FRAMES:
            u = (frame - launch) / float(TRAVEL_FRAMES)
            p = lerp(p0, dock, u)
        elif frame < launch + TRAVEL_FRAMES + DOCK_HOLD_FRAMES:
            p = dock
        elif frame < launch + TRAVEL_FRAMES + DOCK_HOLD_FRAMES + ENTER_FRAMES:
            u = (frame - (launch + TRAVEL_FRAMES + DOCK_HOLD_FRAMES)) / float(ENTER_FRAMES)
            p = lerp(dock, inside, u)
        else:
            p = inside
        out.append(p)
    return out


def invisible_ids(count: int, visible: int):
    return list(range(visible, count))


def fmt_vec(v):
    return f"({v[0]:.6f}, {v[1]:.6f}, {v[2]:.6f})"


def fmt_vec_array(vs, indent="                    "):
    lines = [f"{indent}{fmt_vec(v)}" for v in vs]
    return ",\n".join(lines)


def fmt_int_array(xs):
    if not xs:
        return "[]"
    return "[" + ", ".join(str(x) for x in xs) + "]"


def main():
    src = MOLECULES.read_text()
    hero_base = parse_positions(src, "GlutamateMolecules")
    keyframes = list(range(0, 961, 24))

    hero_pos_samples = {}
    hero_inv_samples = {}
    for f in keyframes:
        hero_pos_samples[f] = build_hero_positions(hero_base, f)
        hero_visible = visible_count_at_frame(len(hero_base), f)
        hero_inv_samples[f] = invisible_ids(len(hero_base), hero_visible)

    lines = []
    lines.append("#usda 1.0")
    lines.append("(")
    lines.append("    timeCodesPerSecond = 24")
    lines.append("    startTimeCode = 0")
    lines.append("    endTimeCode = 960")
    lines.append(")")
    lines.append("")
    lines.append('over Xform "World"')
    lines.append("{")
    lines.append("    float userProperties:releaseRate.timeSamples = {")
    lines.append("        0: 0.2, 240: 0.2, 960: 0.2")
    lines.append("    }")
    lines.append("    float userProperties:stressLevel.timeSamples = {")
    lines.append("        0: 0.0, 960: 0.0")
    lines.append("    }")
    lines.append("    bool userProperties:thcPresent.timeSamples = {")
    lines.append("        0: false, 960: false")
    lines.append("    }")
    lines.append("")
    lines.append('    over Xform "SynapticCleft"')
    lines.append("    {")
    lines.append('        over PointInstancer "GlutamateMolecules"')
    lines.append("        {")
    lines.append("            point3f[] positions.timeSamples = {")
    for f in keyframes:
        lines.append(f"                {f}: [")
        lines.append(fmt_vec_array(hero_pos_samples[f]))
        lines.append("                ],")
    lines.append("            }")
    lines.append("            int64[] invisibleIds.timeSamples = {")
    for f in keyframes:
        lines.append(f"                {f}: {fmt_int_array(hero_inv_samples[f])},")
    lines.append("            }")
    lines.append("        }")
    lines.append("")
    lines.append('        over PointInstancer "GlutamateStream"')
    lines.append("        {")
    lines.append('            token visibility.timeSamples = { 0: "invisible", 960: "invisible" }')
    lines.append("        }")
    lines.append("    }")
    lines.append("}")
    lines.append("")

    OUT.write_text("\n".join(lines))
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
