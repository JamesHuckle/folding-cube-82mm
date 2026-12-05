# Modular 82 mm marker cube (magnet joints)

Six separate rigid panels with plain 45-degree mitred edges, held together by 24 small disc magnets.
Every joint feature rises straight up from a panel's flat inner face, so each panel prints outer face down with
**no supports, no overhangs and no bridges**. Outside is an 82.0 mm cube with the same 54 marker tiles as the
original folding cube; the 1/4"-20 tripod thread is copied unchanged from the original model (left panel).

![Assembled cube, each panel tinted a different colour](pictures/1_assembled.png)

## Why it changed
The previous version (T-shaped keys sliding along the edges) looked fine on screen but its 45-degree key heads and
slot ceilings sagged when printed. A new strict check (`printability.py`, run by `checks.py`) now rejects it:
1088 mm2 of downward faces flatter than 60 degrees on the left panel alone, slivers under 0.8 mm, and 0.03-0.15 mm gaps.
The magnet design passes the same check with zero flagged area on every panel.

| Sliced on the Bambu X1C (same project settings, supports off) | Old T-key cube | New magnet cube |
|---|---|---|
| Print time (whole plate) | 3 h 25 min | **3 h 16 min** |
| Filament (black + white) | 113.5 g | **107.1 g** |
| Overhang wall, whole plate (feature blocks / path length) | 66 / 4.8 mm | **0 / 0 mm** |
| Bridge on the joint features (above the inner face) | 37 / 7972 mm | 14 / 1915 mm (*) |
| Floating vertical shell on the joint features | 198 / 25242 mm | 61 / 2078 mm |
| Strict printability check (overhang flatter than 60 deg, under 0.8 mm, gap under 0.20 mm) | FAIL on all 6 panels | **PASS on all 6 panels** |

(*) What is left is the tripod thread boss (copied unchanged, about 950 mm) and the slicer's own internal bridge layer
inside each solid magnet block, printed over its own infill. The geometry has no downward-facing surface at all.

| Old joints in the slicer (red overhang, blue bridge, orange floating shell) | New joints |
|---|---|
| ![](pictures/10_slicer_joints_old.png) | ![](pictures/11_slicer_joints_new.png) |

## What you need
- 24 neodymium disc magnets, **N52, 6 mm diameter x 3 mm thick** (one pack of 25 or 50).
- Superglue (one drop per pocket magnet, 12 drops).
- Stronger option: 24 x N52 **8 mm x 3 mm** discs (19.1 N per panel instead of 11.4 N). Rebuild first with
  `.venv/bin/python make_outputs.py '{"magnet_diameter": 8.0, "magnet_inset": 8.8}'` (all 19 checks pass with these values).
- A felt pen (to mark magnet polarity).

## Files
| File | What it is |
|---|---|
| `out/magnet_joint_coupons.3mf` | Bambu Studio project: 3 small fit-test pairs (print these first, 20 min, 5.4 g) |
| `out/magnet_cube_82mm.3mf` | Bambu Studio project: all six panels on one plate, two colours |
| `sliced/magnet_joint_coupons/magnet_joint_coupons.gcode.3mf` | The coupons sliced for a Bambu X1C |
| `sliced/magnet_cube_82mm/magnet_cube_82mm.gcode.3mf` | The cube sliced for a Bambu X1C (3 h 16 min, 107.1 g) |
| `out/panel_*.stl` | Each panel on its own, outer face down, for other slicers (one colour) |
| `pictures/*.png` | The pictures in this README |
| `checks_output.txt` | Result of the 19 checks in `checks.py` |

## Print
1. Print `out/magnet_joint_coupons.3mf` first (19 min 59 s, 5.4 g). Three pairs; 1-3 dimples = magnet hole clearance
   0.20 / 0.25 / 0.30 mm per side. Push a magnet into each ring and each slot: pick the tightest pair where the magnet
   goes in by finger without forcing. Hold the two pieces together at the mitre: they should snap shut and the
   cheeks should stop them sliding sideways.
2. If the pick is not 0.20, rebuild: `.venv/bin/python make_outputs.py '{"magnet_clearance": 0.25}'`.
3. Print `out/magnet_cube_82mm.3mf` (Bambu X1C, PLA, two colours, outer faces down, no supports).

![Coupons as printed](pictures/9_coupon_plate.png)
![Print plate: six panels, outer faces down, front strip left free for the wipe tower](pictures/6_print_plate.png)
![As printed: every joint feature rises straight up](pictures/6b_print_plate_3d.png)

## Fit the magnets (polarity matters)
1. Stack all 24 magnets into one column. Without turning the column over, put a pen dot on the top face of every
   magnet (take them off the top one by one and dot the new top). Every dot is now the same pole.
2. **Rings (12, round pockets):** one drop of superglue, magnet in, **dot facing up** (you can see it).
3. **Blocks (12, slots):** drop the magnet into the slot, **dot facing away from the ring it pairs with** (towards the thick wall of the block).
   The magnet pulls itself against the wall when the cube is closed; a drop of glue stops it falling out when apart.
4. Test each edge before the glue sets: hold the two panels together at that edge; they should snap shut.

## Assemble (left panel = tripod thread)
![Exploded: every panel comes straight off outward](pictures/2_exploded.png)

Any order works: every panel goes on and comes off straight along its own face direction.
For example: lay the bottom down, add left, right and back, then top, then the front last. Each panel snaps in and
the mitres pull it into exactly the same place every time. To open, put a coin in the slot at the front panel's
bottom edge and lever the front off; the rest then lift off one by one.

![Inside with front and top removed: one magnet ring or block at the middle of each edge](pictures/3_inside.png)

## How the joint works
Each edge has one magnet pair at its middle. One panel carries a ring with a magnet in a round pocket; the neighbour
carries a block with the partner magnet in a drop-in slot, 1.2 mm away behind a 0.9 mm wall. The pair pulls the
ring's panel inward, and the 45-degree mitres close and centre the cube. Pairs are arranged so every panel is pulled
inward on two opposite edges (left and right by their top and bottom edges, top and bottom by front and back, front
and back by left and right): about 5.7 N per pair, 11.4 N per panel (`magnet_force.py`). The block's two cheeks
straddle the ring (0.2 mm per side), so panels cannot slide along an edge, for example while screwing onto a tripod.

![One edge joint](pictures/5_joint_closeup.png)
![The same joint cut through the magnets](pictures/5b_joint_cutaway.png)
![Cross-section at mid height](pictures/4_joint_section.png)

## Code
- `modular_cube.py`: parametric model (all sizes in `PARAMETERS`).
- `checks.py`: 19 checks (closed solids, zero overlap with the magnets, mitre gaps, outer box, mobility, assembly path,
  magnet pairs and pull, strict printability on the new design, the same check failing the old design, tiles, thread, coupons).
- `printability.py`: the strict printability check. `gcode_features.py`: counts overhang, bridge and floating shell
  per panel in sliced G-code and draws where they are. `magnet_force.py`: magnet pull versus gap.
- `make_outputs.py`: 3MF and STL files. `render.py`, `render_coupons.py`: pictures. `coupons.py`: fit test.
- `old_design/`: the previous T-key model, kept so `checks.py` can show the new check rejects it.
