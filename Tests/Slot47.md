# 0.47 · Rigid rectangular slot mate

Windows, FreeCAD 26.3 engine, Qt/VTK. Automated validation, 2027-01-01.

- PASS 5/5 isolated engine tests (slot_engine, mate_engine, drive_engine, axis_engine, tilt_engine). Includes moving either body, changed opening position, undo/redo, invalid resize rollback, reopen, explicit side allowance and rejection of off-axis overlap.
- PASS slot47_test. Constructed two parametric bodies in code. Qt mouse events picked Pad Face6 and Pocket Face5, previewed 0.2 × 0.2 mm total gaps and zero overlap, blocked 0.3 mm minimum, accepted 0.1 mm, edited protrusion to 1 mm from the inspector. Repeated after correcting the preview marker. See Slot47.png.
- PASS mate_test. Existing face mates, three linked components, edit, resize, save/reopen and STEP.

## Local acceptance fixture

Four leg mates created by script against two supports, then reopened in Studio. No source art or customer files included. Explicit side limit 0.301 mm for this experiment only. Measured side projections 0.299994–0.300073 mm. The solver uses 0.001 mm geometric tolerance. The UI run exceeded the 100 s diagnostic timer but reached PASS END. Layout and DXF readback passed with 22 pieces, 85 CUT and 187 ENGRAVE at zero kerf.

**Full assembly clearance FAILED.** The complete check covered 231 pairs. From 29 to 33 overlaps (16.30999 to 16.42080 mm³ total). Centering shifted leg centers by less than 0.0004 mm. New pairs and volumes in mm³ were 10/11 (0.055805), 12/13 (0.025170), 17/4 (0.012044) and 19/20 (0.018585). These neighbors remain independently placed. Keep warnings visible and review the adjacent placements before cutting. No physical fit test or manual end-to-end assembly claimed.
