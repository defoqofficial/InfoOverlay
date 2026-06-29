# Support dynamic script reloading when developing
if "bpy" in locals():
    import importlib
    if "properties" in locals():
        importlib.reload(properties)
    if "ui" in locals():
        importlib.reload(ui)
    if "preferences" in locals():
        importlib.reload(preferences)

import bpy
from . import properties
from . import ui
from . import preferences

# No bl_info dictionary is needed here for Blender 4.2+ extensions,
# as all metadata is managed via blender_manifest.toml.

def register():
    """Register all add-on modules and classes."""
    properties.register()
    preferences.register()
    ui.register()

def unregister():
    """Unregister all add-on modules and classes."""
    ui.unregister()
    preferences.unregister()
    properties.unregister()
