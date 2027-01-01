# Zayed Studio 0.48 · Connected assembly validation

Windows, FreeCAD 26.3, Qt/VTK, 2027-01-01. Automated runs on E. No third-party designs included.

## Regression coverage

- PASS rigid48_engine. A rigid follower with a face-mated child was translated and rotated 90° from a child selection. Undo, redo, save, reopen, reset, duplicate and cycle rejection passed. The first test draft lost the Path import during CAD initialization. Its cache invalidation fixture also assigned identity to an already identity placement. Both tests were corrected and rerun.
- PASS rigid48_engine, review_engine. Six unchanged pairs required no repeated overlap operations. Moving one of four solids recomputed three pairs and matched a fresh scan. Tested disjoint clipped spans, boxes, touching and inclined stock.
- PASS drive_engine including a rigid follower, motion_engine, mate_engine, slot_engine, linked_engine. Targeted tests only.
- PASS linked48_test and slot47_test. Qt clicks selected a leader and follower on editable test bodies, rotated the group and verified the resulting position. Existing slot preview and editing passed.

## Local Manticore fixture

The 0.47 test copy had 33 positive overlaps. The new copy was prepared by script. Geometry changed. The two radial plates had eight receivers each relieved to 3.04 mm. The four leg openings became 6.64 × 3.02 mm to clear lateral protrusions. Local shoulder and crossing reliefs used 0.01 mm offsets. All 22 profiles stayed connected with the same hole counts. The four slot mates now use zero side allowance. Seventeen rigid links hold the other components around part 7. Fixed layout, no insertion simulation or physical test. Clearance removes press retention at some joints. Test fit and retention on actual stock before production.

Before adding the span rejection optimization the full engine check found no remaining volume above 0.000001 mm³. The first UI measurement script incorrectly asked for a compound centroid. Rerunning against each single solid verified 25 mm translation on all 22. Two scans of 231 pairs found zero clashes. DXF readback counted 85 CUT and 187 ENGRAVE at zero kerf compensation. The 100 s diagnostic watchdog printed stacks during some runs. Completion was verified separately.

## Final local run

- PASS motion_test. Viewport drag, shift drag, two joints and reopen.
- PASS Manticore48.FCStd. All 22 displayed meshes matched the six solid bounds to 0.001 mm after reopen. All 22 solid centers translated by 25 mm after Apply. Both scans reported 231 pairs and zero clashes. Flat layout and DXF readback still passed.
- Local UI timings from a single run with the app initialized. File load 10.41 s. Five preview updates 160, 179, 162, 236 and 155 ms (mean 178 ms versus 239 ms before switching linked panels to profile meshes). Full scan 7.471 s, unchanged repeat 0.055 s. These are observations on this workstation, not guaranteed frame rates. Free placement does not continuously solve collisions.
