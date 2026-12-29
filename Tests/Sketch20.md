# Desktop 0.20 · Sketch checks

Windows, FreeCAD 26.3 Python runtime, standalone Qt window. These are automated checks. Human acceptance and physical cutting remain open.

## New checks passed

- sketch20_engine.py verified five snap target types, closed fully constrained fillets and 45° chamfers edited from 5 to 10 mm, extension to a line, parallel and point-to-line gaps, perpendicular, lock/unlock and symmetry. A converted face on a 200 × 100 × 10 mm pad supported another 10 mm pad. After saving Projected.FCStd, closing, reopening and changing the source width to 250 mm, volume changed from 400000 to 500000 mm³.
- sketch20_test.py used QtTest pointer and keyboard events for a 200 × 100 rectangle and two Ø8.5 circles in one sketch, Ctrl selection, Delete, Undo, window selection and an 80 mm line at 30°. See [selection](Sketch20.png).
- sketch20_tools_test.py exercised both corner menu actions at 6 mm, converted all five edges of a chamfered face, extruded the projection and set a 31 mm parallel gap with Ctrl and Smart Dimension. Some setup geometry and extrusion calls in this test use the application API.

## Regression checks

- auto_sketch_test, foundation_test, foundation_menu_test and plane_test passed. The default sketch stayed open through successive profiles. Deletion, dependent features, undo, construction and plane checks passed.
- The foundation sequence returned 197989.38, 198492.04, 298492.04 and 330492.04 mm³. At 250 mm width it returned 280492.04, after shelf removal 248492.04, after undo and after reopening 280492.04 mm³. See [sketch](Foundation-Sketch.png), [pad](Foundation-Pad.png) and [shelf](Foundation-Shelf.png).
- pattern_test, part_test, handles_test, chain_test, face_test, tools_test, edge_test and desktop_test passed in an isolated test directory.
- multi_engine.py passed once including three bends, oblique placement, partial and full unfolding, reopen and thickness edit. The earlier intermittent "Bend no longer fits" did not reproduce in this run. Its cause remains unconfirmed.

## Limitations and corrections

The initial corner implementation lost controlling dimensions. The revised corner operation preserves the tested rectangle dimensions. Projection initially failed the internal geometry count guard. The guard now checks actual wires, including defining external edges. No manual model repair was used in the passing tests.

Snap candidates are positioning aids. The tests do not establish persistent geometric constraints for every snap, arbitrary topology changes after projection or performance on large imported drawings.

Run the engine script under the CAD Python environment configured in Start-Zayed-Studio.cmd. The two UI modules expose run(w) for an initialized, visible test Studio window with Tests on sys.path. Use a dedicated test session because the UI tests create and replace documents. Check for PASS END and absence of tracebacks for each module.
