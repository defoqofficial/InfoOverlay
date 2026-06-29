import sys
import os
import importlib.util
import bpy

# Get workspace directory
workspace_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
module_name = os.path.basename(workspace_dir)

# Add parent directory to sys.path so nested relative imports work
parent_dir = os.path.dirname(workspace_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

def run_tests():
    print(f"=== Starting Headless Add-on Tests (Blender {bpy.app.version_string}) ===")
    print(f"Workspace path: {workspace_dir}")
    print(f"Loading module: {module_name}")

    try:
        # Load the add-on module dynamically to support directory names with hyphens
        spec = importlib.util.spec_from_file_location(
            module_name, 
            os.path.join(workspace_dir, "__init__.py")
        )
        addon = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = addon
        spec.loader.exec_module(addon)

        # Trigger registration
        print("Registering add-on...")
        addon.register()
        print("Registration successful!")

        # Verify class registration in Blender API
        print("Verifying API integration...")
        assert hasattr(bpy.types.Scene, "realtime_overlay"), "Error: custom property group 'realtime_overlay' not found in Scene type."
        assert hasattr(bpy.ops.mesh, "realtime_overlay_analyze"), "Error: mesh.realtime_overlay_analyze operator not found"
        print("API registration check: PASSED")

        # Basic test of settings default values
        settings = bpy.context.scene.realtime_overlay
        
        # Verify new viewport overlay properties are registered and have correct defaults
        assert settings.show_overlay is False, "Error: show_overlay default should be False"
        assert settings.update_mode == 'REALTIME', f"Error: update_mode default is {settings.update_mode}, expected 'REALTIME'"
        assert abs(settings.update_interval - 0.5) < 1e-5, f"Error: update_interval default is {settings.update_interval}, expected 0.5"
        assert settings.check_multishared_edges is True, "Error: check_multishared_edges default should be True"
        assert settings.check_flipped_normals is True, "Error: check_flipped_normals default should be True"
        assert settings.max_vertices == 100000, f"Error: max_vertices default is {settings.max_vertices}, expected 100000"
        assert abs(settings.edge_width - 5.0) < 1e-5, f"Error: edge_width default is {settings.edge_width}, expected 5.0"
        assert abs(settings.vertex_size - 12.0) < 1e-5, f"Error: vertex_size default is {settings.vertex_size}, expected 12.0"
        assert settings.check_poles is False, "Error: check_poles default should be False"
        assert settings.check_interior_faces is True, "Error: check_interior_faces default should be True"
        assert settings.check_overhangs is False, "Error: check_overhangs default should be False"
        assert abs(settings.overhang_angle - 45.0) < 1e-5, f"Error: overhang_angle default is {settings.overhang_angle}, expected 45.0"
        assert settings.hud_position == 'BOTTOM_LEFT', f"Error: hud_position default is {settings.hud_position}, expected 'BOTTOM_LEFT'"
        print("Default settings check: PASSED")

        # Trigger unregistration
        print("Unregistering add-on...")
        addon.unregister()
        print("Unregistration successful!")

        assert not hasattr(bpy.types.Scene, "realtime_overlay"), "Error: custom property group 'realtime_overlay' was not cleaned up from Scene type."
        print("API unregistration check: PASSED")

        print("=== All Tests Completed Successfully ===")
        sys.exit(0)

    except Exception as e:
        import traceback
        print("\n--- TEST RUNNER CRITICAL EXCEPTION ---")
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    run_tests()
