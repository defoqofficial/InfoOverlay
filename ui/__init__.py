# Support dynamic reloading
if "bpy" in locals():
    import importlib
    if "panel_main" in locals():
        importlib.reload(panel_main)
    if "viewport_overlay" in locals():
        importlib.reload(viewport_overlay)

import bpy
from . import panel_main
from . import viewport_overlay

def register():
    bpy.utils.register_class(panel_main.VIEW3D_PT_realtime_overlay_main)
    viewport_overlay.register()

def unregister():
    viewport_overlay.unregister()
    bpy.utils.unregister_class(panel_main.VIEW3D_PT_realtime_overlay_main)
