# Assembly 0.58 · Straight withdrawal review

From **Assembly → Review → More → Assembly sequence**, choose **Refine by shape**.
The inexpensive bounding-box plan still runs on opening. Refinement replaces the
displayed order only on completion. Stop leaves the prior order intact. Inspect
a question mark by hovering the row. The tooltip gives one possible obstacle
per world direction, among parts that remain at the stalled step. Use Save
order and save the project to preserve the chosen sequence. Reopened orders
are treated as manual, and editing the order invalidates the obstacle hints.

The planner compares projected surface triangles and height intervals along
six axes for the full withdrawal. Edge contact permits sliding. Conservative
triangle height ranges can reject viable paths on sloping faces. Tessellation
(0.025 mm requested) can miss fine curved interference. This is an estimate,
with no minimum insertion clearance, simultaneous group motion, or rotation.
The scan yields between checks. One complex mesh or pair can still take time.

| Prepared sample | Box unknown | Refined unknown | Static clashes |
|---|---:|---:|---:|
| House55 | 0 | 0 | 0 of 15 pairs |
| Hilal | 11 | 8 | 0 of 55 pairs |
| Manticore48 (local adjusted sample) | 20 | 16 | 0 of 231 pairs |

- Windows Qt desktop automation passed sequence57_test and assembly_tools_test,
  including cancellation, sustained playback, pause, scene restoration and
  saved order reopening. The 100 s diagnostic stack occurred during Hilal
  static interference checks. Both tests subsequently reached PASS END.
- Targeted run passed sweep58_engine, assembly57_engine, cross57_engine and
  mates57_engine. Covered a sliding peg, blocked lateral directions, 0.01 mm
  shim, jam and obstacle references. Full regression suite not rerun.
- Pending acceptance from blank projects: multi-storey house with gabled roof
  and stairs, faceted lantern with angled connections, and a multi-building
  scene with independent subassemblies. No physical manufacturing test.

## Gable study from a blank part

- gable58_test and sketch53_test passed. First unassisted pixel placement
  produced 100.1 × 80.2 mm. With Snap on, hold Shift in Line to snap each
  coordinate to 1 mm in the sketch plane. Alt bypasses snapping. This does
  not add dimensional constraints. The diagnostic timer printed a stack
  during drawing, then both tests reached PASS END.
- Use Line to close (0,0), (100,0), (100,50), (50,80), (0,50) back at
  the origin. Stay in the same sketch. For each x in 20, 40, 60, 80 draw
  (x−5,10), (x+5,10), (x+5,30), (x,35), (x−5,30) and close. Finish
  and Extrude 3 mm. Qt simulated the pointer and entered the depth in
  the panel. One solid, 27 faces, 100 × 80 × 3 mm, 16,800 mm³.
  Dimensions are examples, not measurements from the reference image.
