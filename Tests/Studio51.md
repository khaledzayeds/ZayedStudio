# Desktop 0.51 — workspace migration

Windows QtTest using the desktop runtime in an isolated E drive copy, with a 1366 × 745 client area. The geometry viewport measured 1070 × 486. These were automated checks with visual review of captures. No physical fabrication or full engine suite run.

| Test | Result | Coverage |
| --- | --- | --- |
| studio51_test | PASS | Five workspaces, 32 groups, matching All tools menu counts, icon presence, non-overlapping ribbon controls, placeholder click without document changes, three plane labels and view normals, Esc, Assembly navigation and language switch |
| manager50_test | PASS | Mouse sketch, cancel from tree, Extrude, Cut through all, expected volumes, camera and left manager |
| classic49_test | PASS | Existing group IDs, tree planes, command search, planned and active buttons |
| workspace_test | PASS | Cube, filtering, editing dimensions, Undo and Arabic pane position |
| linked48_test | PASS | Linked component movement |
| slot47_test | PASS | Face selection, slot alignment, 0.2 mm gaps, zero overlap |
| auto_sketch_test | PASS | Default multi-profile sketch, center selection, fractional input and Finish |

The initial run found a stylesheet quoting error. Review also found crowded ribbon buttons. Explicit widths and a layout regression assertion were added. Two earlier test runs clicked immediately after rebuilding controls. The final test waits for Qt to display them. Periodic diagnostic stack dumps appeared during the run. All seven tests then printed PASS END and the process exited.

The blank document inventory contains 150 command placements with callbacks and 235 reserved placements. Counts include repeated commands and partial implementations. They do not measure unique features or validate every callback. Some commands depend on the active document. Slicing is a reserved interface. Send to Assembly changes workspace in the same document. Send to Slicing has no data transfer yet.

Local captures are in E:/Codex2/Studio51-Review outside the repository.
