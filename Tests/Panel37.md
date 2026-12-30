# Desktop 0.37 · In-place feature editing

[Joint preview](Panel37.png) · [Fillet preview](Fillet37.png) · [Existing project to try](Smart36.FCStd)

## What changed

One side panel with a green check, red cancel, Esc and an interactive model view for Smart Joinery, Fillet, Chamfer, Shell, Draft, sketch Extrude, sketch Cut and Wood Bend. The panel replaces the tree temporarily. Other commands including vector operations, mates and export retain their existing editors.

Click a dimension label on the model to type a new value. For Smart Joinery click a numbered marker to omit or restore a tab and its slot. Red marks an omitted position. The exploded switch reuses the current geometry. A new reference or parameter invalidates it. Saved exclusions are zero-based positions in the original pattern, retained while in range. The original 0.36 document gets the new property on edit.

## Validation on E drive

- FreeCAD 26.3 headless · 5/5 targeted checks passed in run_engines.py with smart_engine, edge_engine, shell_engine, bend_engine, face_engine. Includes removing the middle pair without redistribution and rejecting an empty set.
- Compatibility · panel_engine passed in a separate isolated run. Opened Smart36.FCStd without the new field, omitted the middle pair, measured 8580 and 17820 mm³, saved a copy, reopened, changed stock thickness from 3 to 4 mm, measured 11520 and 23680 mm³ and restored all slots.
- Qt and VTK via automated mouse input · face_test passed Loft cut, Extrude cancel and apply, side pocket, through cut and reopen. bend_test passed line placement, live angle and radius changes, invalid placement, fold, unfold and tree edit.
- smart_test exercises real viewport selection, the width label, skip/restore, exploded toggle and cache reuse, invalid width, fit, tree editing, export, reopening, linked resize, delete, undo and the Arabic command label. edge_test exercises Fillet and Chamfer picks and previews.
- The desktop harness periodically prints a stack at 100 seconds. Completion requires the final PASS markers and checking for callback exceptions. These are targeted automated tests, not physical fabrication. Shell and Draft were verified at kernel level only. Some labels may crowd together in dense patterns. Complex solid recalculation still runs on the UI thread.
