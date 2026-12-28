# Zayed Studio

Private Windows project for parametric design and laser/CNC fabrication.

## Running locally

Use Start-Zayed-Studio.cmd from the project root. The current development build needs the FreeCAD 26.3 Windows x64 portable runtime unpacked under P1/cad/<distribution>/bin with its bundled Python, PySide6, VTK, Part and Sketcher modules. The runtime, user profiles and environment files are intentionally excluded. Create P1/profile locally if absent. Blender is optional and used only for the .blend export. Legacy-P28.cmd launches the previous workbench.

- [Desktop guide](Desktop.md)
- [Project roadmap](PROJECT.md)
- [Design notes](P1/DECISION.md)

## Development

Use the same Python runtime and environment as the launcher. Studio.pyw --test runs the current desktop test inside a separate window and writes Tests/desktop-test.log. Run node build.cjs for the roadmap checks. Test in a clean working copy when generating sample files. Sample geometry and prices are illustrative. Verify manufacturing files against the actual machine and material.
