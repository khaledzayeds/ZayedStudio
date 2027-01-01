# Desktop 0.54 · linked assembly handoff

Windows QtTest, 1366 × 745, bundled CAD runtime, isolated working copy. Targeted runs, not a full regression.

- PASS send54_test. Source profiles, extrusions and circular pocket created by the test fixture. Qt controls exercised cancel, selection, two-body rigid send and movement, undo, separate send, five placements and preview. Six visible solids, expected bounds within 0.00001 mm, all 15 pairs below 0.00001 mm³ overlap and each wall within 0.000001 mm of floor and roof. Checked again after reopening. Changing base width to 125 updated its component volume to 33750 mm³.
- PASS sketch52_test. Moved sketch and pocket alignment, resize and reopen, linked copy, undo and redo.
- PASS sketch53_test. Relation actions, labels and alignment.
- PASS workspace_test. Cube, dimension editing, undo, English and Arabic panels.

The 100-second diagnostic watchdog dumped stacks during the combined runs. Each test reached PASS END. HouseStart54.FCStd and House54.FCStd are local training artifacts. Numeric placement does not constrain neighboring parts. No external file synchronization, laser output or physical fit tested.
