# Desktop 0.24 · Face artwork

The full engine runner passed 21/21. The expanded artwork_engine check passed separately after the preview cache and side-face tests were added.

Automated on Windows with FreeCAD 26.3. Test vectors were generated for validation. No customer CorelDRAW file, CorelDRAW export session or physical laser test was used.

- artwork_engine compared a 30 × 20 mm transformed SVG with DXF geometry, applied both to a 200 × 100 × 6 panel, checked the resulting volume and measured the output DXF coordinates and layers. The initial SVG run missed the volume tolerance due to rounding millimetres to inches. Explicit conversion to exact CSS pixel units fixed it. Reopen and resize succeeded after deleting the external fixture. Undo, feature removal, a vertical side face, off-face placement, through engraving and open cuts were checked.
- artwork_test drove a face pick and both imports with QtTest. File chooser results were injected. Preview and Apply passed for both formats. Editing from the inspector and undoing the edit and the operation passed. The initial DXF library load was slow. The final run used background parsing and reused a matching 3D preview.
- [Editable plate](Star24.FCStd), [source](Star24.svg), [DXF](Star24.dxf), [path assignments](Artwork24.png), [3D preview](Artwork-preview24.png), [finished model](Star24.png). Plate 180 × 110 × 6 mm. Design 100 × 50 mm at (8, 5) mm and 8°. Engraving width 1.2 mm, depth 0.6 mm. Result volume 109265.408 mm³.

Export is nominal face geometry and engraving centerlines. Verify CAM mapping and material settings separately. Curves are approximated as polylines. See Desktop.md for supported artwork and setup.
