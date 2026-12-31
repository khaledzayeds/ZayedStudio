# 0.43 | Free placement and manufacturing references

## Try the assembly tools

1. Open a part with at least two separate solids. In Assembly → Fix, click the reference component and Apply. Look for (f) in the tree. Use Fix again to float it.
2. Choose Move and click a different component. Drag an axis arrow. Hold Shift for whole millimetres. Edit XYZ translations on the model or in the pane. Rotate about the bounding-box center with the three sliders or numeric angle fields. Apply adds a linked Move feature. Double-click that feature to revise a free placement. Cancel leaves the geometry unchanged.
3. Select Mate faces or Concentric. Choose the fixed reference first and the moving face second. Use the existing mate controls for offset and twist. Edit the mate in the tree after attachment. Free placement is for positioning before mating. It does not solve contact or check collisions.
4. Prepare for laser uses the panel's manufacturing frame. Translations and rotations do not mirror the laser paths. Imported score lines move with the mesh. An Artwork engraving remains a modeled recess in 3D.

## Regression checks

- Reproduced the original SlotResult rejection before the patch. The order_engine test compares coordinates from independently re-read nested DXFs in both orders, including the artwork hole and the score from (17,42) to (27,48) mm. It changes three 10 mm tabs to two 12 mm tabs and repeats after file reopen. Passed.
- Passed motion_engine for grounding, rejecting a fixed moving side, three-axis placement, undo/redo, mating, reopening, editing the mate, score-on-face distance and identical flat coordinates. Existing smart_engine, axis_engine and mate_engine passed.
- Automated desktop checks passed for [component dragging](Move43.png), cancel, mate and [reopen](Move43.FCStd). The original motion_test waited for a separate dialog after the tool had moved into the viewport. The isolated test session was stopped. The updated test passed drag, Shift-drag, dual drive and reopen. The three-component mate_test passed resize, edit, reopen and STEP.
- order_laser_test exercised both DXF and Prepare for laser. The former enters layout when visible joints consume artwork to avoid exporting the stale pre-joint face. Readback of the [synthetic sheet](Order43.dxf) confirmed six closed cut paths and one open engraving on two parts. [Preview](Order43.png).
- Scope is single solids, one Artwork on a plate and the tested through joint. Unsupported pockets still fail. Moving a floor's contact plane after joining, automatic reseating, arbitrary multiple mates per part, full assembly interference and physical fit are separate work. No machine was run.
