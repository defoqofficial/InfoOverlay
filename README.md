# Mesh Toolkit (Blender 5.1 Extension Add-on)

A modern, modular template project for Blender 5.1+ extensions. This project demonstrates best practices in building Blender add-ons using the Extensions platform (introduced in 4.2), featuring code separation (UI, Operators, Properties, Preferences), automated testing, and rich VS Code integrations.

## Repository Structure

*   `blender_manifest.toml`: Metadata and platform configurations targeting Blender 5.1.
*   `__init__.py`: Add-on entry point, managing module registration and developer-friendly hot-reload.
*   `properties/`: Property groups for scene or object states.
*   `operators/`: Operator classes (actions) with undo support.
*   `ui/`: Sidebar Panels (N-panel) and viewport UI elements.
*   `preferences/`: Add-on configuration settings panel in Blender Preferences.
*   `tests/`: Automated unit and integration test suite.
*   `.vscode/`: Workspace configuration for editing, debugging, and building.

---

## Getting Started

### 1. VS Code Configuration
The project is configured for VS Code out-of-the-box:
1. Open this folder in VS Code.
2. Select the Python interpreter bundled with Blender 5.1:
   * Location: `C:\Program Files\Blender Foundation\Blender 5.1\5.1\python\bin\python.exe`
   * This ensures your IDE matches the exact Python version (**Python 3.13.9**) used by Blender.

### 2. Autocomplete Stubs
To get full autocomplete support for `bpy` and `bmesh`:
```bash
pip install fake-bpy-module
```

---

## Build and Validate Tasks

This repository includes pre-configured VS Code tasks (found under **Terminal** -> **Run Task...**):

*   **Validate Extension Manifest**: Runs Blender 5.1 manifest validation:
    ```bash
    "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" --factory-startup --command extension validate .
    ```
*   **Build Extension Zip**: Packages the add-on into a deployable `.zip` archive matching the name format `{id}-{version}.zip` (e.g., `mesh_toolkit-1.0.0.zip`):
    ```bash
    "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" --factory-startup --command extension build --output-dir .
    ```

---

## Interactive Debugging

To debug the add-on live inside Blender:
1. Ensure the Python package `debugpy` is installed in your Blender Python environment:
   ```bash
   & "C:\Program Files\Blender Foundation\Blender 5.1\5.1\python\bin\python.exe" -m pip install debugpy
   ```
2. Set up the debugger listener inside the add-on preferences or add a helper operator:
   ```python
   import debugpy
   debugpy.listen(5678)
   debugpy.wait_for_client()  # Optional: pauses execution until attached
   ```
3. In VS Code, go to the Run & Debug view and select **"Blender: Attach to Debugger"**.
4. Set breakpoints in your code, execute operations in Blender, and debug interactively.

---

## Running Tests

### Headless Integration Test
Run a headless validation test verifying that all modules, classes, and settings properties register/unregister correctly in Blender 5.1:
```bash
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" --factory-startup --background --python tests/run_headless.py
```
This is also available as a VS Code Task under **Run Test Task...** -> **Run Blender (Headless Test)**.

### Local Python Unit Tests
To run structure tests with `pytest`:
```bash
pytest tests/
```
