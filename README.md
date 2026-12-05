# Modular 82 mm marker cube

Six separate rigid panels that slide together with 45-degree T-keys along the inside edges. No hinges, clips, magnets or screws.
Outside is an 82.0 mm cube with mitred edges, carrying the same 54 marker tiles as the original folding cube.
The 1/4"-20 tripod thread is copied unchanged from the original model.

![Assembled cube, each panel tinted a different colour](pictures/1_assembled.png)

## Files
| File | What it is |
|---|---|
| `out/modular_cube_82mm.3mf` | Bambu Studio project: all six panels on one plate, two colours |
| `out/fit_joint_coupons.3mf` | Bambu Studio project: small fit-test pieces (print these first) |
| `sliced/modular_cube_82mm/modular_cube_82mm.gcode.3mf` | The cube already sliced for a Bambu X1C (3 h 24 min, 113.5 g) |
| `sliced/fit_joint_coupons/fit_joint_coupons.gcode.3mf` | The coupons already sliced for a Bambu X1C (36 min, 13.1 g) |
| `out/panel_*.stl` | Each panel on its own, outer face down, for other slicers (one colour) |
| `pictures/*.png` | The pictures in this README |
| `checks_output.txt` | Result of the 21 geometry checks in `checks.py` |

## Print
1. Print `out/fit_joint_coupons.3mf` first (about 36 min, 13 g).
   - Four short pairs (12 mm long): 1-4 dimples = sliding clearance 0.10 / 0.15 / 0.20 / 0.25 mm per side. Pick the tightest pair that slides by hand without wobble.
   - Three longer pairs (22 mm long): the front-key lock. Push in, slide 8 mm down until it stops. 1-3 dimples = wedge press 0.04 / 0.08 / 0.12 mm. Pick the one that holds firmly and still pushes back up with a coin.
2. If the picks are not 0.15 and 0.08, rebuild: `.venv/bin/python make_outputs.py '{"clearance": 0.20, "key_wedge_interference": 0.12}'`.
3. Print `out/modular_cube_82mm.3mf` (Bambu X1C, PLA, two colours, outer faces down, no supports).

![Print plate: six panels, outer faces down, front strip left free for the wipe tower](pictures/6_print_plate.png)

## Assemble (left panel = tripod thread)
![Exploded view in assembly order: 1 bottom (purple), 2 back (green), 3 top (yellow), 4 front key (red)](pictures/2_exploded.png)

1. Lay left and right panels facing each other.
2. Bottom: slide in from the front along the left and right rails until it stops.
3. Back: slide down from above between left and right until it lands on the bottom.
4. Top: slide in from the front until it lands on the back.
5. Front (the key): hold it 8 mm high, push it straight in (its 3 key segments drop through gaps), then slide it down 8 mm. It wedges tight in the last 3 mm.

Take apart in reverse. To lift the front, put a coin in the notch at its bottom edge.

![Inside with front and top removed: the rails and T-keys along the edges, and the thread boss on the left panel](pictures/3_inside_rails.png)

The front panel owns the 3 mm strip along the top-front edge, so the top panel can slide in past it:

![Top-front corner: the front panel (red) runs over the top panel's front edge](pictures/5_top_front_corner.png)

The left panel carries the tripod thread, seen here from below and behind:

![Assembled cube seen from below and behind](pictures/1b_assembled_back.png)

## How the joint locks
Every edge is a T-shaped key on one panel sliding in a matching slot on the next, cut along the 45-degree mitre. All joint faces are at 45 degrees, so every panel prints face down without supports. The gap is 0.15 mm per side.

![Cross-section at 36 mm height: each colour is a separate panel; close-ups of a sliding T-key and of a front-key segment under its lip](pictures/4_joint_section.png)

## Code
- `modular_cube.py`: parametric model (all sizes in `PARAMETERS`).
- `checks.py`: 21 geometry checks (overlaps, gaps, assembly sweep, mobility, overhangs, tiles, thread, fit coupons).
- `make_outputs.py`: 3MF and STL files. `render.py`: pictures. `coupons.py`: fit test.
