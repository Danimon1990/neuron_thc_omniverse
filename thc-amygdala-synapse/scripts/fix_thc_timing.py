#!/usr/bin/env python3
"""
Fix animation/anim_states.usda — two targeted corrections:
  1. Remove the static -0.45 Y offset from GlutamateMolecules PointInstancer.
  2. Shift THC arrival from frame 480 → 360 (delta = -120 frames).
     Affected blocks: THC_Instance_0/1/2 visibility + translate,
     thcPresent, boundLigandCount, CB1 receptorBindingState (0/1/2),
     THCSpotlight, CB1_Bound emissiveColor, BindingRipple vis/scale/opacity.

Backup written to animation/_anim_pre_fix_thc.usda before any changes.
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANIM = ROOT / "animation" / "anim_states.usda"
BACKUP = ROOT / "animation" / "_anim_pre_fix_thc.usda"

SHIFT = -120

# Binding-event frame numbers (shift these) — prelude/end frames kept as-is
BINDING_FRAMES   = {569, 570, 584, 594, 595, 609, 621, 622, 636}
CB1_BOUND_FRAMES = {560, 569, 570, 576, 594, 595, 601, 621, 622, 628}
SPOTLIGHT_FRAMES = {470, 480, 504, 528, 552, 648, 792}


# ── Helpers ──────────────────────────────────────────────────────────────────

def shift_all_frames(inner: str, delta: int) -> str:
    return re.sub(
        r'^(\s+)(\d+)(:)',
        lambda m: m.group(1) + str(int(m.group(2)) + delta) + m.group(3),
        inner,
        flags=re.MULTILINE,
    )


def shift_selected_frames(inner: str, frame_set: set, delta: int) -> str:
    def repl(m):
        f = int(m.group(2))
        return m.group(1) + str(f + delta) + m.group(3) if f in frame_set else m.group(0)
    return re.sub(r'^(\s+)(\d+)(:)', repl, inner, flags=re.MULTILINE)


def find_timeSamples_block(text: str, attr_pattern: str, search_start: int = 0):
    """Return (brace_open_idx, brace_close_idx+1) for the timeSamples block."""
    idx = text.find(attr_pattern, search_start)
    if idx == -1:
        raise ValueError(f"Pattern not found: {attr_pattern!r}")
    brace_start = text.index('{', idx + len(attr_pattern))
    depth, i = 0, brace_start
    while i < len(text):
        if text[i] == '{':
            depth += 1
        elif text[i] == '}':
            depth -= 1
            if depth == 0:
                return brace_start, i + 1
        i += 1
    raise ValueError(f"Unmatched brace for {attr_pattern!r}")


def transform_block(text: str, attr_pattern: str, search_start: int, fn) -> str:
    start, end = find_timeSamples_block(text, attr_pattern, search_start)
    new_inner = fn(text[start + 1 : end - 1])
    return text[:start] + '{' + new_inner + '}' + text[end:]


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    text = ANIM.read_text()
    shutil.copy2(ANIM, BACKUP)
    print(f"Backup → {BACKUP.name}")

    # ── Fix 1: Remove -0.45 Y static offset from GlutamateMolecules ──────
    old_offset = (
        '            double3 xformOp:translate = (0, -0.45, 0)\n'
        '            uniform token[] xformOpOrder = ["xformOp:translate"]\n'
    )
    count = text.count(old_offset)
    assert count == 1, f"Expected 1 offset block, found {count}"
    text = text.replace(old_offset, '')
    print("Fix 1: Removed GlutamateMolecules -0.45 Y offset")

    # ── Fix 2a: THC visibility (3 identical blocks: 480 → 360) ───────────
    old_vis = (
        '            token visibility.timeSamples = {\n'
        '                0: "invisible",\n'
        '                479: "invisible",\n'
        '                480: "inherited",\n'
        '                960: "inherited"\n'
        '            }'
    )
    new_vis = (
        '            token visibility.timeSamples = {\n'
        '                0: "invisible",\n'
        '                359: "invisible",\n'
        '                360: "inherited",\n'
        '                960: "inherited"\n'
        '            }'
    )
    count = text.count(old_vis)
    assert count == 3, f"Expected 3 THC visibility blocks, found {count}"
    text = text.replace(old_vis, new_vis)
    print(f"Fix 2a: Updated {count} THC visibility blocks (480→360)")

    # ── Fix 2b: thcPresent narrative attribute ────────────────────────────
    old_tcp = '        479:  false,\n        480:  true,   # Part 3 — third quart'
    new_tcp = '        359:  false,\n        360:  true,   # Part 3 — third quart (shifted -120f)'
    assert old_tcp in text, "thcPresent frames not found"
    text = text.replace(old_tcp, new_tcp)
    print("Fix 2b: Updated thcPresent frames (480→360)")

    # ── Fix 2c: boundLigandCount ──────────────────────────────────────────
    old_lig = '        569: 0,\n        570: 1,\n        595: 2,\n        622: 3,'
    new_lig = '        449: 0,\n        450: 1,\n        475: 2,\n        502: 3,'
    assert old_lig in text, "boundLigandCount block not found"
    text = text.replace(old_lig, new_lig)
    print("Fix 2c: Updated boundLigandCount frames (570/595/622 → 450/475/502)")

    # ── Fix 2d: CB1 receptorBindingState (3 receptors) ───────────────────
    cb1_map = [
        ('0: 0, 569: 0, 570: 1', '0: 0, 449: 0, 450: 1'),  # CB1_0
        ('0: 0, 594: 0, 595: 1', '0: 0, 474: 0, 475: 1'),  # CB1_1
        ('0: 0, 621: 0, 622: 1', '0: 0, 501: 0, 502: 1'),  # CB1_2
    ]
    for old, new in cb1_map:
        assert old in text, f"CB1 binding pattern not found: {old!r}"
        text = text.replace(old, new, 1)
    print("Fix 2d: Updated CB1_0/1/2 receptorBindingState frames")

    # ── Fix 2e: THC_Instance_0/1/2 translate (shift all keys by -120) ────
    for inst in ('THC_Instance_0', 'THC_Instance_1', 'THC_Instance_2'):
        sec = text.find(f'over Xform "{inst}"')
        assert sec != -1, f"Section not found: {inst}"
        text = transform_block(
            text,
            'double3 xformOp:translate.timeSamples',
            sec,
            lambda inner: shift_all_frames(inner, SHIFT),
        )
        print(f"Fix 2e: Shifted {inst} translate frames by {SHIFT}")

    # ── Fix 2f: THCSpotlight intensity ────────────────────────────────────
    sec = text.find('over SphereLight "THCSpotlight"')
    assert sec != -1
    text = transform_block(
        text,
        'float inputs:intensity.timeSamples',
        sec,
        lambda inner: shift_selected_frames(inner, SPOTLIGHT_FRAMES, SHIFT),
    )
    print("Fix 2f: Shifted THCSpotlight frames")

    # ── Fix 2g: CB1_Bound emissiveColor ───────────────────────────────────
    sec = text.find('over Material "CB1_Bound"')
    assert sec != -1
    text = transform_block(
        text,
        'color3f inputs:emissiveColor.timeSamples',
        sec,
        lambda inner: shift_selected_frames(inner, CB1_BOUND_FRAMES, SHIFT),
    )
    print("Fix 2g: Shifted CB1_Bound emissiveColor frames")

    # ── Fix 2h/2i: BindingRipple visibility + scale ───────────────────────
    sec = text.find('over Sphere "BindingRipple"')
    assert sec != -1
    text = transform_block(
        text, 'token visibility.timeSamples', sec,
        lambda inner: shift_selected_frames(inner, BINDING_FRAMES, SHIFT),
    )
    text = transform_block(
        text, 'float3 xformOp:scale.timeSamples', sec,
        lambda inner: shift_selected_frames(inner, BINDING_FRAMES, SHIFT),
    )
    print("Fix 2h/2i: Shifted BindingRipple visibility + scale frames")

    # ── Fix 2j: BindingRipple material opacity ────────────────────────────
    sec = text.find('over Material "BindingRipple"')
    assert sec != -1
    text = transform_block(
        text, 'float inputs:opacity.timeSamples', sec,
        lambda inner: shift_selected_frames(inner, BINDING_FRAMES, SHIFT),
    )
    print("Fix 2j: Shifted BindingRipple material opacity frames")

    # ── Update header timing comment ──────────────────────────────────────
    text = text.replace(
        'Timing: prelude ring ~392–406; THC visible from 480; staggered binds\n'
        '    ~570 / 595 / 622; glutamate narrative back to baseline by 840.',
        'Timing: prelude ring ~392–406; THC visible from 360; staggered binds\n'
        '    ~450 / 475 / 502; glutamate narrative back to baseline by 840.',
    )
    text = text.replace(
        '    # Part 3 (480+): THC visible; THCSpotlight builds through binding',
        '    # Part 3 (360+): THC visible; THCSpotlight builds through binding',
    )
    text = text.replace(
        '            # Prelude ~392–406 (stress cue before Part 3). Binds staggered: 570, 595, 622.',
        '            # Prelude ~392–406 (stress cue before Part 3). Binds staggered: 450, 475, 502.',
    )
    print("Updated header comments")

    ANIM.write_text(text)
    print(f"\nWrote: {ANIM}")
    print("Open thc_cb1_neuron.usda and scrub from frame 0 — THC appears at frame 360 (~15s).")


if __name__ == "__main__":
    main()
