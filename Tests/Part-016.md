# Desktop 0.16 · Part modeling

- PASS shell_engine.py. An open 120 × 80 × 40 box with 3 mm internal walls measured 71868 mm³. Edited to 4 mm, saved, reopened and checked volume. Tested a 6° side draft with bottom reference and reversed it. Shelled the draft, increased extrusion height to 50 mm, saved, reopened and checked validity and height.
- PASS body_engine.py. A 100 × 70 base and Ø36 cylinder in two separate bodies. Verified analytic union, subtraction and intersection volumes at 20 mm extrusion, resized to 25 mm and reopened each saved file. Changed height to 15 mm after reopening and rechecked volumes. Saved examples remain at 25 mm.
- PASS part_test.py using Studio.pyw --test. Selected draft and shell faces via Qt mouse events, checked preview and applied both. Drew a circle with mouse drag in a new second body, checked ownership, tested all three boolean buttons and undo after union and intersection. Inspected screenshots of preview, subtraction and reopened draft with shell.
- PASS edge_engine.py and wood_engine.py using temporary outputs. PASS node build.cjs roadmap logic only.
- Scope limited to ordinary extrusion bodies. These tests do not establish robustness for arbitrary topology changes, imported geometry, wood assemblies or every possible wall thickness.
