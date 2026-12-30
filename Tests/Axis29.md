# Desktop 0.29 · Concentric assembly

Final run on 2026-12-30 passed both engine tests (axis 24.59 s, planar 29.39 s) and both desktop tests in one session (axis then planar, normal exit). The crash did not recur in that run. Only these four targeted tests were run for acceptance.

[Open model](Axle29.FCStd) · [Desktop screenshot](Axle29.png)

FreeCAD 26.3 geometry runtime, Zayed Studio desktop on Windows. The fixtures use the model API to create the solids. QtTest operates the assembly controls in the running application. Export paths are supplied by the harness. This covers automated interaction only.

## Geometry checks

Run `Tests/run_engines.py axis_engine mate_engine` with the project runtime.

- **axis_engine** checks a wheel Ø80 × 8 mm, bore Ø14 and perpendicular Ø12 × 60 shaft. Changing the bore centre from X 50 to 55 moves the mounted instance. A change to Ø10 must roll back. Checks include the source position, axis reversal, negative offset, undo/redo, reopening, thickness changes and deletion.
- **mate_engine** checks planar chains, rotation, editing, undo, duplicate rejection, reopening, dependency removal and side mounting.

## Desktop checks

- **axis_test** chooses Concentric, checks the default walls, previews, applies, edits, reverses and moves the bore to X 54. The final offset is −5 mm and rotation is 30°. STEP is read back as two solids. The reopened document must show two meshes and retain reversal.
- **mate_test** mounts a post and cap on a foot, edits twist and changes post height from 75 to 90 mm. The cap must reach Z 103 mm before and after reopening. STEP must contain three solids.

## Issues found during testing

The first reversal assertion used a world axis on a local placement. The test now compares transformed local directions. The first combined desktop run ended in a Windows access violation at the deep shape copy during planar resize. Assigning a location directly on the document shape then failed with an immutable-object error. The implementation now extracts a separate location handle from a temporary compound. The original solid stays in place.

Coverage is limited to the selected pair for interference. No dynamic motion, whole-assembly clearance or manufacturing fit is certified.
