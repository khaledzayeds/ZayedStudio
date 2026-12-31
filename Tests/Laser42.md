# Nested laser output | 0.42.1

Choose a flat plate and apply one Artwork feature. Assign **Cut** to closed holes, **Engrave** to score lines and **Skip** to unused strokes. In Export → Prepare for laser, enter stock thickness and sheet dimensions, then Arrange. Blue paths represent engraving. Check counts before exporting.

- DXF uses millimetres. Nested jobs with marks contain machining entities on ENGRAVE and CUT. Open scores stay open. Closed marks stay closed. SVG uses groups and blue polylines for engraving. Set cut and engraving operations in the machine software.
- The original Face DXF still uses CUT_INNER, CUT_OUTER and ENGRAVE. Before this change single-face DXF worked on the SVG and DXF sample, while nesting rejected the same decorated solid as a non-through cut.
- The layout recovers through cuts in the decorated face's coordinate system, and keeps the original engraving centerlines. Only cut contours receive kerf compensation. Use zero if compensating elsewhere.
- One Artwork on a single flat solid per decorated part. Separate score objects, mixed unclassified import paths, stacked artwork, arbitrary pockets and automatic attachment to assembly instances remain outside this test. Full Manticore acceptance and physical fit remain open.

## Review checks

A Qt mouse-event test on the supplied lantern drawing traced the rectangular base boundary at an illustrative scale, extruded 141 × 67 × 3 mm, saved, reopened and edited picture settings. Slots were not traced. The dimensions and badges compete with reference strokes at full-page zoom. Crop or zoom to the intended part and enter exact dimensions before manufacturing.

SmartJoint rejected a 3 → 4 mm floor when the top moved up and the rib stayed fixed. The transaction rolled back. With a fixed top and the extra millimetre underneath, slot and tab volumes updated to 23,640 and 8,760 mm³. Automatic reseating still needs work.

## Validation

- Passed the existing artwork, flat, panel import and smart joint engine tests. The initial engraving test missed the vector dependency bootstrap. After correction the default engrave_engine passed with reopen, wrong-thickness rejection, 0 and 0.2 mm kerf, both orientations, DXF audit, coordinates and SVG group checks.
- The default engine fixture models three open lines, one closed engraving, one skipped row and one cutout. It adds 184 parallel centerlines to the extracted layout before packing, giving 187 open scores plus one closed engraving. This isolates output behavior from the cost of preview booleans. STUDIO_DENSE_PREVIEW=1 requests the separate full solid stress test.
- The full single-plate stress run passed in 473.19 s including creation of 187 independent open engraving grooves, a subsequent edit, persistence and export checks. This was run separately before adding the batch fixture. Solid preview performance remains a concern.
- The expanded test passed in 50.95 s after fixing its post-reopen selection to use the saved object name. The batch uses 11 copies each of two extracted 3 mm samples with eight and nine marks. Reading back the packed DXF confirmed 22 closed cuts and 187 open marks. These samples do not reproduce the Manticore shapes.
- The [Qt test](Laser42.png) created a 3 mm plate with 19 real engraving strokes and tested the two export buttons with 0.2 mm kerf. One closed CUT and 19 ENGRAVE paths were read back. Fixed a missing fixture filename and waited for ribbon layout before pressing the button. No manual Windows input was available.
