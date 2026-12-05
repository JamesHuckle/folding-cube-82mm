# Modular 82 mm marker cube (all printed)

**Status: passes checks, not yet printed.** Only a print of the fit coupons proves it; print those first.

**Printed parts only, nothing to buy.** Six separate rigid panels and four small flat clips, all printed in PLA.
No magnets, screws, pins, inserts or glue; the only thread is the original printed 1/4"-20 tripod thread.

Every joint feature is a straight vertical wall rising from a panel's flat inner face, so each panel prints outer face
down with **no supports and no downward face flatter than 60 degrees**; the only downward faces are short bridges
(4.4 mm and 3.4 mm, under the 5 mm limit), each standing on a 1.2 mm wall at both ends. Outside is an 82.0 mm cube with the same 54 marker tiles as the original
folding cube; the tripod thread is copied unchanged from the original model (left panel).

![Assembled cube, each panel tinted a different colour](pictures/1_assembled.png)

## Why it changed
The T-key version's 45-degree key heads and slot ceilings sagged when printed. A strict check (`printability.py`,
run by `checks.py`) now rejects it: 1088 mm2 of downward faces flatter than 60 degrees on the left panel alone,
slivers under 0.8 mm, and gaps of 0.00-0.15 mm. The new design passes the same check on every panel and on the clip.

| Sliced on the Bambu X1C (same project settings, supports off) | Old T-key cube | New all-printed cube |
|---|---|---|
| Print time (whole plate) | 3 h 25 min | **3 h 8 min** (3 h 7 min 46 s, panels and 6 clips) |
| Filament (black + white) | 113.5 g | **103.5 g** (11.8 + 91.7) |
| Strict printability check (overhang flatter than 60 deg unless a bridge of 5 mm or less with solid under both ends, under 0.8 mm, gap under 0.20 mm) | FAIL on all 6 panels | **PASS on all 6 panels and the clip** |
| Bridge on the joint features (above the inner face; feature blocks / path length) | 37 / 7972 mm | 22 / 1513 mm (*) |
| Floating vertical shell on the joint features | 198 / 25242 mm | 36 / 630 mm (all in the copied thread boss) |
| "Overhang wall" on the joint features | 66 / 4.8 mm | 80 / 304 mm (**) |

(*) 1077 mm of it is the tripod thread boss (copied unchanged); the rest is the 20 short bridges themselves.
(**) The slicer labels the two outline lines along each side of a bridge's first layer "overhang wall". All 80 sit at
exactly the bridge heights (z 5.2 mm on the 16 fin loops, z 9.6 mm on the 4 clip slots), 4.0 mm or 3.0 mm long each.
These slicer labels do **not** prove a bridge is sound: sliced side by side (`research/bridge_rule_test.3mf`), Bambu
labels a 3 mm cantilever ledge with the same "Bridge" and "Overhang wall" lines as a real 4.4 mm bridge. The proof is
the geometric check: every flat downward face must have solid (at least 0.8 mm) under two opposite ends and span 5 mm
or less. It fails the cantilever and passes all 20 bridges of the cube (each: span 4.4 or 3.4 mm, 1.2 mm under both ends).

| Old joints in the slicer (red overhang, blue bridge, orange floating shell) | New joints |
|---|---|
| ![](pictures/10_slicer_joints_old.png) | ![](pictures/11_slicer_joints_new.png) |

## Files
| File | What it is |
|---|---|
| `out/printed_joint_coupon.3mf` | Bambu Studio project: 3 fit-test pairs (print first: 19 min, 4.9 g) |
| `out/printed_cube_82mm.3mf` | Bambu Studio project: six panels + 4 clips + 2 spare clips on one plate, two colours |
| `sliced/printed_joint_coupon/printed_joint_coupon.gcode.3mf` | The coupons sliced for a Bambu X1C |
| `sliced/printed_cube_82mm/printed_cube_82mm.gcode.3mf` | The cube sliced for a Bambu X1C (3 h 7 min 46 s, 103.5 g) |
| `out/panel_*.stl`, `out/clip.stl` | Each part on its own, in print pose, for other slicers (one colour) |
| `pictures/*.png` | The pictures in this README |
| `checks_output.txt` | Result of the 24 checks in `checks.py` |
| `research/bridge_rule_test.3mf` | Not for printing: a cantilever ledge, a 4.4 mm and a 6 mm bridge, to test the bridge rule and the slicer's labels |

## Print
1. Print `out/printed_joint_coupon.3mf` first (19 min 0 s, 4.9 g). Dimples on each piece = pair number.
   - Pair 1 (1 dimple): a 42 mm piece of a clipped edge, exactly as on the cube (0.20 mm above the fin), and two clips.
     Push a clip's stem into the carrier's slot (flat bar towards the edge), press the carrier onto the receiver's edge:
     the fin slides into the loop and the clip clicks behind the ridge. Pull the carrier straight off: the clip lets go.
     Repeat it a few times.
   - Pairs 2 and 3 (2 and 3 dimples): fin and loop only, with 0.40 and 0.60 mm between the fin's top and the loop
     bridge, in case the bridge sags onto the fin. The steps are whole 0.2 mm layers, because the bridge height snaps
     to a layer (0.30 mm would print exactly like 0.40 mm). If pair 1's fin jams in its loop but pair 2 or 3 slides
     freely, rebuild with that gap: `.venv/bin/python make_outputs.py '{"fin_bridge_gap": 0.40}'`.
2. Print `out/printed_cube_82mm.3mf` (Bambu X1C, PLA, two colours, outer faces down, no supports). The clips print
   lying flat in the front strip, so their layers run along the bending arms.

![Coupons as printed](pictures/9_coupon_plate.png)
![Print plate: six panels, outer faces down, clips in the front strip](pictures/6_print_plate.png)
![As printed: every joint feature rises straight up](pictures/6b_print_plate_3d.png)

## Assemble (left panel = tripod thread)
![Exploded: every panel comes straight off outward](pictures/2_exploded.png)

Order matters: **bottom, left, right, back, top, front**. Each panel goes straight on along its own face direction.
1. Push a clip into the slot on the back panel (bottom edge), on the top panel (back edge), and into both slots on the
   front panel (left and right edges): stem into the slot until the flat bar touches it, bar towards the edge.
2. Lay the bottom panel down. Put on the left, then the right: their fins slide into the loops on the bottom.
3. Put on the back (its fins go into loops on bottom, left and right; its clip clicks over the ridge on the bottom),
   then the top (clip clicks onto the back), then the front last (two clips click onto left and right).
4. To take it apart: put a coin in the slot at the front panel's bottom edge and pull the front straight off
   (an estimated 8-12 N: beam estimate for 4 barbs, not yet measured), then the top, back, right, left.
   Reverse order, every time.

![Inside with front and top removed](pictures/3_inside.png)

## How the joint works
- **Fins in loops (all 12 edges).** The later panel of each edge carries a 1.6 mm fin; the earlier panel carries a
  loop (two posts and a 4.4 mm bridge) with 0.2 mm clearance all round. The fin slides into the loop as the later
  panel goes on, and then holds the earlier panel: it can no longer move outward or slide along the edge. That holds
  every panel on two opposite edges except the back, top and front.
- **Four clips** hold those three: back to bottom, top to back, front to left and front to right. A clip is a flat
  T, 3 mm thick. Its stem sits in a slot on the panel that carries it; the 31 mm bar has a barb at each end. As the
  panel goes on, the barbs ride over a 45-degree ridge on the neighbour and drop in behind it.
- **No strain when seated, at most 0.9 % while passing.** Seated, the barbs sit 0.2 mm clear of the ridge, so
  nothing is bent. Passing the ridge, each 12 mm arm (1.2 mm thick) bends at most 0.7 mm: peak strain
  1.5 x 1.2 x 0.7 / 12^2 = 0.88 %, under the 1 % that PLA takes again and again. `checks.py` computes this from the
  parameters and also measures the 0.7 mm in an assembly simulation. A worn clip is replaced by a spare.
- Without the clips the back, top and front would swing open about one edge (`checks.py` tilts every panel 1 degree
  about each edge); with them nothing moves. Free play of a seated panel is 0.20 mm (front 0.28 mm outward).
- Mitres have a 0.2 mm gap; every sliding gap is 0.20 mm per side.

![Fin joint, cut through its middle](pictures/5_joint_closeup.png)
![Clip in its slot on the front panel, barbs behind the ridge on the left panel](pictures/5b_clip_closeup.png)
![Cross-section at mid height](pictures/4_joint_section.png)
![Where the bridges are anchored: slot caps and loop bridges stand on 1.2 mm walls](pictures/4b_bridge_anchors.png)

## Code
- `modular_cube.py`: parametric model (all sizes in `PARAMETERS`).
- `checks.py`: 24 checks: printed parts only; closed solids; zero overlap; mitre gaps; outer box; no break-through;
  mobility, hinging and free play with and without clips; assembly path in order with the clip bend measured; clip strain; strict
  printability on all panels and the clip; the bridge rule on known answers (cantilever fails); every bridge's span and
  end support; the same check failing the old design; tiles; thread; 3 coupon pairs.
- `printability.py`: the strict printability check. `gcode_features.py`: counts overhang, bridge and floating shell
  per panel in sliced G-code and draws where they are.
- `make_outputs.py`: 3MF and STL files. `render.py`, `render_coupons.py`: pictures. `coupons.py`: fit test.
- `old_design/`: the previous T-key model, kept so `checks.py` can show the new check rejects it.
