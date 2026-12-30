# Native Assembly feasibility · 0.30

## Results · 2026-12-30

- Engine runner passed 3/3 (axis_engine 21.53 s, joint_engine 35.55 s, mate_engine 25.99 s including process startup). All nine poses and three native document reloads passed.
- Automated Qt session passed joint_test, axis_test and mate_test in order. The harness reported a 100 s startup diagnostic before opening the window and then completed normally. No manual usability or performance acceptance was performed.
- [Wheel preview](Motion30.png) shows the native cylindrical joint at 45° and 8 mm. The harness also checked the selected Axle29 mate, hinge and drawer and verified that closing left the original placement, document set, active document and dirty flag unchanged. Existing STEP checks passed. Previewing a selected planar mate was not exercised in this run.
- Earlier test issues included a Path name lost during FreeCAD initialization (imported after initialization now) and an incorrect assumption that the GUI library would be absent. The latter requirement failed. The verified result is an inactive GUI with the library loaded.

## Decision

Use the bundled FreeCAD 26.3 Assembly solver for experimental two-part motion in Zayed Studio. Retain the current parametric mates for editing and persistence. The preview gives the solver a temporary grounded solid, a moving solid, a native joint and explicit local connector frames. The face references inside this disposable document identify the two participants. The frames are detached from those placeholder faces. For existing Zayed mates the frame comes from the actual fixed face. No document migration is required.

The solver is loaded on demand. Assembly's JointObject imports Preferences, which imports FreeCADGui.pyd. Keep that library in the runtime. The acceptance condition is that the FreeCAD GUI remains inactive (GuiUp zero, getMainWindow unavailable). A build without the GUI library has not been validated.

## Measurements

Run `Tests/run_engines.py joint_engine axis_engine mate_engine` with the project runtime. For each native trial, seed a 2 mm sideways error plus the values below and check the solved connector transform to 1e-5. Check that the anchor stays fixed and the moving shape remains one valid solid.

| Trial | Requested (degrees, mm) | Expected solved (degrees, mm) |
| --- | --- | --- |
| Wheel on pin · Cylindrical | (0,0), (35,10), (−20,6) | (0,0), (35,10), (−20,6) |
| Hinge · Revolute | same | (0,0), (35,0), (−20,0) |
| Drawer · Slider along X | same | (0,0), (0,10), (0,6) |

Each trial also saves and reopens a native document in an isolated test folder and resolves from a 3 mm lateral error. This tests native solver persistence separately from the temporary desktop preview.

## Next engineering gate

Validate stable references after topology edits, multi-joint chains, conflicting constraints, motion limits and undo before making native joints permanent in the feature tree. No load, friction or collision simulation is implied.
