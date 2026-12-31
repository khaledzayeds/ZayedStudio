# 0.42.2 | Mixed panel drawings

1. Start a new part. In Assembly → Panels from drawing select an SVG or DXF. Check the count, selected panel, blue strokes and thickness. Cancel if a broken outline appears as a score.
2. Position each panel with the plane, XYZ and rotation controls. Apply. Placement edits and extrusion depth changes use the same local score coordinates. These strokes are visual guides and laser operations. They do not remove solid volume.
3. Save and reopen. In Export → Prepare for laser set matching stock, sheet dimensions and kerf, then Arrange. Inspect CUT and ENGRAVE counts before exporting. Do not send this output to a machine without verifying scale, stock and machine settings.

## Import rules

- Closed contours define cuts and holes by nesting. Explicit ENGRAVE or SCORE paths may be closed. Unlabelled open paths are treated as scores. An open CUT path is rejected. Check that intended open slits are not mistaken for engraving.
- A stroke must fit on exactly one piece. Up to 0.05 mm is allowed when matching flattened curves at an edge. Original score coordinates are retained. An unmatched or ambiguous stroke blocks the import.
- For native vector panels the layout uses the stored polygon after checking thickness and solid volume. Kerf applies to cuts. Offsets that change the hole count are rejected.
- The scope is direct panel extrusions. Score transfer through downstream booleans, mates, bent solids or other derived objects remains unverified. The separate Artwork depth preview is unchanged.
- The automated mixed_engine covers open and closed scores, SVG and DXF round trips, repositioning, save/reopen, kerf, and rejection of wrong thickness, open cuts and out-of-bounds scores.

## Local acceptance

- Both original 3 mm drawing formats yielded 22 panels, 63 holes and 187 scores. Before preserving open strokes, merging adjoining DXF splines reduced the score count to 185. The corrected DXF import retained all 187.
- The Qt test imported the original SVG via the panel dialog, numbered the parts using the local guide, applied 3 mm depth, saved and reopened 22 valid single solids. The isolated UI harness needed its optional library path corrected. The watchdog reported slow import and validation, then the test completed. The layout and file checks used the engine after reopening.
- Extracting the 22 profiles took about 9.5–12.8 s in the measured runs. This excludes construction, saving, reopening, validity checks, packing and writing. Output used a 600 × 400 mm sheet, 3 mm gap and zero kerf. Both nested DXFs were read back with 85 closed CUT loops and 187 open ENGRAVE strokes. No third-party drawing, sample output or screenshot is included in Git.
