#!/usr/bin/env python3.12
"""
Retime animation/anim_states.usda: quart narrative, earlier stream, THC in Q3,
staggered binds at ~570 / 595 / 622, prelude ripple ~392–406.

Run: /usr/bin/python3.12 scripts/retime_anim_quarts.py

IMPORTANT: GlutamateStream must end BEFORE the THC section (marker
`# Phase 04: THC`). Do not slice Stream→FX or the stream −100 shift will
corrupt THC timeSamples.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH = ROOT / "animation" / "anim_states.usda"
text = PATH.read_text()

# --- 1) Doc: replace old phase table with quart story + keep legacy table below ---
OLD_DOC = """    Phase timing (24fps, 960 total frames ≈ 40s):
    ┌─────────────────────────────────────────────────────────────┐
    │  Phase │ Frames   │ Time     │ Event                        │
    ├────────┼──────────┼──────────┼──────────────────────────────┤
    │   01   │   0– 72  │  0– 3s   │ Establishing shot            │
    │   02   │  72–192  │  3– 8s   │ Normal glutamate signaling   │
    │   03   │ 192–360  │  8–15s   │ Stress escalation            │
    │   04   │ 360–432  │ 15–18s   │ THC enters the scene         │
    │   05   │ 432–528  │ 18–22s   │ THC binds CB1 receptors      │
    │   06   │ 528–672  │ 22–28s   │ Glutamate release decreases  │
    │   07   │ 672–960  │ 28–40s   │ Regulated balance            │
    └─────────────────────────────────────────────────────────────┘
"""

NEW_DOC = """    Story beats (960 frames @ 24 fps). Quarters = 240 f each:
    ┌──────────────────────────────────────────────────────────────────────────┐
    │ Part 1 — 0–240   │ Normal glutamate flow (baseline signaling).           │
    │ Part 2 — 240–480 │ Stress: high glutamate / overload; env warms.         │
    │ Part 3 — 480–720 │ THC approaches & binds CB1; release tapers.           │
    │ Part 4 — 720–960 │ Return toward Part 1 calm by ~840, then hold.         │
    └──────────────────────────────────────────────────────────────────────────┘
    Timing: prelude ring ~392–406; THC visible from 480; staggered binds
    ~570 / 595 / 622; glutamate narrative back to baseline by 840.

    Legacy phase labels (reference):
    ┌─────────────────────────────────────────────────────────────┐
    │  Phase │ Frames   │ Time     │ Event                        │
    ├────────┼──────────┼──────────┼──────────────────────────────┤
    │   01   │   0– 72  │  0– 3s   │ Establishing shot            │
    │   02   │  72–192  │  3– 8s   │ Normal glutamate signaling   │
    │   03   │ 192–360  │  8–15s   │ Stress escalation            │
    │   04   │ 360–432  │ 15–18s   │ THC enters the scene         │
    │   05   │ 432–528  │ 18–22s   │ THC binds CB1 receptors      │
    │   06   │ 528–672  │ 22–28s   │ Glutamate release decreases  │
    │   07   │ 672–960  │ 28–40s   │ Regulated balance            │
    └─────────────────────────────────────────────────────────────┘
"""

if OLD_DOC not in text:
    raise SystemExit("doc block not found — file changed?")
text = text.replace(OLD_DOC, NEW_DOC, 1)

NARR = """    float userProperties:releaseRate.timeSamples = {
        0:   0.0,
        12:  0.0,
        24:  0.3,    # Part 1: normal flow starts early (no long silence to 72)
        240: 0.3,    # end Q1 — baseline
        300: 0.55,   # Part 2: stress ramp
        380: 0.82,
        440: 0.92,   # high load
        480: 0.9,    # Part 3: THC era (still elevated)
        620: 0.45,   # taper as CB1 occupied
        720: 0.25,
        800: 0.2,
        840: 0.3,    # back toward Part 1 baseline
        960: 0.3,
    }

    float userProperties:stressLevel.timeSamples = {
        0:   0.0,
        240: 0.15,   # Part 2 start
        360: 0.65,
        440: 1.0,    # peak stress
        480: 1.0,    # held into THC arrival
        600: 0.55,
        700: 0.25,
        800: 0.05,
        840: 0.0,
        960: 0.0,
    }

    bool userProperties:thcPresent.timeSamples = {
        0:    false,
        479:  false,
        480:  true,   # Part 3 — third quart
        960:  true,
    }

    int userProperties:boundLigandCount.timeSamples = {
        0:   0,
        569: 0,
        570: 1,
        595: 2,
        622: 3,
        840: 3,
        960: 3,
    }

    float userProperties:signalingIntensity.timeSamples = {
        0:   0.0,
        24:  0.3,
        240: 0.35,
        380: 0.85,
        460: 1.0,
        480: 1.0,
        640: 0.55,
        760: 0.25,
        840: 0.3,
        960: 0.3,
    }

    float userProperties:pulseSpeed.timeSamples = {
        0:   1.0,
        240: 1.0,
        360: 2.2,
        440: 3.0,    # stress: fast vesicle rhythm
        480: 2.9,
        620: 1.4,
        760: 1.0,
        840: 1.0,
        960: 1.0,
    }
"""

m = re.search(
    r"    float userProperties:releaseRate\.timeSamples = \{.*?"
    r"    float userProperties:pulseSpeed\.timeSamples = \{.*?\n    \}\n",
    text,
    flags=re.DOTALL,
)
if not m:
    raise SystemExit("narrative block not found")
text = text[: m.start()] + NARR + text[m.end() :]


def remap_ts_keys(block: str, frame_fn) -> str:
    """Remap `   N:` time sample keys using frame_fn(old:int)->new:int."""

    def repl(mm: re.Match) -> str:
        indent, old, rest = mm.group(1), int(mm.group(2)), mm.group(3)
        new = frame_fn(old)
        return f"{indent}{new}{rest}"

    return re.sub(r"^(\s+)(\d+)(:)", repl, block, flags=re.MULTILINE)


def thc_instance_0_fn(f: int) -> int:
    return f + 120


def thc_instance_1_fn(f: int) -> int:
    # +120 baseline; +7 extra from first "dock" key 468 -> 595
    return f + 120 + (7 if f >= 468 else 0)


def thc_instance_2_fn(f: int) -> int:
    return f + 120 + (12 if f >= 490 else 0)


def extract_block(full: str, start_marker: str, end_marker: str) -> tuple[int, int, str]:
    a = full.find(start_marker)
    if a < 0:
        raise SystemExit(f"missing start: {start_marker!r}")
    b = full.find(end_marker, a)
    if b < 0:
        raise SystemExit(f"missing end: {end_marker!r}")
    return a, b, full[a:b]


# --- GlutamateStream ONLY (ends before THC — do not include THC prims) ---
a = text.find('        over PointInstancer "GlutamateStream"')
b = text.find("        # Phase 04: THC", a)
if a < 0 or b < 0:
    raise SystemExit("GlutamateStream block not found (need marker # Phase 04: THC)")
stream = text[a:b]


def stream_fn(f: int) -> int:
    nf = f - 100
    if nf < 0:
        nf = 0
    if nf > 960:
        nf = 960
    return nf


stream2 = remap_ts_keys(stream, stream_fn)
# Duplicate end pose at 960 if positions only go to 860
pos_chunk = stream2.split("point3f[] positions.timeSamples = {", 1)
if len(pos_chunk) == 2:
    body = pos_chunk[1]
    first_brace = body.find("            }")
    pos_only = body[:first_brace]
    if "\n                960:" not in pos_only and "\n                860:" in pos_only:
        # append 960 as copy of 860 block
        m860 = re.search(
            r"(\n                860: \[)([\s\S]*?)(\n                \]\n)",
            pos_only,
        )
        if m860:
            insert = f"\n                960: [{m860.group(2)}\n                ]\n"
            pos_only_new = pos_only + insert
            stream2 = pos_chunk[0] + "point3f[] positions.timeSamples = {" + pos_only_new + body[first_brace:]
text = text[:a] + stream2 + text[b:]

# --- Comment line above GlutamateStream ---
text = text.replace(
    "        # 48 instances: staggered release, top→bottom crossing (longer than hero). Visible from frame 150.",
    "        # 48 instances: staggered release, top→bottom crossing (longer than hero). Visible from frame 50 (retimed −100f).",
    1,
)

# --- THC blocks (after stream retime) ---
for start_m, end_m, fn in (
    ('        over Xform "THC_Instance_0"', '        over Xform "THC_Instance_1"', thc_instance_0_fn),
    ('        over Xform "THC_Instance_1"', '        over Xform "THC_Instance_2"', thc_instance_1_fn),
    ('        over Xform "THC_Instance_2"', '        over Xform "FX"', thc_instance_2_fn),
):
    a, b, blk = extract_block(text, start_m, end_m)
    text = text[:a] + remap_ts_keys(blk, fn) + text[b:]

# --- BindingRipple prim: replace whole visibility + scale blocks ---
OLD_RIP = r'''            # ── BindingRipple ─────────────────────────────────────────
            # Prelude pulse ~318–332; THC visible from 360. Then 3 binds: 450, 468, 490.
            # Each ripple: appears, scale expands, fades.
            # One prim fires all 3 — reused via rapid visibility toggles.
            over Sphere "BindingRipple"
            {
                token visibility.timeSamples = {
                    0:   "invisible",
                    # Prelude — red ring just before THC enters (Phase 04)
                    317: "invisible",
                    318: "inherited",
                    332: "invisible",
                    # Ripple 1 (CB1_0 binds, frame 450)
                    449: "invisible",
                    450: "inherited",
                    464: "invisible",
                    # Ripple 2 (CB1_1 binds, frame 468)
                    467: "invisible",
                    468: "inherited",
                    482: "invisible",
                    # Ripple 3 (CB1_2 binds, frame 490)
                    489: "invisible",
                    490: "inherited",
                    504: "invisible",
                    840: "invisible",
                    960: "invisible"
                }

                # Scale expands on each ripple event.
                # One scale animation shared across all 3 events —
                # works because the prim is invisible between events.
                float3 xformOp:scale.timeSamples = {
                    # Prelude (before THC)
                    318: (0.2, 0.05, 0.2),
                    332: (4.0, 0.05, 4.0),
                    # Ripple 1
                    450: (0.2, 0.05, 0.2),
                    464: (4.0, 0.05, 4.0),
                    # Ripple 2
                    468: (0.2, 0.05, 0.2),
                    482: (4.0, 0.05, 4.0),
                    # Ripple 3
                    490: (0.2, 0.05, 0.2),
                    504: (4.0, 0.05, 4.0)
                }
            }'''

NEW_RIP = '''            # ── BindingRipple ─────────────────────────────────────────
            # Prelude ~392–406 (stress cue before Part 3). Binds staggered: 570, 595, 622.
            # Each ripple: appears, scale expands, fades.
            # One prim fires all 3 — reused via rapid visibility toggles.
            over Sphere "BindingRipple"
            {
                token visibility.timeSamples = {
                    0:   "invisible",
                    # Prelude — red ring ~400 (Part 2 → Part 3 handoff)
                    391: "invisible",
                    392: "inherited",
                    406: "invisible",
                    # Ripple 1 (CB1_0)
                    569: "invisible",
                    570: "inherited",
                    584: "invisible",
                    # Ripple 2 (CB1_1)
                    594: "invisible",
                    595: "inherited",
                    609: "invisible",
                    # Ripple 3 (CB1_2)
                    621: "invisible",
                    622: "inherited",
                    636: "invisible",
                    840: "invisible",
                    960: "invisible"
                }

                # Scale expands on each ripple event.
                # One scale animation shared across all 3 events —
                # works because the prim is invisible between events.
                float3 xformOp:scale.timeSamples = {
                    # Prelude
                    392: (0.2, 0.05, 0.2),
                    406: (4.0, 0.05, 4.0),
                    # Ripple 1
                    570: (0.2, 0.05, 0.2),
                    584: (4.0, 0.05, 4.0),
                    # Ripple 2
                    595: (0.2, 0.05, 0.2),
                    609: (4.0, 0.05, 4.0),
                    # Ripple 3
                    622: (0.2, 0.05, 0.2),
                    636: (4.0, 0.05, 4.0)
                }
            }'''

if OLD_RIP not in text:
    raise SystemExit("BindingRipple block mismatch")
text = text.replace(OLD_RIP, NEW_RIP, 1)

# --- receptorBindingState for three CB1 ---
text = text.replace(
    "                    int userProperties:receptorBindingState.timeSamples = {\n                        0: 0, 449: 0, 450: 1\n                    }",
    "                    int userProperties:receptorBindingState.timeSamples = {\n                        0: 0, 569: 0, 570: 1\n                    }",
    1,
)
text = text.replace(
    "                    int userProperties:receptorBindingState.timeSamples = {\n                        0: 0, 467: 0, 468: 1\n                    }",
    "                    int userProperties:receptorBindingState.timeSamples = {\n                        0: 0, 594: 0, 595: 1\n                    }",
    1,
)
text = text.replace(
    "                    int userProperties:receptorBindingState.timeSamples = {\n                        0: 0, 489: 0, 490: 1\n                    }",
    "                    int userProperties:receptorBindingState.timeSamples = {\n                        0: 0, 621: 0, 622: 1\n                    }",
    1,
)

# --- Materials: CB1_Bound ---
OLD_CB1 = """            color3f inputs:emissiveColor.timeSamples = {
                # Pre-binding (material not yet applied — default is CB1_Unbound)
                432: (0.40, 0.00, 0.60),  # unbound reference level
                # Binding event 1 (frame 450)
                449: (0.40, 0.00, 0.60),
                450: (2.00, 0.00, 2.50),  # [HDR] binding flash!
                456: (0.90, 0.00, 1.10),  # settle
                # Binding event 2 (frame 468)
                467: (0.90, 0.00, 1.10),
                468: (2.00, 0.00, 2.50),  # [HDR] binding flash!
                474: (0.90, 0.00, 1.10),
                # Binding event 3 (frame 490)
                489: (0.90, 0.00, 1.10),
                490: (2.00, 0.00, 2.50),  # [HDR] binding flash!
                496: (0.90, 0.00, 1.10),  # all 3 bound — settle to steady glow
                840: (0.90, 0.00, 1.10),
                960: (0.90, 0.00, 1.10)
            }"""

NEW_CB1 = """            color3f inputs:emissiveColor.timeSamples = {
                # Pre-binding (material not yet applied — default is CB1_Unbound)
                560: (0.40, 0.00, 0.60),  # unbound reference level
                # Binding event 1
                569: (0.40, 0.00, 0.60),
                570: (2.00, 0.00, 2.50),  # [HDR] binding flash!
                576: (0.90, 0.00, 1.10),  # settle
                # Binding event 2
                594: (0.90, 0.00, 1.10),
                595: (2.00, 0.00, 2.50),  # [HDR] binding flash!
                601: (0.90, 0.00, 1.10),
                # Binding event 3
                621: (0.90, 0.00, 1.10),
                622: (2.00, 0.00, 2.50),  # [HDR] binding flash!
                628: (0.90, 0.00, 1.10),  # all 3 bound — settle
                840: (0.90, 0.00, 1.10),
                960: (0.90, 0.00, 1.10)
            }"""

if OLD_CB1 not in text:
    raise SystemExit("CB1_Bound emissive block mismatch")
text = text.replace(OLD_CB1, NEW_CB1, 1)

# --- BindingRipple material opacity ---
OLD_BR_OP = """            float inputs:opacity.timeSamples = {
                # Prelude (before THC)
                317: 0.0,
                318: 0.85,
                332: 0.0,
                # Ripple 1
                449: 0.0,
                450: 0.85,
                464: 0.0,
                # Ripple 2
                467: 0.0,
                468: 0.85,
                482: 0.0,
                # Ripple 3
                489: 0.0,
                490: 0.85,
                504: 0.0
            }"""

NEW_BR_OP = """            float inputs:opacity.timeSamples = {
                # Prelude
                391: 0.0,
                392: 0.85,
                406: 0.0,
                # Ripple 1
                569: 0.0,
                570: 0.85,
                584: 0.0,
                # Ripple 2
                594: 0.0,
                595: 0.85,
                609: 0.0,
                # Ripple 3
                621: 0.0,
                622: 0.85,
                636: 0.0
            }"""

if OLD_BR_OP not in text:
    raise SystemExit("BindingRipple material opacity mismatch")
text = text.replace(OLD_BR_OP, NEW_BR_OP, 1)

# --- Light section comments + THCSpotlight ---
text = text.replace(
    """    # Phase 04 (360–432): THC molecules visible; THCSpotlight builds; amber lift
    # Phase 05 (432–528): THCSpotlight peaks — binding phase
    # Phase 06 (528–672): all lights cool as glutamate release drops
    # Phase 07 (672–960): serene cool-blue regulated state""",
    """    # Part 3 (480+): THC visible; THCSpotlight builds through binding
    # Part 4: lights cool as glutamate normalizes toward 840""",
    1,
)

text = text.replace(
    """            float inputs:intensity.timeSamples = {
                0:   0.0,
                350: 0.0,
                360: 0.22,
                384: 0.75,
                408: 1.35,
                432: 1.6,
                528: 1.8,
                672: 1.0,
                840: 0.8,
                960: 0.8
            }""",
    """            float inputs:intensity.timeSamples = {
                0:   0.0,
                470: 0.0,
                480: 0.22,
                504: 0.75,
                528: 1.35,
                552: 1.6,
                648: 1.8,
                792: 1.0,
                840: 0.8,
                960: 0.8
            }""",
    1,
)

PATH.write_text(text)
print("OK:", PATH)
