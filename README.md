# Modular 82 mm marker cube

Six separate rigid panels that slide together with 45-degree T-keys along the inside edges. No hinges, clips, magnets or screws.
Outside is an 82.0 mm cube with mitred edges, carrying the same 54 marker tiles as the original folding cube.
The 1/4"-20 tripod thread is copied unchanged from the original model.

## Print
1. Print `out/fit_joint_coupons.3mf` first (about 22 min, 6 g). Each key/slot pair has 1-4 dimples = clearance 0.10 / 0.15 / 0.20 / 0.25 mm per side.
   Slide each pair together. Pick the tightest pair that slides by hand without wobble.
2. If it is not 0.15 mm, rebuild: `.venv/bin/python make_outputs.py '{"clearance": 0.20}'`.
3. Print `out/modular_cube_82mm.3mf` (Bambu X1C, PLA, two colours, outer faces down, no supports).

## Assemble (left panel = tripod thread)
1. Lay left and right panels facing each other.
2. Bottom: slide in from the front along the left and right rails until it stops.
3. Back: slide down from above between left and right until it lands on the bottom.
4. Top: slide in from the front until it lands on the back.
5. Front (the key): hold it 8 mm high, push it straight in (its 3 key segments drop through gaps), then slide it down 8 mm. It wedges tight in the last 3 mm.
Take apart in reverse. To lift the front, put a coin in the notch at its bottom edge.

## Code
- `modular_cube.py`: parametric model (all sizes in `PARAMETERS`).
- `checks.py`: 20 geometry checks (overlaps, gaps, assembly sweep, mobility, overhangs, tiles, thread).
- `make_outputs.py`: 3MF files. `render.py`: pictures. `coupons.py`: fit test.
