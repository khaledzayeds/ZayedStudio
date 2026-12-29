# Desktop 0.17 • Linked body patterns

## Engine

Run Tests/pattern_engine.py with the bundled CAD Python and project modules on PYTHONPATH. The first run stopped with NameError for math in the volume assertion. Moving that import into the measurement helper fixed the test. The complete rerun passed without manual geometry edits.

- PASS • A 30 × 16 × 8 mm pad rotated 90° and translated to XY (70, 13) has width 16. Its reflection across X = 0 gives two centers at ±70 mm.
- PASS • A 3 × 2 array of the mirrored pair gives 12 solids. Overlapping pitch is rejected. Editing the upstream move updates the grid bound. Reopening Linked-Grid.FCStd and changing the column count gives 16 solids.
- PASS • Negative 180° arc includes both endpoints. A full circular array cuts a Ø140 × 12 mm disk at radius 52 mm. Measured volumes agreed with π × (70² − count × holeRadius²) × 12 within 0.001 mm³.

| State | Holes | Diameter mm | Volume mm³ |
| --- | ---: | ---: | ---: |
| Initial | 8 | 10 | 177185.826 |
| Count and sketch edited | 12 | 12 | 168439.632 |
| Reopened Bolt-Circle.FCStd | 12 | 12 | 168439.632 |
| Count edited after reopen | 6 | 12 | 176582.640 |

## Desktop

Studio.pyw --test runs Tests/pattern_test.py in a separate window. Arabic UI, 1366 × 745. The harness supplies the initial sketch through the model API and drives the actual buttons and editor fields with Qt.

- PASS • Create Move, Mirror and Linear from Bodies. Check live preview, disabled Apply on overlap, corrected spacing and 12 solids. Grid-Preview.png shows this alternate layout.
- PASS • Open the disk, edit CircularBody, cancel, apply six holes and undo to twelve. Check the final solid volume and single visible result. Bolt-Circle.png shows the restored state.
- PASS • node build.cjs checked roadmap routes only. This does not test all desktop commands.

Scope covers regular part bodies and linked groups. No independent assembly mates, wood flat patterns or physical machining tests in this stage.
