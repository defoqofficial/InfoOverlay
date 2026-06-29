import pytest
import os
import sys

# Add workspace directory to python path for pytest execution
workspace_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if workspace_dir not in sys.path:
    sys.path.insert(0, workspace_dir)

def test_addon_structure():
    """Verify that all required files and modules are in place."""
    assert os.path.exists(os.path.join(workspace_dir, "blender_manifest.toml"))
    assert os.path.exists(os.path.join(workspace_dir, "__init__.py"))
    assert os.path.exists(os.path.join(workspace_dir, "ui", "__init__.py"))
    assert os.path.exists(os.path.join(workspace_dir, "properties", "__init__.py"))
    assert os.path.exists(os.path.join(workspace_dir, "preferences", "__init__.py"))

def test_manifest_contents():
    """Read and verify basic manifest options."""
    manifest_path = os.path.join(workspace_dir, "blender_manifest.toml")
    with open(manifest_path, "r") as f:
        content = f.read()
    
    assert 'id = "realtime_overlay"' in content
    assert 'blender_version_min = "5.1.0"' in content
    assert 'type = "add-on"' in content
