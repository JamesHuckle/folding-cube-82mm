# Modular 82 mm marker cube (all printed)

An 82 mm two-colour marker cube (54 square markers, 9 on each face, and a 1/4"-20 tripod thread in the left face) made
of **six separate rigid panels and four small clips** that click together and come apart again as often as you like.
Everything is printed in PLA: no magnets, screws, pins, inserts or glue.

**Status: printed and put together once (6 Dec 2026).** It printed fine; pushing the 28 small supports out of the
joint holes was the slow part.

![Assembled cube, each panel tinted a different colour](pictures/1_assembled.png)

## Why six panels instead of one folding net
The original folding cube (`original/folding_cube_82mm.3mf`, made with [AprilFold](https://github.com/muayad-chalabi/aprilfold)) prints as one flat net whose six faces are joined by thin
plastic hinges that you fold up. The hinges are the weak point: every unfold and refold bends them again, and they
do not survive being taken apart and refolded many times. This version keeps the same outside (the same 54 markers on
the same faces, the same tripod thread) and replaces the hinges with rigid joints.

| | Original folding cube | This modular cube |
|---|---|---|
| Take apart and rebuild | each refold bends the hinges again | nothing bends except the clip arms: at most 0.93 % strain while clicking, none once clicked in |
| Print the whole cube (Bambu X1C, same settings) | **3 h 4 min 29 s**, 107.3 g | 3 h 42 min 29 s, 115.1 g (38 min and 7.8 g more) |
| One face breaks | reprint the whole net: 3 h 4 min 29 s | **reprint that one panel: 47 min 7 s to 52 min 43 s** (3.5 to 3.9 times faster) |
| A clip wears out | no clips | 2 spares come on the plate; one more takes 9 min 24 s, 1.0 g |
| Parts to buy | none | none |

All times are Bambu Studio's estimate for an X1C (0.4 mm nozzle, PLA, the original project's settings), sliced from the
files in this repository on 6 Dec 2026 (`reprint_one_part.py`, `out/one_part/times.md`). **The whole cube takes 38 min
longer to print than the folding original** (the joints add material and colour changes); the time you save is
on every repair, because one panel or one clip prints on its own.

## What to print
1. **The fit test first** (27 min 40 s, 9.3 g): `out/printed_joint_coupon.3mf`, supports on. See [Print](#print).
2. **The cube** (3 h 42 min 29 s, 115.1 g): `out/printed_cube_82mm.3mf`, supports on, two colours (black and white).
   The plate holds 6 panels, 4 clips and 2 spare clips.
3. **To replace one part:** `out/one_part/<part>.3mf` (one panel or one clip, same settings).

## Assemble, step by step
In these pictures **each panel has its own colour** so you can follow it (the printed panels are all white with black
markers). Panels already on the cube are drawn pale; the part you are adding is in full colour, with a red arrow for the
way it moves. You look at the cube from the front, a little from the right and from above, the way you would sit at a
table with the cube in front of you.

**The parts.** Each panel's inside (fins, loops, the clip door) is on the left of its pair and its outside (the markers)
on the right. **The only way to tell the printed panels apart is their markers:** hold a panel markers towards you and
turn it until it matches one picture. You may need to turn it a quarter or half turn, but never flip it. The neighbours
named round each marker picture tell you which edge goes where. A pencil mark on each panel's inside saves doing it
again next time.

![The parts: each panel's inside and outside, and the clip](pictures/assembly/0_parts.png)

**The whole cube pulled apart**, so you can see where everything goes:

![Exploded view, every panel named](pictures/assembly/0b_exploded.png)

**How the pieces hold:**
- **Fins in loops (on all 12 edges, 2 per edge).** One panel of each edge has two small upright tabs (fins), the other
  has two bridged loops. When you slide a panel on, its fins go into its neighbours' loops. No force is needed: they
  just slide in. Once the next panel is on, each loop is trapped and the panels cannot move apart.
- **Clips (on 4 edges).** The back, top and front panels have nothing on their outer side to trap them, so 4 clips
  hold them on. A clip is a flat T: its **stem** goes into a **door** (a small bridged slot) on the panel's inside, and
  the long bar lies along the edge with a **barb** (a small hook) at each end. When you push the panel on, the barbs
  ride up a 45-degree **ridge** on the neighbouring panel, the clip's arms bend 0.7 mm, and the barbs drop in behind the
  ridge: a click. **You push the panel, not the clip.** Clicked in, nothing is bent. Pulling the panel straight off
  lifts the barbs back over the ridge.

![How a clip holds: the clip in its door, then cut through one barb as the panel is pushed on](pictures/assembly/0c_how_a_clip_holds.png)

**Step 0. Push out the supports.** Each of the 24 loops and 4 doors prints with a small support inside it. Push each
one straight out with a small screwdriver or pick; every hole is open at both ends. Check that the clip's stem slides
freely into each of the 4 doors.

**Step 1. BOTTOM (purple).** Hold it markers towards you, its *front edge* up, as in the picture. Then lay it down
markers-down by tipping its top edge towards you: its front edge is now nearest you and its fins and loops point up.

![Step 1](pictures/assembly/1_bottom_on.png)

**Step 2. LEFT (orange, the tripod thread).** Hold it upright on the left of the bottom panel, markers facing out to
the left, the thread's round boss inside, its *bottom edge* down and its *front edge* towards you. Slide it straight
to the right, keeping it flat against the table, until its edge meets the bottom panel: its 2 fins slide into the
bottom's 2 loops on that edge. Nothing clicks yet; keep a hand on it, because it can still slide back out to the left.

![Step 2](pictures/assembly/2_left_on.png)

**Step 3. RIGHT (blue).** The same on the right: markers facing out to the right, *bottom edge* down, *front edge*
towards you. Slide it straight to the left until its 2 fins are in the bottom's loops.

![Step 3](pictures/assembly/3_right_on.png)

**Step 4. One clip into the BACK (green).** Lay the back panel inside up. Its door is in the middle of its *bottom
edge*. Push the clip's stem into the door from the edge side, the long bar along the edge and the barbs at its ends
pointing towards the edge, until the clip stops. The clip is a loose sliding fit (0.2 mm play), so it slides out again
easily: **when you lift the back panel, keep a fingertip on the clip**, because on this panel it hangs down.

![Step 4](pictures/assembly/4_back_clip.png)

**Step 5. BACK on.** Hold it upright behind the cube, markers facing away from you, the clip at its bottom edge.
Slide it straight towards you: its fins go into the loops on the bottom, left and right panels, and its clip meets
the ridge on the bottom panel. **Push firmly on the back panel just above the clip until it clicks.** The left and
right panels are now held at their back edges.

![Step 5](pictures/assembly/5_back_on.png)

**Step 6. One clip into the TOP (yellow).** Lay the top panel inside up. Its door is in the middle of its *back edge*.
Push a clip in the same way: stem into the door, bar along the edge, barbs towards the edge.

![Step 6](pictures/assembly/6_top_clip.png)

**Step 7. TOP on.** Turn it markers-up, the clip underneath at its back edge, *front edge* towards you. Lower it
straight down onto the cube: its fins go into the loops on the left, right and back panels. **Press down just above
the back edge until the clip clicks** onto the back panel's ridge.

![Step 7](pictures/assembly/7_top_on.png)

**Step 8. Two clips into the FRONT (red).** Lay the front panel inside up. It has a door in the middle of its *left
edge* and one in the middle of its *right edge*, and the small coin notch in its *bottom edge*. Push a clip into each
door: stem in, bar along the edge, barbs towards the edge.

![Step 8](pictures/assembly/8_front_clip.png)

**Step 9. FRONT on, last.** Hold it upright in front of the cube, markers towards you, the coin notch at the bottom.
Push it straight in, away from you: its fins go into the loops on the bottom, left, right and top panels. **Press on
its left and right edges until both clips click** onto the ridges of the left and right panels. The cube is done.

![Step 9](pictures/assembly/9_front_on.png)

**Taking it apart: the same steps backwards.** Put a coin or a flat screwdriver in the notch at the bottom of the
front panel, lever it out a little and pull the front straight towards you; both clips let go. Then lift the top
straight up, pull the back straight away from you, and slide the right and the left out sideways. The clips stay in
their doors or drop out; keep them with the panels. How hard you pull is an estimate, not measured: about 25-40 N for
the front (the weight of 2.5-4 kg), from a beam calculation of its 4 barbs on 45-degree ridges.

![Inside with the front and top removed](pictures/3_inside.png)

## How the joint works (numbers)
- **Fins in loops (all 12 edges, 2 per edge).** The later panel of each edge carries 3.0 x 4.4 mm fins with a 0.6 mm
  root gusset; the earlier panel carries loops (two 2.0 mm posts, 5.0 mm wide, and a 3.0 mm deep bridge over a 4.8 mm window) with
  0.2 mm clearance all round. The fins slide into the loops as the later panel goes on, and then hold the earlier
  panel: it can no longer move outward or slide along the edge. That holds every panel on two opposite edges except
  the back, top and front.
- **Four clips** hold those three: back to bottom, top to back, front to left and front to right. A clip is a flat
  T, 4 mm thick. Its stem sits in a slot on the panel that carries it and its centre block stops 0.2 mm short of the
  slot; the 46 mm bar has a barb at each end. As the panel goes on, the barbs ride over a 45-degree ridge on the
  neighbour and drop in behind it.
- **No strain when seated, at most 0.93 % while passing.** Seated, the barbs sit 0.2 mm clear of the ridge, so
  nothing is bent. Passing the ridge, each arm (2.0 mm thick, 15 mm free after a 1.0 mm root fillet) bends at most
  0.7 mm: peak strain 1.5 x 2.0 x 0.7 / 15^2 = 0.93 %, under the 1 % that PLA takes again and again. `checks.py`
  computes this from the parameters and also measures the 0.7 mm in an assembly simulation. A worn clip is replaced
  by a spare (2 on the plate).
- Without the clips the back, top and front would swing open about one edge (`checks.py` tilts every panel 1 degree
  about each edge); with them nothing moves. Free play of a seated panel is 0.20 mm (front 0.28 mm outward).
- Mitres have a 0.2 mm gap; every sliding gap is 0.20 mm per side.

![Fin joint, cut through its middle](pictures/5_joint_closeup.png)
![Clip in its slot on the front panel, barbs behind the ridge on the left panel](pictures/5b_clip_closeup.png)
![Cross-section at mid height](pictures/4_joint_section.png)
![Where the bridges are anchored: slot caps and loop bridges stand on 2.0 mm walls](pictures/4b_bridge_anchors.png)

## Print
Every joint feature is a straight wall rising from a panel's flat inner face (with a 45-degree gusset at its root that
narrows going up), so each panel prints outer face down with **no downward face flatter than 60 degrees**. The only
downward faces are short bridges (4.8 mm over each fin, 4.4 mm over each clip slot, under the 5 mm limit), each
standing on a 2.0 mm wall at both ends. **It prints with Bambu Studio's tree supports on:** Bambu puts one small
support under each of the 28 bridges, which you push out before assembly. **Nothing that carries load is thinner
than 2.0 mm.** Outside is an 82.0 mm cube with the same 54 marker tiles as the original folding cube; the tripod
thread is copied from the original model (left panel) and ends in a pointed roof instead of a flat ceiling.

**Supports ON.** Both projects ship with Bambu Studio's Support > Enable support ticked (default tree(auto) supports,
not "on build plate only"). Leave it on. Bambu puts one small tree support inside each of the 28 holes: the 24 fin
loops and the 4 clip-slot holders ("doors"), stopping 0.2 mm under each bridge. **Before assembly, push the 28
supports out with a small screwdriver or pick:** every hole is open at both ends, so each one pushes straight
through. Nothing else on the plate gets support; the tripod thread needs none because it ends in a pointed roof.
Plate layout: the left and right columns' panels are turned so an edge with no loops or doors faces the bed's sides,
so no support stands at the bed edge (the nearest support is 11.1 mm in, from the sliced G-code, commit b104606).

| Sliced on the Bambu X1C (Bambu Studio command line), supports on | Before (supports off) | Now (supports on) |
|---|---|---|
| Cube: model printing time / total time | 3 h 28 min 12 s / 3 h 35 min 28 s | 3 h 35 min 13 s / 3 h 42 min 29 s |
| Cube: filament (black + white) | 113.1 g | 115.1 g (11.8 + 103.3) |
| Coupon: model printing time / total time | 17 min 13 s / 24 min 29 s | 20 min 24 s / 27 min 40 s |
| Coupon: filament | 7.7 g | 9.3 g |
| Holes with support inside (cube) | 0 of 28 | **28 of 28** |
| Support in the tripod thread | none | none (pointed roof, no blocker) |

Two changes made the supports land where they should (James, 5 Dec 2026):
- **Doors 6 mm deep (were 3 mm).** With supports on, Bambu left the 4 clip-slot holders empty. The slot roof is
  4.4 mm wide; at 4 mm deep (17.6 mm2) it still got none, at 5 mm (22 mm2) it did, so Bambu skips roofs smaller than
  somewhere in between (probably its "remove small overhangs" setting, which is on; a guess). A test plate of the clip carrier with doors 3, 4, 5, 6
  and 8 mm deep (`research/door_depth_test.py`) got support in the slot from 5 mm; the cube uses 6 mm. Only
  `clip_holder_length` changed; the clip's stem is 3 mm longer to match.
- **Pointed roof over the tripod thread.** The thread used to end in a flat ceiling (z 10.0 mm), which Bambu filled
  with support. It now ends in a cone (base 3.5 mm radius at 10.0 mm, sides 60 degrees from flat, tip at 16.1 mm,
  2.0 mm of solid above); the boss grows from 14.0 to 18.1 mm tall with 45-degree sides. The thread itself (1.6 to
  10.0 mm, 8.4 mm usable) is unchanged.

![A clip-slot door before (3 mm, empty) and now (6 mm, support in the slot), from the sliced G-code](pictures/12_door_support_before_after.png)
![The whole plate from above: every support line in red](pictures/13_plate_supports.png)
![The tripod thread cut through its axis: flat ceiling before, pointed roof now](pictures/14_thread_roof_section.png)

1. Print `out/printed_joint_coupon.3mf` first (27 min 40 s, 9.3 g, supports on). Dimples on each piece = pair number.
   Push the 4 supports out of its holes (3 loops, 1 door) first: this also tests that they come out.
   - Pair 1 (1 dimple): a 60 mm piece of a clipped edge, exactly as on the cube (0.20 mm above the fin), and one clip.
     Push the clip's stem into the carrier's slot (long bar towards the edge), press the carrier onto the receiver's
     edge: the fin slides into the loop and the clip clicks behind the ridge. Pull the carrier straight off: the clip
     lets go. Repeat it a few times.
   - Pairs 2 and 3 (2 and 3 dimples): fin and loop only, with 0.40 and 0.60 mm between the fin's top and the loop
     bridge, in case the bridge sags onto the fin. The steps are whole 0.2 mm layers, because the bridge height snaps
     to a layer (0.30 mm would print exactly like 0.40 mm). If pair 1's fin jams in its loop but pair 2 or 3 slides
     freely, rebuild with that gap: `.venv/bin/python make_outputs.py '{"fin_bridge_gap": 0.40}'`.
2. Print `out/printed_cube_82mm.3mf` (Bambu X1C, PLA, two colours, outer faces down, supports on). The clips print
   lying flat in the front strip, so their layers run along the bending arms.

![Coupons as printed](pictures/9_coupon_plate.png)
**Which panel is which:** once the panels are off the plate, turn each one over and match its markers to the right half of
this picture (the left half is how they lie on the bed, seen from above).

![Print plate with every panel's real markers: left, on the bed seen from above; right, each panel turned over, as you hold it](pictures/6_print_plate.png)
![As printed: every joint feature rises straight up](pictures/6b_print_plate_3d.png)

## Stronger joints (5 Dec 2026)
Every connection is now bigger, so nothing should snap off: fins 3.0 mm thick (were 1.6) with a root gusset and two
per edge, loop posts 2.0 mm thick and 5.0 mm wide (were 1.2 x 4.0), loop bridges 3.0 mm deep (were 1.2), clip arms 2.0 mm thick and 15 mm long (were 1.2 x 12) with round
root fillets, ridges 1.6 mm tall (were 1.0). Section numbers from `checks.py` (`checks_strength_table.md`);
area = b x h, section modulus = b x h^2 / 6 (bending strength is proportional to it):

| Feature | Thickness before -> after (mm) | Root area before -> after (mm2) | ratio | Section modulus before -> after (mm3) | ratio |
|---|---|---|---|---|---|
| fin, at its root (with gusset) | 1.6 -> 3.0 | 6.4 -> 20.2 | 3.15x | 1.71 -> 12.10 | 7.09x |
| fin, just above the gusset | 1.6 -> 3.0 | 6.4 -> 13.2 | 2.06x | 1.71 -> 6.60 | 3.87x |
| fins per plain edge (8 edges: 1 fin -> 2), root | 1.6 -> 3.0 | 6.4 -> 40.3 | 6.30x | 1.71 -> 24.19 | 14.17x |
| fins per clipped edge (4 edges: 2 fins -> 2), root | 1.6 -> 3.0 | 12.8 -> 40.3 | 3.15x | 3.41 -> 24.19 | 7.09x |
| fins per clipped edge, above the gusset | 1.6 -> 3.0 | 12.8 -> 26.4 | 2.06x | 3.41 -> 13.20 | 3.87x |
| loop post (2 per loop), root | 1.2 -> 2.0 | 4.8 -> 14.6 | 3.03x | 0.96 -> 6.31 | 6.57x |
| loop bridge (beam over the fin, depth) | 1.2 -> 3.0 | 4.8 -> 15.0 | 3.12x | 0.96 -> 7.50 | 7.81x |
| clip arm (the bending part) | 1.2 -> 2.0 | 3.6 -> 8.0 | 2.22x | 0.72 -> 2.67 | 3.70x |
| clip stem | 3.0 -> 4.0 | 9.0 -> 16.0 | 1.78x | 4.50 -> 10.67 | 2.37x |
| ridge (per mm of length; height) | 1.0 -> 1.6 | 3.0 -> 5.2 | 1.73x | - | - |

| Other numbers | Before | After |
|---|---|---|
| Loop bridge span over a fin (limit 5 mm) | 4.4 mm | 4.8 mm |
| Clip-slot bridge span | 3.4 mm | 4.4 mm |
| Clip arm free length / peak strain while passing the ridge (limit 1 %) | 12 mm / 0.88 % | 15 mm / 0.93 % |
| Clip root fillet radius | none | 1.0 mm (half the arm) |
| Cube print time and filament (Bambu X1C, whole plate, supports off) | 3 h 7 min 47 s, 103.6 g | 3 h 35 min 28 s, 113.1 g |
| Fit coupon print time (supports off) | 19 min 1 s | 24 min 29 s |

With supports on (now), see Print below.

Every loop is now at least 3x the old one on its own (bridge 3.12x area, 7.81x modulus; post 3.03x, 6.57x); the bridge
got deeper (3.0 mm), not longer, so its span stays 4.8 mm. On the 8 plain edges there are also two loops instead of one.

## Why it changed from the T-key version
The T-key version's 45-degree key heads and slot ceilings sagged when printed. A strict check (`printability.py`,
run by `checks.py`) rejects it: 1088 mm2 of downward faces flatter than 60 degrees on the left panel alone,
slivers under 0.8 mm, and gaps of 0.00-0.15 mm. The new design passes the same check on every panel and on the clip.

| Sliced on the Bambu X1C (old: supports off; new: supports on) | Old T-key cube | New all-printed cube |
|---|---|---|
| Print time (whole plate) | 3 h 25 min | 3 h 42 min 29 s (panels and 6 clips) |
| Filament (black + white) | 113.5 g | 115.1 g (11.8 + 103.3) |
| Strict printability check (overhang flatter than 60 deg unless a bridge of 5 mm or less with solid under both ends, under 0.8 mm, gap under 0.20 mm) | FAIL on all 6 panels | **PASS on all 6 panels and the clip** |
| Bridge on the joint features (above the inner face; feature blocks / path length) | 37 / 7972 mm | 62 / 4110 mm (*) |
| Floating vertical shell on the joint features | 198 / 25242 mm | 112 / 5033 mm (**) |
| "Overhang wall" on the joint features | 66 / 4.8 mm | 112 / 486 mm (***) |

(*) The 28 short bridges themselves (z 6.6 and 12.2 mm), the solid top layers the slicer lays over its own sparse
infill (loop tops z 8.6, door tops z 13.2, boss top z 17.2 mm) and the point where the thread's roof closes (z 16.2 mm).
(**) Shell lines the slicer prints over its own sparse infill or on the root gussets' 45-degree slopes (z 3.2-3.8 mm),
inside the loop tops (z 8.4 mm), the doors (z 13.0 mm) and the thread boss and its roof (z 4-17 mm); the geometry has
no downward face there.
(***) The slicer labels the outline lines along each side of a bridge's first layer "overhang wall": all 112 sit at
exactly the bridge heights (z 6.6 mm on the 24 fin loops, z 12.2 mm on the 4 clip slots).
These slicer labels do **not** prove a bridge is sound: sliced side by side (`research/bridge_rule_test.3mf`), Bambu
labels a 3 mm cantilever ledge with the same "Bridge" and "Overhang wall" lines as a real 4.4 mm bridge. The proof is
the geometric check: every flat downward face must have solid (at least 0.8 mm) under two opposite ends and span 5 mm
or less. It fails the cantilever and passes all 28 bridges of the cube (span 4.8 or 4.4 mm, 2.0 mm under both ends).

The two pictures below count lines at every height (the outer mitre bevels and the sparse infill too); the table
above counts only the joint features, above the 3 mm inner face.

| Old joints in the slicer (red overhang, blue bridge, orange floating shell) | New joints |
|---|---|
| ![](pictures/10_slicer_joints_old.png) | ![](pictures/11_slicer_joints_new.png) |

## Files
| File | What it is |
|---|---|
| `out/printed_joint_coupon.3mf` | Bambu Studio project: 3 fit-test pairs and a clip, supports on (print first: 28 min, 9.3 g) |
| `out/printed_cube_82mm.3mf` | Bambu Studio project: six panels + 4 clips + 2 spare clips on one plate, two colours, supports on |
| `sliced/printed_joint_coupon/printed_joint_coupon.gcode.3mf` | The coupons sliced for a Bambu X1C |
| `sliced/printed_cube_82mm/printed_cube_82mm.gcode.3mf` | The cube sliced for a Bambu X1C (3 h 42 min 29 s, 115.1 g) |
| `out/one_part/*.3mf`, `out/one_part/times.md` | Each panel and one clip as its own Bambu Studio project, to reprint one part; their sliced times |
| `out/panel_*.stl`, `out/clip.stl` | Each part on its own, in print pose, for other slicers (one colour) |
| `original/folding_cube_82mm.3mf` | The original folding cube this is built from: the markers and the tripod thread are copied from it |
| `pictures/*.png`, `pictures/assembly/*.png` | The pictures in this README; `pictures/assembly/` is the step-by-step guide |
| `checks_output.txt`, `checks_strength_table.md` | Result of the 29 checks in `checks.py`, and the before/after section table |
| `research/bridge_rule_test.3mf` | Not for printing: a cantilever ledge, a 4.4 mm and a 6 mm bridge, to test the bridge rule and the slicer's labels |
| `research/door_depth_test.3mf` | Not for printing: the clip carrier with doors 3-8 mm deep, to find where Bambu starts supporting the slot |
| `research/supports_on_19edd39.*` | The previous cube (3 mm doors, flat thread ceiling) sliced with supports on: `checks.py` must fail it |

## Code
- `modular_cube.py`: parametric model (all sizes in `PARAMETERS`) and the one assembly path (`assembly_steps`).
- `checks.py`: 29 checks: printed parts only; closed solids; zero overlap; mitre gaps; outer box; no break-through;
  mobility, hinging and free play with and without clips; assembly path in order with the clip bend measured; clip
  strain; strict printability on all panels and the clip; the bridge rule on known answers (cantilever fails); every
  bridge's span and end support; nothing in a load path under 2.0 mm (known answers: 1.9 mm fails, 2.0 passes);
  strength before/after; the same check failing the old design; tiles; thread unchanged below its roof; no flat roof
  on a blind hole (the old flat ceiling fails); 3 coupon pairs; supports on with every hole supported and none in the
  thread (the previous cube fails); every hole open at both ends for push-out.
- `printability.py`: the strict printability check. `gcode_features.py`: counts overhang, bridge and floating shell
  per panel in sliced G-code and draws where they are. `support_accounting.py`: puts every support line of a sliced
  plate in a hole, the thread or a listed remainder (`research/support_account.py` prints it).
- `make_outputs.py`: 3MF and STL files. `reprint_one_part.py`: one project per part and the print-time comparison.
  `render.py`, `render_coupons.py`: pictures. `assembly_guide.py`: the step-by-step guide's pictures, drawn from the
  same assembly path `checks.py` checks. `coupons.py`: fit test.
- `old_design/`: the previous T-key model, kept so `checks.py` can show the new check rejects it.

## Credits and licence
This is a remix of a folding marker cube made with [AprilFold](https://github.com/muayad-chalabi/aprilfold) by the
aprilfold contributors, which builds on [aprilcube](https://github.com/younghyopark/aprilcube) by Younghyo Park. The
original cube, `original/folding_cube_82mm.3mf` (a Bambu Studio project made with AprilFold on 3 Dec 2026), gives this
one its marker layout, its two-colour print settings and its 1/4\"-20 tripod thread. Both projects are MIT licensed. If
you use the markers for pose detection in research, please cite aprilcube as its README asks.

This repository is MIT licensed too: see `LICENSE`, which keeps the aprilcube and AprilFold copyright notices.
