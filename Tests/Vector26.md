# Vector Sketch · desktop 0.26

Tests used the installed FreeCAD 26.3 Python, PySide6 and VTK on Windows. The real SVG, generated projects and screenshots are local. The optional fixture is supplied via ZAYED_TEST_SVG. The repository includes a repeatable synthetic engine test and a UI test that defaults to Star24.svg.

## Butterfly acceptance

QtTest ran the maximized application in an isolated copy. The OS picker returned the supplied path via a test stub. The test used mouse events on the real buttons, canvas and face, and set numeric inputs directly. Point editing was exercised by selecting the largest outline in the harness, dragging a point and undoing it. The 200 × 200 × 6 mm blank was created programmatically. No cutter was run.

- 61 source paths, 60 valid closed contours. Excluded one degenerate backtracking line. Even-odd fill includes disconnected islands. The editor keeps the SVG cubic handles. The solid uses sampled segments.
- PASS. New part, import, Outline and All, drag, point edit/undo, resize to 149.2224 × 150 mm, Finish Sketch, Extrude 3 mm. 12 solids, 22466.8182 mm³. Saved and reopened with its vector profile.
- PASS. Select board top face, import, fit, drag, resize, Finish Sketch, Cut through all. 51 solids including loose islands, 195066.3636 mm³. Verified stock location, saved and reopened. Both volumes checked against the planar area and known depths.
- Timing samples on this machine. The earlier parser took 26.02 seconds from cold, compared with 4.71 seconds after changing Bézier evaluation. A warm read with handles took 2.51 seconds. In the final GUI run the editor appeared in 3.97 and 3.63 seconds. Full-detail Extrude took 27.03 seconds, Cut took 39.80 seconds including display. The CAD step is synchronous and can still pause on complex designs. Periodic 100-second stack reports from the diagnostic harness did not terminate the runs.

## Regression checks

- PASS vector_engine. SVG and DXF profiles, holes and nested island, Front placement, rotated outline, depth and linked profile edits, save and reopen, invalid placement rollback, through and blind cuts, delete and undo. The initial Front check found a placement reset. Applying the support transform to the wire points fixed it. The rerun checked the face plane and board centre too.
- PASS artwork_engine, foundation_engine and the Qt artwork_test. Existing artwork SVG and DXF preview, application, editing and undo worked. This was a targeted regression run.
- An early standalone benchmark failed during module loading when importing Part before FreeCAD. It was rerun with FreeCAD initialized first. No runtime or source changes to FreeCAD.
